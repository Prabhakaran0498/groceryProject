import streamlit as st
import os
from db import (get_store, save_store, create_backup, restore_backup, list_backups, DATA_DIR,
                get_users, add_user, update_user, delete_user,
                get_cash_counters, open_cash_counter, close_cash_counter, get_open_counter,
                INDIAN_STATES)
from license_manager import check_license, activate_license, get_machine_id, get_license_info, deactivate_license
from email_utils import get_email_config, save_email_config, send_backup_email, send_email, SMTP_PRESETS

st.set_page_config(page_title="Settings", layout="wide")

st.markdown("""
<style>
    .settings-header { background: linear-gradient(135deg, #2c3e50 0%, #3498db 100%); color: white; padding: 1.5rem; border-radius: 12px; margin-bottom: 1rem; }
    .settings-header h1 { color: white; margin: 0; }
    .settings-section { background: #f8f9fa; border-radius: 10px; padding: 1.5rem; margin: 1rem 0; border-left: 4px solid #3498db; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="settings-header"><h1>⚙️ Store Settings</h1></div>', unsafe_allow_html=True)

store = get_store()

tab_profile, tab_billing, tab_users, tab_cash, tab_backup, tab_email, tab_license, tab_about = st.tabs(
    ["🏪 Store Profile", "🧾 Billing Config", "👤 Users", "💰 Cash Counter", "💾 Backup & Restore", "📧 Email Config", "🔑 License", "ℹ️ About"])

with tab_profile:
    st.subheader("Store Information")
    with st.form("store_form"):
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Store Name", value=store.get("name", ""))
            phone = st.text_input("Phone Number", value=store.get("phone", ""))
            currency = st.selectbox("Currency Symbol", ["₹", "$", "€", "£"], index=["₹", "$", "€", "£"].index(store.get("currency", "₹")))
        with col2:
            address = st.text_area("Address", value=store.get("address", ""), height=100)
            # State selection for GST place of supply
            state_options = [f"{code} - {name}" for code, name in sorted(INDIAN_STATES.items())]
            current_state = store.get("state_code", "33")
            current_state_label = f"{current_state} - {INDIAN_STATES.get(current_state, 'Tamil Nadu')}"
            state_idx = state_options.index(current_state_label) if current_state_label in state_options else 0
            state_sel = st.selectbox("State (Place of Supply)", state_options, index=state_idx)
            state_code = state_sel.split(" - ")[0]

        if st.form_submit_button("💾 Save Store Profile", type="primary", use_container_width=True):
            store["name"] = name
            store["phone"] = phone
            store["address"] = address
            store["currency"] = currency
            store["state_code"] = state_code
            save_store(store)
            st.success("Store profile updated!")
            st.rerun()

with tab_billing:
    st.subheader("GST Configuration")
    with st.form("gst_form"):
        col1, col2 = st.columns(2)
        with col1:
            gst_number = st.text_input("GST Number", value=store.get("gst_number", ""))
        with col2:
            gst_percent = st.number_input("GST Percentage (%)", value=float(store.get("gst_percent", 0)), min_value=0.0, max_value=100.0, step=0.5)

        st.markdown("""
        <div class="settings-section">
            <strong>How GST works:</strong><br>
            - Set store-level default GST % (used when products don't have item-level GST)<br>
            - <strong>Intra-state</strong> (same state): GST splits into CGST + SGST (50% each)<br>
            - <strong>Inter-state</strong> (different state): GST charged as IGST (100%)<br>
            - Products can have their own GST rate (set in Inventory) which overrides this<br>
            - GST number and CGST/SGST/IGST breakdown will appear on printed bills
        </div>
        """, unsafe_allow_html=True)

        if st.form_submit_button("💾 Save GST Settings", type="primary", use_container_width=True):
            store["gst_number"] = gst_number
            store["gst_percent"] = gst_percent
            save_store(store)
            st.success("GST settings updated!")
            st.rerun()

    st.markdown("---")
    st.subheader("Current Configuration")
    config_col1, config_col2 = st.columns(2)
    with config_col1:
        st.markdown(f"**Store Name:** {store.get('name', 'Not set')}")
        st.markdown(f"**Phone:** {store.get('phone', 'Not set')}")
        st.markdown(f"**Address:** {store.get('address', 'Not set')}")
    with config_col2:
        st.markdown(f"**Currency:** {store.get('currency', '₹')}")
        sc = store.get('state_code', '33')
        st.markdown(f"**State:** {sc} - {INDIAN_STATES.get(sc, 'N/A')}")
        st.markdown(f"**GST Number:** {store.get('gst_number', 'Not set')}")
        st.markdown(f"**GST %:** {store.get('gst_percent', 0)}%")

# ==================== USERS ====================
with tab_users:
    st.subheader("👤 User Management")
    users = get_users()

    st.markdown("### Add New User")
    with st.form("add_user_form"):
        uc1, uc2 = st.columns(2)
        with uc1:
            new_username = st.text_input("Username")
            new_password = st.text_input("Password", type="password")
        with uc2:
            new_name = st.text_input("Full Name")
            new_role = st.selectbox("Role", ["admin", "cashier", "manager"])
        if st.form_submit_button("➕ Add User", type="primary", use_container_width=True):
            if new_username and new_password and new_name:
                result = add_user(new_username, new_password, new_role, new_name)
                if result:
                    st.success(f"User '{new_username}' created!")
                    st.rerun()
                else:
                    st.error("Username already exists!")
            else:
                st.error("All fields are required.")

    st.markdown("---")
    st.markdown("### Existing Users")
    for u in users:
        with st.expander(f"{u['name']} (@{u['username']}) — {u['role']}"):
            st.caption(f"Created: {u.get('created_at', 'N/A')}")
            if u["username"] != "admin":
                ue1, ue2 = st.columns(2)
                with ue1:
                    new_pw = st.text_input("New Password", key=f"pw_{u['id']}", type="password")
                    if st.button("Update Password", key=f"upw_{u['id']}"):
                        if new_pw:
                            update_user(u["id"], {"password": new_pw})
                            st.success("Password updated!")
                            st.rerun()
                with ue2:
                    new_r = st.selectbox("Role", ["admin", "cashier", "manager"],
                                         index=["admin", "cashier", "manager"].index(u["role"]),
                                         key=f"role_{u['id']}")
                    if st.button("Update Role", key=f"ur_{u['id']}"):
                        update_user(u["id"], {"role": new_r})
                        st.success("Role updated!")
                        st.rerun()
                if st.button("🗑️ Delete User", key=f"del_{u['id']}"):
                    delete_user(u["id"])
                    st.success(f"User '{u['username']}' deleted.")
                    st.rerun()
            else:
                st.info("Admin user cannot be deleted.")

# ==================== CASH COUNTER ====================
with tab_cash:
    st.subheader("💰 Cash Counter / Shift Management")

    open_counter = get_open_counter()
    if open_counter:
        expected = (open_counter["opening_balance"] +
                    open_counter.get("cash_sales", 0) -
                    open_counter.get("cash_expenses", 0) +
                    open_counter.get("cash_in", 0) -
                    open_counter.get("cash_out", 0))
        st.success(f"Counter is **OPEN** — Opened by: {open_counter['user_name']} at {open_counter['opened_at']}")
        cc1, cc2, cc3, cc4 = st.columns(4)
        cc1.metric("Opening Balance", f"₹{open_counter['opening_balance']:,.2f}")
        cc2.metric("Cash Sales", f"₹{open_counter.get('cash_sales', 0):,.2f}")
        cc3.metric("Cash Expenses", f"₹{open_counter.get('cash_expenses', 0):,.2f}")
        cc4.metric("Expected Balance", f"₹{expected:,.2f}")

        st.markdown("---")
        closing_bal = st.number_input("Actual Closing Balance (₹)", min_value=0.0, value=expected, format="%.2f")
        diff = closing_bal - expected
        if diff != 0:
            color = "red" if diff < 0 else "green"
            st.markdown(f"**Difference:** <span style='color:{color};font-weight:bold;'>₹{diff:,.2f}</span>", unsafe_allow_html=True)

        if st.button("🔒 Close Counter", type="primary", use_container_width=True):
            close_cash_counter(open_counter["id"], closing_bal)
            st.success(f"Counter closed! Closing balance: ₹{closing_bal:,.2f}")
            st.rerun()
    else:
        st.info("No counter is currently open.")
        st.markdown("### Open New Counter")
        oc1, oc2 = st.columns(2)
        with oc1:
            counter_user = st.text_input("Your Name", value="Admin")
        with oc2:
            opening_bal = st.number_input("Opening Balance (₹)", min_value=0.0, value=0.0, format="%.2f")
        if st.button("🔓 Open Counter", type="primary", use_container_width=True):
            open_cash_counter(counter_user, opening_bal)
            st.success(f"Counter opened with ₹{opening_bal:,.2f}!")
            st.rerun()

    st.markdown("---")
    st.markdown("### Counter History")
    all_counters = get_cash_counters()
    if all_counters:
        for c in reversed(all_counters[-10:]):
            status = "🟢 Open" if c["status"] == "open" else "🔴 Closed"
            with st.expander(f"{status} — {c['user_name']} — {c['opened_at']}"):
                hc1, hc2, hc3 = st.columns(3)
                hc1.markdown(f"**Opening:** ₹{c['opening_balance']:,.2f}")
                if c.get("closing_balance") is not None:
                    hc2.markdown(f"**Closing:** ₹{c['closing_balance']:,.2f}")
                    hc3.markdown(f"**Closed at:** {c.get('closed_at', 'N/A')}")
                st.caption(f"Sales: ₹{c.get('cash_sales',0):,.2f} | Expenses: ₹{c.get('cash_expenses',0):,.2f}")
    else:
        st.info("No counter history.")

# ==================== BACKUP & RESTORE ====================
with tab_backup:
    st.subheader("💾 Backup & Restore")

    st.markdown("""
    <div class="settings-section">
        <strong>Backup:</strong> Creates a snapshot of all your data (products, bills, customers, expenses, credits, suppliers, etc.)<br>
        <strong>Restore:</strong> Overwrites current data with a selected backup. Use with caution!
    </div>
    """, unsafe_allow_html=True)

    bc1, bc2 = st.columns(2)
    with bc1:
        st.markdown("### Create Backup")
        if st.button("💾 Create Backup Now", type="primary", use_container_width=True):
            path = create_backup()
            st.success(f"Backup created at: `{path}`")
            st.rerun()

    with bc2:
        st.markdown("### Data Files")
        data_files = [f for f in os.listdir(DATA_DIR) if f.endswith(".json")]
        for f in sorted(data_files):
            fpath = os.path.join(DATA_DIR, f)
            size = os.path.getsize(fpath)
            st.caption(f"**{f}** — {size:,} bytes")

    st.markdown("---")
    st.markdown("### Restore from Backup")
    backups = list_backups()
    if not backups:
        st.info("No backups found. Create one first.")
    else:
        sel_backup = st.selectbox("Select Backup", backups, key="sel_backup")
        backup_path = os.path.join(DATA_DIR, "backups", sel_backup)

        # Show files in backup
        if os.path.exists(backup_path):
            backup_files = [f for f in os.listdir(backup_path) if f.endswith(".json")]
            st.caption(f"Contains {len(backup_files)} files: {', '.join(backup_files)}")

        st.warning("Restoring will **overwrite** all current data with the backup data!")
        if st.button("⚠️ Restore This Backup", use_container_width=True):
            restore_backup(backup_path)
            st.success(f"Data restored from {sel_backup}!")
            st.rerun()

    st.markdown("---")
    st.markdown("### 📧 Email Backup")
    email_cfg = get_email_config(store)
    if email_cfg.get("enabled") and email_cfg.get("owner_email"):
        st.info(f"Backup will be sent to: **{email_cfg['owner_email']}**")
        if st.button("📧 Email Backup Now", type="primary", use_container_width=True):
            with st.spinner("Creating backup ZIP and sending email..."):
                ok, msg = send_backup_email(store, DATA_DIR)
            if ok:
                st.success(msg)
            else:
                st.error(msg)
    else:
        st.warning("Email not configured. Go to **📧 Email Config** tab first.")

# ==================== EMAIL CONFIG ====================
with tab_email:
    st.subheader("📧 Email Configuration")

    st.markdown("""
    <div class="settings-section">
        <strong>How it works:</strong><br>
        - Configure your email (Gmail recommended) to send backups, daily summaries, and bills<br>
        - For Gmail: You must use an <strong>App Password</strong>, not your regular password<br>
        - Go to <a href="https://myaccount.google.com/apppasswords" target="_blank">Google App Passwords</a> to generate one<br>
        - Enable 2-Step Verification first, then create an App Password for "Mail"
    </div>
    """, unsafe_allow_html=True)

    email_cfg = get_email_config(store)

    with st.form("email_config_form"):
        em_enabled = st.checkbox("Enable Email", value=email_cfg.get("enabled", False))

        ec1, ec2 = st.columns(2)
        with ec1:
            provider = st.selectbox("Email Provider",
                                     list(SMTP_PRESETS.keys()),
                                     index=list(SMTP_PRESETS.keys()).index(email_cfg.get("provider", "Gmail")))
            preset = SMTP_PRESETS[provider]
            sender_email = st.text_input("Your Email (Sender)", value=email_cfg.get("sender_email", ""),
                                          placeholder="yourstore@gmail.com")
            sender_password = st.text_input("App Password", value=email_cfg.get("sender_password", ""),
                                             type="password", placeholder="xxxx xxxx xxxx xxxx")
        with ec2:
            smtp_host = st.text_input("SMTP Host", value=email_cfg.get("smtp_host", "") or preset.get("host", ""),
                                       disabled=(provider != "Custom"))
            smtp_port = st.number_input("SMTP Port", value=int(email_cfg.get("smtp_port", 587) or preset.get("port", 587)),
                                         min_value=1, max_value=65535, disabled=(provider != "Custom"))
            owner_email = st.text_input("Owner Email (receives backups & summaries)",
                                         value=email_cfg.get("owner_email", ""),
                                         placeholder="owner@example.com")

        if st.form_submit_button("💾 Save Email Settings", type="primary", use_container_width=True):
            new_cfg = {
                "enabled": em_enabled,
                "provider": provider,
                "smtp_host": smtp_host if provider == "Custom" else preset["host"],
                "smtp_port": smtp_port if provider == "Custom" else preset["port"],
                "sender_email": sender_email,
                "sender_password": sender_password,
                "owner_email": owner_email,
            }
            save_email_config(store, new_cfg, save_store)
            st.success("Email settings saved!")
            st.rerun()

    # Test email
    st.markdown("---")
    st.markdown("### 🧪 Test Email")
    if email_cfg.get("enabled"):
        test_to = st.text_input("Send test email to", value=email_cfg.get("owner_email", ""), key="test_email_to")
        if st.button("📧 Send Test Email", use_container_width=True):
            if test_to:
                with st.spinner("Sending test email..."):
                    ok, msg = send_email(
                        email_cfg, test_to,
                        "🧪 QuickBill Test Email",
                        f"""<div style="font-family:Arial;padding:20px;text-align:center;">
                            <h2>✅ Email works!</h2>
                            <p>Your QuickBill email is configured correctly.</p>
                            <p><strong>{store.get('name', 'Store')}</strong></p>
                        </div>"""
                    )
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)
            else:
                st.warning("Enter an email address to send test to.")
    else:
        st.info("Enable email and save settings first, then test.")

with tab_license:
    st.subheader("🔑 License Management")
    lic_info = get_license_info()
    lic_status = check_license()

    # Status card
    if lic_status["status"] == "active":
        st.success(f"**Licensed** — {lic_info.get('plan', 'lifetime').title()} Plan")
        st.markdown(f"- **License Key:** `{lic_info.get('key', 'N/A')}`")
        st.markdown(f"- **Activated:** {lic_info.get('activated_at', 'N/A')}")
        st.markdown(f"- **Machine ID:** `{get_machine_id()}`")
    elif lic_status["status"] == "trial":
        st.warning(f"**Free Trial** — {lic_status['days_remaining']} day(s) remaining")
        st.markdown(f"- **Trial Started:** {lic_info.get('trial_start', 'N/A')}")
        st.markdown(f"- **Trial Ends:** {lic_info.get('trial_end', 'N/A')}")
        st.markdown(f"- **Machine ID:** `{get_machine_id()}`")
    else:
        st.error(lic_status["message"])
        st.markdown(f"- **Machine ID:** `{get_machine_id()}`")

    st.markdown("---")
    st.markdown("### Activate License")
    st.info("Share your **Machine ID** above with QuickBill support to get your license key.")
    lic_key = st.text_input("Enter License Key", placeholder="QB-XXXX-XXXX-XXXX", key="lic_key_settings")
    if st.button("Activate", type="primary", key="activate_lic_settings"):
        if lic_key:
            success, msg = activate_license(lic_key)
            if success:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    if lic_status["status"] == "active":
        st.markdown("---")
        st.markdown("### Transfer License")
        st.caption("Deactivate this license to move it to another computer.")
        if st.button("Deactivate License", key="deactivate_lic"):
            deactivate_license()
            st.success("License deactivated. You can now activate on another machine.")
            st.rerun()

    st.markdown("---")
    st.caption("Contact: support@quickbillindia.in | +91-XXXXXXXXXX")

with tab_about:
    st.markdown("""
    <div style="text-align: center; padding: 2rem;">
        <h2>🛒 QuickBill India v3.0</h2>
        <p style="font-size: 1.1rem; color: #666;">Smart Billing & Inventory for Retail Stores</p>
        <hr>
        <h4>Features</h4>
    </div>
    """, unsafe_allow_html=True)

    features = [
        ("📊 Dashboard", "Today's profit, top sellers, hourly chart, cash counter status, low stock alerts"),
        ("🧾 Billing", "Barcode scan, product code, item-wise discount & GST, bill search/reprint, hold/resume, returns, cancel"),
        ("📦 Inventory", "Product code, HSN, MRP, dealer price, item GST, stock adjustment, log, analysis, wastage, Excel import/export"),
        ("👥 Customers", "Loyalty points, purchase history, search, edit"),
        ("📈 Reports", "Sales (bill/item/hourly), profit (item/day/bill), GST report, day book, cash/bank book"),
        ("💸 Expenses", "Track store expenses by category, auto cash book entry"),
        ("💳 Credits", "Debt billing, partial payments, payment history, add items to existing debts"),
        ("🏭 Suppliers", "Supplier master, purchase orders, supplier payments, balance tracking"),
        ("👤 Users", "Admin/cashier/manager roles, login, user management"),
        ("💰 Cash Counter", "Opening/closing balance, shift management, expected vs actual"),
        ("💾 Backup", "Create and restore local JSON backups"),
        ("⚙️ Settings", "Store profile, GST configuration"),
    ]

    for icon_title, desc in features:
        st.markdown(f"- **{icon_title}** — {desc}")

    st.markdown("""
    <div style="text-align: center; padding: 1rem; margin-top: 2rem;">
        <p style="color: #999;">QuickBill India v3.0 | Built with ❤️</p>
    </div>
    """, unsafe_allow_html=True)
