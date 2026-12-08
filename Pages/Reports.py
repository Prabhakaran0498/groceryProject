import streamlit as st
import pandas as pd
from datetime import date, timedelta, datetime
from db import (get_bills, get_expenses, get_products, get_store,
                get_cash_book, get_returns, get_cancelled_bills,
                get_active_bills, INDIAN_STATES)

st.set_page_config(page_title="Reports", layout="wide")

st.markdown("""
<style>
    .report-header { background: linear-gradient(135deg, #eb3349 0%, #f45c43 100%); color: white; padding: 1.5rem; border-radius: 12px; margin-bottom: 1rem; }
    .report-header h1 { color: white; margin: 0; }
    .profit-card { background: linear-gradient(135deg, #11998e, #38ef7d); color: white; padding: 1.5rem; border-radius: 12px; text-align: center; }
    .loss-card { background: linear-gradient(135deg, #eb3349, #f45c43); color: white; padding: 1.5rem; border-radius: 12px; text-align: center; }
    .profit-card h2, .loss-card h2 { color: white; margin: 0; font-size: 2rem; }
    .profit-card p, .loss-card p { color: white; margin: 0; opacity: 0.9; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="report-header"><h1>📈 Reports & Analytics</h1></div>', unsafe_allow_html=True)

store = get_store()
all_bills = get_bills()
active_bills = [b for b in all_bills if b.get("status", "active") == "active"]
expenses = get_expenses()
products = get_products()

tab_sales, tab_items, tab_hourly, tab_profit, tab_gst, tab_daybook, tab_cashbook, tab_control = st.tabs([
    "📊 Sales", "🛒 Item-wise", "⏰ Hourly", "💰 Profit",
    "🧾 GST", "� Day Book", "💵 Cash/Bank", "🔒 Control"
])

# ==================== SALES REPORT ====================
with tab_sales:
    if not active_bills:
        st.info("No sales data yet.")
    else:
        qc1, qc2, qc3 = st.columns([1, 1, 2])
        with qc1:
            quick_range = st.selectbox("Quick Range", ["Custom", "Today", "Yesterday", "This Week", "This Month", "Last 30 Days", "Last 90 Days"], key="sales_quick")
        with qc2:
            if quick_range == "Today":
                _from, _to = date.today(), date.today()
            elif quick_range == "Yesterday":
                _from = _to = date.today() - timedelta(days=1)
            elif quick_range == "This Week":
                _from, _to = date.today() - timedelta(days=date.today().weekday()), date.today()
            elif quick_range == "This Month":
                _from, _to = date.today().replace(day=1), date.today()
            elif quick_range == "Last 90 Days":
                _from, _to = date.today() - timedelta(days=90), date.today()
            else:
                _from, _to = date.today() - timedelta(days=30), date.today()
            start_date = st.date_input("From", value=_from, key="sales_from")
        with qc3:
            end_date = st.date_input("To", value=_to, key="sales_to")

        df = pd.DataFrame(active_bills)
        df["date"] = pd.to_datetime(df["created_at"]).dt.date
        df = df[(df["date"] >= start_date) & (df["date"] <= end_date)]

        if df.empty:
            st.warning("No sales in the selected date range.")
        else:
            total_sales = df["total_amount"].sum()
            total_bills = len(df)
            avg_bill = total_sales / total_bills if total_bills > 0 else 0
            total_discount = df["discount"].sum() if "discount" in df.columns else 0

            mc1, mc2, mc3, mc4 = st.columns(4)
            mc1.metric("Total Sales", f"₹{total_sales:,.2f}")
            mc2.metric("Total Bills", total_bills)
            mc3.metric("Avg Bill Value", f"₹{avg_bill:,.2f}")
            mc4.metric("Total Discounts", f"₹{total_discount:,.2f}")

            st.subheader("Daily Sales Trend")
            daily = df.groupby("date")["total_amount"].sum().reset_index()
            daily.columns = ["Date", "Sales"]
            st.area_chart(daily.set_index("Date"), color="#eb3349")

            if "payment_method" in df.columns:
                st.subheader("Sales by Payment Method")
                pay_data = df.groupby("payment_method")["total_amount"].sum().reset_index()
                pay_data.columns = ["Method", "Amount"]
                pc1, pc2 = st.columns([1, 1])
                with pc1:
                    st.bar_chart(pay_data.set_index("Method"), color="#667eea")
                with pc2:
                    st.dataframe(pay_data, use_container_width=True)

            # Bill-wise report table
            st.subheader("Bill-wise Report")
            bill_cols = ["bill_number", "customer_name", "total_amount", "payment_method", "discount", "gst", "created_at"]
            avail = [c for c in bill_cols if c in df.columns]
            bill_report = df[avail].sort_values("created_at", ascending=False)
            bill_report.index = range(1, len(bill_report) + 1)
            st.dataframe(bill_report, use_container_width=True, height=400)
            st.download_button("📥 Download Sales CSV", data=bill_report.to_csv(index=False), file_name="sales_report.csv", mime="text/csv")

# ==================== ITEM-WISE SALES ====================
with tab_items:
    if not active_bills:
        st.info("No sales data yet.")
    else:
        fc1, fc2 = st.columns(2)
        with fc1:
            istart = st.date_input("From", value=date.today() - timedelta(days=30), key="item_from")
        with fc2:
            iend = st.date_input("To", value=date.today(), key="item_to")

        all_items = []
        for b in active_bills:
            bdate = datetime.strptime(b["created_at"], "%Y-%m-%d %H:%M:%S").date()
            if istart <= bdate <= iend:
                for item in b.get("items", []):
                    item_copy = dict(item)
                    item_copy["bill_number"] = b["bill_number"]
                    item_copy["bill_date"] = b["created_at"]
                    item_copy["customer"] = b["customer_name"]
                    all_items.append(item_copy)

        if all_items:
            idf = pd.DataFrame(all_items)

            # Summary by product
            st.subheader("Product-wise Sales Summary")
            summary = idf.groupby("product").agg(
                total_qty=("qty", "sum"),
                total_revenue=("total", "sum"),
                times_sold=("product", "count"),
            ).reset_index().sort_values("total_revenue", ascending=False)
            summary.index = range(1, len(summary) + 1)
            st.dataframe(summary, use_container_width=True)
            st.bar_chart(summary.head(15).set_index("product")["total_revenue"], color="#4ECDC4")

            # Detailed item-wise
            st.subheader("Detailed Item-wise Report")
            detail_cols = ["bill_number", "customer", "product", "qty", "unit", "price", "total", "bill_date"]
            davail = [c for c in detail_cols if c in idf.columns]
            st.dataframe(idf[davail].sort_values("bill_date", ascending=False), use_container_width=True, height=400)
            st.download_button("📥 Download Item Report CSV", data=idf[davail].to_csv(index=False), file_name="item_report.csv", mime="text/csv")
        else:
            st.warning("No item data in selected range.")

# ==================== HOURLY SALES ====================
with tab_hourly:
    if not active_bills:
        st.info("No sales data yet.")
    else:
        hdate = st.date_input("Select Date", value=date.today(), key="hourly_date")
        hdf = pd.DataFrame(active_bills)
        hdf["datetime"] = pd.to_datetime(hdf["created_at"])
        hdf["date"] = hdf["datetime"].dt.date
        hdf["hour"] = hdf["datetime"].dt.hour
        day_data = hdf[hdf["date"] == hdate]

        if day_data.empty:
            st.warning(f"No sales on {hdate}")
        else:
            st.metric("Day Total", f"₹{day_data['total_amount'].sum():,.2f}")
            st.metric("Bills", len(day_data))

            hourly = day_data.groupby("hour").agg(
                sales=("total_amount", "sum"),
                bills=("id", "count"),
            ).reset_index()
            hourly.columns = ["Hour", "Sales (₹)", "Bills"]
            st.bar_chart(hourly.set_index("Hour")["Sales (₹)"], color="#f45c43")
            st.dataframe(hourly, use_container_width=True)

            # Itemwise for the day
            st.subheader("Items Sold Today")
            day_items = []
            for _, row in day_data.iterrows():
                for item in row.get("items", []) if isinstance(row.get("items"), list) else []:
                    day_items.append(item)
            if day_items:
                didf = pd.DataFrame(day_items)
                ds = didf.groupby("product").agg(total_qty=("qty", "sum"), total_revenue=("total", "sum")).reset_index().sort_values("total_revenue", ascending=False)
                ds.index = range(1, len(ds) + 1)
                st.dataframe(ds, use_container_width=True)

# ==================== PROFIT REPORTS ====================
with tab_profit:
    st.subheader("💰 Profit & Loss")

    pf1, pf2 = st.columns(2)
    with pf1:
        pstart = st.date_input("From", value=date.today() - timedelta(days=30), key="profit_from")
    with pf2:
        pend = st.date_input("To", value=date.today(), key="profit_to")

    # Filter bills in range
    range_bills = []
    for b in active_bills:
        bdate = datetime.strptime(b["created_at"], "%Y-%m-%d %H:%M:%S").date()
        if pstart <= bdate <= pend:
            range_bills.append(b)

    range_expenses = []
    for e in expenses:
        edate = datetime.strptime(e["created_at"], "%Y-%m-%d %H:%M:%S").date()
        if pstart <= edate <= pend:
            range_expenses.append(e)

    total_revenue = sum(b["total_amount"] for b in range_bills)
    total_expense = sum(e["amount"] for e in range_expenses)

    # Calculate cost of goods sold
    cogs = 0
    for b in range_bills:
        for item in b.get("items", []):
            cogs += item.get("purchase_price", 0) * item.get("qty", 0)

    gross_profit = total_revenue - cogs
    net_profit = gross_profit - total_expense

    pc1, pc2, pc3, pc4 = st.columns(4)
    with pc1:
        st.markdown(f'<div class="profit-card"><h2>₹{total_revenue:,.2f}</h2><p>Revenue</p></div>', unsafe_allow_html=True)
    with pc2:
        st.markdown(f'<div class="loss-card"><h2>₹{cogs:,.2f}</h2><p>Cost of Goods</p></div>', unsafe_allow_html=True)
    with pc3:
        cls = "profit-card" if gross_profit >= 0 else "loss-card"
        st.markdown(f'<div class="{cls}"><h2>₹{abs(gross_profit):,.2f}</h2><p>Gross Profit</p></div>', unsafe_allow_html=True)
    with pc4:
        cls = "profit-card" if net_profit >= 0 else "loss-card"
        lbl = "Net Profit" if net_profit >= 0 else "Net Loss"
        st.markdown(f'<div class="{cls}"><h2>₹{abs(net_profit):,.2f}</h2><p>{lbl}</p></div>', unsafe_allow_html=True)

    # Item-wise profit
    if range_bills:
        st.subheader("Item-wise Profit")
        profit_items = []
        for b in range_bills:
            for item in b.get("items", []):
                cost = item.get("purchase_price", 0) * item.get("qty", 0)
                revenue = item.get("total", 0)
                profit_items.append({
                    "product": item.get("product", ""),
                    "qty": item.get("qty", 0),
                    "revenue": revenue,
                    "cost": cost,
                    "profit": revenue - cost,
                })
        if profit_items:
            pidf = pd.DataFrame(profit_items)
            item_profit = pidf.groupby("product").agg(
                total_qty=("qty", "sum"), revenue=("revenue", "sum"),
                cost=("cost", "sum"), profit=("profit", "sum"),
            ).reset_index().sort_values("profit", ascending=False)
            item_profit.index = range(1, len(item_profit) + 1)
            st.dataframe(item_profit, use_container_width=True)

    # Day-wise profit
    if range_bills:
        st.subheader("Day-wise Profit")
        day_profit = []
        for b in range_bills:
            bdate = b["created_at"][:10]
            bill_cogs = sum(it.get("purchase_price", 0) * it.get("qty", 0) for it in b.get("items", []))
            day_profit.append({"date": bdate, "revenue": b["total_amount"], "cost": bill_cogs, "profit": b["total_amount"] - bill_cogs})
        dpdf = pd.DataFrame(day_profit)
        day_summary = dpdf.groupby("date").agg(revenue=("revenue", "sum"), cost=("cost", "sum"), profit=("profit", "sum")).reset_index()
        st.dataframe(day_summary, use_container_width=True)
        st.area_chart(day_summary.set_index("date")["profit"], color="#11998e")

    # Bill-wise profit
    if range_bills:
        st.subheader("Bill-wise Profit")
        bill_profits = []
        for b in range_bills:
            bill_cogs = sum(it.get("purchase_price", 0) * it.get("qty", 0) for it in b.get("items", []))
            bill_profits.append({
                "bill_number": b["bill_number"], "customer": b["customer_name"],
                "revenue": b["total_amount"], "cost": bill_cogs,
                "profit": b["total_amount"] - bill_cogs, "date": b["created_at"],
            })
        bpdf = pd.DataFrame(bill_profits).sort_values("date", ascending=False)
        bpdf.index = range(1, len(bpdf) + 1)
        st.dataframe(bpdf, use_container_width=True)

    # Expense breakdown
    if range_expenses:
        st.subheader("Expenses by Category")
        edf = pd.DataFrame(range_expenses)
        if "category" in edf.columns:
            cat_exp = edf.groupby("category")["amount"].sum().reset_index()
            cat_exp.columns = ["Category", "Amount"]
            st.bar_chart(cat_exp.set_index("Category"), color="#f45c43")

    # Monthly P&L
    if range_bills:
        st.subheader("Monthly Summary")
        bdf = pd.DataFrame(range_bills)
        bdf["month"] = pd.to_datetime(bdf["created_at"]).dt.to_period("M").astype(str)
        monthly_rev = bdf.groupby("month")["total_amount"].sum().reset_index()
        monthly_rev.columns = ["Month", "Revenue"]
        if range_expenses:
            edf2 = pd.DataFrame(range_expenses)
            edf2["month"] = pd.to_datetime(edf2["created_at"]).dt.to_period("M").astype(str)
            monthly_exp = edf2.groupby("month")["amount"].sum().reset_index()
            monthly_exp.columns = ["Month", "Expenses"]
            monthly = pd.merge(monthly_rev, monthly_exp, on="Month", how="outer").fillna(0)
        else:
            monthly = monthly_rev.copy()
            monthly["Expenses"] = 0
        monthly["Profit"] = monthly["Revenue"] - monthly["Expenses"]
        st.dataframe(monthly, use_container_width=True)

# ==================== GST REPORT ====================
with tab_gst:
    st.subheader("🧾 GST Reports")
    gf1, gf2 = st.columns(2)
    with gf1:
        gstart = st.date_input("From", value=date.today().replace(day=1), key="gst_from")
    with gf2:
        gend = st.date_input("To", value=date.today(), key="gst_to")

    gst_bills = []
    for b in active_bills:
        bdate = datetime.strptime(b["created_at"], "%Y-%m-%d %H:%M:%S").date()
        if gstart <= bdate <= gend and (b.get("gst", 0) > 0 or b.get("cgst", 0) > 0 or b.get("igst", 0) > 0):
            gst_bills.append(b)

    if not gst_bills:
        st.info("No GST-applicable bills in selected range.")
    else:
        gdf = pd.DataFrame(gst_bills)
        total_gst = gdf["gst"].sum() if "gst" in gdf.columns else 0
        total_cgst = gdf["cgst"].sum() if "cgst" in gdf.columns else 0
        total_sgst = gdf["sgst"].sum() if "sgst" in gdf.columns else 0
        total_igst = gdf["igst"].sum() if "igst" in gdf.columns else 0
        total_taxable = gdf["taxable_amount"].sum() if "taxable_amount" in gdf.columns else (gdf["total_amount"].sum() - total_gst)

        gst_sub1, gst_sub2, gst_sub3 = st.tabs(["📋 GSTR-3B Summary", "📝 GSTR-1 Details", "📦 HSN Summary"])

        # ---------- GSTR-3B Summary ----------
        with gst_sub1:
            st.markdown("### GSTR-3B Summary")
            st.caption(f"Period: {gstart.strftime('%d-%m-%Y')} to {gend.strftime('%d-%m-%Y')}")
            st.markdown(f"**GSTIN:** {store.get('gst_number', 'Not configured')}")

            mc1, mc2, mc3, mc4 = st.columns(4)
            mc1.metric("Taxable Amount", f"₹{total_taxable:,.2f}")
            mc2.metric("CGST", f"₹{total_cgst:,.2f}")
            mc3.metric("SGST", f"₹{total_sgst:,.2f}")
            mc4.metric("IGST", f"₹{total_igst:,.2f}")

            st.markdown("---")
            st.markdown("#### 3.1 - Tax on Outward Supplies")
            gstr3b_data = {
                "Description": ["(a) Outward taxable supplies (other than zero rated, nil rated and exempted)",
                                "(b) Outward taxable supplies (zero rated)", "(c) Other outward supplies (Nil rated, exempted)",
                                "(d) Inward supplies (liable to reverse charge)", "(e) Non-GST outward supplies"],
                "Total Taxable (₹)": [f"{total_taxable:,.2f}", "0.00", "0.00", "0.00", "0.00"],
                "IGST (₹)": [f"{total_igst:,.2f}", "0.00", "0.00", "0.00", "0.00"],
                "CGST (₹)": [f"{total_cgst:,.2f}", "0.00", "0.00", "0.00", "0.00"],
                "SGST (₹)": [f"{total_sgst:,.2f}", "0.00", "0.00", "0.00", "0.00"],
            }
            st.dataframe(pd.DataFrame(gstr3b_data), use_container_width=True, hide_index=True)

            # Total tax payable
            total_tax = total_cgst + total_sgst + total_igst
            st.markdown(f"### Total Tax Payable: ₹{total_tax:,.2f}")

            csv_3b = pd.DataFrame(gstr3b_data).to_csv(index=False)
            st.download_button("📥 Download GSTR-3B CSV", data=csv_3b, file_name=f"GSTR3B_{gstart}_{gend}.csv", mime="text/csv")

        # ---------- GSTR-1 Details ----------
        with gst_sub2:
            st.markdown("### GSTR-1 - Outward Supply Details")
            st.caption(f"Period: {gstart.strftime('%d-%m-%Y')} to {gend.strftime('%d-%m-%Y')}")

            # B2B invoices (customer has GSTIN)
            b2b_bills = [b for b in gst_bills if b.get("customer_gstin")]
            # B2CS invoices (no GSTIN - consumers)
            b2cs_bills = [b for b in gst_bills if not b.get("customer_gstin")]

            st.markdown("#### B2B Invoices (Business to Business)")
            if b2b_bills:
                b2b_rows = []
                for b in b2b_bills:
                    b2b_rows.append({
                        "GSTIN": b.get("customer_gstin", ""),
                        "Invoice No": b["bill_number"],
                        "Date": b["created_at"][:10],
                        "Taxable (₹)": round(b.get("taxable_amount", b.get("subtotal", 0) - b.get("discount", 0)), 2),
                        "CGST (₹)": round(b.get("cgst", 0), 2),
                        "SGST (₹)": round(b.get("sgst", 0), 2),
                        "IGST (₹)": round(b.get("igst", 0), 2),
                        "Total (₹)": round(b["total_amount"], 2),
                        "Place of Supply": f"{b.get('place_of_supply', '')} - {INDIAN_STATES.get(b.get('place_of_supply', ''), '')}",
                    })
                b2b_df = pd.DataFrame(b2b_rows)
                b2b_df.index = range(1, len(b2b_df) + 1)
                st.dataframe(b2b_df, use_container_width=True)
                st.download_button("📥 Download B2B CSV", data=b2b_df.to_csv(index=False), file_name=f"GSTR1_B2B_{gstart}_{gend}.csv", mime="text/csv", key="dl_b2b")
            else:
                st.info("No B2B invoices in this period.")

            st.markdown("---")
            st.markdown("#### B2CS Invoices (Business to Consumer - Small)")
            if b2cs_bills:
                # Group by GST rate
                b2cs_grouped = {}
                for b in b2cs_bills:
                    pos = b.get("place_of_supply", store.get("state_code", ""))
                    for item in b.get("items", []):
                        rate = item.get("gst_rate", 0)
                        key = (pos, rate)
                        if key not in b2cs_grouped:
                            b2cs_grouped[key] = {"taxable": 0, "cgst": 0, "sgst": 0, "igst": 0}
                        line_taxable = item.get("qty", 1) * item.get("price", 0)
                        gst_amt = line_taxable * (rate / 100) if rate else 0
                        b2cs_grouped[key]["taxable"] += line_taxable
                        if pos != store.get("state_code", ""):
                            b2cs_grouped[key]["igst"] += gst_amt
                        else:
                            b2cs_grouped[key]["cgst"] += gst_amt / 2
                            b2cs_grouped[key]["sgst"] += gst_amt / 2
                b2cs_rows = []
                for (pos, rate), vals in sorted(b2cs_grouped.items()):
                    b2cs_rows.append({
                        "Place of Supply": f"{pos} - {INDIAN_STATES.get(pos, '')}",
                        "GST Rate (%)": rate,
                        "Taxable (₹)": round(vals["taxable"], 2),
                        "CGST (₹)": round(vals["cgst"], 2),
                        "SGST (₹)": round(vals["sgst"], 2),
                        "IGST (₹)": round(vals["igst"], 2),
                    })
                b2cs_df = pd.DataFrame(b2cs_rows)
                b2cs_df.index = range(1, len(b2cs_df) + 1)
                st.dataframe(b2cs_df, use_container_width=True)
                st.download_button("📥 Download B2CS CSV", data=b2cs_df.to_csv(index=False), file_name=f"GSTR1_B2CS_{gstart}_{gend}.csv", mime="text/csv", key="dl_b2cs")
            else:
                st.info("No B2CS invoices in this period.")

            st.markdown("---")
            st.markdown("#### All GST Bills")
            gcols = ["bill_number", "customer_name", "customer_gstin", "taxable_amount", "cgst", "sgst", "igst", "total_amount", "place_of_supply", "created_at"]
            gavail = [c for c in gcols if c in gdf.columns]
            gst_report = gdf[gavail].sort_values("created_at", ascending=False)
            gst_report.index = range(1, len(gst_report) + 1)
            st.dataframe(gst_report, use_container_width=True)
            st.download_button("📥 Download All GST Bills CSV", data=gst_report.to_csv(index=False), file_name=f"GST_All_{gstart}_{gend}.csv", mime="text/csv", key="dl_gst_all")

        # ---------- HSN Summary ----------
        with gst_sub3:
            st.markdown("### HSN-wise Summary")
            st.caption(f"Period: {gstart.strftime('%d-%m-%Y')} to {gend.strftime('%d-%m-%Y')}")

            hsn_data = {}
            for b in gst_bills:
                pos = b.get("place_of_supply", store.get("state_code", ""))
                is_inter = pos != store.get("state_code", "")
                for item in b.get("items", []):
                    hsn = item.get("hsn_code", "") or "N/A"
                    rate = item.get("gst_rate", 0)
                    key = (hsn, rate)
                    if key not in hsn_data:
                        hsn_data[key] = {"qty": 0, "taxable": 0, "cgst": 0, "sgst": 0, "igst": 0, "total_tax": 0}
                    qty = item.get("qty", 1)
                    line_val = qty * item.get("price", 0)
                    gst_amt = line_val * (rate / 100) if rate else 0
                    hsn_data[key]["qty"] += qty
                    hsn_data[key]["taxable"] += line_val
                    hsn_data[key]["total_tax"] += gst_amt
                    if is_inter:
                        hsn_data[key]["igst"] += gst_amt
                    else:
                        hsn_data[key]["cgst"] += gst_amt / 2
                        hsn_data[key]["sgst"] += gst_amt / 2

            if hsn_data:
                hsn_rows = []
                for (hsn, rate), vals in sorted(hsn_data.items()):
                    hsn_rows.append({
                        "HSN Code": hsn,
                        "GST Rate (%)": rate,
                        "Quantity": round(vals["qty"], 2),
                        "Taxable Value (₹)": round(vals["taxable"], 2),
                        "CGST (₹)": round(vals["cgst"], 2),
                        "SGST (₹)": round(vals["sgst"], 2),
                        "IGST (₹)": round(vals["igst"], 2),
                        "Total Tax (₹)": round(vals["total_tax"], 2),
                    })
                hsn_df = pd.DataFrame(hsn_rows)
                hsn_df.index = range(1, len(hsn_df) + 1)
                st.dataframe(hsn_df, use_container_width=True)

                # Totals
                st.markdown(f"**Total Taxable:** ₹{sum(r['Taxable Value (₹)'] for r in hsn_rows):,.2f} | "
                           f"**Total CGST:** ₹{sum(r['CGST (₹)'] for r in hsn_rows):,.2f} | "
                           f"**Total SGST:** ₹{sum(r['SGST (₹)'] for r in hsn_rows):,.2f} | "
                           f"**Total IGST:** ₹{sum(r['IGST (₹)'] for r in hsn_rows):,.2f}")

                st.download_button("📥 Download HSN Summary CSV", data=hsn_df.to_csv(index=False), file_name=f"HSN_Summary_{gstart}_{gend}.csv", mime="text/csv", key="dl_hsn")
            else:
                st.info("No HSN data available.")

# ==================== DAY BOOK ====================
with tab_daybook:
    st.subheader("📒 Day Book")
    db_date = st.date_input("Select Date", value=date.today(), key="daybook_date")

    # Sales for the day
    day_bills = [b for b in active_bills if datetime.strptime(b["created_at"], "%Y-%m-%d %H:%M:%S").date() == db_date]
    day_expenses_list = [e for e in expenses if datetime.strptime(e["created_at"], "%Y-%m-%d %H:%M:%S").date() == db_date]
    day_returns = [r for r in get_returns() if datetime.strptime(r["created_at"], "%Y-%m-%d %H:%M:%S").date() == db_date]

    day_sales = sum(b["total_amount"] for b in day_bills)
    day_exp = sum(e["amount"] for e in day_expenses_list)
    day_ret = sum(r["return_amount"] for r in day_returns)

    dc1, dc2, dc3, dc4 = st.columns(4)
    dc1.metric("Sales", f"₹{day_sales:,.2f}")
    dc2.metric("Expenses", f"₹{day_exp:,.2f}")
    dc3.metric("Returns", f"₹{day_ret:,.2f}")
    dc4.metric("Net", f"₹{day_sales - day_exp - day_ret:,.2f}")

    if day_bills:
        st.markdown("### Sales")
        sdf = pd.DataFrame(day_bills)[["bill_number", "customer_name", "total_amount", "payment_method", "created_at"]]
        sdf.index = range(1, len(sdf) + 1)
        st.dataframe(sdf, use_container_width=True)

    if day_expenses_list:
        st.markdown("### Expenses")
        exdf = pd.DataFrame(day_expenses_list)[["title", "amount", "category", "created_at"]]
        exdf.index = range(1, len(exdf) + 1)
        st.dataframe(exdf, use_container_width=True)

    if day_returns:
        st.markdown("### Returns")
        rdf = pd.DataFrame(day_returns)
        rcols = [c for c in ["return_number", "bill_number", "return_amount", "reason", "created_at"] if c in rdf.columns]
        rdf2 = rdf[rcols]
        rdf2.index = range(1, len(rdf2) + 1)
        st.dataframe(rdf2, use_container_width=True)

# ==================== CASH / BANK BOOK ====================
with tab_cashbook:
    st.subheader("💵 Cash & Bank Book")
    entries = get_cash_book()
    if not entries:
        st.info("No cash book entries yet.")
    else:
        cb_filter = st.selectbox("Filter", ["All", "Sales (Cash/UPI)", "Sales (Card/Bank)", "Expenses", "Returns", "Credit Collections", "Supplier Payments"], key="cb_filter")
        edf = pd.DataFrame(entries)
        edf["datetime"] = pd.to_datetime(edf["created_at"])
        edf["date"] = edf["datetime"].dt.date

        if cb_filter == "Sales (Cash/UPI)":
            edf = edf[edf["type"] == "sale"]
        elif cb_filter == "Sales (Card/Bank)":
            edf = edf[edf["type"] == "sale_bank"]
        elif cb_filter == "Expenses":
            edf = edf[edf["type"] == "expense"]
        elif cb_filter == "Returns":
            edf = edf[edf["type"] == "sale_return"]
        elif cb_filter == "Credit Collections":
            edf = edf[edf["type"] == "credit_collection"]
        elif cb_filter == "Supplier Payments":
            edf = edf[edf["type"] == "supplier_payment"]

        if not edf.empty:
            cash_in = edf[edf["amount"] > 0]["amount"].sum()
            cash_out = abs(edf[edf["amount"] < 0]["amount"].sum())
            cc1, cc2, cc3 = st.columns(3)
            cc1.metric("Cash In", f"₹{cash_in:,.2f}")
            cc2.metric("Cash Out", f"₹{cash_out:,.2f}")
            cc3.metric("Balance", f"₹{cash_in - cash_out:,.2f}")

            display_cols = ["type", "amount", "description", "created_at"]
            avail = [c for c in display_cols if c in edf.columns]
            show = edf[avail].sort_values("created_at", ascending=False)
            show.index = range(1, len(show) + 1)

            def color_amount(row):
                if row.get("amount", 0) > 0:
                    return ["background-color: #ccffcc"] * len(row)
                return ["background-color: #ffcccc"] * len(row)

            styled = show.style.apply(color_amount, axis=1)
            st.dataframe(styled, use_container_width=True, height=500)
            st.download_button("📥 Download Cash Book CSV", data=show.to_csv(index=False), file_name="cash_book.csv", mime="text/csv")
        else:
            st.info("No entries match the filter.")

# ==================== CONTROL REPORTS ====================
with tab_control:
    st.subheader("🔒 Control Reports")

    ctrl_tab1, ctrl_tab2 = st.tabs(["❌ Cancelled Bills", "↩️ Returns Report"])

    with ctrl_tab1:
        cancelled = get_cancelled_bills()
        if not cancelled:
            st.info("No cancelled bills.")
        else:
            st.metric("Total Cancelled", len(cancelled))
            st.metric("Cancelled Amount", f"₹{sum(b['total_amount'] for b in cancelled):,.2f}")
            cdf = pd.DataFrame(cancelled)
            ccols = ["bill_number", "customer_name", "total_amount", "cancel_reason", "cancelled_at"]
            cavail = [c for c in ccols if c in cdf.columns]
            cdf2 = cdf[cavail].sort_values("cancelled_at" if "cancelled_at" in cavail else "bill_number", ascending=False)
            cdf2.index = range(1, len(cdf2) + 1)
            st.dataframe(cdf2, use_container_width=True)

    with ctrl_tab2:
        returns = get_returns()
        if not returns:
            st.info("No returns recorded.")
        else:
            st.metric("Total Returns", len(returns))
            st.metric("Returned Amount", f"₹{sum(r['return_amount'] for r in returns):,.2f}")
            rdf = pd.DataFrame(returns)
            rcols = ["return_number", "bill_number", "return_amount", "reason", "created_at"]
            ravail = [c for c in rcols if c in rdf.columns]
            rdf2 = rdf[ravail].sort_values("created_at", ascending=False)
            rdf2.index = range(1, len(rdf2) + 1)
            st.dataframe(rdf2, use_container_width=True)