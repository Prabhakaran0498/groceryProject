import streamlit as st
import pandas as pd
from datetime import date, datetime, timedelta
from db import (get_products, get_customers, get_bills, get_expenses, get_low_stock_products, get_store,
                get_open_counter, get_pending_credits, get_wastage)
from email_utils import get_email_config, send_daily_summary_email

st.set_page_config(page_title="Dashboard", layout="wide")

st.markdown("""
<style>
    .dash-card { border-radius: 14px; padding: 1.2rem; text-align: center; color: white; margin-bottom: 0.5rem; box-shadow: 0 4px 12px rgba(0,0,0,0.1); }
    .dash-green { background: linear-gradient(135deg, #11998e, #38ef7d); }
    .dash-blue { background: linear-gradient(135deg, #2193b0, #6dd5ed); }
    .dash-orange { background: linear-gradient(135deg, #F2994A, #F2C94C); }
    .dash-purple { background: linear-gradient(135deg, #667eea, #764ba2); }
    .dash-red { background: linear-gradient(135deg, #eb3349, #f45c43); }
    .dash-teal { background: linear-gradient(135deg, #00b09b, #96c93d); }
    .dash-card h2 { margin: 0; font-size: 2rem; color: white; }
    .dash-card p { margin: 0.2rem 0 0 0; font-size: 0.9rem; opacity: 0.9; color: white; }
    .low-stock-item { background: #fff3cd; border-left: 4px solid #ffc107; padding: 0.5rem 1rem; margin: 0.3rem 0; border-radius: 5px; }
</style>
""", unsafe_allow_html=True)

store = get_store()
st.title(f"📊 {store['name']} - Dashboard")

bills = get_bills()
active_bills = [b for b in bills if b.get("status", "active") == "active"]
products = get_products()
customers = get_customers()
expenses = get_expenses()
low_stock = get_low_stock_products()
open_counter = get_open_counter()

today_str = date.today().strftime("%Y-%m-%d")
today_bills = [b for b in active_bills if b["created_at"].startswith(today_str)]
today_sales = sum(b["total_amount"] for b in today_bills)
today_expenses = sum(e["amount"] for e in expenses if e["created_at"].startswith(today_str))

# Today's profit
today_profit = 0
for b in today_bills:
    for item in b.get("items", []):
        cost = item.get("purchase_price", 0) * item.get("qty", 0)
        revenue = item.get("total", 0)
        today_profit += (revenue - cost)
today_profit -= today_expenses

yesterday_str = (date.today() - timedelta(days=1)).strftime("%Y-%m-%d")
yesterday_sales = sum(b["total_amount"] for b in active_bills if b["created_at"].startswith(yesterday_str))

total_revenue = sum(b["total_amount"] for b in active_bills)
total_expenses = sum(e["amount"] for e in expenses)

inventory_value = sum(p["purchase_price"] * p["stock"] for p in products)
retail_value = sum(p["selling_price"] * p["stock"] for p in products)

pending_credits = get_pending_credits()
total_debt = sum(c["balance"] for c in pending_credits)

col1, col2, col3, col4, col5, col6 = st.columns(6)
with col1:
    st.markdown(f'<div class="dash-card dash-green"><h2>₹{today_sales:,.0f}</h2><p>Today\'s Sales</p></div>', unsafe_allow_html=True)
with col2:
    profit_color = "dash-teal" if today_profit >= 0 else "dash-red"
    st.markdown(f'<div class="dash-card {profit_color}"><h2>₹{today_profit:,.0f}</h2><p>Today\'s Profit</p></div>', unsafe_allow_html=True)
with col3:
    st.markdown(f'<div class="dash-card dash-blue"><h2>{len(today_bills)}</h2><p>Bills Today</p></div>', unsafe_allow_html=True)
with col4:
    st.markdown(f'<div class="dash-card dash-purple"><h2>{len(products)}</h2><p>Products</p></div>', unsafe_allow_html=True)
with col5:
    st.markdown(f'<div class="dash-card dash-orange"><h2>₹{total_debt:,.0f}</h2><p>Pending Credits</p></div>', unsafe_allow_html=True)
