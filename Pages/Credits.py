import streamlit as st
import pandas as pd
import urllib.parse
from datetime import datetime, date
from db import (
    get_credits, add_credit, add_credit_payment, get_pending_credits,
    delete_credit, add_items_to_credit, get_products, update_stock,
    get_store,
)

st.set_page_config(page_title="Credits & Debts", layout="wide")

st.markdown("""
<style>
    .credit-header { background: linear-gradient(135deg, #e55d87 0%, #5fc3e4 100%); color: white; padding: 1.5rem; border-radius: 12px; margin-bottom: 1rem; }
    .credit-header h1 { color: white; margin: 0; }
    .pending-card { background: linear-gradient(135deg, #eb3349, #f45c43); color: white; padding: 1.2rem; border-radius: 12px; text-align: center; }
    .cleared-card { background: linear-gradient(135deg, #11998e, #38ef7d); color: white; padding: 1.2rem; border-radius: 12px; text-align: center; }
    .pending-card h2, .cleared-card h2 { color: white; margin: 0; font-size: 2rem; }
    .pending-card p, .cleared-card p { color: white; margin: 0; opacity: 0.9; }
    .payment-entry { background: #f0f8f0; padding: 0.5rem 1rem; border-radius: 6px; margin: 0.3rem 0; font-size: 0.9rem; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="credit-header"><h1>💳 Credits & Debts</h1></div>', unsafe_allow_html=True)

credits = get_credits()
pending = get_pending_credits()
cleared = [c for c in credits if c["status"] == "cleared"]
products = get_products()

total_debt = sum(c["balance"] for c in pending)
total_collected = sum(c["paid_amount"] for c in credits)

s1, s2, s3, s4 = st.columns(4)
with s1:
    st.markdown(f'<div class="pending-card"><h2>₹{total_debt:,.2f}</h2><p>Total Pending</p></div>', unsafe_allow_html=True)
with s2:
    st.markdown(f'<div class="cleared-card"><h2>₹{total_collected:,.2f}</h2><p>Collected</p></div>', unsafe_allow_html=True)
with s3:
    st.metric("Pending", len(pending))
with s4:
    st.metric("Cleared", len(cleared))

st.markdown("---")

tab_new, tab_add_items, tab_pending_tab, tab_pay, tab_all = st.tabs([
    "🛒 New Debt Bill", "➕ Add to Existing Debt", "🔴 Pending Debts", "💰 Record Payment", "📋 All Records"
])

# ==================== NEW DEBT BILL ====================
with tab_new:
    st.subheader("Create a new debt bill with products")

    if "debt_items" not in st.session_state:
        st.session_state.debt_items = []

    if not products:
        st.warning("No products in inventory.")
    else:
        products_df = pd.DataFrame(products).sort_values("name")

        dc1, dc2 = st.columns([1, 1])
        with dc1:
            cust_name = st.text_input("Customer Name", key="debt_cust")
            phone = st.text_input("Phone Number", key="debt_phone")
            note = st.text_input("Note (optional)", key="debt_note")

        with dc2:
            search = st.text_input("🔍 Search Product", key="debt_search")
            if search:
                filt = products_df[products_df["name"].str.contains(search, case=False, na=False)]
            else:
                filt = products_df

            if not filt.empty:
                sel_prod = st.selectbox("Product", filt["name"], key="debt_prod")
                prow = filt[filt["name"] == sel_prod].iloc[0]
                punit = prow.get("unit", "piece")
                st.caption(f"₹{prow['selling_price']:.2f}/{punit} | Stock: {prow.get('stock', 0)} {punit}")
                dqty = st.number_input("Qty", min_value=0.01, value=1.0, format="%f", key="debt_qty")
                if st.button("➕ Add Item", type="primary", use_container_width=True, key="debt_add_btn"):
                    st.session_state.debt_items.append({
                        "product_id": int(prow["id"]),
                        "product": sel_prod,
                        "qty": dqty,
                        "unit": punit,
                        "price": prow["selling_price"],
                        "total": dqty * prow["selling_price"],
                    })
                    st.rerun()

        if st.session_state.debt_items:
            df = pd.DataFrame(st.session_state.debt_items)
            show = df[["product", "qty", "unit", "price", "total"]].copy()
            show.index = range(1, len(show) + 1)
            show.columns = ["Product", "Qty", "Unit", "Price (₹)", "Total (₹)"]
            st.dataframe(show, use_container_width=True)

            debt_total = sum(i["total"] for i in st.session_state.debt_items)
            st.markdown(f"### Debt Total: ₹{debt_total:,.2f}")

            paid_now = st.number_input("Amount Paid Now (₹)", min_value=0.0, value=0.0, format="%.2f", key="debt_paid")

            bc1, bc2, bc3 = st.columns(3)
            with bc1:
                if st.button("💾 Save Debt Bill", type="primary", use_container_width=True):
                    if not cust_name:
                        st.error("Customer name is required.")
                    else:
                        bill_num = f"DEBT-{datetime.now().strftime('%Y%m%d%H%M%S')}"
                        add_credit(cust_name, phone, bill_num, debt_total, paid_now, note, st.session_state.debt_items)
                        for item in st.session_state.debt_items:
                            if "product_id" in item:
                                update_stock(item["product_id"], -item["qty"])
                        st.session_state.debt_items = []
                        balance = debt_total - paid_now
                        st.success(f"Debt bill created! Balance: ₹{balance:.2f}")
                        st.rerun()
            with bc2:
                rm_idx = st.selectbox("Remove #", list(range(1, len(st.session_state.debt_items) + 1)), key="debt_rm")
                if st.button("🗑️ Remove", key="debt_rm_btn"):
                    st.session_state.debt_items.pop(rm_idx - 1)
                    st.rerun()
            with bc3:
                if st.button("🗑️ Clear All", key="debt_clear"):
                    st.session_state.debt_items = []
                    st.rerun()
        else:
            st.info("Add products above to create a debt bill.")

# ==================== ADD TO EXISTING DEBT ====================
with tab_add_items:
    if not pending:
        st.info("No pending debts to add items to.")
    elif not products:
        st.warning("No products in inventory.")
    else:
        st.subheader("Add more products to an existing debt")

        pending_opts = [
            f"{c['customer_name']} — {c['bill_number']} — Balance: ₹{c['balance']:,.2f} (ID: {c['id']})"
            for c in pending
        ]
        sel_debt = st.selectbox("Select Debt", pending_opts, key="additem_debt")
        sel_debt_id = int(sel_debt.split("ID: ")[1].rstrip(")"))
        sel_credit_entry = next(c for c in pending if c["id"] == sel_debt_id)

        st.markdown(f"**Customer:** {sel_credit_entry['customer_name']} | **Current Balance:** ₹{sel_credit_entry['balance']:,.2f} | **Total:** ₹{sel_credit_entry['total_amount']:,.2f}")

        existing_items = sel_credit_entry.get("items", [])
        if existing_items:
            st.caption("Current items in this debt:")
            edf = pd.DataFrame(existing_items)
            ecols = [c for c in ["product", "qty", "unit", "price", "total"] if c in edf.columns]
            if ecols:
                st.dataframe(edf[ecols], use_container_width=True)

        st.markdown("---")

        if "add_debt_items" not in st.session_state:
            st.session_state.add_debt_items = []

        products_df = pd.DataFrame(products).sort_values("name")
        ac1, ac2, ac3, ac4 = st.columns([3, 2, 1, 1])
        with ac1:
            asearch = st.text_input("🔍 Search", key="adddebt_search", label_visibility="collapsed", placeholder="Search product...")
        with ac2:
            if asearch:
                afilt = products_df[products_df["name"].str.contains(asearch, case=False, na=False)]
            else:
                afilt = products_df
            if not afilt.empty:
                asel = st.selectbox("Product", afilt["name"], key="adddebt_prod", label_visibility="collapsed")
            else:
                asel = None
        if asel and not afilt.empty:
            arow = afilt[afilt["name"] == asel].iloc[0]
            aunit = arow.get("unit", "piece")
            with ac3:
                aqty = st.number_input("Qty", min_value=0.01, value=1.0, format="%f", key="adddebt_qty", label_visibility="collapsed")
            with ac4:
                if st.button("➕ Add", type="primary", use_container_width=True, key="adddebt_btn"):
                    st.session_state.add_debt_items.append({
                        "product_id": int(arow["id"]),
                        "product": asel,
                        "qty": aqty,
                        "unit": aunit,
                        "price": arow["selling_price"],
                        "total": aqty * arow["selling_price"],
                    })
                    st.rerun()
            st.caption(f"**{asel}** — ₹{arow['selling_price']:.2f}/{aunit}")

        if st.session_state.add_debt_items:
            adf = pd.DataFrame(st.session_state.add_debt_items)
            ashow = adf[["product", "qty", "unit", "price", "total"]].copy()
            ashow.index = range(1, len(ashow) + 1)
            ashow.columns = ["Product", "Qty", "Unit", "Price (₹)", "Total (₹)"]
            st.dataframe(ashow, use_container_width=True)

            add_total = sum(i["total"] for i in st.session_state.add_debt_items)
            new_balance = sel_credit_entry["balance"] + add_total
            st.markdown(f"**Adding:** ₹{add_total:,.2f} | **New Balance will be:** ₹{new_balance:,.2f}")

            ab1, ab2 = st.columns(2)
            with ab1:
                if st.button("💾 Add Items to Debt", type="primary", use_container_width=True, key="adddebt_save"):
                    add_items_to_credit(sel_debt_id, st.session_state.add_debt_items, add_total)
                    for item in st.session_state.add_debt_items:
                        if "product_id" in item:
                            update_stock(item["product_id"], -item["qty"])
                    st.session_state.add_debt_items = []
                    st.success(f"Items added! New balance: ₹{new_balance:.2f}")
                    st.rerun()
            with ab2:
                if st.button("🗑️ Clear", key="adddebt_clear"):
                    st.session_state.add_debt_items = []
                    st.rerun()

# ==================== PENDING DEBTS ====================
with tab_pending_tab:
    if not pending:
        st.success("No pending debts! All cleared.")
    else:
        store = get_store()

        def _debt_age_days(c):
            try:
                created = datetime.strptime(c.get("created_at", ""), "%Y-%m-%d %H:%M:%S")
                return (datetime.now() - created).days
            except (ValueError, TypeError):
                return 0

        ps1, ps2 = st.columns(2)
        with ps1:
            search = st.text_input("🔍 Search by name or phone", key="search_pending")
        with ps2:
            sort_by = st.selectbox("Sort by", ["Oldest First", "Highest Balance", "Newest First"], key="debt_sort")

        filtered_pending = pending
        if search:
            filtered_pending = [c for c in filtered_pending if search.lower() in c["customer_name"].lower() or search in c.get("phone", "")]

        if sort_by == "Oldest First":
            filtered_pending = sorted(filtered_pending, key=lambda x: _debt_age_days(x), reverse=True)
        elif sort_by == "Highest Balance":
            filtered_pending = sorted(filtered_pending, key=lambda x: x["balance"], reverse=True)
        else:
            filtered_pending = sorted(filtered_pending, key=lambda x: _debt_age_days(x))

        if not filtered_pending:
            st.warning("No debts match your search.")

        for c in filtered_pending:
            age_days = _debt_age_days(c)
            age_tag = ""
            if age_days > 15:
                st.markdown(f'<div style="background:#ffe0e0;border:2px solid #ff4444;border-radius:8px;padding:8px 12px;margin-bottom:4px;"><strong>⚠️ {age_days} days overdue — {c["customer_name"]} — ₹{c["balance"]:,.2f}</strong></div>', unsafe_allow_html=True)
                age_tag = f" ⚠️ {age_days}d"

            with st.expander(
                f"🔴 {c['customer_name']} | {c['bill_number']} | "
                f"Balance: ₹{c['balance']:,.2f} / ₹{c['total_amount']:,.2f}{age_tag}"
            ):
                dc1, dc2, dc3 = st.columns(3)
                with dc1:
                    st.markdown(f"**Customer:** {c['customer_name']}")
                    st.markdown(f"**Phone:** {c.get('phone', 'N/A')}")
                with dc2:
                    st.markdown(f"**Bill:** {c['bill_number']}")
                    st.markdown(f"**Date:** {c['created_at']}")
                    if age_days > 0:
                        color = "#ff4444" if age_days > 15 else "#ffc107" if age_days > 7 else "#888"
                        st.markdown(f'<span style="color:{color};font-weight:bold;">{age_days} days ago</span>', unsafe_allow_html=True)
                with dc3:
                    st.markdown(f"**Total:** ₹{c['total_amount']:,.2f}")
                    st.markdown(f"**Paid:** ₹{c['paid_amount']:,.2f}")
                    st.markdown(f"**Balance:** ₹{c['balance']:,.2f}")

                items = c.get("items", [])
                if items:
                    st.markdown("**Items:**")
                    idf = pd.DataFrame(items)
                    icols = [col for col in ["product", "qty", "unit", "price", "total"] if col in idf.columns]
                    if icols:
                        st.dataframe(idf[icols], use_container_width=True)

                if c.get("note"):
                    st.markdown(f"📝 *{c['note']}*")

                if c["payments"]:
                    st.markdown("**Payment History:**")
                    for i, p in enumerate(c["payments"], 1):
                        st.markdown(
                            f'<div class="payment-entry">'
                            f'#{i} — ₹{p["amount"]:,.2f} on {p["date"]} '
                            f'{"— " + p["note"] if p.get("note") else ""}</div>',
                            unsafe_allow_html=True,
                        )

                progress = (c["paid_amount"] / c["total_amount"]) * 100 if c["total_amount"] > 0 else 0
                st.progress(min(progress / 100, 1.0), text=f"{progress:.0f}% paid")

                # Print debt bill
                debt_html = f"""
                <div id="debt-bill-{c['id']}" style="font-family:'Courier New',monospace;padding:20px;max-width:420px;margin:auto;border:2px dashed #333;background:#fafafa;">
                    <h2 style="text-align:center;margin:0;color:#333;">{store['name']}</h2>
                    <p style="text-align:center;margin:2px 0;font-size:12px;color:#666;">{store.get('address','')}</p>
                    <p style="text-align:center;margin:2px 0;font-size:12px;color:#666;">Ph: {store.get('phone','')}</p>
                    <hr style="border:1px dashed #999;">
                    <p style="font-size:13px;text-align:center;"><strong>{c['bill_number']}</strong> <span style="color:#eb3349;font-weight:bold;">(CREDIT)</span></p>
                    <p style="font-size:12px;"><strong>Customer:</strong> {c['customer_name']} {f'| <strong>Ph:</strong> {c.get("phone","")}' if c.get("phone") else ''}</p>
                    <p style="font-size:12px;"><strong>Date:</strong> {c['created_at']}</p>
                    <hr style="border:1px dashed #999;">
                    <table style="width:100%;border-collapse:collapse;font-size:12px;">
                        <tr style="border-bottom:2px solid #333;"><th style="text-align:left;padding:4px;">Item</th><th style="text-align:center;padding:4px;">Qty</th><th style="text-align:right;padding:4px;">Rate</th><th style="text-align:right;padding:4px;">Amt</th></tr>
                """
                for ci in items:
                    debt_html += f'<tr style="border-bottom:1px dotted #ccc;"><td style="text-align:left;padding:3px;">{ci.get("product","")}</td><td style="text-align:center;padding:3px;">{ci.get("qty",1)} {ci.get("unit","")}</td><td style="text-align:right;padding:3px;">₹{ci.get("price",0):.2f}</td><td style="text-align:right;padding:3px;">₹{ci.get("total",0):.2f}</td></tr>'
                debt_html += f"""</table><hr style="border:2px solid #333;">
                    <table style="width:100%;font-size:13px;">
                        <tr><td><strong>Total:</strong></td><td style="text-align:right;">₹{c['total_amount']:,.2f}</td></tr>
                        <tr><td><strong>Paid:</strong></td><td style="text-align:right;">₹{c['paid_amount']:,.2f}</td></tr>
                        <tr style="font-size:16px;color:#eb3349;"><td><strong>Balance Due:</strong></td><td style="text-align:right;"><strong>₹{c['balance']:,.2f}</strong></td></tr>
                    </table>
                    <hr style="border:1px dashed #999;">
                    <p style="text-align:center;font-size:11px;color:#888;">Please clear your dues at the earliest.</p>
                </div>"""
                st.markdown(debt_html, unsafe_allow_html=True)

                debt_print_js = f"""<script>function printDebt{c['id']}(){{var el=document.getElementById('debt-bill-{c["id"]}').outerHTML;var w=window.open('','_blank');w.document.write('<html><head><title>Debt Bill</title><style>body{{margin:0;padding:20px;font-family:Courier New,monospace;}}table{{width:100%;border-collapse:collapse;}}td,th{{padding:3px;}}</style></head><body>');w.document.write(el);w.document.write('</body></html>');w.document.close();w.print();}}</script>"""
                dp1, dp2 = st.columns(2)
                with dp1:
                    st.components.v1.html(
                        debt_print_js + f'<button onclick="printDebt{c["id"]}()" style="background:linear-gradient(135deg,#eb3349,#f45c43);color:white;padding:10px;font-size:14px;border:none;border-radius:8px;cursor:pointer;width:100%;font-weight:bold;">🖨️ Print Debt Bill</button>',
                        height=50,
                    )
                with dp2:
                    # WhatsApp debt reminder
                    debt_items_wa = "\\n".join([f"• {ci.get('product','')} x{ci.get('qty',1)} = ₹{ci.get('total',0):.2f}" for ci in items])
                    debt_wa_text = f"🧾 *{store['name']}*\\n\\n📋 {c['bill_number']} (CREDIT)\\n👤 {c['customer_name']}\\n📅 {c['created_at']}\\n\\n{debt_items_wa}\\n\\n💰 Total: ₹{c['total_amount']:,.2f}\\n✅ Paid: ₹{c['paid_amount']:,.2f}\\n🔴 *Balance Due: ₹{c['balance']:,.2f}*\\n\\nKindly clear your pending dues at the earliest. 🙏"
                    debt_wa_encoded = urllib.parse.quote(debt_wa_text)
                    phone_num = c.get("phone", "").replace(" ", "").replace("-", "")
                    wa_link = f"https://wa.me/{phone_num}?text={debt_wa_encoded}" if phone_num and len(phone_num) >= 10 else f"https://wa.me/?text={debt_wa_encoded}"
                    wa_btn = f'<a href="{wa_link}" target="_blank" style="display:block;background:linear-gradient(135deg,#25D366,#128C7E);color:white;padding:10px;font-size:14px;border:none;border-radius:8px;cursor:pointer;width:100%;font-weight:bold;text-align:center;text-decoration:none;">📱 WhatsApp Reminder</a>'
                    st.components.v1.html(wa_btn, height=50)

# ==================== RECORD PAYMENT ====================
with tab_pay:
    if not pending:
        st.success("No pending debts to collect!")
    else:
        st.subheader("Record a Partial or Full Payment")

        pending_options = [
            f"{c['customer_name']} — {c['bill_number']} — Balance: ₹{c['balance']:,.2f} (ID: {c['id']})"
            for c in pending
        ]
        selected_credit = st.selectbox("Select Debt", pending_options, key="pay_select")
        sel_id = int(selected_credit.split("ID: ")[1].rstrip(")"))
        sel_credit = next(c for c in pending if c["id"] == sel_id)

        ic1, ic2, ic3 = st.columns(3)
        with ic1:
            st.markdown(f"**Customer:** {sel_credit['customer_name']}")
            st.markdown(f"**Phone:** {sel_credit.get('phone', 'N/A')}")
        with ic2:
            st.markdown(f"**Total:** ₹{sel_credit['total_amount']:,.2f}")
            st.markdown(f"**Paid:** ₹{sel_credit['paid_amount']:,.2f}")
        with ic3:
            st.markdown(f"**Balance:** ₹{sel_credit['balance']:,.2f}")
            st.markdown(f"**Payments:** {len(sel_credit.get('payments', []))}")

        st.markdown("---")
        pay_amount = st.number_input("Payment Amount (₹)", min_value=0.01, max_value=float(sel_credit["balance"]), value=float(sel_credit["balance"]), format="%.2f", key="pay_amt")
        pay_note = st.text_input("Note (optional)", placeholder="e.g. Paid via UPI", key="pay_note")

        pc1, pc2 = st.columns(2)
        with pc1:
            if st.button("💰 Record Payment", type="primary", use_container_width=True, key="pay_btn"):
                add_credit_payment(sel_id, pay_amount, pay_note)
                remaining = sel_credit["balance"] - pay_amount
                if remaining <= 0:
                    st.success(f"✅ FULLY CLEARED for {sel_credit['customer_name']}!")
                    st.balloons()
                else:
                    st.success(f"₹{pay_amount:.2f} recorded. Remaining: ₹{remaining:.2f}")
                st.rerun()
        with pc2:
            if st.button("💰 Pay Full", use_container_width=True, key="pay_full"):
                add_credit_payment(sel_id, sel_credit["balance"], pay_note or "Full payment")
                st.success(f"✅ FULLY CLEARED for {sel_credit['customer_name']}!")
                st.balloons()
                st.rerun()

        if sel_credit["payments"]:
            st.markdown("---")
            st.caption("Payment History")
            for i, p in enumerate(sel_credit["payments"], 1):
                st.markdown(f'<div class="payment-entry">#{i} — ₹{p["amount"]:,.2f} on {p["date"]} {"— "+p["note"] if p.get("note") else ""}</div>', unsafe_allow_html=True)

# ==================== ALL RECORDS ====================
with tab_all:
    if not credits:
        st.info("No credit records yet.")
    else:
        status_filter = st.selectbox("Filter", ["All", "Pending", "Cleared"], key="credit_filter")

        filtered_credits = credits
        if status_filter == "Pending":
            filtered_credits = pending
        elif status_filter == "Cleared":
            filtered_credits = cleared

        if filtered_credits:
            df = pd.DataFrame(filtered_credits)
            display_cols = ["id", "customer_name", "phone", "bill_number", "total_amount", "paid_amount", "balance", "status", "created_at"]
            available = [c for c in display_cols if c in df.columns]
            display = df[available].sort_values("created_at", ascending=False)
            display.index = range(1, len(display) + 1)

            def color_status(row):
                if row.get("status") == "pending":
                    return ["background-color: #ffcccc"] * len(row)
                elif row.get("status") == "cleared":
                    return ["background-color: #ccffcc"] * len(row)
                return [""] * len(row)

            styled = display.style.apply(color_status, axis=1)
            st.dataframe(styled, use_container_width=True, height=400)

            st.caption(f"🔴 Pending: {len(pending)} | 🟢 Cleared: {len(cleared)} | Total: {len(credits)}")

            st.download_button("📥 Download CSV", data=display.to_csv(index=False), file_name="credits_report.csv", mime="text/csv")

            st.markdown("---")
            del_options = [f"{c['customer_name']} — {c['bill_number']} — ₹{c['balance']} (ID: {c['id']})" for c in credits]
            selected_del = st.selectbox("Delete entry", del_options, key="del_credit")
            if st.button("🗑️ Delete", key="del_btn"):
                del_id = int(selected_del.split("ID: ")[1].rstrip(")"))
                delete_credit(del_id)
                st.success("Deleted!")
                st.rerun()
        else:
            st.info(f"No {status_filter.lower()} records.")
