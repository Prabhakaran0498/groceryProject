import streamlit as st
from db import (get_store, get_products, get_customers, get_bills, get_low_stock_products,
                get_pending_credits, get_suppliers, get_held_bills, get_returns,
                authenticate_user, get_users)
from license_manager import check_license, activate_license, get_machine_id, start_trial
from translations import t, LANGUAGES

st.set_page_config(
    page_title="QuickBill India",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==================== LICENSE CHECK ====================
license_status = check_license()

if not license_status["valid"]:
    st.markdown("""
    <style>
        .license-box { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 2rem; border-radius: 16px; text-align: center; margin: 2rem auto; max-width: 600px; }
        .license-box h1 { color: white; }
        .license-box p { color: #e0e0e0; font-size: 1.1rem; }
    </style>
    """, unsafe_allow_html=True)
    st.markdown('<div class="license-box"><h1>🛒 QuickBill India</h1><p>Smart Billing & Inventory for Retail Stores</p></div>', unsafe_allow_html=True)

    if license_status["status"] == "trial_expired":
        st.error("Your 30-day free trial has expired. Please activate a license to continue.")
    else:
        st.error(license_status["message"])

    st.markdown("---")
    st.markdown("### Activate License")
    st.info(f"**Your Machine ID:** `{get_machine_id()}`\n\nShare this ID with QuickBill support to get your license key.")

    key_input = st.text_input("Enter License Key", placeholder="QB-XXXX-XXXX-XXXX")
    if st.button("Activate License", type="primary", use_container_width=True):
        if key_input:
            success, msg = activate_license(key_input)
            if success:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)
        else:
            st.warning("Please enter a license key.")

    st.markdown("---")
    st.caption("Contact: support@quickbillindia.in | +91-XXXXXXXXXX")
    st.stop()

# ==================== LOGIN SCREEN ====================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.current_user = None
if "lang" not in st.session_state:
    st.session_state.lang = "en"

if not st.session_state.logged_in:
    st.markdown("""
    <style>
        .login-container { max-width: 420px; margin: 3rem auto; padding: 2.5rem; border-radius: 16px; box-shadow: 0 8px 30px rgba(0,0,0,0.08); background: white; }
        .login-header { text-align: center; margin-bottom: 2rem; }
        .login-header h1 { font-size: 2rem; background: linear-gradient(135deg, #667eea, #764ba2); -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin-bottom: 0.3rem; }
        .login-header p { color: #888; font-size: 0.95rem; }
    </style>
    """, unsafe_allow_html=True)

    # Language selector on login page
    lang_col1, lang_col2 = st.columns([4, 1])
    with lang_col2:
        lang_choice = st.selectbox("🌐", list(LANGUAGES.keys()), index=list(LANGUAGES.values()).index(st.session_state.lang), label_visibility="collapsed")
        st.session_state.lang = LANGUAGES[lang_choice]
    L = st.session_state.lang

    st.markdown(f'<div class="login-header"><h1>🛒 {t("app_title", L)}</h1><p>{t("login_to_continue", L)}</p></div>', unsafe_allow_html=True)

    col_left, col_center, col_right = st.columns([1, 2, 1])
    with col_center:
        with st.form("login_form"):
            username = st.text_input(t("username", L), placeholder=t("username", L))
            password = st.text_input(t("password", L), type="password", placeholder=t("password", L))
            login_btn = st.form_submit_button(t("login", L), type="primary", use_container_width=True)

            if login_btn:
                if username and password:
                    user = authenticate_user(username, password)
                    if user:
                        st.session_state.logged_in = True
                        st.session_state.current_user = user
                        st.rerun()
                    else:
                        st.error(t("invalid_credentials", L))
                else:
                    st.warning(t("enter_both", L))

        st.caption("Default: **admin** / **admin123**")
    st.stop()

L = st.session_state.lang

# Show trial banner if on trial
if license_status["status"] == "trial":
    days = license_status["days_remaining"]
    if days <= 7:
        st.warning(t("trial_expiring", L, days=days))
    else:
        st.info(t("trial_days_remaining", L, days=days))

# Sidebar: user info + language selector + logout
st.sidebar.markdown(f"👤 **{st.session_state.current_user.get('name', 'User')}** ({st.session_state.current_user.get('role', '')})")
lang_choice_sb = st.sidebar.selectbox(
    f"🌐 {t('language', L)}",
    list(LANGUAGES.keys()),
    index=list(LANGUAGES.values()).index(st.session_state.lang),
    key="lang_sidebar",
)
if LANGUAGES[lang_choice_sb] != st.session_state.lang:
    st.session_state.lang = LANGUAGES[lang_choice_sb]
    st.rerun()
if st.sidebar.button(t("logout", L), use_container_width=True):
    st.session_state.logged_in = False
    st.session_state.current_user = None
    st.rerun()

