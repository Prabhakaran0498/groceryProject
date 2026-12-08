"""
QuickBill India — Full Flask Application
Replaces Streamlit with Flask + HTML/JS for full UI control
"""
import os
import re
import json
import shutil
from datetime import datetime, timedelta
from functools import wraps
from flask import (Flask, render_template, jsonify, request,
                   redirect, url_for, session, flash, make_response)

from db import (
    # Products
    get_products, add_product, update_product, delete_product,
    get_product_by_code, search_products, update_stock, adjust_stock,
    get_low_stock_products, get_stock_logs,
    # Customers
    get_customers, add_customer, update_customer, delete_customer, add_loyalty_points,
    # Bills
    get_bills, add_bill, cancel_bill, get_active_bills,
    hold_bill, get_held_bills, resume_held_bill, delete_held_bill,
    add_return, get_returns, search_bills,
    # Expenses
    get_expenses, add_expense, delete_expense,
    # Credits
    get_credits, add_credit, add_credit_payment, get_pending_credits,
    delete_credit, add_items_to_credit,
    # Suppliers
    get_suppliers, add_supplier, update_supplier, delete_supplier,
    add_supplier_payment, get_purchases, add_purchase,
    # Settings
    get_store, save_store,
    get_users, add_user, update_user, delete_user, authenticate_user,
    get_cash_counters, open_cash_counter, close_cash_counter, get_open_counter,
    create_backup, restore_backup, list_backups,
    # Wastage
    add_wastage, get_wastage,
    # Quotations
    get_quotations, add_quotation, update_quotation, update_quotation_status,
    delete_quotation, convert_quotation_to_invoice,
    # Invoices
    get_invoices, add_invoice, update_invoice, update_invoice_status,
    delete_invoice, get_overdue_invoices, get_invoice_aging,
    # Credit & Debit Notes
    get_credit_notes, add_credit_note, update_credit_note_status,
    get_debit_notes, add_debit_note,
    # Payments
    get_payments, add_payment, get_customer_payments, get_invoice_payments,
    # Audit
    get_audit_logs, add_audit_log,
    # Accounting
    get_chart_of_accounts, add_account, update_account, delete_account, get_account_by_code,
    get_journal_entries, add_journal_entry, void_journal_entry,
    get_account_ledger, get_trial_balance,
    create_sale_journal_entry, create_expense_journal_entry,
    create_payment_received_journal_entry, create_purchase_journal_entry,
    # Bank
    get_bank_accounts, add_bank_account, update_bank_account,
    get_bank_transactions, add_bank_transaction, reconcile_transaction,
    get_reconciliation_summary,
    # Recurring
    get_recurring_invoices, add_recurring_invoice, update_recurring_invoice,
    delete_recurring_invoice, process_recurring_invoices,
    # Constants
    UNITS, CATEGORIES, EXPENSE_CATEGORIES, INDIAN_STATES, GST_RATES,
)
from tamil_dict import translate_product_name, get_tamil_suggestions, TAMIL_GROCERY
from billing import number_to_words_inr
from email_utils import get_email_config, send_invoice_email, send_bill_email
from pdf_utils import generate_invoice_pdf, generate_quotation_pdf, generate_receipt_pdf, generate_statement_pdf
from payment_gateway import get_payment_config, save_payment_config, create_payment_order, verify_payment_signature, create_payment_link
from db import (get_gst_settings, save_gst_settings, get_hsn_codes, add_hsn_code,
    update_hsn_code, delete_hsn_code, calculate_gst, calculate_invoice_gst,
    validate_gstin, get_gst_report)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(24))

# ════════════════════════════════════════════
#  Auth helpers
# ════════════════════════════════════════════

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        if session["user"].get("role") not in ("admin",):
            return jsonify({"error": "Admin access required"}), 403
        return f(*args, **kwargs)
    return decorated


def manager_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        if session["user"].get("role") not in ("admin", "manager"):
            return jsonify({"error": "Manager access required"}), 403
        return f(*args, **kwargs)
    return decorated


@app.context_processor
def inject_globals():
    return dict(
        current_user=session.get("user"),
        store=get_store(),
    )


# ════════════════════════════════════════════
#  Page Routes
# ════════════════════════════════════════════