with col6:
    st.markdown(f'<div class="dash-card dash-red"><h2>₹{today_expenses:,.0f}</h2><p>Today\'s Expenses</p></div>', unsafe_allow_html=True)

# Cash counter status
if open_counter:
    expected = open_counter["opening_balance"] + open_counter.get("cash_sales", 0) - open_counter.get("cash_expenses", 0) + open_counter.get("cash_in", 0) - open_counter.get("cash_out", 0)
    st.markdown(f'<div class="dash-card dash-teal" style="padding:0.8rem;"><p style="font-size:1rem;">💰 Cash Counter Open — Opening: ₹{open_counter["opening_balance"]:,.0f} | Expected: ₹{expected:,.0f} | By: {open_counter["user_name"]}</p></div>', unsafe_allow_html=True)
else:
    st.info("💰 No cash counter open. Open one from Settings.")

st.markdown("---")

chart_col, info_col = st.columns([2, 1])

with chart_col:
    st.subheader("📈 Sales Trend (Last 30 Days)")
    if active_bills:
        df = pd.DataFrame(active_bills)
        df["date"] = pd.to_datetime(df["created_at"]).dt.date
        last_30 = date.today() - timedelta(days=30)
        df = df[df["date"] >= last_30]
        if not df.empty:
            daily = df.groupby("date")["total_amount"].sum().reset_index()
            daily.columns = ["Date", "Sales"]
            st.area_chart(daily.set_index("Date"), color="#4ECDC4")
        else:
            st.info("No sales in the last 30 days.")
    else:
        st.info("No sales data yet.")

    # Hourly Sales Chart (Today)
    st.subheader("⏰ Hourly Sales Today")
    if today_bills:
        hdf = pd.DataFrame(today_bills)
        hdf["hour"] = pd.to_datetime(hdf["created_at"]).dt.hour
        hourly = hdf.groupby("hour")["total_amount"].sum().reindex(range(0, 24), fill_value=0)
        hourly.index = [f"{h:02d}:00" for h in hourly.index]
        st.bar_chart(hourly, color="#667eea")
    else:
        st.info("No sales today.")

    # Top Sellers Today
    st.subheader("🏆 Top Sellers Today")
    if today_bills:
        all_items = []
        for b in today_bills:
            all_items.extend(b.get("items", []))
        if all_items:
            tdf = pd.DataFrame(all_items)
            top = tdf.groupby("product").agg(qty=("qty", "sum"), revenue=("total", "sum")).sort_values("revenue", ascending=False).head(10)
            top.index = range(1, len(top) + 1)
            st.dataframe(top, use_container_width=True)
    else:
        st.info("No sales today.")

    st.subheader("📊 Sales by Payment Method")
    if active_bills:
        df = pd.DataFrame(active_bills)
        if "payment_method" in df.columns:
            payment_data = df.groupby("payment_method")["total_amount"].sum()
            st.bar_chart(payment_data, color="#667eea")
        else:
            st.info("No payment method data.")
    else:
        st.info("No sales data yet.")