st.markdown("""
<style>
    .main-header { text-align: center; padding: 1rem 0; }
    .main-header h1 { font-size: 2.8rem; background: linear-gradient(90deg, #FF6B6B, #4ECDC4, #45B7D1, #96CEB4); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    .card { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 16px; padding: 1.5rem; color: white; text-align: center; margin: 0.5rem 0; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }
    .card-green { background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%); }
    .card-orange { background: linear-gradient(135deg, #F2994A 0%, #F2C94C 100%); }
    .card-red { background: linear-gradient(135deg, #eb3349 0%, #f45c43 100%); }
    .card-blue { background: linear-gradient(135deg, #2193b0 0%, #6dd5ed 100%); }
    .card h2 { font-size: 2.5rem; margin: 0; color: white; }
    .card p { font-size: 1rem; margin: 0.3rem 0 0 0; opacity: 0.9; color: white; }
    .feature-box { border: 2px solid #e0e0e0; border-radius: 12px; padding: 1.2rem; text-align: center; transition: transform 0.2s; }
    .feature-box:hover { transform: translateY(-3px); box-shadow: 0 5px 15px rgba(0,0,0,0.08); }
    .alert-box { background: linear-gradient(135deg, #ff6b6b, #ee5a24); color: white; padding: 1rem 1.5rem; border-radius: 10px; margin: 0.5rem 0; }
    .welcome-text { text-align: center; font-size: 1.1rem; color: #666; margin-bottom: 2rem; }
    div[data-testid="stSidebar"] { background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%); }
    div[data-testid="stSidebar"] .stMarkdown p, div[data-testid="stSidebar"] .stMarkdown li { color: #e0e0e0; }
</style>
""", unsafe_allow_html=True)

store = get_store()
products = get_products()
customers = get_customers()
bills = get_bills()
active_bills = [b for b in bills if b.get("status", "active") == "active"]
low_stock = get_low_stock_products()
suppliers = get_suppliers()
held_bills = get_held_bills()

st.markdown(f'<div class="main-header"><h1>🛒 {store["name"]}</h1></div>', unsafe_allow_html=True)
st.markdown('<p class="welcome-text">Your complete departmental store management system</p>', unsafe_allow_html=True)

pending_credits = get_pending_credits()
total_debt = sum(c["balance"] for c in pending_credits)

if low_stock:
    st.markdown(f'<div class="alert-box">⚠️ <strong>{len(low_stock)} product(s)</strong> running low on stock! Check Inventory.</div>', unsafe_allow_html=True)

if pending_credits:
    st.markdown(f'<div class="alert-box">💳 <strong>{len(pending_credits)} pending credit(s)</strong> — Total debt: ₹{total_debt:,.2f}. Check Credits page.</div>', unsafe_allow_html=True)

if held_bills:
    st.markdown(f'<div class="alert-box">⏸️ <strong>{len(held_bills)} bill(s) on hold</strong>. Resume from Billing page.</div>', unsafe_allow_html=True)

sup_balance = sum(s.get("balance", 0) for s in suppliers)
if sup_balance > 0:
    st.markdown(f'<div class="alert-box">🏭 <strong>Supplier outstanding: ₹{sup_balance:,.2f}</strong>. Check Suppliers page.</div>', unsafe_allow_html=True)

col1, col2, col3, col4 = st.columns(4)

from datetime import date
today = date.today().strftime("%Y-%m-%d")
today_sales = sum(b["total_amount"] for b in active_bills if b["created_at"].startswith(today))
today_bills = len([b for b in active_bills if b["created_at"].startswith(today)])

with col1:
    st.markdown(f'<div class="card card-green"><h2>₹{today_sales:,.2f}</h2><p>Today\'s Sales</p></div>', unsafe_allow_html=True)
with col2:
    st.markdown(f'<div class="card card-blue"><h2>{today_bills}</h2><p>Bills Today</p></div>', unsafe_allow_html=True)
with col3:
    st.markdown(f'<div class="card card-orange"><h2>{len(products)}</h2><p>Total Products</p></div>', unsafe_allow_html=True)
with col4:
    st.markdown(f'<div class="card card-red"><h2>{len(customers)}</h2><p>Customers</p></div>', unsafe_allow_html=True)

st.markdown("---")
st.markdown("### Quick Navigation")

c1, c2, c3, c4 = st.columns(4)

with c1:
    st.markdown("""
    <div class="feature-box">
        <h3>📊 Dashboard</h3>
        <p>Sales overview, charts & alerts</p>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown("""
    <div class="feature-box">
        <h3>🧾 Billing</h3>
        <p>Create bills, discounts & print</p>
    </div>
    """, unsafe_allow_html=True)

with c3:
    st.markdown("""
    <div class="feature-box">
        <h3>📦 Inventory</h3>
        <p>Products, stock & categories</p>
    </div>
    """, unsafe_allow_html=True)

with c4:
    st.markdown("""
    <div class="feature-box">
        <h3>👥 Customers</h3>
        <p>Loyalty points & history</p>
    </div>
    """, unsafe_allow_html=True)

c5, c6, c7, c8 = st.columns(4)

with c5:
    st.markdown("""
    <div class="feature-box">
        <h3>📈 Reports</h3>
        <p>Sales, profit, GST, cash book</p>
    </div>
    """, unsafe_allow_html=True)

with c6:
    st.markdown("""
    <div class="feature-box">
        <h3>💸 Expenses</h3>
        <p>Track store expenses</p>
    </div>
    """, unsafe_allow_html=True)

with c7:
    st.markdown("""
    <div class="feature-box">
        <h3>💳 Credits</h3>
        <p>Debt tracking & payments</p>
    </div>
    """, unsafe_allow_html=True)

with c8:
    st.markdown("""
    <div class="feature-box">
        <h3>🏭 Suppliers</h3>
        <p>Purchase orders & payments</p>
    </div>
    """, unsafe_allow_html=True)

c9, c10, _, _ = st.columns(4)

with c9:
    st.markdown("""
    <div class="feature-box">
        <h3>⚙️ Settings</h3>
        <p>Store profile, backup & GST</p>
    </div>
    """, unsafe_allow_html=True)

with c10:
    st.markdown("""
    <div class="feature-box">
        <h3>💾 Backup</h3>
        <p>Backup & restore data</p>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")
st.markdown(
    '<p style="text-align:center; color:#999; font-size:0.85rem;">QuickBill India v3.0 | Smart Billing & Inventory for Retail Stores</p>',
    unsafe_allow_html=True,
)