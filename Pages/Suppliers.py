import streamlit as st
import pandas as pd
from datetime import datetime
from db import (get_suppliers, add_supplier, update_supplier, delete_supplier,
                add_supplier_payment, get_purchases, add_purchase, get_products, get_store)

st.set_page_config(page_title="Suppliers", layout="wide")

st.markdown("""
<style>
    .sup-header { background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); color: white; padding: 1.5rem; border-radius: 12px; margin-bottom: 1rem; }
    .sup-header h1 { color: white; margin: 0; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="sup-header"><h1>🏭 Suppliers & Purchases</h1></div>', unsafe_allow_html=True)

suppliers = get_suppliers()
purchases = get_purchases()
products = get_products()

total_purchase = sum(s.get("total_purchases", 0) for s in suppliers)
total_paid = sum(s.get("total_paid", 0) for s in suppliers)
total_balance = sum(s.get("balance", 0) for s in suppliers)

s1, s2, s3, s4 = st.columns(4)
s1.metric("Suppliers", len(suppliers))
s2.metric("Total Purchases", f"₹{total_purchase:,.2f}")
s3.metric("Total Paid", f"₹{total_paid:,.2f}")
s4.metric("Outstanding", f"₹{total_balance:,.2f}")

st.markdown("---")

tab_list, tab_add, tab_pay, tab_purchase, tab_po_history = st.tabs([
    "📋 Suppliers", "➕ Add Supplier", "💰 Supplier Payment", "🛒 New Purchase", "📦 Purchase History"
])

# ==================== SUPPLIER LIST ====================
with tab_list:
    if not suppliers:
        st.info("No suppliers yet. Add one!")
    else:
        # Overdue supplier payments warning
        overdue_suppliers = []
        for s in suppliers:
            if s.get("balance", 0) > 0:
                try:
                    created = datetime.strptime(s.get("created_at", ""), "%Y-%m-%d %H:%M:%S")
                    age = (datetime.now() - created).days
                    if age > 15:
                        overdue_suppliers.append((s, age))
                except (ValueError, TypeError):
                    pass
        if overdue_suppliers:
            overdue_suppliers.sort(key=lambda x: x[1], reverse=True)
            st.markdown(f'<div style="background:#ffe0e0;border:2px solid #ff4444;border-radius:8px;padding:10px 14px;margin-bottom:10px;"><strong>⚠️ {len(overdue_suppliers)} supplier(s) with overdue balance (&gt;15 days)</strong></div>', unsafe_allow_html=True)
            for s, age in overdue_suppliers:
                st.markdown(f'<div style="background:#fff3cd;border-left:4px solid #ff4444;padding:0.4rem 0.8rem;margin:0.2rem 0;border-radius:4px;font-size:0.9rem;"><strong>{s["name"]}</strong> — ₹{s["balance"]:,.2f} outstanding — <span style="color:#ff4444;font-weight:bold;">{age}d overdue</span></div>', unsafe_allow_html=True)
            st.markdown("---")

        search_sup = st.text_input("🔍 Search supplier", key="search_supplier")

        sdf = pd.DataFrame(suppliers)
        if search_sup:
            sdf = sdf[sdf["name"].str.contains(search_sup, case=False, na=False) | sdf["phone"].astype(str).str.contains(search_sup, na=False)]

        display_cols = ["id", "name", "phone", "gst_number", "total_purchases", "total_paid", "balance", "created_at"]
        avail = [c for c in display_cols if c in sdf.columns]
        show = sdf[avail].sort_values("name")
        show.index = range(1, len(show) + 1)

        def color_balance(row):
            if row.get("balance", 0) > 0:
                return ["background-color: #ffcccc"] * len(row)
            return [""] * len(row)

        styled = show.style.apply(color_balance, axis=1)
        st.dataframe(styled, use_container_width=True, height=400)

        # Edit/Delete
        st.markdown("---")
        st.subheader("Edit / Delete Supplier")
        sup_opts = [f"{s['name']} (ID: {s['id']})" for s in suppliers]
        sel_sup = st.selectbox("Select Supplier", sup_opts, key="edit_sup")
        sel_sup_id = int(sel_sup.split("ID: ")[1].rstrip(")"))
        sel_s = next(s for s in suppliers if s["id"] == sel_sup_id)

        with st.form("edit_supplier"):
            ec1, ec2 = st.columns(2)
            with ec1:
                en = st.text_input("Name", value=sel_s["name"])
                ep = st.text_input("Phone", value=sel_s.get("phone", ""))
            with ec2:
                ee = st.text_input("Email", value=sel_s.get("email", ""))
                eg = st.text_input("GST Number", value=sel_s.get("gst_number", ""))
            ea = st.text_input("Address", value=sel_s.get("address", ""))

            fc1, fc2 = st.columns(2)
            with fc1:
                if st.form_submit_button("💾 Update", type="primary", use_container_width=True):
                    update_supplier(sel_sup_id, {"name": en, "phone": ep, "email": ee, "gst_number": eg, "address": ea})
                    st.success(f"Updated {en}!")
                    st.rerun()
            with fc2:
                if st.form_submit_button("🗑️ Delete", use_container_width=True):
                    delete_supplier(sel_sup_id)
                    st.success("Deleted!")
                    st.rerun()

# ==================== ADD SUPPLIER ====================
with tab_add:
    st.subheader("Add New Supplier")
    with st.form("add_supplier"):
        ac1, ac2 = st.columns(2)
        with ac1:
            sname = st.text_input("Supplier Name")
            sphone = st.text_input("Phone")
            semail = st.text_input("Email")
        with ac2:
            saddress = st.text_input("Address")
            sgst = st.text_input("GST Number")

        if st.form_submit_button("➕ Add Supplier", type="primary", use_container_width=True):
            if not sname:
                st.error("Name is required.")
            else:
                add_supplier(sname, sphone, semail, saddress, sgst)
                st.success(f"Supplier '{sname}' added!")
                st.rerun()

# ==================== SUPPLIER PAYMENT ====================
with tab_pay:
    if not suppliers:
        st.info("No suppliers.")
    else:
        st.subheader("Record Supplier Payment")
        pending_sups = [s for s in suppliers if s.get("balance", 0) > 0]
        if not pending_sups:
            st.success("No outstanding payments!")
        else:
            pay_opts = [f"{s['name']} — Balance: ₹{s['balance']:,.2f} (ID: {s['id']})" for s in pending_sups]
            sel_pay = st.selectbox("Select Supplier", pay_opts, key="sup_pay")
            sel_pay_id = int(sel_pay.split("ID: ")[1].rstrip(")"))
            sel_sup_data = next(s for s in pending_sups if s["id"] == sel_pay_id)

            st.markdown(f"**Total Purchases:** ₹{sel_sup_data.get('total_purchases', 0):,.2f} | **Paid:** ₹{sel_sup_data.get('total_paid', 0):,.2f} | **Balance:** ₹{sel_sup_data.get('balance', 0):,.2f}")

            pay_amt = st.number_input("Payment Amount (₹)", min_value=0.01, max_value=float(sel_sup_data.get("balance", 0)), value=float(sel_sup_data.get("balance", 0)), format="%.2f")
            pay_note = st.text_input("Note", key="sup_pay_note")

            if st.button("💰 Record Payment", type="primary", use_container_width=True):
                add_supplier_payment(sel_pay_id, pay_amt, pay_note)
                st.success(f"Payment of ₹{pay_amt:.2f} recorded for {sel_sup_data['name']}")
                st.rerun()

# ==================== NEW PURCHASE ====================
with tab_purchase:
    if not suppliers:
        st.warning("Add a supplier first.")
    elif not products:
        st.warning("No products in inventory.")
    else:
        st.subheader("Create Purchase Order")

        if "po_items" not in st.session_state:
            st.session_state.po_items = []

        pc1, pc2 = st.columns(2)
        with pc1:
            po_sup = st.selectbox("Supplier", [f"{s['name']} (ID: {s['id']})" for s in suppliers], key="po_sup")
            po_sup_id = int(po_sup.split("ID: ")[1].rstrip(")"))
            po_sup_name = next(s["name"] for s in suppliers if s["id"] == po_sup_id)
            po_note = st.text_input("Purchase Note", key="po_note")

        with pc2:
            products_df = pd.DataFrame(products).sort_values("name")
            po_search = st.text_input("🔍 Search Product", key="po_search")
            if po_search:
                pfilt = products_df[products_df["name"].str.contains(po_search, case=False, na=False)]
            else:
                pfilt = products_df

            if not pfilt.empty:
                po_prod = st.selectbox("Product", pfilt["name"], key="po_prod")
                prow = pfilt[pfilt["name"] == po_prod].iloc[0]
                ppc1, ppc2 = st.columns(2)
                with ppc1:
                    po_qty = st.number_input("Qty", min_value=0.01, value=1.0, format="%f", key="po_qty")
                with ppc2:
                    po_price = st.number_input("Purchase Price (₹)", min_value=0.0, value=float(prow["purchase_price"]), format="%.2f", key="po_price")

                if st.button("➕ Add to PO", type="primary", use_container_width=True):
                    st.session_state.po_items.append({
                        "product_id": int(prow["id"]),
                        "product": po_prod,
                        "qty": po_qty,
                        "unit": prow.get("unit", "piece"),
                        "price": po_price,
                        "total": po_qty * po_price,
                    })
                    st.rerun()

        if st.session_state.po_items:
            podf = pd.DataFrame(st.session_state.po_items)
            show = podf[["product", "qty", "unit", "price", "total"]].copy()
            show.index = range(1, len(show) + 1)
            show.columns = ["Product", "Qty", "Unit", "Price (₹)", "Total (₹)"]
            st.dataframe(show, use_container_width=True)

            po_total = sum(i["total"] for i in st.session_state.po_items)
            st.markdown(f"### Purchase Total: ₹{po_total:,.2f}")

            po_paid = st.number_input("Amount Paid Now (₹)", min_value=0.0, value=0.0, format="%.2f", key="po_paid")

            bc1, bc2, bc3 = st.columns(3)
            with bc1:
                if st.button("💾 Save Purchase", type="primary", use_container_width=True):
                    po = add_purchase(po_sup_id, po_sup_name, st.session_state.po_items, po_total, po_paid, po_note)
                    st.session_state.po_items = []
                    st.success(f"Purchase {po['purchase_number']} saved! Stock updated.")
                    st.rerun()
            with bc2:
                rm = st.selectbox("Remove #", list(range(1, len(st.session_state.po_items) + 1)), key="po_rm")
                if st.button("🗑️ Remove", key="po_rm_btn"):
                    st.session_state.po_items.pop(rm - 1)
                    st.rerun()
            with bc3:
                if st.button("🗑️ Clear", key="po_clear"):
                    st.session_state.po_items = []
                    st.rerun()

# ==================== PURCHASE HISTORY ====================
with tab_po_history:
    if not purchases:
        st.info("No purchase orders yet.")
    else:
        store = get_store()
        st.subheader("Purchase Order History")

        po_search = st.text_input("🔍 Search by PO number or supplier", key="po_search")

        pdf = pd.DataFrame(purchases)
        if po_search:
            pdf = pdf[pdf["purchase_number"].str.contains(po_search, case=False, na=False) | pdf["supplier_name"].str.contains(po_search, case=False, na=False)]

        pcols = ["purchase_number", "supplier_name", "total_amount", "paid_amount", "balance", "status", "created_at"]
        pavail = [c for c in pcols if c in pdf.columns]
        pshow = pdf[pavail].sort_values("created_at", ascending=False)
        pshow.index = range(1, len(pshow) + 1)

        def color_po(row):
            if row.get("status") == "unpaid":
                return ["background-color: #ffcccc"] * len(row)
            elif row.get("status") == "partial":
                return ["background-color: #fff3cd"] * len(row)
            elif row.get("status") == "paid":
                return ["background-color: #ccffcc"] * len(row)
            return [""] * len(row)

        styled = pshow.style.apply(color_po, axis=1)
        st.dataframe(styled, use_container_width=True, height=400)

        # Overdue POs warning
        overdue_pos = []
        for p in purchases:
            if p.get("status") in ("unpaid", "partial"):
                try:
                    created = datetime.strptime(p.get("created_at", ""), "%Y-%m-%d %H:%M:%S")
                    age = (datetime.now() - created).days
                    if age > 15:
                        overdue_pos.append((p, age))
                except (ValueError, TypeError):
                    pass
        if overdue_pos:
            overdue_pos.sort(key=lambda x: x[1], reverse=True)
            st.markdown(f'<div style="background:#ffe0e0;border:2px solid #ff4444;border-radius:8px;padding:10px 14px;margin:10px 0;"><strong>⚠️ {len(overdue_pos)} purchase order(s) unpaid &gt;15 days</strong></div>', unsafe_allow_html=True)
            for p, age in overdue_pos:
                st.markdown(f'<div style="background:#fff3cd;border-left:4px solid #ff4444;padding:0.4rem 0.8rem;margin:0.2rem 0;border-radius:4px;font-size:0.9rem;"><strong>{p["purchase_number"]}</strong> — {p["supplier_name"]} — ₹{p.get("balance",0):,.2f} — <span style="color:#ff4444;font-weight:bold;">{age}d overdue</span></div>', unsafe_allow_html=True)

        # PO details with print
        st.markdown("---")
        po_detail_opts = [f"{p['purchase_number']} — {p['supplier_name']} — ₹{p['total_amount']:,.2f}" for p in purchases]
        sel_po = st.selectbox("View PO Details", po_detail_opts[::-1], key="po_detail")
        sel_po_num = sel_po.split(" — ")[0]
        sel_po_data = next(p for p in purchases if p["purchase_number"] == sel_po_num)

        po_age = 0
        try:
            po_created = datetime.strptime(sel_po_data.get("created_at", ""), "%Y-%m-%d %H:%M:%S")
            po_age = (datetime.now() - po_created).days
        except (ValueError, TypeError):
            pass
        age_info = f' — <span style="color:#ff4444;font-weight:bold;">⚠️ {po_age}d ago</span>' if po_age > 15 else f" — {po_age}d ago"

        st.markdown(f"**PO:** {sel_po_num} | **Supplier:** {sel_po_data['supplier_name']} | **Total:** ₹{sel_po_data['total_amount']:,.2f} | **Status:** {sel_po_data['status']}{age_info}", unsafe_allow_html=True)
        if sel_po_data.get("items"):
            idf = pd.DataFrame(sel_po_data["items"])
            icols = [c for c in ["product", "qty", "unit", "price", "total"] if c in idf.columns]
            st.dataframe(idf[icols], use_container_width=True)

        # Print PO
        po_items_html = ""
        for pi in sel_po_data.get("items", []):
            po_items_html += f'<tr style="border-bottom:1px dotted #ccc;"><td style="text-align:left;padding:3px;">{pi.get("product","")}</td><td style="text-align:center;padding:3px;">{pi.get("qty",1)} {pi.get("unit","")}</td><td style="text-align:right;padding:3px;">₹{pi.get("price",0):.2f}</td><td style="text-align:right;padding:3px;">₹{pi.get("total",0):.2f}</td></tr>'
        po_html = f"""
        <div id="po-{sel_po_num}" style="font-family:'Courier New',monospace;padding:20px;max-width:420px;margin:auto;border:2px dashed #333;background:#fafafa;">
            <h2 style="text-align:center;margin:0;color:#333;">{store['name']}</h2>
            <p style="text-align:center;margin:2px 0;font-size:12px;color:#666;">{store.get('address','')}</p>
            <hr style="border:1px dashed #999;">
            <p style="font-size:13px;text-align:center;"><strong>{sel_po_num}</strong> <span style="color:#764ba2;font-weight:bold;">(PURCHASE ORDER)</span></p>
            <p style="font-size:12px;"><strong>Supplier:</strong> {sel_po_data['supplier_name']}</p>
            <p style="font-size:12px;"><strong>Date:</strong> {sel_po_data.get('created_at','')}</p>
            <p style="font-size:12px;"><strong>Status:</strong> {sel_po_data['status']}</p>
            <hr style="border:1px dashed #999;">
            <table style="width:100%;border-collapse:collapse;font-size:12px;">
                <tr style="border-bottom:2px solid #333;"><th style="text-align:left;padding:4px;">Item</th><th style="text-align:center;padding:4px;">Qty</th><th style="text-align:right;padding:4px;">Rate</th><th style="text-align:right;padding:4px;">Amt</th></tr>
                {po_items_html}
            </table>
            <hr style="border:2px solid #333;">
            <table style="width:100%;font-size:13px;">
                <tr><td><strong>Total:</strong></td><td style="text-align:right;">₹{sel_po_data['total_amount']:,.2f}</td></tr>
                <tr><td><strong>Paid:</strong></td><td style="text-align:right;">₹{sel_po_data.get('paid_amount',0):,.2f}</td></tr>
                <tr><td><strong>Balance:</strong></td><td style="text-align:right;">₹{sel_po_data.get('balance',0):,.2f}</td></tr>
            </table>
        </div>"""
        st.markdown(po_html, unsafe_allow_html=True)

        po_print_id = sel_po_num.replace("-", "_")
        po_print_js = f"""<script>function printPO_{po_print_id}(){{var el=document.getElementById('po-{sel_po_num}').outerHTML;var w=window.open('','_blank');w.document.write('<html><head><title>Purchase Order</title><style>body{{margin:0;padding:20px;font-family:Courier New,monospace;}}table{{width:100%;border-collapse:collapse;}}td,th{{padding:3px;}}</style></head><body>');w.document.write(el);w.document.write('</body></html>');w.document.close();w.print();}}</script>"""
        st.components.v1.html(
            po_print_js + f'<button onclick="printPO_{po_print_id}()" style="background:linear-gradient(135deg,#f093fb,#f5576c);color:white;padding:10px;font-size:14px;border:none;border-radius:8px;cursor:pointer;width:100%;font-weight:bold;">🖨️ Print Purchase Order</button>',
            height=50,
        )

        st.download_button("📥 Download Purchase CSV", data=pshow.to_csv(index=False), file_name="purchases.csv", mime="text/csv")