with info_col:
    st.subheader("🔔 Low Stock Alerts")
    if low_stock:
        out_of_stock = [p for p in low_stock if p["stock"] == 0]
        low_but_available = [p for p in low_stock if p["stock"] > 0]
        if out_of_stock:
            st.markdown(f'<div style="background:#ffcccc;border:2px solid #ff4444;border-radius:8px;padding:8px 12px;margin-bottom:8px;"><strong>🚨 {len(out_of_stock)} product(s) OUT OF STOCK</strong></div>', unsafe_allow_html=True)
            for p in out_of_stock:
                st.markdown(f'<div style="background:#ffcccc;border-left:4px solid #ff4444;padding:0.5rem 1rem;margin:0.3rem 0;border-radius:5px;"><strong>{p["name"]}</strong> — <span style="color:#ff4444;font-weight:bold;">OUT OF STOCK</span></div>', unsafe_allow_html=True)
        for p in low_but_available:
            st.markdown(
                f'<div class="low-stock-item"><strong>{p["name"]}</strong><br>'
                f'Stock: {p["stock"]} {p.get("unit", "")} | Min: {p.get("min_stock", 5)} {p.get("unit", "")}</div>',
                unsafe_allow_html=True,
            )
    else:
        st.success("All products are well-stocked!")

    # Overdue credits warning
    st.subheader("⚠️ Overdue Credits")
    overdue_credits = []
    for c in pending_credits:
        try:
            created = datetime.strptime(c.get("created_at", ""), "%Y-%m-%d %H:%M:%S")
            age = (datetime.now() - created).days
            if age > 15:
                overdue_credits.append((c, age))
        except (ValueError, TypeError):
            pass
    if overdue_credits:
        overdue_credits.sort(key=lambda x: x[1], reverse=True)
        st.markdown(f'<div style="background:#ffe0e0;border:2px solid #ff4444;border-radius:8px;padding:8px 12px;margin-bottom:8px;"><strong>🔴 {len(overdue_credits)} credit(s) overdue (>15 days)</strong></div>', unsafe_allow_html=True)
        for c, age in overdue_credits[:5]:
            st.markdown(f'<div style="background:#fff3cd;border-left:4px solid #ff4444;padding:0.4rem 0.8rem;margin:0.2rem 0;border-radius:4px;font-size:0.9rem;"><strong>{c["customer_name"]}</strong> — ₹{c["balance"]:,.2f} — <span style="color:#ff4444;">{age}d overdue</span></div>', unsafe_allow_html=True)
        if len(overdue_credits) > 5:
            st.caption(f"... and {len(overdue_credits) - 5} more. Check Credits page.")
    else:
        st.success("No overdue credits!")

    st.subheader("💰 Inventory Value")
    st.markdown(f"**Cost Value:** ₹{inventory_value:,.2f}")
    st.markdown(f"**Retail Value:** ₹{retail_value:,.2f}")
    st.markdown(f"**Potential Profit:** ₹{retail_value - inventory_value:,.2f}")

    st.subheader("🏪 Store Info")
    st.markdown(f"**{store['name']}**")
    if store.get("address"):
        st.markdown(f"📍 {store['address']}")
    if store.get("phone"):
        st.markdown(f"📞 {store['phone']}")
    if store.get("gst_number"):
        st.markdown(f"🔢 GST: {store['gst_number']}")

# ==================== DAILY SUMMARY ====================
st.markdown("---")
st.subheader("📋 End-of-Day Summary")

today_cogs = 0
for b in today_bills:
    for item in b.get("items", []):
        today_cogs += item.get("purchase_price", 0) * item.get("qty", 0)
today_gross = today_sales - today_cogs

# Payment method breakdown
pay_methods = {}
for b in today_bills:
    method = b.get("payment_method", "Cash")
    pay_methods[method] = pay_methods.get(method, 0) + b["total_amount"]

# Top sellers today
today_items_sold = {}
for b in today_bills:
    for item in b.get("items", []):
        name = item.get("product", "")
        today_items_sold[name] = today_items_sold.get(name, 0) + item.get("qty", 0)
top_sellers = sorted(today_items_sold.items(), key=lambda x: x[1], reverse=True)[:5]

summary_html = f"""
<div id="daily-summary" style="font-family:'Courier New',monospace;padding:20px;max-width:500px;margin:auto;border:2px solid #333;background:#fafafa;border-radius:12px;">
    <h2 style="text-align:center;margin:0;color:#333;">📋 Daily Summary</h2>
    <p style="text-align:center;margin:2px 0;font-size:14px;color:#666;"><strong>{store['name']}</strong></p>
    <p style="text-align:center;margin:2px 0;font-size:12px;color:#888;">{date.today().strftime('%d %B %Y')}</p>
    <hr style="border:1px solid #ddd;">
    <table style="width:100%;font-size:13px;border-collapse:collapse;">
        <tr style="background:#e8f5e9;"><td style="padding:6px;"><strong>💰 Total Sales</strong></td><td style="text-align:right;padding:6px;"><strong>₹{today_sales:,.2f}</strong></td></tr>
        <tr><td style="padding:6px;">📊 Bills</td><td style="text-align:right;padding:6px;">{len(today_bills)}</td></tr>
        <tr><td style="padding:6px;">📦 Cost of Goods</td><td style="text-align:right;padding:6px;">₹{today_cogs:,.2f}</td></tr>
        <tr style="background:#e3f2fd;"><td style="padding:6px;"><strong>📈 Gross Profit</strong></td><td style="text-align:right;padding:6px;"><strong>₹{today_gross:,.2f}</strong></td></tr>
        <tr style="background:#fce4ec;"><td style="padding:6px;"><strong>💸 Expenses</strong></td><td style="text-align:right;padding:6px;"><strong>₹{today_expenses:,.2f}</strong></td></tr>
        <tr style="background:{'#c8e6c9' if today_profit>=0 else '#ffcdd2'};"><td style="padding:6px;"><strong>{'✅ Net Profit' if today_profit>=0 else '❌ Net Loss'}</strong></td><td style="text-align:right;padding:6px;font-size:16px;"><strong>₹{abs(today_profit):,.2f}</strong></td></tr>
    </table>
    <hr style="border:1px solid #ddd;">
    <p style="font-size:12px;font-weight:bold;margin:8px 0 4px;">💳 Payment Breakdown:</p>
    <table style="width:100%;font-size:12px;">
"""
for method, amount in pay_methods.items():
    summary_html += f'<tr><td style="padding:3px;">{method}</td><td style="text-align:right;padding:3px;">₹{amount:,.2f}</td></tr>'