@app.route("/")
def index():
    if "user" not in session:
        return redirect(url_for("login"))
    return redirect(url_for("dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        user = authenticate_user(username, password)
        if user:
            session["user"] = {"username": user["username"], "name": user["name"], "role": user["role"]}
            return redirect(url_for("dashboard"), code=303)
        error = "Invalid username or password"
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    bills = get_bills()
    products = get_products()
    customers = get_customers()
    expenses = get_expenses()
    today = datetime.now().strftime("%Y-%m-%d")

    today_bills = [b for b in bills if b.get("created_at", "")[:10] == today and b.get("status", "active") == "active"]
    today_sales = sum(b.get("total_amount", 0) for b in today_bills)
    today_expenses_list = [e for e in expenses if e.get("created_at", "")[:10] == today]
    today_exp = sum(e.get("amount", 0) for e in today_expenses_list)

    # Profit: revenue - COGS - expenses
    today_cogs = 0
    for b in today_bills:
        for item in b.get("items", []):
            today_cogs += item.get("purchase_price", 0) * item.get("qty", 0)
    today_profit = today_sales - today_cogs - today_exp

    pending_credits = get_pending_credits()
    pending_credit_total = sum(c.get("balance", 0) for c in pending_credits)
    low_stock = get_low_stock_products()
    held = get_held_bills()

    recent = sorted(bills, key=lambda b: b.get("created_at", ""), reverse=True)[:10]

    # Invoice & payment data
    invoices = get_invoices()
    aging = get_invoice_aging()
    total_invoiced = sum(inv.get("grand_total", 0) for inv in invoices if inv.get("status") != "cancelled")
    total_received = sum(inv.get("amount_paid", 0) for inv in invoices)
    total_outstanding = sum(inv.get("balance_due", 0) for inv in invoices
                           if inv.get("payment_status") in ("unpaid", "partial") and inv.get("status") != "cancelled")
    overdue_invoices = get_overdue_invoices()
    total_overdue = sum(inv.get("balance_due", 0) for inv in overdue_invoices)
    quotations = get_quotations()
    open_quotes = [q for q in quotations if q.get("status") in ("draft", "sent")]

    # Cash position
    cash_book = __import__('db').get_cash_book()
    cash_position = sum(e.get("amount", 0) for e in cash_book)

    return render_template("dashboard.html",
        today_sales=today_sales,
        today_bills=len(today_bills),
        today_profit=today_profit,
        product_count=len(products),
        pending_credit=pending_credit_total,
        today_expenses=today_exp,
        low_stock_count=len(low_stock),
        held_count=len(held),
        recent_bills=recent,
        total_invoiced=total_invoiced,
        total_received=total_received,
        total_outstanding=total_outstanding,
        total_overdue=total_overdue,
        overdue_count=len(overdue_invoices),
        open_quotes=len(open_quotes),
        aging=aging,
        cash_position=cash_position,
        today_date=datetime.now().strftime("%d %b %Y"),
    )


@app.route("/billing")
@login_required
def billing():
    return render_template("billing.html",
        customers=get_customers(),
        store=get_store(),
    )


@app.route("/inventory")
@login_required
def inventory():
    return render_template("inventory.html",
        products=get_products(),
        categories=CATEGORIES,
        units=UNITS,
        suppliers=get_suppliers(),
        gst_rates=GST_RATES,
    )


@app.route("/customers")
@login_required
def customers_page():
    return render_template("customers.html",
        customers=get_customers(),
        states=INDIAN_STATES,
        bills=get_bills(),
        store=get_store(),
    )


@app.route("/expenses")
@login_required
def expenses_page():
    return render_template("expenses.html",
        expenses=get_expenses(),
        expense_categories=EXPENSE_CATEGORIES,
        store=get_store(),
    )


@app.route("/credits")
@login_required
def credits_page():
    return render_template("credits.html",
        credits=get_credits(),
        products=get_products(),
        store=get_store(),
    )


@app.route("/suppliers")
@login_required
def suppliers_page():
    return render_template("suppliers.html",
        suppliers=get_suppliers(),
        purchases=get_purchases(),
        products=get_products(),
        store=get_store(),
    )


@app.route("/reports")
@login_required
def reports_page():
    return render_template("reports.html",
        bills=get_bills(),
        expenses=get_expenses(),
        returns=get_returns(),
        products=get_products(),
    )


@app.route("/settings")
@admin_required
def settings_page():
    safe_users = [{k: v for k, v in u.items() if k != "password"} for u in get_users()]
    return render_template("settings.html",
        store=get_store(),
        users=safe_users,
        counters=get_cash_counters(),
        backups=list_backups(),
        states=INDIAN_STATES,
    )


@app.route("/quotations")
@login_required
def quotations_page():
    return render_template("quotations.html",
        customers=get_customers(),
        quotations=get_quotations(),
        products=get_products(),
        store=get_store(),
    )


@app.route("/invoices")
@login_required
def invoices_page():
    return render_template("invoices.html",
        customers=get_customers(),
        invoices=get_invoices(),
        payments=get_payments(),
        credit_notes=get_credit_notes(),
        debit_notes=get_debit_notes(),
        products=get_products(),
    )


@app.route("/accounting")
@login_required
def accounting_page():
    return render_template("accounting.html",
        customers=get_customers(),
    )


# ════════════════════════════════════════════
#  API — Products
# ════════════════════════════════════════════

@app.route("/api/products")
@login_required
def api_products():
    return jsonify(get_products())


@app.route("/api/products/add", methods=["POST"])
@login_required
def api_products_add():
    d = request.json
    try:
        p = add_product(
            name=d["name"],
            purchase_price=float(d.get("purchase_price", 0)),
            selling_price=float(d.get("selling_price", 0)),
            stock=float(d.get("stock", 0)),
            unit=d.get("unit", "piece"),
            category=d.get("category", "Others"),
            barcode=d.get("barcode", ""),
            min_stock=float(d.get("min_stock", 0)),
            wholesale_price=float(d.get("wholesale_price", 0)),
            supplier_id=d.get("supplier_id"),
            product_code=d.get("product_code", ""),
            hsn_code=d.get("hsn_code", ""),
            gst_rate=float(d.get("gst_rate", 0)),
            mrp=float(d.get("mrp", 0)),
            dealer_price=float(d.get("dealer_price", 0)),
        )
        return jsonify(p), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/products/<int:pid>", methods=["PUT"])
@login_required
def api_products_update(pid):
    update_product(pid, request.json)
    return jsonify({"ok": True})


@app.route("/api/products/<int:pid>", methods=["DELETE"])
@manager_required
def api_products_delete(pid):
    delete_product(pid)
    return jsonify({"ok": True})


@app.route("/api/stock/adjust", methods=["POST"])
@login_required
def api_stock_adjust():
    d = request.json
    adjust_stock(int(d["product_id"]), float(d["new_stock"]), d.get("reason", "physical_count"))
    return jsonify({"ok": True})


@app.route("/api/stock/logs")
@login_required
def api_stock_logs():
    pid = request.args.get("product_id")
    return jsonify(get_stock_logs(int(pid) if pid else None))


# ════════════════════════════════════════════
#  API — Search (Tamil-aware)
# ════════════════════════════════════════════

@app.route("/api/search")
@login_required
def api_search():
    q = request.args.get("q", "").lower().strip()
    if not q:
        return jsonify([])

    products = get_products()
    seen_ids = set()
    results = []

    # Direct name / code search
    for p in products:
        if (q in p["name"].lower() or
            q in p.get("product_code", "").lower() or
            q in p.get("barcode", "").lower()):
            if p["id"] not in seen_ids:
                results.append(p)
                seen_ids.add(p["id"])

    # Tamil dictionary expansion
    tamil_sugs = get_tamil_suggestions(q)
    related_terms = set()
    for sug in tamil_sugs:
        tamil_val = sug["tamil"]
        for eng_key, tam_val in TAMIL_GROCERY.items():
            if tam_val == tamil_val:
                related_terms.add(eng_key)
        related_terms.add(tamil_val)

    for term in related_terms:
        for p in products:
            if term.lower() in p["name"].lower() and p["id"] not in seen_ids:
                results.append(p)
                seen_ids.add(p["id"])

    for r in results:
        r["display_name"] = translate_product_name(r["name"], "ta")

    return jsonify(results)


@app.route("/api/barcode/<code>")
@login_required
def api_barcode_lookup(code):
    p = get_product_by_code(code)
    if p:
        p["display_name"] = translate_product_name(p["name"], "ta")
        return jsonify(p)
    return jsonify({"error": "Not found"}), 404


@app.route("/api/barcode/generate/<int:pid>")
@login_required
def api_barcode_generate(pid):
    """Generate barcode SVG for a product."""
    products = get_products()
    product = next((p for p in products if p["id"] == pid), None)
    if not product:
        return "Not found", 404
    barcode_val = product.get("barcode") or product.get("product_code") or str(pid)
    try:
        import barcode
        from barcode.writer import SVGWriter
        import io
        code128 = barcode.get("code128", barcode_val, writer=SVGWriter())
        buf = io.BytesIO()
        code128.write(buf)
        return buf.getvalue(), 200, {"Content-Type": "image/svg+xml"}
    except Exception:
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="200" height="50"><text y="30">{barcode_val}</text></svg>', 200, {"Content-Type": "image/svg+xml"}


# ════════════════════════════════════════════
#  API — Bills
# ════════════════════════════════════════════

@app.route("/api/save_bill", methods=["POST"])
@login_required
def api_save_bill():
    d = request.json
    items = d.get("items", [])

    # Server-side recomputation of totals
    products = get_products()
    product_map = {p["id"]: p for p in products}
    is_wholesale = d.get("is_wholesale", False)

    for item in items:
        pid = item.get("product_id")
        if pid and pid in product_map:
            p = product_map[pid]
            price = p.get("wholesale_price", p["selling_price"]) if is_wholesale else p["selling_price"]
            item["price"] = price
            item["purchase_price"] = p.get("purchase_price", 0)
            item["total"] = round(price * item.get("qty", 1), 2)

    subtotal = sum(item.get("total", 0) for item in items)
    discount_pct = d.get("discount_pct", 0)
    discount = subtotal * (discount_pct / 100) if discount_pct else d.get("discount", 0)
    grand_total = round(subtotal - discount)

    # Get current user for created_by
    created_by = session.get("user", {}).get("username", "")

    bill = add_bill(
        customer_name=d.get("customer_name", "Walk-in Customer"),
        items=items,
        subtotal=subtotal,
        discount=discount,
        gst=d.get("gst", 0),
        grand_total=grand_total,
        payment_method=d.get("payment_method", "Cash"),
        bill_type=d.get("bill_type", "sales"),
        is_wholesale=is_wholesale,
        created_by=created_by,
    )
    cust_name = d.get("customer_name", "Walk-in Customer")
    if cust_name != "Walk-in Customer":
        custs = get_customers()
        cust = next((c for c in custs if c["name"] == cust_name), None)
        if cust:
            add_loyalty_points(cust["id"], d.get("grand_total", 0))
    # Auto-create credit record for Credit payment sales
    if d.get("payment_method") == "Credit" and cust_name != "Walk-in Customer":
        try:
            custs = get_customers() if not cust else [cust]
            cust_obj = cust or next((c for c in custs if c["name"] == cust_name), None)
            phone = cust_obj.get("phone", "") if cust_obj else ""
            add_credit(
                customer_name=cust_name,
                phone=phone,
                total_amount=grand_total,
                paid_amount=0,
                items=items,
                bill_number=bill.get("bill_number", ""),
                note="Credit sale from billing",
            )
        except Exception:
            pass

    # Auto journal entry for the sale
    try:
        create_sale_journal_entry(bill)
    except Exception:
        pass
    return jsonify(bill)


@app.route("/api/bills")
@login_required
def api_bills():
    return jsonify(get_bills())


@app.route("/api/bills/search")
@login_required
def api_bills_search():
    q = request.args.get("q", "")
    date_from = request.args.get("from")
    date_to = request.args.get("to")
    customer = request.args.get("customer")
    bill_type = request.args.get("type")
    return jsonify(search_bills(q, date_from, date_to, customer, bill_type))


@app.route("/api/bills/<int:bid>/cancel", methods=["POST"])
@manager_required
def api_bill_cancel(bid):
    # Check if already cancelled
    bills = get_bills()
    bill = next((b for b in bills if b["id"] == bid), None)
    if not bill:
        return jsonify({"error": "Bill not found"}), 404
    if bill.get("status") == "cancelled":
        return jsonify({"error": "Bill is already cancelled"}), 400
    reason = request.json.get("reason", "")
    cancel_bill(bid, reason)
    return jsonify({"ok": True})


@app.route("/api/hold_bill", methods=["POST"])
@login_required
def api_hold_bill():
    d = request.json
    held = hold_bill(d.get("customer_name", ""), d.get("items", []),
                     d.get("note", ""), d.get("phone", ""))
    return jsonify(held)


@app.route("/api/held_bills")
@login_required
def api_held_bills():
    return jsonify(get_held_bills())


@app.route("/api/held_bills/<int:hid>/resume", methods=["POST"])
@login_required
def api_held_resume(hid):
    entry = resume_held_bill(hid)
    return jsonify(entry) if entry else (jsonify({"error": "Not found"}), 404)


@app.route("/api/held_bills/<int:hid>", methods=["DELETE"])
@login_required
def api_held_delete(hid):
    delete_held_bill(hid)
    return jsonify({"ok": True})


@app.route("/api/returns/add", methods=["POST"])
@login_required
def api_return_add():
    d = request.json
    ret = add_return(d["bill_number"], d["items"], float(d["return_amount"]), d.get("reason", ""))
    return jsonify(ret)


@app.route("/api/returns")
@login_required
def api_returns():
    return jsonify(get_returns())


# ════════════════════════════════════════════
#  API — Customers
# ════════════════════════════════════════════

@app.route("/api/customers")
@login_required
def api_customers():
    return jsonify(get_customers())


@app.route("/api/customers/add", methods=["POST"])
@login_required
def api_customers_add():
    d = request.json
    c = add_customer(d["name"], d.get("phone", ""), d.get("email", ""),
                     d.get("address", ""), d.get("gstin", ""), d.get("state_code", ""))
    return jsonify(c), 201


@app.route("/api/customers/<int:cid>", methods=["PUT"])
@login_required
def api_customers_update(cid):
    update_customer(cid, request.json)
    return jsonify({"ok": True})


@app.route("/api/customers/<int:cid>", methods=["DELETE"])
@login_required
def api_customers_delete(cid):
    delete_customer(cid)
    return jsonify({"ok": True})


# ════════════════════════════════════════════
#  API — Expenses
# ════════════════════════════════════════════

@app.route("/api/expenses")
@login_required
def api_expenses():
    return jsonify(get_expenses())


@app.route("/api/expenses/add", methods=["POST"])
@login_required
def api_expenses_add():
    d = request.json
    e = add_expense(d["title"], float(d["amount"]), d["category"], d.get("note", ""))
    # Auto journal entry for the expense
    try:
        create_expense_journal_entry(e)
    except Exception:
        pass
    return jsonify(e), 201


@app.route("/api/expenses/<int:eid>", methods=["DELETE"])
@manager_required
def api_expenses_delete(eid):
    delete_expense(eid)
    return jsonify({"ok": True})


# ════════════════════════════════════════════
#  API — Credits / Debts
# ════════════════════════════════════════════

@app.route("/api/credits")
@login_required
def api_credits():
    return jsonify(get_credits())


@app.route("/api/credits/add", methods=["POST"])
@login_required
def api_credits_add():
    d = request.json
    items = d.get("items", [])
    # Deduct stock for debt items
    for item in items:
        if "product_id" in item:
            update_stock(item["product_id"], -item.get("qty", 0), "debt_sale")
    c = add_credit(
        d["customer_name"], d.get("phone", ""), d.get("bill_number", ""),
        float(d.get("total_amount", 0)), float(d.get("paid_amount", 0)),
        d.get("note", ""), items,
    )
    return jsonify(c), 201


@app.route("/api/credits/<int:cid>/pay", methods=["POST"])
@login_required
def api_credits_pay(cid):
    d = request.json
    add_credit_payment(cid, float(d["amount"]), d.get("note", ""))
    return jsonify({"ok": True})


@app.route("/api/credits/<int:cid>/add_items", methods=["POST"])
@login_required
def api_credits_add_items(cid):
    d = request.json
    items = d.get("items", [])
    amount = float(d.get("amount", 0))
    for item in items:
        if "product_id" in item:
            update_stock(item["product_id"], -item.get("qty", 0), "debt_sale_addition")
    add_items_to_credit(cid, items, amount)
    return jsonify({"ok": True})


@app.route("/api/credits/<int:cid>", methods=["DELETE"])
@login_required
def api_credits_delete(cid):
    delete_credit(cid)
    return jsonify({"ok": True})


# ════════════════════════════════════════════
#  API — Suppliers & Purchases
# ════════════════════════════════════════════

@app.route("/api/suppliers")
@login_required
def api_suppliers():
    return jsonify(get_suppliers())


@app.route("/api/suppliers/add", methods=["POST"])
@login_required
def api_suppliers_add():
    d = request.json
    s = add_supplier(d["name"], d.get("phone", ""), d.get("email", ""),
                     d.get("address", ""), d.get("gst_number", ""))
    return jsonify(s), 201


@app.route("/api/suppliers/<int:sid>", methods=["PUT"])
@login_required
def api_suppliers_update(sid):
    update_supplier(sid, request.json)
    return jsonify({"ok": True})


@app.route("/api/suppliers/<int:sid>", methods=["DELETE"])
@login_required
def api_suppliers_delete(sid):
    delete_supplier(sid)
    return jsonify({"ok": True})


@app.route("/api/suppliers/<int:sid>/pay", methods=["POST"])
@login_required
def api_suppliers_pay(sid):
    d = request.json
    add_supplier_payment(sid, float(d["amount"]), d.get("note", ""))
    return jsonify({"ok": True})


@app.route("/api/purchases")
@login_required
def api_purchases():
    return jsonify(get_purchases())


@app.route("/api/purchases/add", methods=["POST"])
@login_required
def api_purchases_add():
    d = request.json
    po = add_purchase(
        int(d["supplier_id"]), d["supplier_name"], d["items"],
        float(d["total_amount"]), float(d.get("paid_amount", 0)), d.get("note", ""),
    )
    # Auto journal entry for the purchase
    try:
        create_purchase_journal_entry(po)
    except Exception:
        pass
    return jsonify(po), 201


# ════════════════════════════════════════════
#  API — Wastage
# ════════════════════════════════════════════

@app.route("/api/wastage")
@login_required
def api_wastage():
    return jsonify(get_wastage())


@app.route("/api/wastage/add", methods=["POST"])
@login_required
def api_wastage_add():
    d = request.json
    w = add_wastage(int(d["product_id"]), d["product_name"],
                    float(d["qty"]), d["unit"], d.get("reason", ""))
    return jsonify(w), 201


# ════════════════════════════════════════════
#  API — Settings
# ════════════════════════════════════════════

@app.route("/api/settings/store", methods=["POST"])
@login_required
def api_settings_store():
    save_store(request.json)
    return jsonify({"ok": True})


@app.route("/api/users")
@login_required
def api_users():
    users = get_users()
    safe_users = [{k: v for k, v in u.items() if k != "password"} for u in users]
    return jsonify(safe_users)


@app.route("/api/users/add", methods=["POST"])
@admin_required
def api_users_add():
    d = request.json
    u = add_user(d["username"], d["password"], d["role"], d["name"])
    if u:
        return jsonify(u), 201
    return jsonify({"error": "Username already exists"}), 409


@app.route("/api/users/<int:uid>", methods=["PUT"])
@admin_required
def api_users_update(uid):
    update_user(uid, request.json)
    return jsonify({"ok": True})


@app.route("/api/users/<int:uid>", methods=["DELETE"])
@admin_required
def api_users_delete(uid):
    delete_user(uid)
    return jsonify({"ok": True})


# ════════════════════════════════════════════
#  API — Cash Counter
# ════════════════════════════════════════════

@app.route("/api/counter/open", methods=["POST"])
@login_required
def api_counter_open():
    d = request.json
    c = open_cash_counter(d["user_name"], float(d["opening_balance"]))
    return jsonify(c), 201


@app.route("/api/counter/close", methods=["POST"])
@login_required
def api_counter_close():
    d = request.json
    close_cash_counter(int(d["counter_id"]), float(d["closing_balance"]))
    return jsonify({"ok": True})


@app.route("/api/counter/current")
@login_required
def api_counter_current():
    c = get_open_counter()
    return jsonify(c) if c else jsonify(None)


# ════════════════════════════════════════════
#  API — Backup
# ════════════════════════════════════════════

@app.route("/api/backup", methods=["POST"])
@admin_required
def api_backup_create():
    path = create_backup()
    return jsonify({"path": path, "name": os.path.basename(path)})


@app.route("/api/backup/<name>/restore", methods=["POST"])
@admin_required
def api_backup_restore(name):
    if not re.match(r'^backup_\d{8}_\d{6}$', name):
        return jsonify({"error": "Invalid backup name"}), 400
    backup_dir = os.path.join(os.path.dirname(__file__), "data", "backups", name)
    if os.path.isdir(backup_dir):
        restore_backup(backup_dir)
        return jsonify({"ok": True})
    return jsonify({"error": "Backup not found"}), 404


@app.route("/api/backup/<name>", methods=["DELETE"])
@admin_required
def api_backup_delete(name):
    # Sanitize: only allow backup folder names
    if not re.match(r'^backup_\d{8}_\d{6}$', name):
        return jsonify({"error": "Invalid backup name"}), 400
    backup_dir = os.path.join(os.path.dirname(__file__), "data", "backups", name)
    if os.path.isdir(backup_dir):
        shutil.rmtree(backup_dir)
        return jsonify({"ok": True})
    return jsonify({"error": "Backup not found"}), 404


# ════════════════════════════════════════════
#  API — Quotations
# ════════════════════════════════════════════

@app.route("/api/quotations")
@login_required
def api_quotations():
    return jsonify(get_quotations())


@app.route("/api/quotations/add", methods=["POST"])
@login_required
def api_quotations_add():
    d = request.json
    q = add_quotation(
        customer_name=d.get("customer_name", ""),
        customer_phone=d.get("customer_phone", ""),
        items=d.get("items", []),
        subtotal=d.get("subtotal", 0),
        discount=d.get("discount", 0),
        grand_total=d.get("grand_total", 0),
        validity_days=d.get("validity_days", 30),
        notes=d.get("notes", ""),
        terms=d.get("terms", ""),
    )
    if d.get("status") == "sent":
        update_quotation_status(q["id"], "sent")
        q["status"] = "sent"
    return jsonify(q)


@app.route("/api/quotations/<int:qid>", methods=["PUT"])
@login_required
def api_quotations_update(qid):
    update_quotation(qid, request.json)
    return jsonify({"ok": True})


@app.route("/api/quotations/<int:qid>/status", methods=["POST"])
@login_required
def api_quotations_status(qid):
    d = request.json
    update_quotation_status(qid, d.get("status", "draft"))
    return jsonify({"ok": True})


@app.route("/api/quotations/<int:qid>/convert", methods=["POST"])
@login_required
def api_quotations_convert(qid):
    invoice = convert_quotation_to_invoice(qid)
    if invoice:
        return jsonify(invoice)
    return jsonify({"error": "Quotation not found"}), 404


@app.route("/api/quotations/<int:qid>", methods=["DELETE"])
@login_required
def api_quotations_delete(qid):
    delete_quotation(qid)
    return jsonify({"ok": True})


# ════════════════════════════════════════════
#  API — Invoices
# ════════════════════════════════════════════

@app.route("/api/invoices")
@login_required
def api_invoices():
    return jsonify({"success": True, "invoices": get_invoices()})


@app.route("/api/invoices/add", methods=["POST"])
@login_required
def api_invoices_add():
    d = request.json
    inv = add_invoice(
        customer_name=d.get("customer_name", ""),
        customer_phone=d.get("customer_phone", ""),
        customer_email=d.get("customer_email", ""),
        items=d.get("items", []),
        subtotal=d.get("subtotal", 0),
        discount=d.get("discount", 0),
        grand_total=d.get("grand_total", 0),
        payment_terms=d.get("payment_terms", 30),
        notes=d.get("notes", ""),
        terms=d.get("terms", ""),
        reference=d.get("reference", ""),
        due_date=d.get("due_date"),
    )
    if d.get("status") == "sent":
        update_invoice_status(inv["id"], "sent")
        inv["status"] = "sent"
    return jsonify({"success": True, "invoice": inv})


@app.route("/api/invoices/<int:iid>", methods=["PUT"])
@login_required
def api_invoices_update(iid):
    update_invoice(iid, request.json)
    return jsonify({"ok": True})


@app.route("/api/invoices/<int:iid>/status", methods=["POST"])
@login_required
def api_invoices_status(iid):
    d = request.json
    update_invoice_status(iid, d.get("status", "draft"))
    return jsonify({"ok": True})


@app.route("/api/invoices/<int:iid>/send", methods=["POST"])
@login_required
def api_invoices_send(iid):
    update_invoice_status(iid, "sent")
    invoices = get_invoices()
    target_inv = None
    for inv in invoices:
        if inv["id"] == iid:
            inv["sent_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            target_inv = inv
            break
    from db import _write_json, INVOICES_FILE
    _write_json(INVOICES_FILE, invoices)

    # Try to send email if customer has email
    email_sent = False
    if target_inv:
        to_email = target_inv.get("customer_email", "")
        if to_email:
            store = get_store()
            ok, msg = send_invoice_email(store, to_email, target_inv)
            email_sent = ok

    return jsonify({"success": True, "email_sent": email_sent})


@app.route("/api/invoices/<int:iid>/cancel", methods=["POST"])
@login_required
def api_invoices_cancel(iid):
    d = request.json or {}
    update_invoice_status(iid, "cancelled")
    invoices = get_invoices()
    for inv in invoices:
        if inv["id"] == iid:
            inv["cancel_reason"] = d.get("reason", "")
            break
    from db import _write_json, INVOICES_FILE
    _write_json(INVOICES_FILE, invoices)
    return jsonify({"success": True})


@app.route("/api/invoices/<int:iid>", methods=["DELETE"])
@login_required
def api_invoices_delete(iid):
    delete_invoice(iid)
    return jsonify({"ok": True})


@app.route("/api/invoices/overdue")
@login_required
def api_invoices_overdue():
    return jsonify({"success": True, "invoices": get_overdue_invoices()})


@app.route("/api/invoices/aging")
@login_required
def api_invoices_aging():
    return jsonify({"success": True, "aging": get_invoice_aging()})


# ════════════════════════════════════════════
#  API — Payments
# ════════════════════════════════════════════

@app.route("/api/payments")
@login_required
def api_payments():
    return jsonify({"success": True, "payments": get_payments()})


@app.route("/api/payments/add", methods=["POST"])
@login_required
def api_payments_add():
    d = request.json
    pmt = add_payment(
        invoice_number=d.get("invoice_number", ""),
        customer_name=d.get("customer_name", ""),
        amount=d.get("amount", 0),
        payment_method=d.get("payment_method", "Cash"),
        reference=d.get("reference", ""),
        note=d.get("note", ""),
        payment_type=d.get("payment_type", "receipt"),
    )
    # Auto journal entry for payment received
    try:
        create_payment_received_journal_entry(pmt)
    except Exception:
        pass
    return jsonify({"success": True, "payment": pmt})


# ════════════════════════════════════════════
#  API — Credit Notes & Debit Notes
# ════════════════════════════════════════════

@app.route("/api/credit-notes")
@login_required
def api_credit_notes():
    return jsonify({"success": True, "credit_notes": get_credit_notes()})


@app.route("/api/credit-notes/add", methods=["POST"])
@login_required
def api_credit_notes_add():
    d = request.json
    cn = add_credit_note(
        invoice_number=d.get("invoice_number", ""),
        customer_name=d.get("customer_name", ""),
        items=d.get("items", []),
        amount=d.get("amount", 0),
        reason=d.get("reason", ""),
    )
    return jsonify({"success": True, "credit_note": cn})


@app.route("/api/debit-notes")
@login_required
def api_debit_notes():
    return jsonify({"success": True, "debit_notes": get_debit_notes()})


@app.route("/api/debit-notes/add", methods=["POST"])
@login_required
def api_debit_notes_add():
    d = request.json
    dn = add_debit_note(
        invoice_number=d.get("invoice_number", ""),
        customer_name=d.get("customer_name", ""),
        items=d.get("items", []),
        amount=d.get("amount", 0),
        reason=d.get("reason", ""),
    )
    return jsonify({"success": True, "debit_note": dn})


# ════════════════════════════════════════════
#  API — Audit Trail
# ════════════════════════════════════════════

@app.route("/api/audit-logs")
@login_required
def api_audit_logs():
    limit = request.args.get("limit", 200, type=int)
    action = request.args.get("action")
    return jsonify(get_audit_logs(limit=limit, action_filter=action))


# ════════════════════════════════════════════
#  API — Chart of Accounts
# ════════════════════════════════════════════

@app.route("/api/accounts")
@login_required
def api_accounts():
    return jsonify({"success": True, "accounts": get_chart_of_accounts()})


@app.route("/api/accounts/add", methods=["POST"])
@login_required
def api_accounts_add():
    d = request.json
    try:
        acc = add_account(
            code=d.get("code", ""),
            name=d.get("name", ""),
            account_type=d.get("account_type", "expense"),
            parent_code=d.get("parent_code"),
            description=d.get("description", ""),
        )
        return jsonify({"success": True, "account": acc})
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 400


@app.route("/api/accounts/<int:aid>", methods=["PUT"])
@login_required
def api_accounts_update(aid):
    update_account(aid, request.json)
    return jsonify({"success": True})


@app.route("/api/accounts/<int:aid>", methods=["DELETE"])
@login_required
def api_accounts_delete(aid):
    try:
        delete_account(aid)
        return jsonify({"success": True})
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 400


# ════════════════════════════════════════════
#  API — Journal Entries
# ════════════════════════════════════════════

@app.route("/api/journal-entries")
@login_required
def api_journal_entries():
    status = request.args.get("status")
    from_date = request.args.get("from")
    to_date = request.args.get("to")
    entries = get_journal_entries(status=status, from_date=from_date, to_date=to_date)
    return jsonify({"success": True, "entries": entries})


@app.route("/api/journal-entries/add", methods=["POST"])
@login_required
def api_journal_entries_add():
    d = request.json
    try:
        entry = add_journal_entry(
            date=d.get("date", ""),
            description=d.get("description", ""),
            lines=d.get("lines", []),
            reference=d.get("reference", ""),
            entry_type=d.get("entry_type", "manual"),
            status=d.get("status", "posted"),
        )
        return jsonify({"success": True, "entry": entry})
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 400


@app.route("/api/journal-entries/<int:eid>/void", methods=["POST"])
@login_required
def api_journal_entries_void(eid):
    void_journal_entry(eid)
    return jsonify({"success": True})


@app.route("/api/ledger/<account_code>")
@login_required
def api_ledger(account_code):
    from_date = request.args.get("from")
    to_date = request.args.get("to")
    ledger = get_account_ledger(account_code, from_date=from_date, to_date=to_date)
    return jsonify({"success": True, "ledger": ledger})


@app.route("/api/trial-balance")
@login_required
def api_trial_balance():
    as_of = request.args.get("as_of")
    tb = get_trial_balance(as_of_date=as_of)
    return jsonify({"success": True, "trial_balance": tb})


# ════════════════════════════════════════════
#  API — Bank Accounts & Reconciliation
# ════════════════════════════════════════════

@app.route("/api/bank-accounts")
@login_required
def api_bank_accounts():
    return jsonify({"success": True, "accounts": get_bank_accounts()})


@app.route("/api/bank-accounts/add", methods=["POST"])
@login_required
def api_bank_accounts_add():
    d = request.json
    ba = add_bank_account(
        name=d.get("name", ""),
        bank_name=d.get("bank_name", ""),
        account_number=d.get("account_number", ""),
        ifsc=d.get("ifsc", ""),
        balance=d.get("balance", 0),
        account_type=d.get("account_type", "savings"),
    )
    return jsonify({"success": True, "account": ba})


@app.route("/api/bank-transactions")
@login_required
def api_bank_transactions():
    bank_id = request.args.get("bank_id", type=int)
    reconciled = request.args.get("reconciled")
    if reconciled is not None:
        reconciled = reconciled.lower() == "true"
    txns = get_bank_transactions(bank_account_id=bank_id, reconciled=reconciled)
    return jsonify({"success": True, "transactions": txns})


@app.route("/api/bank-transactions/add", methods=["POST"])
@login_required
def api_bank_transactions_add():
    d = request.json
    txn = add_bank_transaction(
        bank_account_id=d.get("bank_account_id", 0),
        date=d.get("date", ""),
        description=d.get("description", ""),
        amount=d.get("amount", 0),
        txn_type=d.get("txn_type", "deposit"),
        reference=d.get("reference", ""),
    )
    return jsonify({"success": True, "transaction": txn})


@app.route("/api/bank-transactions/<int:tid>/reconcile", methods=["POST"])
@login_required
def api_bank_transactions_reconcile(tid):
    d = request.json or {}
    reconcile_transaction(tid, journal_entry_id=d.get("journal_entry_id"))
    return jsonify({"success": True})


@app.route("/api/bank-reconciliation/<int:bank_id>")
@login_required
def api_bank_reconciliation(bank_id):
    summary = get_reconciliation_summary(bank_id)
    return jsonify({"success": True, "summary": summary})


# ════════════════════════════════════════════
#  API — Recurring Invoices
# ════════════════════════════════════════════

@app.route("/api/recurring-invoices")
@login_required
def api_recurring_invoices():
    return jsonify({"success": True, "recurring_invoices": get_recurring_invoices()})


@app.route("/api/recurring-invoices/add", methods=["POST"])
@login_required
def api_recurring_invoices_add():
    d = request.json
    ri = add_recurring_invoice(
        customer_name=d.get("customer_name", ""),
        customer_phone=d.get("customer_phone", ""),
        items=d.get("items", []),
        subtotal=d.get("subtotal", 0),
        discount=d.get("discount", 0),
        grand_total=d.get("grand_total", 0),
        frequency=d.get("frequency", "monthly"),
        next_date=d.get("next_date", ""),
        end_date=d.get("end_date"),
        notes=d.get("notes", ""),
    )
    return jsonify({"success": True, "recurring_invoice": ri})


@app.route("/api/recurring-invoices/<int:rid>", methods=["PUT"])
@login_required
def api_recurring_invoices_update(rid):
    update_recurring_invoice(rid, request.json)
    return jsonify({"success": True})


@app.route("/api/recurring-invoices/<int:rid>", methods=["DELETE"])
@login_required
def api_recurring_invoices_delete(rid):
    delete_recurring_invoice(rid)
    return jsonify({"success": True})


@app.route("/api/recurring-invoices/process", methods=["POST"])
@login_required
def api_recurring_invoices_process():
    generated = process_recurring_invoices()
    return jsonify({"success": True, "generated": generated, "count": len(generated)})


# ════════════════════════════════════════════
#  API — PDF Generation
# ════════════════════════════════════════════

@app.route("/api/invoices/<int:iid>/pdf")
@login_required
def api_invoice_pdf(iid):
    invoices = get_invoices()
    inv = next((i for i in invoices if i["id"] == iid), None)
    if not inv:
        return jsonify({"error": "Invoice not found"}), 404
    store = get_store()
    pdf_bytes = generate_invoice_pdf(store, inv)
    response = make_response(pdf_bytes)
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = f"inline; filename={inv['invoice_number']}.pdf"
    return response


@app.route("/api/quotations/<int:qid>/pdf")
@login_required
def api_quotation_pdf(qid):
    quots = get_quotations()
    quot = next((q for q in quots if q["id"] == qid), None)
    if not quot:
        return jsonify({"error": "Quotation not found"}), 404
    store = get_store()
    pdf_bytes = generate_quotation_pdf(store, quot)
    response = make_response(pdf_bytes)
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = f"inline; filename={quot['quote_number']}.pdf"
    return response


@app.route("/api/bills/<int:bid>/pdf")
@login_required
def api_bill_pdf(bid):
    bills = get_bills()
    bill = next((b for b in bills if b["id"] == bid), None)
    if not bill:
        return jsonify({"error": "Bill not found"}), 404
    store = get_store()
    pdf_bytes = generate_receipt_pdf(store, bill)
    response = make_response(pdf_bytes)
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = f"inline; filename={bill.get('bill_number', 'receipt')}.pdf"
    return response


@app.route("/api/statements/<customer_name>/pdf")
@login_required
def api_statement_pdf(customer_name):
    from_date = request.args.get("from", "")
    to_date = request.args.get("to", "")
    invoices = [i for i in get_invoices() if i.get("customer_name") == customer_name]
    payments = get_customer_payments(customer_name)
    store = get_store()
    pdf_bytes = generate_statement_pdf(store, customer_name, invoices, payments, from_date, to_date)
    response = make_response(pdf_bytes)
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = f"inline; filename=Statement_{customer_name}.pdf"
    return response


# ════════════════════════════════════════════
#  API — GST Compliance
# ════════════════════════════════════════════

@app.route("/api/gst/settings")
@login_required
def api_gst_settings():
    return jsonify({"success": True, "settings": get_gst_settings()})


@app.route("/api/gst/settings", methods=["POST"])
@login_required
def api_gst_settings_save():
    save_gst_settings(request.json)
    return jsonify({"success": True})


@app.route("/api/gst/validate-gstin")
@login_required
def api_validate_gstin():
    gstin = request.args.get("gstin", "")
    is_valid, message = validate_gstin(gstin)
    return jsonify({"success": True, "valid": is_valid, "message": message})


@app.route("/api/hsn-codes")
@login_required
def api_hsn_codes():
    return jsonify({"success": True, "hsn_codes": get_hsn_codes()})


@app.route("/api/hsn-codes/add", methods=["POST"])
@login_required
def api_hsn_codes_add():
    d = request.json
    hsn = add_hsn_code(d.get("code", ""), d.get("description", ""), d.get("gst_rate", 0))
    return jsonify({"success": True, "hsn_code": hsn})


@app.route("/api/hsn-codes/<int:hid>", methods=["PUT"])
@login_required
def api_hsn_codes_update(hid):
    update_hsn_code(hid, request.json)
    return jsonify({"success": True})


@app.route("/api/hsn-codes/<int:hid>", methods=["DELETE"])
@login_required
def api_hsn_codes_delete(hid):
    delete_hsn_code(hid)
    return jsonify({"success": True})


@app.route("/api/gst/calculate", methods=["POST"])
@login_required
def api_gst_calculate():
    d = request.json
    items = d.get("items", [])
    discount = d.get("discount", 0)
    is_inter_state = d.get("is_inter_state", False)
    result = calculate_invoice_gst(items, discount=discount, is_inter_state=is_inter_state)
    return jsonify({"success": True, "gst": result})


@app.route("/api/gst/report")
@login_required
def api_gst_report():
    from_date = request.args.get("from", "")
    to_date = request.args.get("to", "")
    report = get_gst_report(from_date, to_date)
    return jsonify({"success": True, "report": report})


# ════════════════════════════════════════════
#  API — Payment Gateway (Razorpay)
# ════════════════════════════════════════════

@app.route("/api/payment-gateway/config")
@login_required
def api_payment_config():
    store = get_store()
    config = get_payment_config(store)
    safe_config = {k: v for k, v in config.items() if k != "key_secret"}
    safe_config["configured"] = bool(config.get("key_id") and config.get("key_secret"))
    return jsonify({"success": True, "config": safe_config})


@app.route("/api/payment-gateway/config", methods=["POST"])
@login_required
def api_payment_config_save():
    store = get_store()
    save_payment_config(store, request.json, lambda s: __import__('db').update_store(s))
    return jsonify({"success": True})


@app.route("/api/payment-gateway/create-order", methods=["POST"])
@login_required
def api_create_payment_order():
    d = request.json
    inv_number = d.get("invoice_number", "")
    invoices = get_invoices()
    inv = next((i for i in invoices if i.get("invoice_number") == inv_number), None)
    if not inv:
        return jsonify({"success": False, "message": "Invoice not found"}), 404
    store = get_store()
    config = get_payment_config(store)
    ok, result = create_payment_order(config, inv)
    if ok:
        result["store_name"] = store.get("name", "QuickBill India")
        return jsonify({"success": True, "order": result})
    return jsonify({"success": False, "message": result}), 400


@app.route("/api/payment-gateway/verify", methods=["POST"])
@login_required
def api_verify_payment():
    d = request.json
    store = get_store()
    config = get_payment_config(store)
    valid = verify_payment_signature(
        config,
        d.get("razorpay_order_id", ""),
        d.get("razorpay_payment_id", ""),
        d.get("razorpay_signature", ""),
    )
    if valid:
        # Auto-record the payment
        inv_number = d.get("invoice_number", "")
        amount = d.get("amount", 0)
        if inv_number and amount:
            pmt = add_payment(
                invoice_number=inv_number,
                customer_name=d.get("customer_name", ""),
                amount=amount,
                payment_method="Razorpay",
                reference=d.get("razorpay_payment_id", ""),
                note=f"Online payment via Razorpay (Order: {d.get('razorpay_order_id', '')})",
            )
            try:
                create_payment_received_journal_entry(pmt)
            except Exception:
                pass
        return jsonify({"success": True, "message": "Payment verified and recorded"})
    return jsonify({"success": False, "message": "Payment verification failed"}), 400


@app.route("/api/payment-gateway/create-link", methods=["POST"])
@login_required
def api_create_payment_link():
    d = request.json
    inv_number = d.get("invoice_number", "")
    invoices = get_invoices()
    inv = next((i for i in invoices if i.get("invoice_number") == inv_number), None)
    if not inv:
        return jsonify({"success": False, "message": "Invoice not found"}), 404
    store = get_store()
    config = get_payment_config(store)
    ok, result = create_payment_link(config, inv, store)
    if ok:
        return jsonify({"success": True, "link": result})
    return jsonify({"success": False, "message": result}), 400


# ════════════════════════════════════════════
#  Run
# ════════════════════════════════════════════

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_ENV") != "production"
    app.run(debug=debug, host="0.0.0.0", port=port)
