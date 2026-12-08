import streamlit as st
import pandas as pd
from db import get_customers, add_customer, update_customer, delete_customer, get_bills, INDIAN_STATES

st.set_page_config(page_title="Customers", layout="wide")

st.markdown("""
<style>
    .cust-header { background: linear-gradient(135deg, #F2994A 0%, #F2C94C 100%); color: white; padding: 1.5rem; border-radius: 12px; margin-bottom: 1rem; }
    .cust-header h1 { color: white; margin: 0; }
    .loyalty-badge { background: linear-gradient(135deg, #667eea, #764ba2); color: white; padding: 5px 12px; border-radius: 20px; font-size: 0.85rem; display: inline-block; }
    .cust-card { background: white; border: 1px solid #eee; border-radius: 10px; padding: 1rem; margin: 0.5rem 0; box-shadow: 0 2px 8px rgba(0,0,0,0.05); }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="cust-header"><h1>� Customer Management</h1></div>', unsafe_allow_html=True)

customers = get_customers()
bills = get_bills()

s1, s2, s3 = st.columns(3)
with s1:
    st.metric("Total Customers", len(customers))
with s2:
    total_loyalty = sum(c.get("loyalty_points", 0) for c in customers)
    st.metric("Total Loyalty Points", f"{total_loyalty:,}")
with s3:
    total_spent = sum(c.get("total_spent", 0) for c in customers)
    st.metric("Total Customer Spend", f"₹{total_spent:,.0f}")

st.markdown("---")

tab_add, tab_view, tab_history = st.tabs(["➕ Add Customer", "� Customer List", "🛍️ Purchase History"])

with tab_add:
    col1, col2 = st.columns(2)
    with col1:
        name = st.text_input("Customer Name")
        phone = st.text_input("Phone Number")
        email = st.text_input("Email (optional)")
    with col2:
        address = st.text_area("Address (optional)", height=68)
        gstin = st.text_input("GSTIN (for B2B invoices)", placeholder="22AAAAA0000A1Z5")
        state_options_cust = [""] + [f"{code} - {sname}" for code, sname in sorted(INDIAN_STATES.items())]
        cust_state = st.selectbox("State", state_options_cust, index=0, key="add_cust_state")
        cust_state_code = cust_state.split(" - ")[0] if cust_state else ""

    if st.button("➕ Add Customer", type="primary", use_container_width=True):
        if not name:
            st.error("Customer name is required.")
        elif not phone:
            st.error("Phone number is required.")
        elif gstin and (len(gstin) != 15 or not gstin[:2].isdigit()):
            st.error("Invalid GSTIN format. Must be 15 characters starting with state code (e.g., 33AAAAA0000A1Z5)")
        else:
            add_customer(name, phone, email, address, gstin, cust_state_code)
            st.success(f"Customer '{name}' added!")
            st.rerun()

with tab_view:
    if not customers:
        st.info("No customers yet.")
    else:
        cs1, cs2 = st.columns(2)
        with cs1:
            search = st.text_input("🔍 Search by name or phone", key="search_cust")
        with cs2:
            cust_filter = st.selectbox("Filter", ["All", "Top Spenders", "Inactive (No purchases)"], key="cust_view_filter")

        df = pd.DataFrame(customers)
        if search:
            df = df[
                df["name"].str.contains(search, case=False, na=False)
                | df["phone"].str.contains(search, case=False, na=False)
            ]

        if cust_filter == "Top Spenders":
            df = df.sort_values("total_spent", ascending=False).head(20) if "total_spent" in df.columns else df
        elif cust_filter == "Inactive (No purchases)":
            # Customers who have never purchased
            purchased_names = set(b.get("customer_name") for b in bills if b.get("status", "active") == "active")
            df = df[~df["name"].isin(purchased_names)]

        if not df.empty:
            display_cols = ["id", "name", "phone", "email", "gstin", "loyalty_points", "total_spent", "created_at"]
            available_cols = [c for c in display_cols if c in df.columns]
            display_df = df[available_cols].sort_values("name")
            display_df.index = range(1, len(display_df) + 1)

            # Loyalty tier badges
            def loyalty_tier(row):
                pts = row.get("loyalty_points", 0)
                spent = row.get("total_spent", 0)
                if spent >= 50000 or pts >= 5000:
                    return ["background-color: #ffe4b5"] * len(row)  # Gold
                elif spent >= 20000 or pts >= 2000:
                    return ["background-color: #e8e8e8"] * len(row)  # Silver
                elif spent >= 5000 or pts >= 500:
                    return ["background-color: #ffd6cc"] * len(row)  # Bronze
                return [""] * len(row)

            styled = display_df.style.apply(loyalty_tier, axis=1)
            st.dataframe(styled, use_container_width=True, height=400)
            st.caption("🥇 Gold (₹50K+) | 🥈 Silver (₹20K+) | 🥉 Bronze (₹5K+)")

            st.markdown("---")
            st.subheader("Edit / Delete Customer")

            cust_names = [f"{c['name']} (ID: {c['id']})" for c in customers]
            selected_cust = st.selectbox("Select Customer", cust_names, key="edit_cust")
            sel_id = int(selected_cust.split("ID: ")[1].rstrip(")"))
            sel_customer = next(c for c in customers if c["id"] == sel_id)

            with st.form("edit_cust_form"):
                ec1, ec2 = st.columns(2)
                with ec1:
                    new_name = st.text_input("Name", value=sel_customer["name"])
                    new_phone = st.text_input("Phone", value=sel_customer["phone"])
                    new_email = st.text_input("Email", value=sel_customer.get("email", ""))
                with ec2:
                    new_address = st.text_area("Address", value=sel_customer.get("address", ""), height=68)
                    new_gstin = st.text_input("GSTIN", value=sel_customer.get("gstin", ""))
                    edit_state_options = [""] + [f"{code} - {sname}" for code, sname in sorted(INDIAN_STATES.items())]
                    cur_sc = sel_customer.get("state_code", "")
                    cur_sc_label = f"{cur_sc} - {INDIAN_STATES.get(cur_sc, '')}" if cur_sc else ""
                    edit_state_idx = edit_state_options.index(cur_sc_label) if cur_sc_label in edit_state_options else 0
                    new_state = st.selectbox("State", edit_state_options, index=edit_state_idx, key="edit_cust_state")
                    new_state_code = new_state.split(" - ")[0] if new_state else ""

                bc1, bc2 = st.columns(2)
                with bc1:
                    update_btn = st.form_submit_button("💾 Update", type="primary", use_container_width=True)
                with bc2:
                    delete_btn = st.form_submit_button("🗑️ Delete", use_container_width=True)

                if update_btn:
                    update_customer(sel_id, {"name": new_name, "phone": new_phone, "email": new_email,
                                             "address": new_address, "gstin": new_gstin, "state_code": new_state_code})
                    st.success(f"Updated '{new_name}'!")
                    st.rerun()
                if delete_btn:
                    delete_customer(sel_id)
                    st.success(f"Deleted '{sel_customer['name']}'!")
                    st.rerun()
        else:
            st.warning("No customers match your search.")

with tab_history:
    if not customers:
        st.info("No customers yet.")
    elif not bills:
        st.info("No purchase history yet.")
    else:
        cust_for_history = st.selectbox(
            "Select Customer",
            [c["name"] for c in customers],
            key="hist_cust",
        )

        cust_bills = [b for b in bills if b.get("customer_name") == cust_for_history]
        sel_c = next((c for c in customers if c["name"] == cust_for_history), None)

        if sel_c:
            hc1, hc2, hc3 = st.columns(3)
            with hc1:
                st.metric("Total Purchases", len(cust_bills))
            with hc2:
                st.metric("Total Spent", f"₹{sel_c.get('total_spent', 0):,.2f}")
            with hc3:
                st.markdown(f'<span class="loyalty-badge">⭐ {sel_c.get("loyalty_points", 0)} Loyalty Points</span>', unsafe_allow_html=True)

        if cust_bills:
            for b in sorted(cust_bills, key=lambda x: x["created_at"], reverse=True):
                with st.expander(f"🧾 {b.get('bill_number', b['id'])} | ₹{b['total_amount']:.2f} | {b['created_at']}"):
                    items_df = pd.DataFrame(b["items"])
                    st.dataframe(items_df, use_container_width=True)
                    st.markdown(f"**Payment:** {b.get('payment_method', 'Cash')} | **Discount:** ₹{b.get('discount', 0):.2f}")
        else:
            st.info(f"No purchase history for {cust_for_history}.")