summary_html += '</table>'

if top_sellers:
    summary_html += '<hr style="border:1px solid #ddd;"><p style="font-size:12px;font-weight:bold;margin:8px 0 4px;">🔥 Top Sellers Today:</p><table style="width:100%;font-size:12px;">'
    for name, qty in top_sellers:
        summary_html += f'<tr><td style="padding:3px;">{name}</td><td style="text-align:right;padding:3px;">{qty:.0f} sold</td></tr>'
    summary_html += '</table>'

summary_html += f"""
    <hr style="border:1px solid #ddd;">
    <table style="width:100%;font-size:12px;">
        <tr><td style="padding:3px;">🔴 Pending Credits</td><td style="text-align:right;padding:3px;">₹{total_debt:,.2f} ({len(pending_credits)} debts)</td></tr>
        <tr><td style="padding:3px;">⚠️ Low Stock Items</td><td style="text-align:right;padding:3px;">{len(low_stock)}</td></tr>
    </table>
    <hr style="border:1px solid #ddd;">
    <p style="text-align:center;font-size:10px;color:#aaa;">Generated by {store['name']} • QuickBill India</p>
</div>
"""
st.markdown(summary_html, unsafe_allow_html=True)

ds_col1, ds_col2 = st.columns(2)
with ds_col1:
    summary_print_js = """<script>function printDailySummary(){var c=document.getElementById('daily-summary').outerHTML;var w=window.open('','_blank');w.document.write('<html><head><title>Daily Summary</title><style>body{margin:0;padding:20px;font-family:Courier New,monospace;}table{width:100%;border-collapse:collapse;}td,th{padding:4px;}</style></head><body>');w.document.write(c);w.document.write('</body></html>');w.document.close();w.print();}</script>"""
    st.components.v1.html(
        summary_print_js + '<button onclick="printDailySummary()" style="background:linear-gradient(135deg,#2c3e50,#3498db);color:white;padding:12px;font-size:15px;border:none;border-radius:8px;cursor:pointer;width:100%;font-weight:bold;">🖨️ Print Daily Summary</button>',
        height=55,
    )
with ds_col2:
    email_cfg = get_email_config(store)
    if email_cfg.get("enabled") and email_cfg.get("owner_email"):
        if st.button("📧 Email Daily Summary", type="primary", use_container_width=True):
            summary_data = {
                "total_sales": today_sales,
                "bills_count": len(today_bills),
                "cogs": today_cogs,
                "gross_profit": today_gross,
                "expenses": today_expenses,
                "net_profit": today_profit,
                "payment_methods": pay_methods,
                "top_sellers": top_sellers,
                "pending_credits": total_debt,
                "credit_count": len(pending_credits),
                "low_stock_count": len(low_stock),
            }
            with st.spinner("Sending daily summary..."):
                ok, msg = send_daily_summary_email(store, summary_data)
            if ok:
                st.success(msg)
            else:
                st.error(msg)
    else:
        st.info("📧 Configure email in Settings > Email Config to email summaries.")