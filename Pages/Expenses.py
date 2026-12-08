import streamlit as st
import pandas as pd
from datetime import date
from db import get_expenses, add_expense, delete_expense, EXPENSE_CATEGORIES

st.set_page_config(page_title="Expenses", layout="wide")

st.markdown("""
<style>
    .exp-header { background: linear-gradient(135deg, #2193b0 0%, #6dd5ed 100%); color: white; padding: 1.5rem; border-radius: 12px; margin-bottom: 1rem; }
    .exp-header h1 { color: white; margin: 0; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="exp-header"><h1>💸 Expense Tracker</h1></div>', unsafe_allow_html=True)

expenses = get_expenses()

s1, s2, s3 = st.columns(3)
with s1:
    total_exp = sum(e["amount"] for e in expenses)
    st.metric("Total Expenses", f"₹{total_exp:,.2f}")
with s2:
    from datetime import date
    today_str = date.today().strftime("%Y-%m-%d")
    today_exp = sum(e["amount"] for e in expenses if e["created_at"].startswith(today_str))
    st.metric("Today's Expenses", f"₹{today_exp:,.2f}")
with s3:
    this_month = date.today().strftime("%Y-%m")
    month_exp = sum(e["amount"] for e in expenses if e["created_at"].startswith(this_month))
    st.metric("This Month", f"₹{month_exp:,.2f}")

st.markdown("---")

tab_add, tab_view = st.tabs(["➕ Add Expense", "📋 View Expenses"])

with tab_add:
    col1, col2 = st.columns(2)
    with col1:
        title = st.text_input("Expense Title")
        amount = st.number_input("Amount (₹)", min_value=0.01, format="%.2f")
    with col2:
        category = st.selectbox("Category", EXPENSE_CATEGORIES)
        note = st.text_area("Notes (optional)", height=100)

    if st.button("💾 Save Expense", type="primary", use_container_width=True):
        if not title:
            st.error("Please enter an expense title.")
        else:
            add_expense(title, amount, category, note)
            st.success(f"Expense '{title}' - ₹{amount:.2f} saved!")
            st.rerun()

with tab_view:
    if not expenses:
        st.info("No expenses recorded yet.")
    else:
        ef1, ef2, ef3 = st.columns(3)
        with ef1:
            filter_cat = st.selectbox("Filter by Category", ["All"] + EXPENSE_CATEGORIES, key="exp_cat_filter")
        with ef2:
            from datetime import timedelta
            exp_period = st.selectbox("Period", ["All Time", "Today", "This Week", "This Month"], key="exp_period")
        with ef3:
            exp_search = st.text_input("🔍 Search expense", key="exp_search")

        df = pd.DataFrame(expenses)
        if filter_cat != "All" and "category" in df.columns:
            df = df[df["category"] == filter_cat]

        if exp_period != "All Time" and "created_at" in df.columns:
            df["_date"] = pd.to_datetime(df["created_at"]).dt.date
            if exp_period == "Today":
                df = df[df["_date"] == date.today()]
            elif exp_period == "This Week":
                df = df[df["_date"] >= date.today() - timedelta(days=7)]
            elif exp_period == "This Month":
                df = df[df["_date"] >= date.today().replace(day=1)]
            df = df.drop(columns=["_date"])

        if exp_search and "title" in df.columns:
            df = df[df["title"].str.contains(exp_search, case=False, na=False)]

        if not df.empty:
            # High expense warning
            avg_expense = df["amount"].mean() if "amount" in df.columns else 0
            high_expenses = df[df["amount"] > avg_expense * 2] if "amount" in df.columns and avg_expense > 0 else pd.DataFrame()
            if not high_expenses.empty:
                st.markdown(f'<div style="background:#fff3cd;border:2px solid #ffc107;border-radius:8px;padding:8px 12px;margin-bottom:8px;"><strong>💰 {len(high_expenses)} high-value expense(s) (>₹{avg_expense*2:,.0f})</strong></div>', unsafe_allow_html=True)

            display_cols = ["id", "title", "amount", "category", "note", "created_at"]
            available = [c for c in display_cols if c in df.columns]
            display_df = df[available].sort_values("created_at", ascending=False)
            display_df.index = range(1, len(display_df) + 1)

            def color_expense(row):
                if row.get("amount", 0) > avg_expense * 2 and avg_expense > 0:
                    return ["background-color: #fff3cd"] * len(row)
                return [""] * len(row)

            styled = display_df.style.apply(color_expense, axis=1)
            st.dataframe(styled, use_container_width=True, height=400)

            st.subheader("Expenses by Category")
            if "category" in df.columns:
                cat_data = df.groupby("category")["amount"].sum().reset_index()
                cat_data.columns = ["Category", "Amount"]
                st.bar_chart(cat_data.set_index("Category"), color="#2193b0")

            st.markdown("---")
            st.subheader("Delete Expense")
            exp_items = [f"{e['title']} - ₹{e['amount']} (ID: {e['id']})" for e in expenses]
            selected_exp = st.selectbox("Select expense to delete", exp_items, key="del_exp")
            if st.button("🗑️ Delete Expense"):
                del_id = int(selected_exp.split("ID: ")[1].rstrip(")"))
                delete_expense(del_id)
                st.success("Expense deleted!")
                st.rerun()

            st.download_button(
                "📥 Download Expenses CSV",
                data=display_df.to_csv(index=False),
                file_name="expenses_report.csv",
                mime="text/csv",
            )
        else:
            st.warning("No expenses match your filter.")
