import streamlit as st
import pandas as pd
import urllib.parse
from datetime import datetime
from db import (get_products, get_customers, add_bill, add_loyalty_points, get_store,
                hold_bill, get_held_bills, resume_held_bill, delete_held_bill,
                cancel_bill, get_bills, add_return, UNITS, get_product_by_code,
                search_products, search_bills, INDIAN_STATES)
from translations import t, LANGUAGES
from tamil_dict import translate_product_name, get_tamil_suggestions, TAMIL_GROCERY
from email_utils import get_email_config, send_bill_email
from billing import number_to_words_inr
from streamlit_searchbox import st_searchbox

L = st.session_state.get("lang", "en")

st.set_page_config(page_title="Billing", layout="wide")

st.markdown("""
<style>
    .bill-header { background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%); color: white; padding: 1.5rem; border-radius: 12px; margin-bottom: 1rem; }
    .bill-header h1 { color: white; margin: 0; }
    .bill-total { font-size: 2rem; font-weight: bold; color: #11998e; }
    .held-badge { background: #ffc107; color: #333; padding: 4px 10px; border-radius: 8px; font-size: 0.8rem; font-weight: bold; }
    .item-row { background: #f8f9fa; border-radius: 8px; padding: 0.3rem 0; margin: 2px 0; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="bill-header"><h1>🧾 Billing Counter</h1></div>', unsafe_allow_html=True)

store = get_store()
products = get_products()
customers = get_customers()

if not products:
    st.warning("No products in inventory. Add products first in the Inventory page.")
    st.stop()

products_df = pd.DataFrame(products).sort_values("name")

if "bill_items" not in st.session_state:
    st.session_state.bill_items = []

# --- Unit conversion helpers ---
UNIT_TO_BASE = {"kg": 1000, "g": 1, "litre": 1000, "ml": 1, "piece": 1, "dozen": 12,
                "packet": 1, "box": 1, "bundle": 1, "bottle": 1, "can": 1, "pouch": 1, "bag": 1}
UNIT_GROUPS = {"kg": "weight", "g": "weight", "litre": "volume", "ml": "volume"}

def get_compatible_units(base_unit):
    group = UNIT_GROUPS.get(base_unit)
    if group == "weight":
        return ["kg", "g"]
    elif group == "volume":
        return ["litre", "ml"]
    return UNITS

def convert_price(base_price, base_unit, new_unit):
    try:
        bp = float(base_price)
        if bp != bp:  # NaN check
            bp = 0.0
    except (TypeError, ValueError):
        bp = 0.0
    base_g = UNIT_TO_BASE.get(base_unit, 1)
    new_g = UNIT_TO_BASE.get(new_unit, 1)
    group_base = UNIT_GROUPS.get(base_unit)
    group_new = UNIT_GROUPS.get(new_unit)
    if group_base and group_base == group_new:
        return bp * (new_g / base_g)
    return bp

def _safe_float(val, default=0.0):
    try:
        v = float(val)
        if v != v:  # NaN check
            return default
        return v
    except (TypeError, ValueError):
        return default

tab_bill, tab_held, tab_returns, tab_cancel, tab_search = st.tabs([
    f"🧾 {t('new_bill', L)}", f"⏸️ {t('held_bills', L)}", f"↩️ {t('sale_returns', L)}", f"❌ {t('cancel_bill', L)}", f"🔍 {t('bill_search', L)}"
])

# ==================== NEW BILL ====================
with tab_bill:

    # --- Settings Row ---
    sc1, sc2, sc3, sc4 = st.columns([2, 2, 1, 1])
    with sc1:
        customer_names = ["Walk-in Customer"] + [c["name"] for c in customers]
        selected_customer = st.selectbox(t("customer", L), customer_names)
    with sc2:
        payment_method = st.selectbox(t("payment", L), [t("cash", L), "UPI", "Card", "Net Banking"])
    with sc3:
        discount_pct = st.number_input(t("bill_discount", L), min_value=0.0, max_value=100.0, value=0.0, step=0.5)
    with sc4:
        is_wholesale = st.checkbox(t("wholesale_rate", L), value=False)

    # --- Customer Purchase History ---
    if selected_customer != "Walk-in Customer":
        cust_bills = [b for b in get_bills() if b.get("customer_name") == selected_customer and b.get("status", "active") == "active"]
        if cust_bills:
            cust_bills_sorted = sorted(cust_bills, key=lambda x: x.get("created_at", ""), reverse=True)[:5]
            cust_total_spent = sum(b["total_amount"] for b in cust_bills)
            with st.expander(f"📜 {selected_customer}'s History — {len(cust_bills)} bills — ₹{cust_total_spent:,.0f} total", expanded=False):
                for cb in cust_bills_sorted:
                    top_items = ", ".join([f"{it.get('product','')} x{it.get('qty',1)}" for it in cb.get("items", [])[:3]])
                    more = f" +{len(cb.get('items',[]))-3} more" if len(cb.get("items", [])) > 3 else ""
                    st.markdown(f"**{cb['bill_number']}** — ₹{cb['total_amount']:,.2f} — {cb['created_at'][:10]} — {top_items}{more}")
                # Frequently bought items
                freq_items = {}
                for cb in cust_bills:
                    for it in cb.get("items", []):
                        name = it.get("product", "")
                        freq_items[name] = freq_items.get(name, 0) + it.get("qty", 0)
                top_freq = sorted(freq_items.items(), key=lambda x: x[1], reverse=True)[:5]
                if top_freq:
                    st.caption("🔄 Frequently bought: " + " | ".join([f"**{n}** ({q:.0f})" for n, q in top_freq]))

    # --- Barcode / Code / Search Input ---
    st.markdown("---")

    def _add_to_bill(product_id, name, unit, price, purchase_price, gst_rate, hsn_code, qty=1.0):
        price = _safe_float(price)
        purchase_price = _safe_float(purchase_price)
        gst_rate = _safe_float(gst_rate)
        qty = _safe_float(qty, 1.0)
        existing = next((i for i, item in enumerate(st.session_state.bill_items) if item["product_id"] == product_id), None)
        if existing is not None:
            st.session_state.bill_items[existing]["qty"] += qty
            st.session_state.bill_items[existing]["total"] = st.session_state.bill_items[existing]["qty"] * st.session_state.bill_items[existing]["price"]
            # Bump version so widget keys change, forcing Streamlit to re-create them
            st.session_state.bill_items_version = st.session_state.get("bill_items_version", 0) + 1
        else:
            st.session_state.bill_items.append({
                "product_id": product_id,
                "product": name,
                "qty": qty,
                "unit": unit,
                "price": price,
                "purchase_price": purchase_price,
                "gst_rate": gst_rate,
                "hsn_code": hsn_code,
                "item_discount": 0.0,
                "total": qty * price,
            })

    bc1, bc2 = st.columns([2, 3])

    with bc1:
        barcode_input = st.text_input(f"📷 {t('scan_barcode', L)}", placeholder=t("scan_barcode", L), key="barcode_input")

    with bc2:
        # Build display options with price/stock info for searchable dropdown
        product_options = []
        product_name_map = {}
        for _, row in products_df.iterrows():
            display_name = translate_product_name(row['name'], L)
            # Add Tamil transliteration aliases so searching works
            name_lower = row['name'].lower()
            aliases = [k for k in TAMIL_GROCERY if k != name_lower and (name_lower in k or k in name_lower)]
            alias_hint = f" ({' / '.join(aliases[:3])})" if aliases else ""
            label = f"{display_name}{alias_hint} — ₹{row['selling_price']:.2f}/{row.get('unit','piece')} | {t('stock', L)}: {row['stock']}"
            product_options.append(label)
            product_name_map[label] = row['name']

        if "prod_sel_counter" not in st.session_state:
            st.session_state.prod_sel_counter = 0

        selected_label = st.selectbox(
            f"🔍 {t('search_product', L)}",
            product_options,
            index=None,
            key=f"prod_sel_{st.session_state.prod_sel_counter}",
            placeholder=t("type_to_search", L),
        )
        selected_product = product_name_map.get(selected_label) if selected_label else None

    # Handle barcode/code scan — auto-add with qty 1
    if barcode_input:
        scanned = get_product_by_code(barcode_input)
        if scanned:
            use_price = scanned.get("wholesale_price", scanned["selling_price"]) if is_wholesale else scanned["selling_price"]
            _add_to_bill(scanned["id"], scanned["name"], scanned.get("unit", "piece"), use_price, scanned["purchase_price"], scanned.get("gst_rate", 0), scanned.get("hsn_code", ""))
            st.rerun()
        else:
            st.warning(f"{t('no_product_found', L)} {barcode_input}")

    # Product selected from dropdown → auto-add with qty 1, clear dropdown
    if selected_product:
        product_row = products_df[products_df["name"] == selected_product].iloc[0]
        use_price = product_row.get("wholesale_price", product_row["selling_price"]) if is_wholesale else product_row["selling_price"]
        _add_to_bill(int(product_row["id"]), selected_product, product_row.get("unit", "piece"), use_price, product_row["purchase_price"], float(product_row.get("gst_rate", 0)), product_row.get("hsn_code", ""))
        st.session_state.prod_sel_counter += 1
        st.rerun()

    # Real-time searchbox with suggestions as you type
    def _search_products(query):
        if not query or len(query) < 1:
            return []
        q = query.lower().strip()
        results = []
        seen_ids = set()

        # 1. Direct DB name search
        for _, row in products_df.iterrows():
            if q in row["name"].lower():
                if row["id"] not in seen_ids:
                    display = translate_product_name(row['name'], L)
                    label = f"{display} — ₹{row['selling_price']:.2f}/{row.get('unit','piece')} | Stock: {row['stock']}"
                    results.append((label, row['name']))
                    seen_ids.add(row["id"])

        # 2. Tamil dictionary search — find related product names
        tamil_sugs = get_tamil_suggestions(q)
        related_terms = set()
        for sug in tamil_sugs:
            tamil_val = sug["tamil"]
            for eng_key, tam_val in TAMIL_GROCERY.items():
                if tam_val == tamil_val:
                    related_terms.add(eng_key)
            related_terms.add(tamil_val)
        for term in related_terms:
            for _, row in products_df.iterrows():
                if term.lower() in row["name"].lower() and row["id"] not in seen_ids:
                    display = translate_product_name(row['name'], L)
                    label = f"{display} — ₹{row['selling_price']:.2f}/{row.get('unit','piece')} | Stock: {row['stock']}"
                    results.append((label, row['name']))
                    seen_ids.add(row["id"])

        return results

    selected_product_name = st_searchbox(
        _search_products,
        placeholder=t("type_to_search", L),
        label=f"⌨️ {t('type_to_search', L)}",
        clear_on_submit=True,
        key="product_searchbox",
    )

    # Auto-focus: find the searchbox iframe and focus its input
    st.components.v1.html("""
    <script>
    (function() {
        function focusSearchbox() {
            var iframes = window.parent.document.querySelectorAll('iframe');
            for (var i = 0; i < iframes.length; i++) {
                try {
                    var doc = iframes[i].contentDocument;
                    if (!doc) continue;
                    var input = doc.querySelector('input[type="text"]');
                    if (input) {
                        var ph = (input.getAttribute('placeholder') || '').toLowerCase();
                        if (ph.indexOf('search') >= 0 || ph.indexOf('type') >= 0) {
                            input.focus();
                            iframes[i].scrollIntoView({block: 'nearest'});
                            return;
                        }
                    }
                } catch(e) {}
            }
        }
        setTimeout(focusSearchbox, 400);
        setTimeout(focusSearchbox, 900);
        setTimeout(focusSearchbox, 1500);
    })();
    </script>
    """, height=0)

    if selected_product_name:
        match = products_df[products_df["name"] == selected_product_name]
        if not match.empty:
            row = match.iloc[0]
            use_price = row.get("wholesale_price", row["selling_price"]) if is_wholesale else row["selling_price"]
            _add_to_bill(int(row["id"]), row["name"], row.get("unit", "piece"), use_price, row["purchase_price"], float(row.get("gst_rate", 0)), row.get("hsn_code", ""))
            st.toast(f"✅ Added: {row['name']}")
            # Clear searchbox state so it won't re-trigger on next rerun
            for k in list(st.session_state.keys()):
                if k.startswith("product_searchbox"):
                    del st.session_state[k]
            st.rerun()

    # --- Bill Items Table (editable with item-wise discount & GST) ---
    if st.session_state.bill_items:
        st.markdown("---")
        # Table header styling
        st.markdown("""
        <div style="background:#f0f2f6;padding:10px 5px;border-radius:6px 6px 0 0;border-bottom:2px solid #999;display:flex;align-items:center;">
            <span style="width:5%;font-weight:bold;font-size:13px;text-align:center;">No</span>
            <span style="width:28%;font-weight:bold;font-size:13px;padding-left:8px;">""" + t('product', L) + """</span>
            <span style="width:15%;font-weight:bold;font-size:13px;text-align:center;">""" + t('qty', L) + """</span>
            <span style="width:12%;font-weight:bold;font-size:13px;text-align:center;">""" + t('unit', L) + """</span>
            <span style="width:15%;font-weight:bold;font-size:13px;text-align:center;">""" + t('rate', L) + """</span>
            <span style="width:15%;font-weight:bold;font-size:13px;text-align:center;">""" + t('total', L) + """</span>
            <span style="width:10%;font-weight:bold;font-size:13px;text-align:center;">""" + t('delete', L) + """</span>
        </div>
        """, unsafe_allow_html=True)

        bv = st.session_state.get("bill_items_version", 0)
        items_changed = False
        for idx, item in enumerate(st.session_state.bill_items):
            ic0, ic1, ic2, ic3, ic4, ic5, ic6 = st.columns([0.4, 2.5, 1.2, 1, 1.2, 1.2, 0.5])
            base_unit = item.get("base_unit", item["unit"])
            compatible = get_compatible_units(base_unit)
            new_item_disc = float(item.get("item_discount", 0))
            new_gst = float(item.get("gst_rate", 0))

            with ic0:
                st.markdown(f"<p style='padding-top:8px;font-weight:bold;text-align:center;'>{idx + 1}</p>", unsafe_allow_html=True)
            with ic1:
                st.text_input("p", value=translate_product_name(item["product"], L), disabled=True, key=f"prod_{bv}_{idx}", label_visibility="collapsed")
            with ic2:
                new_qty = st.number_input("q", min_value=0.01, value=float(item["qty"]), step=1.0, format="%.2f", key=f"qty_{bv}_{idx}", label_visibility="collapsed")
            with ic3:
                current_unit = item["unit"]
                unit_idx = compatible.index(current_unit) if current_unit in compatible else 0
                new_unit = st.selectbox("u", compatible, index=unit_idx, key=f"unit_{bv}_{idx}", label_visibility="collapsed")
            with ic4:
                new_price = convert_price(item.get("base_price", item["price"]), base_unit, new_unit)
                st.text_input("r", value=f"₹{new_price:.2f}", disabled=True, key=f"price_{bv}_{idx}", label_visibility="collapsed")
            with ic5:
                line_subtotal = new_qty * new_price
                disc_amt = line_subtotal * (new_item_disc / 100)
                after_disc = line_subtotal - disc_amt
                gst_amt_line = after_disc * (new_gst / 100)
                new_total = after_disc + gst_amt_line
                st.text_input("t", value=f"₹{new_total:.2f}", disabled=True, key=f"total_{bv}_{idx}", label_visibility="collapsed")
            with ic6:
                if st.button("🗑️", key=f"rm_{bv}_{idx}", use_container_width=True):
                    st.session_state.bill_items.pop(idx)
                    st.session_state.bill_items_version = bv + 1
                    st.rerun()

            if new_qty != item["qty"] or new_unit != item["unit"]:
                st.session_state.bill_items[idx]["qty"] = new_qty
                st.session_state.bill_items[idx]["unit"] = new_unit
                st.session_state.bill_items[idx]["price"] = new_price
                st.session_state.bill_items[idx]["total"] = new_total
                if "base_unit" not in st.session_state.bill_items[idx]:
                    st.session_state.bill_items[idx]["base_unit"] = base_unit
                    st.session_state.bill_items[idx]["base_price"] = item["price"]
                items_changed = True

        if items_changed:
            st.rerun()

        # --- Summary with CGST/SGST/IGST ---
        item_subtotal = sum(_safe_float(i["qty"]) * convert_price(_safe_float(i.get("base_price", i["price"])), i.get("base_unit", i["unit"]), i["unit"]) for i in st.session_state.bill_items)
        item_disc_total = sum(
            (_safe_float(i["qty"]) * convert_price(_safe_float(i.get("base_price", i["price"])), i.get("base_unit", i["unit"]), i["unit"])) * (_safe_float(i.get("item_discount", 0)) / 100)
            for i in st.session_state.bill_items
        )
        after_item_disc = item_subtotal - item_disc_total

        # Determine place of supply (inter-state vs intra-state)
        store_state = store.get("state_code", "33")
        cust_obj = next((c for c in customers if c["name"] == selected_customer), None)
        cust_state = cust_obj.get("state_code", "") if cust_obj else ""
        # If customer has GSTIN, derive state from first 2 digits
        cust_gstin = cust_obj.get("gstin", "") if cust_obj else ""
        if cust_gstin and len(cust_gstin) >= 2:
            cust_state = cust_gstin[:2]
        is_inter_state = bool(cust_state) and cust_state != store_state
        place_of_supply = cust_state if cust_state else store_state

        # Calculate GST per item and split into CGST/SGST or IGST
        item_gst_total = 0.0
        total_cgst = 0.0
        total_sgst = 0.0
        total_igst = 0.0
        for i in st.session_state.bill_items:
            line_sub = _safe_float(i["qty"]) * convert_price(_safe_float(i.get("base_price", i["price"])), i.get("base_unit", i["unit"]), i["unit"])
            line_disc = line_sub * (_safe_float(i.get("item_discount", 0)) / 100)
            taxable = line_sub - line_disc
            gst_rate = _safe_float(i.get("gst_rate", 0))
            gst_amt = taxable * (gst_rate / 100)
            item_gst_total += gst_amt
            if is_inter_state:
                total_igst += gst_amt
            else:
                total_cgst += gst_amt / 2
                total_sgst += gst_amt / 2

        subtotal_with_gst = after_item_disc + item_gst_total
        bill_disc_amt = subtotal_with_gst * (_safe_float(discount_pct) / 100)
        pre_round_total = subtotal_with_gst - bill_disc_amt

        # Also check store-level GST if no item-level GST
        store_gst_pct = _safe_float(store.get("gst_percent", 0))
        has_item_gst = any(_safe_float(i.get("gst_rate", 0)) > 0 for i in st.session_state.bill_items)
        if not has_item_gst and store_gst_pct > 0:
            store_gst_amt = after_item_disc * (store_gst_pct / 100)
            item_gst_total = store_gst_amt
            if is_inter_state:
                total_igst = store_gst_amt
                total_cgst = 0.0
                total_sgst = 0.0
            else:
                total_cgst = store_gst_amt / 2
                total_sgst = store_gst_amt / 2
                total_igst = 0.0
            subtotal_with_gst = after_item_disc + store_gst_amt
            bill_disc_amt = subtotal_with_gst * (_safe_float(discount_pct) / 100)
            pre_round_total = subtotal_with_gst - bill_disc_amt

        # Round-off to nearest rupee
        import math
        grand_total = round(pre_round_total)
        round_off = grand_total - pre_round_total
        taxable_amount = after_item_disc - bill_disc_amt

        st.markdown("---")
        sc1, sc2 = st.columns(2)
        with sc1:
            parts = [f"**Subtotal:** ₹{item_subtotal:.2f}"]
            if item_disc_total > 0:
                parts.append(f"**Item Disc:** -₹{item_disc_total:.2f}")
            if item_gst_total > 0:
                if is_inter_state:
                    parts.append(f"**IGST:** +₹{total_igst:.2f}")
                else:
                    parts.append(f"**CGST:** +₹{total_cgst:.2f}")
                    parts.append(f"**SGST:** +₹{total_sgst:.2f}")
            if discount_pct > 0:
                parts.append(f"**Bill Disc ({discount_pct}%):** -₹{bill_disc_amt:.2f}")
            if round_off != 0:
                parts.append(f"**Round Off:** ₹{round_off:+.2f}")
            parts.append(f"**{t('items', L)}:** {len(st.session_state.bill_items)}")
            st.markdown(" | ".join(parts))
        with sc2:
            st.markdown(f'<p class="bill-total">{t("grand_total", L)}: ₹{grand_total:.2f}</p>', unsafe_allow_html=True)

        # --- Print preview ---
        now = datetime.now().strftime("%d-%m-%Y %H:%M")
        bill_date = datetime.now().strftime("%d-%m-%Y")
        existing_bills = get_bills()
        next_bill_id = (max((b["id"] for b in existing_bills), default=0) + 1)
        next_bill_number = f"BILL-{next_bill_id:05d}"
        amount_words = number_to_words_inr(grand_total)
        total_qty = sum(_safe_float(i["qty"]) for i in st.session_state.bill_items)
        total_items = len(st.session_state.bill_items)
        UNIT_DISPLAY = {"piece": "Nos", "kg": "Kg", "g": "Gms", "litre": "Ltr", "ml": "Ml",
                        "dozen": "Dzn", "packet": "Pkt", "box": "Box", "bundle": "Bdl",
                        "bottle": "Btl", "can": "Can", "pouch": "Pch", "bag": "Bag"}
        item_rows_html = ""
        for sno, item in enumerate(st.session_state.bill_items, 1):
            prod_display = translate_product_name(item["product"], "ta")
            unit_label = UNIT_DISPLAY.get(item["unit"], item["unit"])
            qty_val = item["qty"]
            qty_str = str(int(qty_val)) if qty_val == int(qty_val) else f"{qty_val:.2f}"
            item_rows_html += f'<tr><td style="padding:3px;">{sno}.</td><td style="padding:3px;">{prod_display}</td><td style="text-align:center;padding:3px;">{qty_str}</td><td style="text-align:center;padding:3px;">{unit_label}</td><td style="text-align:right;padding:3px;">{item["total"]:.2f}</td></tr>'
        summary_lines = ""
        if item_disc_total > 0 or discount_pct > 0:
            total_discount = item_disc_total + bill_disc_amt
            summary_lines += f'<p style="font-size:11px;margin:2px 0;">Discount : -{total_discount:.2f}</p>'
        if item_gst_total > 0:
            if is_inter_state:
                summary_lines += f'<p style="font-size:11px;margin:2px 0;">IGST     : +{total_igst:.2f}</p>'
            else:
                summary_lines += f'<p style="font-size:11px;margin:2px 0;">CGST     : +{total_cgst:.2f}</p>'
                summary_lines += f'<p style="font-size:11px;margin:2px 0;">SGST     : +{total_sgst:.2f}</p>'
        if round_off != 0:
            summary_lines += f'<p style="font-size:11px;margin:2px 0;">Round Off: {round_off:+.2f}</p>'
        store_gstin_line = f'<p style="font-size:10px;text-align:center;margin:2px 0;">GSTIN: {store.get("gst_number","")}</p>' if store.get("gst_number") else ""
        store_phone_line = f'<p style="font-size:10px;text-align:center;margin:2px 0;">Ph: {store.get("phone","")}</p>' if store.get("phone") else ""
        store_addr_line = f'<p style="font-size:10px;text-align:center;margin:2px 0;">{store.get("address","")}</p>' if store.get("address") else ""
        cust_gstin_line = f'<p style="font-size:10px;margin:2px 0;">Customer GSTIN: {cust_gstin}</p>' if cust_gstin else ""
        pos_label = INDIAN_STATES.get(place_of_supply, "")
        pos_line = f'<p style="font-size:10px;margin:2px 0;">Place of Supply: {place_of_supply} - {pos_label}</p>' if item_gst_total > 0 else ""
        bill_html = f"""
        <div id="printable-bill" style="font-family:'Courier New',monospace;padding:15px;max-width:350px;margin:auto;background:#fff;color:#000;border:1px solid #ccc;">
            <p style="text-align:center;font-size:14px;font-weight:bold;margin:4px 0;">{store.get('name','')}</p>
            {store_addr_line}
            {store_phone_line}
            {store_gstin_line}
            <p style="text-align:center;font-size:18px;font-weight:bold;letter-spacing:3px;margin:8px 0;">CASH BILL</p>
            <p style="font-size:12px;margin:5px 0;"><span>Bill No : {next_bill_id}</span><span style="float:right;">Date : {bill_date}</span></p>
            {cust_gstin_line}
            {pos_line}
            <hr style="border:1px dashed #000;margin:5px 0;">
            <table style="width:100%;font-size:12px;border-collapse:collapse;">
                <tr style="border-bottom:1px solid #000;"><th style="text-align:left;padding:4px;">No</th><th style="text-align:left;padding:4px;">Item Name</th><th style="text-align:center;padding:4px;">Qty</th><th style="text-align:center;padding:4px;"></th><th style="text-align:right;padding:4px;">Amount</th></tr>
                {item_rows_html}
            </table>
            <hr style="border:1px dashed #000;margin:5px 0;">
            {summary_lines}
            <table style="width:100%;margin:8px 0;border:none;border-collapse:collapse;">
                <tr>
                    <td style="font-size:14px;font-weight:bold;text-align:left;border:none;padding:0;">NET AMOUNT</td>
                    <td style="font-size:22px;font-weight:bold;text-align:right;border:none;padding:0;">{grand_total:.2f}</td>
                </tr>
            </table>
            <hr style="border:1px dashed #000;margin:5px 0;">
            <p style="font-size:11px;margin:4px 0;">{amount_words}</p>
            <p style="font-size:11px;margin:3px 0;">Total Items  : {total_items}</p>
            <p style="font-size:11px;margin:3px 0;">Total Qty    : {total_qty:.2f}</p>
        </div>
        """
        bill_height = 350 + (len(st.session_state.bill_items) * 30)
        print_btn = '<button onclick="printBill()" style="background:linear-gradient(135deg,#11998e,#38ef7d);color:white;padding:14px;font-size:16px;border:none;border-radius:8px;cursor:pointer;width:100%;font-weight:bold;margin-top:10px;">🖨️ PRINT BILL</button>'
        print_js = """<script>function printBill(){var c=document.getElementById('printable-bill').outerHTML;var w=window.open('','_blank');w.document.write('<html><head><title>Bill</title><style>@page{margin:0;size:80mm auto;}body{margin:0;padding:5px;font-family:Courier New,monospace;width:76mm;}table{width:100%;border-collapse:collapse;}td,th{padding:3px;}</style></head><body>');w.document.write(c);w.document.write('</body></html>');w.document.close();w.print();}</script>"""
        st.components.v1.html(bill_html + print_js + print_btn, height=bill_height, scrolling=True)

        # WhatsApp Share
        wa_items = "\\n".join([f"• {it['product']} x{it['qty']} {it['unit']} = ₹{it['total']:.2f}" for it in st.session_state.bill_items])
        wa_text = f"🧾 *{store['name']}*\\n📋 Bill No: {next_bill_number}\\n📅 Date: {now}\\n👤 Customer: {selected_customer}\\n\\n{wa_items}\\n\\n💰 *Total: ₹{grand_total:.2f}*\\n💳 Payment: {payment_method}\\n\\nThank you for shopping with us! 🙏"
        wa_encoded = urllib.parse.quote(wa_text)
        wa_btn_html = f'<a href="https://wa.me/?text={wa_encoded}" target="_blank" style="display:block;background:linear-gradient(135deg,#25D366,#128C7E);color:white;padding:12px;font-size:15px;border:none;border-radius:8px;cursor:pointer;width:100%;font-weight:bold;text-align:center;text-decoration:none;">📱 Share on WhatsApp</a>'
        st.components.v1.html(wa_btn_html, height=55)

        # --- Action Buttons ---
        b1, b2, b3, b4, b5 = st.columns(5)
        # Common args for save_bill
        _bill_kwargs = dict(
            cgst=total_cgst, sgst=total_sgst, igst=total_igst,
            customer_gstin=cust_gstin, place_of_supply=place_of_supply,
            round_off=round_off, taxable_amount=taxable_amount,
        )
        with b1:
            if st.button(f"💾 {t('save_bill', L)}", type="primary", use_container_width=True):
                bill = add_bill(selected_customer, st.session_state.bill_items, item_subtotal, bill_disc_amt + item_disc_total, item_gst_total, grand_total, payment_method, "sales", is_wholesale, **_bill_kwargs)
                if selected_customer != "Walk-in Customer":
                    cust = next((c for c in customers if c["name"] == selected_customer), None)
                    if cust:
                        add_loyalty_points(cust["id"], grand_total)
                st.session_state.last_bill = bill
                st.session_state.bill_items = []
                st.success(f"Bill {bill['bill_number']} saved!")
                st.rerun()
        with b2:
            if st.button(f"💾 {t('save_only', L)}", use_container_width=True):
                bill = add_bill(selected_customer, st.session_state.bill_items, item_subtotal, bill_disc_amt + item_disc_total, item_gst_total, grand_total, payment_method, "sales", is_wholesale, **_bill_kwargs)
                if selected_customer != "Walk-in Customer":
                    cust = next((c for c in customers if c["name"] == selected_customer), None)
                    if cust:
                        add_loyalty_points(cust["id"], grand_total)
                st.session_state.bill_items = []
                st.success(f"Bill {bill['bill_number']} saved!")
                st.rerun()
        with b3:
            if st.button(f"⏸️ {t('hold_bill', L)}", use_container_width=True):
                st.session_state.show_hold_form = True

        # Hold Bill form — ask for name & phone
        if st.session_state.get("show_hold_form", False):
            st.markdown("---")
            st.markdown(f"### ⏸️ {t('hold_bill', L)}")
            hf1, hf2 = st.columns(2)
            with hf1:
                hold_name = st.text_input("Customer Name", value=selected_customer if selected_customer != "Walk-in Customer" else "", key="hold_name", placeholder="Enter customer name")
            with hf2:
                hold_phone = st.text_input("Phone Number", key="hold_phone", placeholder="Enter phone number")
            hb1, hb2 = st.columns(2)
            with hb1:
                if st.button("✅ Confirm Hold", type="primary", use_container_width=True):
                    if hold_name and hold_phone:
                        hold_bill(hold_name, st.session_state.bill_items, f"Held at {now}", hold_phone)
                        st.session_state.bill_items = []
                        st.session_state.show_hold_form = False
                        st.success("Bill put on hold!")
                        st.rerun()
                    else:
                        st.warning("Please enter both customer name and phone number.")
            with hb2:
                if st.button("❌ Cancel", use_container_width=True):
                    st.session_state.show_hold_form = False
                    st.rerun()
        with b4:
            if st.button(f"📋 {t('estimate', L)}", use_container_width=True):
                bill = add_bill(selected_customer, st.session_state.bill_items, item_subtotal, bill_disc_amt + item_disc_total, item_gst_total, grand_total, payment_method, "estimate", is_wholesale, **_bill_kwargs)
                st.session_state.bill_items = []
                st.info(f"Estimate {bill['bill_number']} saved.")
                st.rerun()
        with b5:
            if st.button(f"🗑️ {t('clear_all', L)}", use_container_width=True):
                st.session_state.bill_items = []
                st.rerun()

        # Email Bill to customer
        email_cfg = get_email_config(store)
        if email_cfg.get("enabled"):
            cust_obj = next((c for c in customers if c["name"] == selected_customer), None)
            cust_email = cust_obj.get("email", "") if cust_obj else ""
            if cust_email or selected_customer != "Walk-in Customer":
                em1, em2 = st.columns([3, 1])
                with em1:
                    bill_email_to = st.text_input("📧 Email bill to", value=cust_email, key="bill_email_to", placeholder="customer@email.com")
                with em2:
                    st.markdown("<br>", unsafe_allow_html=True)
                    if st.button("📧 Send Bill", use_container_width=True, key="send_bill_email"):
                        if bill_email_to:
                            bill_data = {
                                "bill_number": next_bill_number,
                                "customer_name": selected_customer,
                                "items": st.session_state.bill_items,
                                "subtotal": item_subtotal,
                                "discount": bill_disc_amt + item_disc_total,
                                "gst": item_gst_total,
                                "total_amount": grand_total,
                                "payment_method": payment_method,
                                "created_at": now,
                            }
                            with st.spinner("Sending bill email..."):
                                ok, msg = send_bill_email(store, bill_email_to, bill_data)
                            if ok:
                                st.success(msg)
                            else:
                                st.error(msg)
                        else:
                            st.warning("Enter customer email address.")
    else:
        st.markdown(f"""
        <div style="text-align:center; padding:2rem; background:#f0f8f0; border-radius:12px; border:2px dashed #38ef7d;">
            <h3 style="color:#888;">🛒 {t('no_items_in_bill', L)}</h3>
            <p style="color:#aaa;">{t('scan_or_search', L)}</p>
        </div>
        """, unsafe_allow_html=True)

# ==================== HELD BILLS ====================
with tab_held:
    held_bills = get_held_bills()
    if not held_bills:
        st.info("No bills on hold.")
    else:
        st.subheader(f"⏸️ {len(held_bills)} Held Bill(s)")
        hs1, hs2 = st.columns(2)
        with hs1:
            held_name_search = st.text_input("🔍 Search by Name", key="held_name_search", placeholder="Customer name...")
        with hs2:
            held_phone_search = st.text_input("📞 Search by Phone", key="held_phone_search", placeholder="Phone number...")

        filtered_held = held_bills
        if held_name_search:
            filtered_held = [h for h in filtered_held if held_name_search.lower() in h.get("customer_name", "").lower()]
        if held_phone_search:
            filtered_held = [h for h in filtered_held if held_phone_search in h.get("phone", "")]

        if not filtered_held:
            st.warning("No held bills found matching your search.")

        # Sort: bills older than 15 days come first
        from datetime import datetime as _dt
        def _hold_age_days(h):
            try:
                created = _dt.strptime(h.get("created_at", ""), "%Y-%m-%d %H:%M:%S")
                return (_dt.now() - created).days
            except (ValueError, TypeError):
                return 0

        filtered_held = sorted(filtered_held, key=lambda h: _hold_age_days(h), reverse=True)

        for h in filtered_held:
            hold_num = h.get('hold_number', f"HOLD-{h['id']:05d}")
            phone_str = f" | 📞 {h['phone']}" if h.get('phone') else ""
            age_days = _hold_age_days(h)
            if age_days > 15:
                st.markdown(f'<div style="background:#ffe0e0;border:2px solid #ff4444;border-radius:8px;padding:8px 12px;margin-bottom:4px;"><strong>⚠️ {age_days} days old</strong></div>', unsafe_allow_html=True)
            with st.expander(f"🧾 {hold_num} | {h['customer_name']}{phone_str} — {len(h['items'])} items — {h['created_at']}" + (f" ⚠️ {age_days}d" if age_days > 15 else "")):
                hdf = pd.DataFrame(h["items"])
                hcols = [c for c in ["product", "qty", "unit", "price", "total"] if c in hdf.columns]
                if hcols:
                    st.dataframe(hdf[hcols], use_container_width=True)
                htotal = sum(_safe_float(i.get("total", 0)) for i in h["items"])
                st.markdown(f"**Total: ₹{htotal:,.2f}**")
                if h.get("note"):
                    st.caption(h["note"])

                # Print preview for held bill
                h_now = h.get("created_at", "")
                hold_html = f"""
                <div id="hold-bill-{h['id']}" style="font-family:'Courier New',monospace;padding:20px;max-width:420px;margin:auto;border:2px dashed #333;background:#fafafa;">
                    <h2 style="text-align:center;margin:0;color:#333;">{store['name']}</h2>
                    <p style="text-align:center;margin:2px 0;font-size:12px;color:#666;">{store.get('address','')}</p>
                    <p style="text-align:center;margin:2px 0;font-size:12px;color:#666;">Ph: {store.get('phone','')}</p>
                    <hr style="border:1px dashed #999;">
                    <p style="font-size:13px;text-align:center;"><strong>{hold_num}</strong> <span style="color:#ffc107;font-weight:bold;">(ON HOLD)</span></p>
                    <p style="font-size:12px;"><strong>Customer:</strong> {h['customer_name']} {f'| <strong>Ph:</strong> {h["phone"]}' if h.get("phone") else ''}</p>
                    <p style="font-size:12px;"><strong>Date:</strong> {h_now}</p>
                    <hr style="border:1px dashed #999;">
                    <table style="width:100%;border-collapse:collapse;font-size:12px;">
                        <tr style="border-bottom:2px solid #333;"><th style="text-align:left;padding:4px;">Item</th><th style="text-align:center;padding:4px;">Qty</th><th style="text-align:right;padding:4px;">Rate</th><th style="text-align:right;padding:4px;">Amt</th></tr>
                """
                for hi in h["items"]:
                    hi_name = translate_product_name(hi.get("product", ""), "ta")
                    hi_total = _safe_float(hi.get("total", 0))
                    hold_html += f'<tr style="border-bottom:1px dotted #ccc;"><td style="text-align:left;padding:3px;">{hi_name}</td><td style="text-align:center;padding:3px;">{hi.get("qty",1)} {hi.get("unit","")}</td><td style="text-align:right;padding:3px;">₹{_safe_float(hi.get("price",0)):.2f}</td><td style="text-align:right;padding:3px;">₹{hi_total:.2f}</td></tr>'
                hold_html += f'</table><hr style="border:2px solid #333;"><h2 style="text-align:right;margin:5px 0;color:#ffc107;">TOTAL: ₹{htotal:.2f}</h2><hr style="border:1px dashed #999;"><p style="text-align:center;font-size:11px;color:#888;">Bill on hold — pending collection</p></div>'
                st.markdown(hold_html, unsafe_allow_html=True)

                hold_print_js = f"""<script>function printHold{h['id']}(){{var c=document.getElementById('hold-bill-{h["id"]}').outerHTML;var w=window.open('','_blank');w.document.write('<html><head><title>Hold Bill</title><style>body{{margin:0;padding:20px;font-family:Courier New,monospace;}}table{{width:100%;border-collapse:collapse;}}td,th{{padding:3px;}}</style></head><body>');w.document.write(c);w.document.write('</body></html>');w.document.close();w.print();}}</script>"""
                st.components.v1.html(
                    hold_print_js + f'<button onclick="printHold{h["id"]}()" style="background:linear-gradient(135deg,#ffc107,#ff9800);color:#333;padding:10px;font-size:14px;border:none;border-radius:8px;cursor:pointer;width:100%;font-weight:bold;">🖨️ Print Hold Bill</button>',
                    height=50,
                )

                hc1, hc2 = st.columns(2)
                with hc1:
                    if st.button("▶️ Resume", key=f"resume_{h['id']}", type="primary", use_container_width=True):
                        entry = resume_held_bill(h["id"])
                        if entry:
                            st.session_state.bill_items = entry["items"]
                        st.success("Bill resumed! Switch to New Bill tab.")
                        st.rerun()
                with hc2:
                    if st.button("🗑️ Delete", key=f"delhold_{h['id']}", use_container_width=True):
                        delete_held_bill(h["id"])
                        st.success("Held bill deleted.")
                        st.rerun()

# ==================== SALE RETURNS ====================
with tab_returns:
    st.subheader("↩️ Sale Return")
    st.caption("Return items from a previous bill. Stock will be added back.")

    all_bills = [b for b in get_bills() if b.get("status", "active") == "active"]
    if not all_bills:
        st.info("No active bills to return from.")
    else:
        bill_opts = [f"{b['bill_number']} — {b['customer_name']} — ₹{b['total_amount']:,.2f} ({b['created_at']})" for b in all_bills[-50:]]
        sel_bill = st.selectbox("Select Bill", bill_opts[::-1], key="return_bill")
        sel_bill_num = sel_bill.split(" — ")[0]
        bill_data = next(b for b in all_bills if b["bill_number"] == sel_bill_num)

        st.markdown(f"**Bill:** {sel_bill_num} | **Customer:** {bill_data['customer_name']} | **Total:** ₹{bill_data['total_amount']:,.2f}")

        bill_items = bill_data.get("items", [])
        if bill_items:
            idf = pd.DataFrame(bill_items)
            icols = [c for c in ["product", "qty", "unit", "price", "total"] if c in idf.columns]
            st.dataframe(idf[icols], use_container_width=True)

            ret_items_idx = st.multiselect("Select items to return (by #)", list(range(1, len(bill_items) + 1)), key="ret_items")
            ret_reason = st.text_input("Return Reason", key="ret_reason")

            if ret_items_idx and st.button("↩️ Process Return", type="primary", use_container_width=True):
                return_items = [bill_items[i - 1] for i in ret_items_idx]
                return_amount = sum(it.get("total", 0) for it in return_items)
                add_return(sel_bill_num, return_items, return_amount, ret_reason)
                st.success(f"Return processed! ₹{return_amount:.2f} — Stock restored.")
                st.rerun()

# ==================== CANCEL BILL ====================
with tab_cancel:
    st.subheader("❌ Cancel Bill")
    st.caption("Cancel a bill — stock will be restored and entry reversed.")

    active_bills = [b for b in get_bills() if b.get("status", "active") == "active"]
    if not active_bills:
        st.info("No active bills to cancel.")
    else:
        cancel_opts = [f"{b['bill_number']} — {b['customer_name']} — ₹{b['total_amount']:,.2f} ({b['created_at']})" for b in active_bills[-30:]]
        sel_cancel = st.selectbox("Select Bill to Cancel", cancel_opts[::-1], key="cancel_bill")
        cancel_num = sel_cancel.split(" — ")[0]
        cancel_data = next(b for b in active_bills if b["bill_number"] == cancel_num)

        st.markdown(f"**Bill:** {cancel_num} | **Amount:** ₹{cancel_data['total_amount']:,.2f} | **Date:** {cancel_data['created_at']}")

        cancel_items = cancel_data.get("items", [])
        if cancel_items:
            cdf = pd.DataFrame(cancel_items)
            ccols = [c for c in ["product", "qty", "unit", "price", "total"] if c in cdf.columns]
            st.dataframe(cdf[ccols], use_container_width=True)

        cancel_reason = st.text_input("Cancel Reason", key="cancel_reason")
        if st.button("❌ Cancel This Bill", type="primary", use_container_width=True):
            cancel_bill(cancel_data["id"], cancel_reason)
            st.success(f"Bill {cancel_num} cancelled! Stock restored.")
            st.rerun()

# ==================== BILL SEARCH / REPRINT ====================
with tab_search:
    st.subheader("🔍 Bill Search & Reprint")

    src1, src2, src3 = st.columns(3)
    with src1:
        search_q = st.text_input("Bill # or Customer", key="bill_search_q")
    with src2:
        from datetime import date
        search_date = st.date_input("Date", value=date.today(), key="bill_search_date")
    with src3:
        search_type = st.selectbox("Type", ["All", "sales", "estimate"], key="bill_search_type")

    results = search_bills(
        query=search_q,
        date_from=search_date.strftime("%Y-%m-%d"),
        date_to=search_date.strftime("%Y-%m-%d"),
        bill_type=search_type if search_type != "All" else None,
    )

    if results:
        st.markdown(f"**{len(results)} bill(s) found**")
        for bill in reversed(results[-20:]):
            status_icon = "✅" if bill.get("status") == "active" else "❌"
            with st.expander(f"{status_icon} {bill['bill_number']} — {bill['customer_name']} — ₹{bill['total_amount']:,.2f} — {bill['created_at']}"):
                if bill.get("items"):
                    bdf = pd.DataFrame(bill["items"])
                    bcols = [c for c in ["product", "qty", "unit", "price", "total"] if c in bdf.columns]
                    st.dataframe(bdf[bcols], use_container_width=True)

                gst_detail = ""
                if bill.get("cgst", 0) > 0 or bill.get("sgst", 0) > 0:
                    gst_detail = f"CGST: ₹{bill.get('cgst',0):,.2f} | SGST: ₹{bill.get('sgst',0):,.2f}"
                elif bill.get("igst", 0) > 0:
                    gst_detail = f"IGST: ₹{bill.get('igst',0):,.2f}"
                else:
                    gst_detail = f"GST: ₹{bill.get('gst', 0):,.2f}"
                st.markdown(f"**Subtotal:** ₹{bill.get('subtotal', 0):,.2f} | **Discount:** ₹{bill.get('discount', 0):,.2f} | **{gst_detail}** | **Total:** ₹{bill['total_amount']:,.2f}")
                extra_info = f"Payment: {bill.get('payment_method', 'N/A')} | Type: {bill.get('bill_type', 'sales')} | Status: {bill.get('status', 'active')}"
                if bill.get("customer_gstin"):
                    extra_info += f" | GSTIN: {bill['customer_gstin']}"
                st.caption(extra_info)

                # Reprint button
                reprint_html = f"""
                <div id="reprint-{bill['id']}" style="font-family:'Courier New',monospace;padding:15px;max-width:400px;border:1px dashed #999;background:#fafafa;display:none;">
                    <h3 style="text-align:center;margin:0;">{store['name']}</h3>
                    <p style="text-align:center;font-size:11px;">{store.get('address','')} | Ph: {store.get('phone','')}</p>
                    <hr><p style="font-size:11px;">Bill: {bill['bill_number']} | Date: {bill['created_at']} | Customer: {bill['customer_name']}</p>
                    <table style="width:100%;font-size:11px;border-collapse:collapse;">
                        <tr style="border-bottom:1px solid #333;"><th>Item</th><th>Qty</th><th>Rate</th><th>Amt</th></tr>
                """
                for it in bill.get("items", []):
                    reprint_html += f"<tr><td>{it.get('product','')}</td><td>{it.get('qty','')} {it.get('unit','')}</td><td>₹{it.get('price',0):.2f}</td><td>₹{it.get('total',0):.2f}</td></tr>"
                reprint_html += f"""</table><hr><h3 style="text-align:right;">TOTAL: ₹{bill['total_amount']:.2f}</h3></div>"""

                reprint_js = f"""<script>function reprint_{bill['id']}(){{var el=document.getElementById('reprint-{bill['id']}');el.style.display='block';var w=window.open('','_blank');w.document.write('<html><head><title>Bill</title><style>body{{margin:0;padding:20px;font-family:Courier New,monospace;}}table{{width:100%;}}td,th{{padding:3px;}}</style></head><body>');w.document.write(el.outerHTML);w.document.write('</body></html>');w.document.close();w.print();el.style.display='none';}}</script>"""
                st.components.v1.html(
                    reprint_html + reprint_js + f'<button onclick="reprint_{bill["id"]}()" style="background:#11998e;color:white;padding:8px 16px;border:none;border-radius:6px;cursor:pointer;font-weight:bold;">🖨️ Reprint</button>',
                    height=50,
                )
    else:
        st.info("No bills found for the selected criteria.")
