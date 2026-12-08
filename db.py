import json
import os
import re
import shutil
import hashlib
import tempfile
from datetime import datetime, timedelta

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(DATA_DIR, exist_ok=True)

PRODUCTS_FILE = os.path.join(DATA_DIR, "products.json")
CUSTOMERS_FILE = os.path.join(DATA_DIR, "customers.json")
BILLS_FILE = os.path.join(DATA_DIR, "bills.json")
EXPENSES_FILE = os.path.join(DATA_DIR, "expenses.json")
STORE_FILE = os.path.join(DATA_DIR, "store.json")
CREDITS_FILE = os.path.join(DATA_DIR, "credits.json")
SUPPLIERS_FILE = os.path.join(DATA_DIR, "suppliers.json")
PURCHASES_FILE = os.path.join(DATA_DIR, "purchases.json")
STOCK_LOG_FILE = os.path.join(DATA_DIR, "stock_log.json")
HELD_BILLS_FILE = os.path.join(DATA_DIR, "held_bills.json")
RETURNS_FILE = os.path.join(DATA_DIR, "returns.json")
CASH_BOOK_FILE = os.path.join(DATA_DIR, "cash_book.json")
USERS_FILE = os.path.join(DATA_DIR, "users.json")
CASH_COUNTER_FILE = os.path.join(DATA_DIR, "cash_counter.json")
WASTAGE_FILE = os.path.join(DATA_DIR, "wastage.json")
QUOTATIONS_FILE = os.path.join(DATA_DIR, "quotations.json")
INVOICES_FILE = os.path.join(DATA_DIR, "invoices.json")
CREDIT_NOTES_FILE = os.path.join(DATA_DIR, "credit_notes.json")
DEBIT_NOTES_FILE = os.path.join(DATA_DIR, "debit_notes.json")
PAYMENTS_FILE = os.path.join(DATA_DIR, "payments.json")
AUDIT_LOG_FILE = os.path.join(DATA_DIR, "audit_log.json")
CHART_OF_ACCOUNTS_FILE = os.path.join(DATA_DIR, "chart_of_accounts.json")
JOURNAL_ENTRIES_FILE = os.path.join(DATA_DIR, "journal_entries.json")
BANK_ACCOUNTS_FILE = os.path.join(DATA_DIR, "bank_accounts.json")
BANK_TRANSACTIONS_FILE = os.path.join(DATA_DIR, "bank_transactions.json")
RECURRING_INVOICES_FILE = os.path.join(DATA_DIR, "recurring_invoices.json")
GST_SETTINGS_FILE = os.path.join(DATA_DIR, "gst_settings.json")
HSN_CODES_FILE = os.path.join(DATA_DIR, "hsn_codes.json")

CATEGORIES = [
    "Rice & Grains",
    "Pulses & Lentils",
    "Spices & Masala",
    "Sugar & Salt",
    "Oils & Ghee",
    "Dairy",
    "Vegetables",
    "Fruits",
    "Snacks & Biscuits",
    "Beverages",
    "Cleaning & Household",
    "Personal Care",
    "Bakery",
    "Frozen & Ready-to-eat",
    "Stationery",
    "Others",
]

UNITS = ["kg", "g", "litre", "ml", "piece", "dozen", "packet", "box", "bundle", "bottle", "can", "pouch", "bag"]

EXPENSE_CATEGORIES = [
    "Rent", "Salary", "Electricity", "Water", "Transport", "Maintenance",
    "Packaging", "Marketing", "Insurance", "Taxes", "Miscellaneous",
]

# Indian State Codes for GST (Place of Supply)
INDIAN_STATES = {
    "01": "Jammu & Kashmir", "02": "Himachal Pradesh", "03": "Punjab", "04": "Chandigarh",
    "05": "Uttarakhand", "06": "Haryana", "07": "Delhi", "08": "Rajasthan",
    "09": "Uttar Pradesh", "10": "Bihar", "11": "Sikkim", "12": "Arunachal Pradesh",
    "13": "Nagaland", "14": "Manipur", "15": "Mizoram", "16": "Tripura",
    "17": "Meghalaya", "18": "Assam", "19": "West Bengal", "20": "Jharkhand",
    "21": "Odisha", "22": "Chhattisgarh", "23": "Madhya Pradesh", "24": "Gujarat",
    "26": "Dadra & Nagar Haveli and Daman & Diu", "27": "Maharashtra", "29": "Karnataka",
    "30": "Goa", "31": "Lakshadweep", "32": "Kerala", "33": "Tamil Nadu",
    "34": "Puducherry", "35": "Andaman & Nicobar", "36": "Telangana",
    "37": "Andhra Pradesh", "38": "Ladakh",
}

# GST slab rates used in India
GST_RATES = [0, 5, 12, 18, 28]


def _read_json(filepath):
    if not os.path.exists(filepath):
        return []
    try:
        with open(filepath, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, ValueError):
        # Corrupt file — try backup
        bak = filepath + ".bak"
        if os.path.exists(bak):
            with open(bak, "r") as f:
                return json.load(f)
        return []


def _read_json_dict(filepath):
    if not os.path.exists(filepath):
        return {}
    try:
        with open(filepath, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, ValueError):
        bak = filepath + ".bak"
        if os.path.exists(bak):
            with open(bak, "r") as f:
                return json.load(f)
        return {}


def _write_json(filepath, data):
    # Keep a backup of the previous version
    if os.path.exists(filepath):
        bak = filepath + ".bak"
        try:
            shutil.copy2(filepath, bak)
        except Exception:
            pass
    # Atomic write: write to temp file, then rename
    dir_name = os.path.dirname(filepath)
    fd, tmp_path = tempfile.mkstemp(dir=dir_name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=2, default=str, ensure_ascii=False)
        os.replace(tmp_path, filepath)
    except Exception:
        os.unlink(tmp_path)
        raise


def _next_id(records):
    if not records:
        return 1
    return max(r["id"] for r in records) + 1


def _hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


# ---------- Store Profile ----------

def get_store():
    data = _read_json_dict(STORE_FILE)
    if not data:
        data = {
            "name": "My Grocery Store",
            "address": "",
            "phone": "",
            "gst_number": "",
            "gst_percent": 0.0,
            "currency": "₹",
            "state_code": "33",  # Default: Tamil Nadu
        }
        _write_json(STORE_FILE, data)
    # Ensure state_code exists for existing stores
    if "state_code" not in data:
        data["state_code"] = "33"
    return data


def save_store(store_data):
    _write_json(STORE_FILE, store_data)


# ---------- Products ----------

def get_products():
    return _read_json(PRODUCTS_FILE)


def add_product(name, purchase_price, selling_price, stock, unit, category="Others",
                barcode="", min_stock=0, wholesale_price=0, supplier_id=None,
                product_code="", hsn_code="", gst_rate=0.0, mrp=0, dealer_price=0):
    products = get_products()
    if barcode:
        existing = [p for p in products if p.get("barcode") == barcode]
        if existing:
            raise ValueError(f"Product with barcode '{barcode}' already exists: {existing[0]['name']}")
    if not product_code:
        product_code = str(1000 + _next_id(products))
    product = {
        "id": _next_id(products),
        "product_code": product_code,
        "name": name,
        "purchase_price": purchase_price,
        "selling_price": selling_price,
        "wholesale_price": wholesale_price if wholesale_price else selling_price,
        "mrp": mrp if mrp else selling_price,
        "dealer_price": dealer_price if dealer_price else purchase_price,
        "stock": stock,
        "unit": unit,
        "category": category,
        "barcode": barcode,
        "hsn_code": hsn_code,
        "gst_rate": gst_rate,
        "min_stock": min_stock,
        "supplier_id": supplier_id,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    products.append(product)
    _write_json(PRODUCTS_FILE, products)
    _add_stock_log(product["id"], name, "initial", stock, stock, "Initial stock entry")
    return product


def get_product_by_code(code):
    """Find product by product_code or barcode."""
    products = get_products()
    for p in products:
        if p.get("product_code") == code or p.get("barcode") == code:
            return p
    return None


def search_products(query):
    """Search products by name, code, or barcode."""
    products = get_products()
    q = query.lower()
    return [p for p in products if
            q in p["name"].lower() or
            q in p.get("product_code", "").lower() or
            q in p.get("barcode", "").lower()]


def update_product(product_id, updates):
    products = get_products()
    for p in products:
        if p["id"] == product_id:
            p.update(updates)
            break
    _write_json(PRODUCTS_FILE, products)


def delete_product(product_id):
    products = get_products()
    products = [p for p in products if p["id"] != product_id]
    _write_json(PRODUCTS_FILE, products)


def update_stock(product_id, qty_change, reason="sale"):
    products = get_products()
    for p in products:
        if p["id"] == product_id:
            old_stock = p["stock"]
            p["stock"] = max(0, p["stock"] + qty_change)
            _add_stock_log(product_id, p["name"], reason, qty_change, p["stock"],
                           f"{reason}: {old_stock} -> {p['stock']}")
            break
    _write_json(PRODUCTS_FILE, products)


def adjust_stock(product_id, new_stock, reason="physical_count"):
    products = get_products()
    for p in products:
        if p["id"] == product_id:
            old = p["stock"]
            diff = new_stock - old
            p["stock"] = new_stock
            _add_stock_log(product_id, p["name"], reason, diff, new_stock,
                           f"Adjusted: {old} -> {new_stock}")
            break
    _write_json(PRODUCTS_FILE, products)


def get_low_stock_products():
    products = get_products()
    return [p for p in products if p["stock"] <= p.get("min_stock", 5)]


# ---------- Stock Log ----------

def _add_stock_log(product_id, product_name, log_type, qty_change, new_stock, note=""):
    logs = _read_json(STOCK_LOG_FILE)
    logs.append({
        "id": _next_id(logs),
        "product_id": product_id,
        "product_name": product_name,
        "type": log_type,
        "qty_change": qty_change,
        "new_stock": new_stock,
        "note": note,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    _write_json(STOCK_LOG_FILE, logs)


def get_stock_logs(product_id=None):
    logs = _read_json(STOCK_LOG_FILE)
    if product_id:
        return [l for l in logs if l["product_id"] == product_id]
    return logs


# ---------- Suppliers ----------

def get_suppliers():
    return _read_json(SUPPLIERS_FILE)


def add_supplier(name, phone="", email="", address="", gst_number=""):
    suppliers = get_suppliers()
    supplier = {
        "id": _next_id(suppliers),
        "name": name,
        "phone": phone,
        "email": email,
        "address": address,
        "gst_number": gst_number,
        "total_purchases": 0,
        "total_paid": 0,
        "balance": 0,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    suppliers.append(supplier)
    _write_json(SUPPLIERS_FILE, suppliers)
    return supplier


def update_supplier(supplier_id, updates):
    suppliers = get_suppliers()
    for s in suppliers:
        if s["id"] == supplier_id:
            s.update(updates)
            break
    _write_json(SUPPLIERS_FILE, suppliers)


def delete_supplier(supplier_id):
    suppliers = get_suppliers()
    suppliers = [s for s in suppliers if s["id"] != supplier_id]
    _write_json(SUPPLIERS_FILE, suppliers)


def add_supplier_payment(supplier_id, amount, note=""):
    suppliers = get_suppliers()
    for s in suppliers:
        if s["id"] == supplier_id:
            s["total_paid"] = s.get("total_paid", 0) + amount
            s["balance"] = s.get("total_purchases", 0) - s["total_paid"]
            break
    _write_json(SUPPLIERS_FILE, suppliers)
    _add_cash_book_entry("supplier_payment", -amount, f"Payment to supplier ID {supplier_id}: {note}")


# ---------- Purchase Orders ----------

def get_purchases():
    return _read_json(PURCHASES_FILE)


def add_purchase(supplier_id, supplier_name, items, total_amount, paid_amount=0, note=""):
    purchases = get_purchases()
    purchase = {
        "id": _next_id(purchases),
        "purchase_number": f"PO-{_next_id(purchases):05d}",
        "supplier_id": supplier_id,
        "supplier_name": supplier_name,
        "items": items,
        "total_amount": total_amount,
        "paid_amount": paid_amount,
        "balance": total_amount - paid_amount,
        "status": "paid" if paid_amount >= total_amount else "partial" if paid_amount > 0 else "unpaid",
        "note": note,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    purchases.append(purchase)
    _write_json(PURCHASES_FILE, purchases)
    suppliers = get_suppliers()
    for s in suppliers:
        if s["id"] == supplier_id:
            s["total_purchases"] = s.get("total_purchases", 0) + total_amount
            s["total_paid"] = s.get("total_paid", 0) + paid_amount
            s["balance"] = s["total_purchases"] - s["total_paid"]
            break
    _write_json(SUPPLIERS_FILE, suppliers)
    for item in items:
        if "product_id" in item:
            update_stock(item["product_id"], item["qty"], "purchase_inward")
    if paid_amount > 0:
        _add_cash_book_entry("purchase", -paid_amount, f"Purchase {purchase['purchase_number']} to {supplier_name}")
    return purchase


# ---------- Customers ----------

def get_customers():
    return _read_json(CUSTOMERS_FILE)


def add_customer(name, phone, email="", address="", gstin="", state_code=""):
    customers = get_customers()
    customer = {
        "id": _next_id(customers),
        "name": name,
        "phone": phone,
        "email": email,
        "address": address,
        "gstin": gstin,
        "state_code": state_code,
        "loyalty_points": 0,
        "total_spent": 0,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    customers.append(customer)
    _write_json(CUSTOMERS_FILE, customers)
    return customer


def update_customer(customer_id, updates):
    customers = get_customers()
    for c in customers:
        if c["id"] == customer_id:
            c.update(updates)
            break
    _write_json(CUSTOMERS_FILE, customers)


def add_loyalty_points(customer_id, amount):
    customers = get_customers()
    for c in customers:
        if c["id"] == customer_id:
            pts = int(amount // 100)
            c["loyalty_points"] = c.get("loyalty_points", 0) + pts
            c["total_spent"] = c.get("total_spent", 0) + amount
            break
    _write_json(CUSTOMERS_FILE, customers)


def delete_customer(customer_id):
    customers = get_customers()
    customers = [c for c in customers if c["id"] != customer_id]
    _write_json(CUSTOMERS_FILE, customers)


# ---------- Bills ----------

def get_bills():
    return _read_json(BILLS_FILE)


def add_bill(customer_name, items, subtotal, discount=0, gst=0, grand_total=0,
             payment_method="Cash", bill_type="sales", is_wholesale=False,
             cgst=0, sgst=0, igst=0, customer_gstin="", place_of_supply="",
             round_off=0, taxable_amount=0, created_by=""):
    bills = get_bills()
    bill = {
        "id": _next_id(bills),
        "bill_number": f"BILL-{_next_id(bills):05d}",
        "customer_name": customer_name,
        "items": items,
        "subtotal": subtotal,
        "discount": discount,
        "gst": gst,
        "cgst": cgst,
        "sgst": sgst,
        "igst": igst,
        "taxable_amount": taxable_amount,
        "customer_gstin": customer_gstin,
        "place_of_supply": place_of_supply,
        "round_off": round_off,
        "total_amount": grand_total if grand_total else subtotal,
        "payment_method": payment_method,
        "bill_type": bill_type,
        "is_wholesale": is_wholesale,
        "status": "active",
        "created_by": created_by,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    bills.append(bill)
    _write_json(BILLS_FILE, bills)
    for item in items:
        if "product_id" in item:
            update_stock(item["product_id"], -item["qty"], "sale")
    if payment_method in ("Cash", "UPI"):
        _add_cash_book_entry("sale", bill["total_amount"],
                             f"Bill {bill['bill_number']} - {customer_name} ({payment_method})")
    elif payment_method in ("Card", "Net Banking"):
        _add_cash_book_entry("sale_bank", bill["total_amount"],
                             f"Bill {bill['bill_number']} - {customer_name} ({payment_method})")
    return bill


def cancel_bill(bill_id, reason=""):
    bills = get_bills()
    for b in bills:
        if b["id"] == bill_id:
            if b.get("status") == "cancelled":
                return  # Already cancelled, don't double-restock
            b["status"] = "cancelled"
            b["cancel_reason"] = reason
            b["cancelled_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            for item in b["items"]:
                if "product_id" in item:
                    update_stock(item["product_id"], item["qty"], "bill_cancel_restock")
            _add_cash_book_entry("bill_cancel", -b["total_amount"],
                                 f"Cancelled Bill {b['bill_number']}: {reason}")
            break
    _write_json(BILLS_FILE, bills)


def get_active_bills():
    return [b for b in get_bills() if b.get("status", "active") == "active"]


def get_cancelled_bills():
    return [b for b in get_bills() if b.get("status") == "cancelled"]


# ---------- Held Bills ----------

def get_held_bills():
    return _read_json(HELD_BILLS_FILE)


def hold_bill(customer_name, items, note="", phone=""):
    held = get_held_bills()
    next_id = _next_id(held)
    entry = {
        "id": next_id,
        "hold_number": f"HOLD-{next_id:05d}",
        "customer_name": customer_name,
        "phone": phone,
        "items": items,
        "note": note,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    held.append(entry)
    _write_json(HELD_BILLS_FILE, held)
    return entry


def resume_held_bill(held_id):
    held = get_held_bills()
    entry = next((h for h in held if h["id"] == held_id), None)
    if entry:
        held = [h for h in held if h["id"] != held_id]
        _write_json(HELD_BILLS_FILE, held)
    return entry


def delete_held_bill(held_id):
    held = get_held_bills()
    held = [h for h in held if h["id"] != held_id]
    _write_json(HELD_BILLS_FILE, held)


# ---------- Sale Returns ----------

def get_returns():
    return _read_json(RETURNS_FILE)


def add_return(bill_number, items, return_amount, reason=""):
    # Validate that returned qty doesn't exceed sold qty
    bills = get_bills()
    bill = next((b for b in bills if b.get("bill_number") == bill_number), None)
    if not bill:
        raise ValueError(f"Bill '{bill_number}' not found")
    for ret_item in items:
        pid = ret_item.get("product_id")
        if pid is None:
            continue
        ret_qty = ret_item.get("qty", 0)
        sold_qty = 0
        for bill_item in bill.get("items", []):
            if bill_item.get("product_id") == pid:
                sold_qty = bill_item.get("qty", 0)
                break
        if ret_qty > sold_qty:
            raise ValueError(
                f"Return qty ({ret_qty}) exceeds sold qty ({sold_qty}) for product ID {pid}"
            )
    returns = get_returns()
    ret = {
        "id": _next_id(returns),
        "return_number": f"RET-{_next_id(returns):05d}",
        "bill_number": bill_number,
        "items": items,
        "return_amount": return_amount,
        "reason": reason,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    returns.append(ret)
    _write_json(RETURNS_FILE, returns)
    for item in items:
        if "product_id" in item:
            update_stock(item["product_id"], item["qty"], "sale_return")
    _add_cash_book_entry("sale_return", -return_amount, f"Return {ret['return_number']} for {bill_number}: {reason}")
    return ret


# ---------- Cash Book ----------

def _add_cash_book_entry(entry_type, amount, description=""):
    entries = _read_json(CASH_BOOK_FILE)
    entries.append({
        "id": _next_id(entries),
        "type": entry_type,
        "amount": amount,
        "description": description,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    _write_json(CASH_BOOK_FILE, entries)


def get_cash_book():
    return _read_json(CASH_BOOK_FILE)


def add_cash_book_manual(entry_type, amount, description=""):
    _add_cash_book_entry(entry_type, amount, description)


# ---------- Expenses ----------

def get_expenses():
    return _read_json(EXPENSES_FILE)


def add_expense(title, amount, category, note=""):
    expenses = get_expenses()
    expense = {
        "id": _next_id(expenses),
        "title": title,
        "amount": amount,
        "category": category,
        "note": note,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    expenses.append(expense)
    _write_json(EXPENSES_FILE, expenses)
    _add_cash_book_entry("expense", -amount, f"Expense: {title} ({category})")
    return expense


def delete_expense(expense_id):
    expenses = get_expenses()
    expenses = [e for e in expenses if e["id"] != expense_id]
    _write_json(EXPENSES_FILE, expenses)


# ---------- Credits / Debts ----------

def get_credits():
    return _read_json(CREDITS_FILE)


def add_credit(customer_name, phone, bill_number, total_amount, paid_amount=0, note="", items=None):
    credits = get_credits()
    balance = total_amount - paid_amount
    credit = {
        "id": _next_id(credits),
        "customer_name": customer_name,
        "phone": phone,
        "bill_number": bill_number,
        "total_amount": total_amount,
        "paid_amount": paid_amount,
        "balance": balance,
        "status": "cleared" if balance <= 0 else "pending",
        "note": note,
        "items": items or [],
        "payments": [],
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    if paid_amount > 0:
        credit["payments"].append({
            "amount": paid_amount,
            "note": "Initial partial payment",
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
    credits.append(credit)
    _write_json(CREDITS_FILE, credits)
    return credit


def add_credit_payment(credit_id, amount, note=""):
    credits = get_credits()
    for c in credits:
        if c["id"] == credit_id:
            c["paid_amount"] = c.get("paid_amount", 0) + amount
            c["balance"] = c["total_amount"] - c["paid_amount"]
            if c["balance"] <= 0:
                c["balance"] = 0
                c["status"] = "cleared"
            c["payments"].append({
                "amount": amount,
                "note": note,
                "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            })
            break
    _write_json(CREDITS_FILE, credits)
    _add_cash_book_entry("credit_collection", amount, f"Credit payment from ID {credit_id}: {note}")


def get_pending_credits():
    credits = get_credits()
    return [c for c in credits if c["status"] == "pending"]


def add_items_to_credit(credit_id, new_items, additional_amount):
    credits = get_credits()
    for c in credits:
        if c["id"] == credit_id:
            existing_items = c.get("items", [])
            existing_items.extend(new_items)
            c["items"] = existing_items
            c["total_amount"] = c["total_amount"] + additional_amount
            c["balance"] = c["total_amount"] - c["paid_amount"]
            if c["balance"] <= 0:
                c["balance"] = 0
                c["status"] = "cleared"
            else:
                c["status"] = "pending"
            break
    _write_json(CREDITS_FILE, credits)


def delete_credit(credit_id):
    credits = get_credits()
    credits = [c for c in credits if c["id"] != credit_id]
    _write_json(CREDITS_FILE, credits)


# ---------- Backup ----------

def create_backup():
    backup_dir = os.path.join(DATA_DIR, "backups")
    os.makedirs(backup_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(backup_dir, f"backup_{ts}")
    os.makedirs(backup_path, exist_ok=True)
    for f in os.listdir(DATA_DIR):
        if f.endswith(".json"):
            shutil.copy2(os.path.join(DATA_DIR, f), os.path.join(backup_path, f))
    return backup_path


def restore_backup(backup_path):
    for f in os.listdir(backup_path):
        if f.endswith(".json"):
            shutil.copy2(os.path.join(backup_path, f), os.path.join(DATA_DIR, f))


def list_backups():
    backup_dir = os.path.join(DATA_DIR, "backups")
    if not os.path.exists(backup_dir):
        return []
    result = []
    for name in sorted(os.listdir(backup_dir), reverse=True):
        path = os.path.join(backup_dir, name)
        if os.path.isdir(path):
            # Calculate size
            size = sum(os.path.getsize(os.path.join(path, f)) for f in os.listdir(path) if f.endswith('.json'))
            if size > 1024 * 1024:
                size_str = f"{size / (1024*1024):.1f} MB"
            else:
                size_str = f"{size / 1024:.1f} KB"
            # Parse date from folder name like backup_20261003_194506
            created_at = name.replace("backup_", "")
            if len(created_at) >= 15:
                try:
                    created_at = f"{created_at[:4]}-{created_at[4:6]}-{created_at[6:8]} {created_at[9:11]}:{created_at[11:13]}:{created_at[13:15]}"
                except Exception:
                    pass
            result.append({
                "id": name,
                "filename": name,
                "created_at": created_at,
                "size": size_str,
            })
    return result


# ---------- Users / Auth ----------

def get_users():
    users = _read_json(USERS_FILE)
    if not users:
        admin = {
            "id": 1,
            "username": "admin",
            "password": _hash_password("admin123"),
            "role": "admin",
            "name": "Administrator",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        users = [admin]
        _write_json(USERS_FILE, users)
    return users


def add_user(username, password, role, name):
    users = get_users()
    if any(u["username"] == username for u in users):
        return None
    user = {
        "id": _next_id(users),
        "username": username,
        "password": _hash_password(password),
        "role": role,
        "name": name,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    users.append(user)
    _write_json(USERS_FILE, users)
    return user


def authenticate_user(username, password):
    users = get_users()
    hashed = _hash_password(password)
    for u in users:
        if u["username"] == username:
            if u["password"] == hashed:
                return u
            # Migration: accept plaintext match and upgrade
            if u["password"] == password:
                u["password"] = hashed
                _write_json(USERS_FILE, users)
                return u
    return None


def update_user(user_id, updates):
    users = get_users()
    for u in users:
        if u["id"] == user_id:
            u.update(updates)
            break
    _write_json(USERS_FILE, users)


def delete_user(user_id):
    users = get_users()
    users = [u for u in users if u["id"] != user_id]
    _write_json(USERS_FILE, users)


# ---------- Cash Counter (Shifts) ----------

def get_cash_counters():
    return _read_json(CASH_COUNTER_FILE)


def open_cash_counter(user_name, opening_balance):
    counters = get_cash_counters()
    counter = {
        "id": _next_id(counters),
        "user_name": user_name,
        "opening_balance": opening_balance,
        "closing_balance": None,
        "cash_sales": 0,
        "cash_expenses": 0,
        "cash_in": 0,
        "cash_out": 0,
        "status": "open",
        "opened_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "closed_at": None,
    }
    counters.append(counter)
    _write_json(CASH_COUNTER_FILE, counters)
    return counter


def close_cash_counter(counter_id, closing_balance):
    counters = get_cash_counters()
    for c in counters:
        if c["id"] == counter_id:
            c["closing_balance"] = closing_balance
            c["status"] = "closed"
            c["closed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            break
    _write_json(CASH_COUNTER_FILE, counters)


def get_open_counter():
    counters = get_cash_counters()
    for c in reversed(counters):
        if c["status"] == "open":
            return c
    return None


def update_counter_totals(counter_id, cash_sales=0, cash_expenses=0, cash_in=0, cash_out=0):
    counters = get_cash_counters()
    for c in counters:
        if c["id"] == counter_id:
            c["cash_sales"] = c.get("cash_sales", 0) + cash_sales
            c["cash_expenses"] = c.get("cash_expenses", 0) + cash_expenses
            c["cash_in"] = c.get("cash_in", 0) + cash_in
            c["cash_out"] = c.get("cash_out", 0) + cash_out
            break
    _write_json(CASH_COUNTER_FILE, counters)


# ---------- Wastage ----------

def get_wastage():
    return _read_json(WASTAGE_FILE)


def add_wastage(product_id, product_name, qty, unit, reason=""):
    wastage = get_wastage()
    entry = {
        "id": _next_id(wastage),
        "product_id": product_id,
        "product_name": product_name,
        "qty": qty,
        "unit": unit,
        "reason": reason,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    wastage.append(entry)
    _write_json(WASTAGE_FILE, wastage)
    update_stock(product_id, -qty, "wastage")
    return entry


# ---------- Bill Search ----------

def search_bills(query="", date_from=None, date_to=None, customer=None, bill_type=None):
    bills = get_bills()
    results = []
    for b in bills:
        if query:
            q = query.lower()
            if not (q in b.get("bill_number", "").lower() or
                    q in b.get("customer_name", "").lower()):
                continue
        if date_from and b["created_at"][:10] < date_from:
            continue
        if date_to and b["created_at"][:10] > date_to:
            continue
        if customer and b.get("customer_name", "") != customer:
            continue
        if bill_type and b.get("bill_type", "sales") != bill_type:
            continue
        results.append(b)
    return results


# ---------- Audit Trail ----------

def add_audit_log(action, details="", user="system"):
    logs = _read_json(AUDIT_LOG_FILE)
    logs.append({
        "id": _next_id(logs),
        "action": action,
        "details": details,
        "user": user,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    _write_json(AUDIT_LOG_FILE, logs)


def get_audit_logs(limit=100, action_filter=None):
    logs = _read_json(AUDIT_LOG_FILE)
    if action_filter:
        logs = [l for l in logs if l.get("action") == action_filter]
    return sorted(logs, key=lambda x: x.get("timestamp", ""), reverse=True)[:limit]


# ---------- Quotations / Estimates ----------

def get_quotations():
    return _read_json(QUOTATIONS_FILE)


def add_quotation(customer_name, customer_phone, items, subtotal, discount=0,
                  grand_total=0, validity_days=30, notes="", terms=""):
    quots = get_quotations()
    quot = {
        "id": _next_id(quots),
        "quote_number": f"QT-{_next_id(quots):05d}",
        "customer_name": customer_name,
        "customer_phone": customer_phone,
        "items": items,
        "subtotal": subtotal,
        "discount": discount,
        "grand_total": grand_total if grand_total else subtotal - discount,
        "validity_days": validity_days,
        "notes": notes,
        "terms": terms,
        "status": "draft",  # draft, sent, accepted, rejected, expired, converted
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "valid_until": (datetime.now() + timedelta(days=validity_days)).strftime("%Y-%m-%d"),
        "converted_to": None,  # invoice number if converted
    }
    quots.append(quot)
    _write_json(QUOTATIONS_FILE, quots)
    add_audit_log("quotation_created", f"Quotation {quot['quote_number']} created for {customer_name}")
    return quot


def update_quotation(quot_id, updates):
    quots = get_quotations()
    for q in quots:
        if q["id"] == quot_id:
            q.update(updates)
            break
    _write_json(QUOTATIONS_FILE, quots)


def update_quotation_status(quot_id, status):
    quots = get_quotations()
    for q in quots:
        if q["id"] == quot_id:
            q["status"] = status
            break
    _write_json(QUOTATIONS_FILE, quots)
    add_audit_log("quotation_status", f"Quotation ID {quot_id} status changed to {status}")


def delete_quotation(quot_id):
    quots = get_quotations()
    quots = [q for q in quots if q["id"] != quot_id]
    _write_json(QUOTATIONS_FILE, quots)


def convert_quotation_to_invoice(quot_id):
    """Convert accepted quotation to invoice. Returns the new invoice."""
    quots = get_quotations()
    quot = next((q for q in quots if q["id"] == quot_id), None)
    if not quot:
        return None
    invoice = add_invoice(
        customer_name=quot["customer_name"],
        customer_phone=quot.get("customer_phone", ""),
        items=quot["items"],
        subtotal=quot["subtotal"],
        discount=quot.get("discount", 0),
        grand_total=quot["grand_total"],
        notes=quot.get("notes", ""),
        terms=quot.get("terms", ""),
        reference=quot["quote_number"],
    )
    quot["status"] = "converted"
    quot["converted_to"] = invoice["invoice_number"]
    _write_json(QUOTATIONS_FILE, quots)
    add_audit_log("quotation_converted", f"Quotation {quot['quote_number']} converted to Invoice {invoice['invoice_number']}")
    return invoice


# ---------- Invoices ----------

def get_invoices():
    return _read_json(INVOICES_FILE)


def add_invoice(customer_name, customer_phone="", customer_email="", items=None,
                subtotal=0, discount=0, grand_total=0, payment_terms=30,
                notes="", terms="", reference="", due_date=None,
                cgst=0, sgst=0, igst=0, customer_gstin="", place_of_supply="",
                hsn_summary=None):
    invoices = get_invoices()
    inv = {
        "id": _next_id(invoices),
        "invoice_number": f"INV-{_next_id(invoices):05d}",
        "customer_name": customer_name,
        "customer_phone": customer_phone,
        "customer_email": customer_email,
        "items": items or [],
        "subtotal": subtotal,
        "discount": discount,
        "cgst": cgst,
        "sgst": sgst,
        "igst": igst,
        "customer_gstin": customer_gstin,
        "place_of_supply": place_of_supply,
        "hsn_summary": hsn_summary or [],
        "grand_total": grand_total if grand_total else subtotal - discount,
        "amount_paid": 0,
        "balance_due": grand_total if grand_total else subtotal - discount,
        "payment_terms": payment_terms,
        "due_date": due_date or (datetime.now() + timedelta(days=payment_terms)).strftime("%Y-%m-%d"),
        "notes": notes,
        "terms": terms,
        "reference": reference,
        "status": "draft",  # draft, sent, viewed, partially_paid, paid, overdue, cancelled, disputed
        "payment_status": "unpaid",  # unpaid, partial, paid, overpaid, refunded
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "sent_at": None,
        "paid_at": None,
        "cancelled_at": None,
        "cancel_reason": "",
    }
    invoices.append(inv)
    _write_json(INVOICES_FILE, invoices)
    add_audit_log("invoice_created", f"Invoice {inv['invoice_number']} created for {customer_name}, amount: {grand_total}")
    return inv


def update_invoice(inv_id, updates):
    invoices = get_invoices()
    for inv in invoices:
        if inv["id"] == inv_id:
            inv.update(updates)
            break
    _write_json(INVOICES_FILE, invoices)


def update_invoice_status(inv_id, status):
    invoices = get_invoices()
    for inv in invoices:
        if inv["id"] == inv_id:
            inv["status"] = status
            if status == "cancelled":
                inv["cancelled_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            break
    _write_json(INVOICES_FILE, invoices)
    add_audit_log("invoice_status", f"Invoice ID {inv_id} status changed to {status}")


def delete_invoice(inv_id):
    invoices = get_invoices()
    invoices = [i for i in invoices if i["id"] != inv_id]
    _write_json(INVOICES_FILE, invoices)


def get_overdue_invoices():
    invoices = get_invoices()
    today = datetime.now().strftime("%Y-%m-%d")
    return [inv for inv in invoices if inv.get("due_date", "") < today
            and inv.get("payment_status") in ("unpaid", "partial")
            and inv.get("status") not in ("cancelled", "draft")]


def get_invoice_aging():
    """Returns aging buckets: current, 1-30, 31-60, 61-90, 90+ days."""
    invoices = get_invoices()
    today = datetime.now()
    aging = {"current": 0, "1_30": 0, "31_60": 0, "61_90": 0, "over_90": 0}
    for inv in invoices:
        if inv.get("payment_status") in ("unpaid", "partial") and inv.get("status") not in ("cancelled", "draft"):
            balance = inv.get("balance_due", 0)
            due = inv.get("due_date", "")
            if not due:
                aging["current"] += balance
                continue
            try:
                due_dt = datetime.strptime(due, "%Y-%m-%d")
                days_overdue = (today - due_dt).days
                if days_overdue <= 0:
                    aging["current"] += balance
                elif days_overdue <= 30:
                    aging["1_30"] += balance
                elif days_overdue <= 60:
                    aging["31_60"] += balance
                elif days_overdue <= 90:
                    aging["61_90"] += balance
                else:
                    aging["over_90"] += balance
            except Exception:
                aging["current"] += balance
    return aging


# ---------- Credit Notes ----------

def get_credit_notes():
    return _read_json(CREDIT_NOTES_FILE)


def add_credit_note(invoice_number, customer_name, items, amount, reason=""):
    notes = get_credit_notes()
    cn = {
        "id": _next_id(notes),
        "credit_note_number": f"CN-{_next_id(notes):05d}",
        "invoice_number": invoice_number,
        "customer_name": customer_name,
        "items": items,
        "amount": amount,
        "reason": reason,
        "status": "issued",  # issued, applied, refunded, cancelled
        "applied_to": None,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    notes.append(cn)
    _write_json(CREDIT_NOTES_FILE, notes)
    add_audit_log("credit_note_created", f"Credit Note {cn['credit_note_number']} for {invoice_number}, amount: {amount}")
    return cn


def update_credit_note_status(cn_id, status, applied_to=None):
    notes = get_credit_notes()
    for cn in notes:
        if cn["id"] == cn_id:
            cn["status"] = status
            if applied_to:
                cn["applied_to"] = applied_to
            break
    _write_json(CREDIT_NOTES_FILE, notes)


# ---------- Debit Notes ----------

def get_debit_notes():
    return _read_json(DEBIT_NOTES_FILE)


def add_debit_note(invoice_number, customer_name, items, amount, reason=""):
    notes = get_debit_notes()
    dn = {
        "id": _next_id(notes),
        "debit_note_number": f"DN-{_next_id(notes):05d}",
        "invoice_number": invoice_number,
        "customer_name": customer_name,
        "items": items,
        "amount": amount,
        "reason": reason,
        "status": "issued",  # issued, applied, cancelled
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    notes.append(dn)
    _write_json(DEBIT_NOTES_FILE, notes)
    add_audit_log("debit_note_created", f"Debit Note {dn['debit_note_number']} for {invoice_number}, amount: {amount}")
    return dn


# ---------- Payments ----------

def get_payments():
    return _read_json(PAYMENTS_FILE)


def add_payment(invoice_number="", customer_name="", amount=0, payment_method="Cash",
                reference="", note="", payment_type="receipt"):
    """payment_type: receipt (money in), disbursement (money out), refund, advance"""
    payments = get_payments()
    pmt = {
        "id": _next_id(payments),
        "payment_number": f"PMT-{_next_id(payments):05d}",
        "invoice_number": invoice_number,
        "customer_name": customer_name,
        "amount": amount,
        "payment_method": payment_method,
        "reference": reference,
        "note": note,
        "payment_type": payment_type,
        "status": "completed",  # completed, pending, failed, reversed
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    payments.append(pmt)
    _write_json(PAYMENTS_FILE, payments)

    # Update invoice if linked
    if invoice_number and payment_type == "receipt":
        invoices = get_invoices()
        for inv in invoices:
            if inv["invoice_number"] == invoice_number:
                inv["amount_paid"] = inv.get("amount_paid", 0) + amount
                inv["balance_due"] = inv["grand_total"] - inv["amount_paid"]
                if inv["balance_due"] <= 0:
                    inv["balance_due"] = 0
                    inv["payment_status"] = "paid"
                    inv["status"] = "paid"
                    inv["paid_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                else:
                    inv["payment_status"] = "partial"
                    inv["status"] = "partially_paid"
                break
        _write_json(INVOICES_FILE, invoices)

    # Add to cash book
    cash_amount = amount if payment_type in ("receipt", "advance") else -amount
    _add_cash_book_entry(payment_type, cash_amount, f"Payment {pmt['payment_number']}: {note or invoice_number}")
    add_audit_log("payment_recorded", f"Payment {pmt['payment_number']} of {amount} via {payment_method} for {invoice_number or customer_name}")
    return pmt


def get_customer_payments(customer_name):
    payments = get_payments()
    return [p for p in payments if p.get("customer_name") == customer_name]


def get_invoice_payments(invoice_number):
    payments = get_payments()
    return [p for p in payments if p.get("invoice_number") == invoice_number]


# ---------- Chart of Accounts ----------

DEFAULT_ACCOUNTS = [
    {"code": 1000, "name": "Cash", "account_type": "asset", "parent_code": None, "description": "Cash on hand"},
    {"code": 1010, "name": "Bank", "account_type": "asset", "parent_code": None, "description": "Bank accounts"},
    {"code": 1100, "name": "Accounts Receivable", "account_type": "asset", "parent_code": None, "description": "Money owed by customers"},
    {"code": 1200, "name": "Inventory", "account_type": "asset", "parent_code": None, "description": "Stock inventory value"},
    {"code": 2000, "name": "Accounts Payable", "account_type": "liability", "parent_code": None, "description": "Money owed to suppliers"},
    {"code": 2100, "name": "Sales Tax Payable", "account_type": "liability", "parent_code": None, "description": "Collected sales tax to be remitted"},
    {"code": 3000, "name": "Owner's Equity", "account_type": "equity", "parent_code": None, "description": "Owner investment in business"},
    {"code": 3100, "name": "Retained Earnings", "account_type": "equity", "parent_code": None, "description": "Accumulated profits retained"},
    {"code": 4000, "name": "Sales Revenue", "account_type": "income", "parent_code": None, "description": "Revenue from grocery sales"},
    {"code": 4100, "name": "Other Income", "account_type": "income", "parent_code": None, "description": "Miscellaneous income"},
    {"code": 5000, "name": "Cost of Goods Sold", "account_type": "expense", "parent_code": None, "description": "Cost of products sold"},
    {"code": 5100, "name": "Rent", "account_type": "expense", "parent_code": None, "description": "Store rent expense"},
    {"code": 5200, "name": "Utilities", "account_type": "expense", "parent_code": None, "description": "Electricity, water, internet"},
    {"code": 5300, "name": "Salaries", "account_type": "expense", "parent_code": None, "description": "Employee salaries and wages"},
    {"code": 5400, "name": "Marketing", "account_type": "expense", "parent_code": None, "description": "Advertising and promotions"},
    {"code": 5500, "name": "Office Supplies", "account_type": "expense", "parent_code": None, "description": "Office and store supplies"},
    {"code": 5900, "name": "Misc Expense", "account_type": "expense", "parent_code": None, "description": "Miscellaneous expenses"},
]

EXPENSE_CATEGORY_ACCOUNT_MAP = {
    "Rent": 5100,
    "Utilities": 5200,
    "Salary/Wages": 5300,
    "Marketing": 5400,
    "Office": 5500,
}


def _init_default_accounts():
    """Initialize chart of accounts with defaults if empty."""
    accounts = _read_json(CHART_OF_ACCOUNTS_FILE)
    if accounts:
        return accounts
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for i, acct in enumerate(DEFAULT_ACCOUNTS, start=1):
        accounts.append({
            "id": i,
            "code": acct["code"],
            "name": acct["name"],
            "account_type": acct["account_type"],
            "parent_code": acct["parent_code"],
            "description": acct["description"],
            "is_active": True,
            "created_at": now,
        })
    _write_json(CHART_OF_ACCOUNTS_FILE, accounts)
    add_audit_log("chart_of_accounts_initialized", "Default chart of accounts created with 17 accounts")
    return accounts


def get_chart_of_accounts():
    accounts = _read_json(CHART_OF_ACCOUNTS_FILE)
    if not accounts:
        accounts = _init_default_accounts()
    return accounts


def add_account(code, name, account_type, parent_code=None, description=""):
    valid_types = ("asset", "liability", "equity", "income", "expense")
    if account_type not in valid_types:
        raise ValueError(f"account_type must be one of {valid_types}")
    accounts = get_chart_of_accounts()
    # Check duplicate code
    for acct in accounts:
        if acct["code"] == code:
            raise ValueError(f"Account code {code} already exists")
    account = {
        "id": _next_id(accounts),
        "code": code,
        "name": name,
        "account_type": account_type,
        "parent_code": parent_code,
        "description": description,
        "is_active": True,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    accounts.append(account)
    _write_json(CHART_OF_ACCOUNTS_FILE, accounts)
    add_audit_log("account_added", f"Account {code} - {name} ({account_type}) added")
    return account


def update_account(account_id, updates):
    accounts = get_chart_of_accounts()
    for acct in accounts:
        if acct["id"] == account_id:
            acct.update(updates)
            break
    _write_json(CHART_OF_ACCOUNTS_FILE, accounts)
    add_audit_log("account_updated", f"Account ID {account_id} updated")


def delete_account(account_id):
    accounts = get_chart_of_accounts()
    # Check if any journal entries reference this account
    target = None
    for acct in accounts:
        if acct["id"] == account_id:
            target = acct
            break
    if not target:
        raise ValueError(f"Account ID {account_id} not found")
    entries = _read_json(JOURNAL_ENTRIES_FILE)
    for entry in entries:
        for line in entry.get("lines", []):
            if line.get("account_code") == target["code"]:
                raise ValueError(f"Cannot delete account {target['code']} - {target['name']}: referenced by journal entry {entry.get('entry_number')}")
    accounts = [a for a in accounts if a["id"] != account_id]
    _write_json(CHART_OF_ACCOUNTS_FILE, accounts)
    add_audit_log("account_deleted", f"Account {target['code']} - {target['name']} deleted")


def get_account_by_code(code):
    accounts = get_chart_of_accounts()
    code_str = str(code)
    for acct in accounts:
        if str(acct["code"]) == code_str:
            return acct
    return None


# ---------- Journal Entries (Double-Entry) ----------

def get_journal_entries(status=None, from_date=None, to_date=None):
    entries = _read_json(JOURNAL_ENTRIES_FILE)
    if status:
        entries = [e for e in entries if e.get("status") == status]
    if from_date:
        entries = [e for e in entries if e.get("date", "") >= from_date]
    if to_date:
        entries = [e for e in entries if e.get("date", "") <= to_date]
    return entries


def add_journal_entry(date, description, lines, reference="", entry_type="manual", status="posted"):
    # Validate debits == credits
    total_debit = round(sum(l.get("debit", 0) for l in lines), 2)
    total_credit = round(sum(l.get("credit", 0) for l in lines), 2)
    if total_debit != total_credit:
        raise ValueError(f"Total debits ({total_debit}) must equal total credits ({total_credit})")
    if total_debit == 0:
        raise ValueError("Journal entry must have non-zero amounts")

    entries = _read_json(JOURNAL_ENTRIES_FILE)
    # Enrich lines with account names
    accounts = get_chart_of_accounts()
    acct_map = {a["code"]: a["name"] for a in accounts}
    enriched_lines = []
    for line in lines:
        enriched_lines.append({
            "account_code": line["account_code"],
            "account_name": line.get("account_name") or acct_map.get(line["account_code"], "Unknown"),
            "debit": round(line.get("debit", 0), 2),
            "credit": round(line.get("credit", 0), 2),
            "description": line.get("description", ""),
        })

    entry = {
        "id": _next_id(entries),
        "entry_number": f"JE-{_next_id(entries):05d}",
        "date": date,
        "description": description,
        "reference": reference,
        "entry_type": entry_type,
        "status": status,
        "lines": enriched_lines,
        "total_debit": total_debit,
        "total_credit": total_credit,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "created_by": "system",
    }
    entries.append(entry)
    _write_json(JOURNAL_ENTRIES_FILE, entries)
    add_audit_log("journal_entry_created", f"{entry['entry_number']}: {description} (Debit: {total_debit}, Credit: {total_credit})")
    return entry


def void_journal_entry(entry_id):
    entries = _read_json(JOURNAL_ENTRIES_FILE)
    for entry in entries:
        if entry["id"] == entry_id:
            entry["status"] = "void"
            entry["voided_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            add_audit_log("journal_entry_voided", f"{entry['entry_number']} voided")
            break
    _write_json(JOURNAL_ENTRIES_FILE, entries)


def get_account_ledger(account_code, from_date=None, to_date=None):
    entries = get_journal_entries(status="posted", from_date=from_date, to_date=to_date)
    ledger = []
    running_balance = 0
    account_code_str = str(account_code)
    for entry in sorted(entries, key=lambda e: e.get("date", "")):
        for line in entry.get("lines", []):
            if str(line.get("account_code")) == account_code_str:
                debit = line.get("debit", 0)
                credit = line.get("credit", 0)
                # Assets & Expenses: debit increases, credit decreases
                # Liabilities, Equity & Income: credit increases, debit decreases
                acct = get_account_by_code(account_code)
                if acct and acct["account_type"] in ("asset", "expense"):
                    running_balance += debit - credit
                else:
                    running_balance += credit - debit
                ledger.append({
                    "date": entry.get("date"),
                    "entry_number": entry.get("entry_number"),
                    "description": entry.get("description"),
                    "reference": entry.get("reference"),
                    "debit": debit,
                    "credit": credit,
                    "balance": round(running_balance, 2),
                })
    return ledger


def get_trial_balance(as_of_date=None):
    entries = _read_json(JOURNAL_ENTRIES_FILE)
    entries = [e for e in entries if e.get("status") == "posted"]
    if as_of_date:
        entries = [e for e in entries if e.get("date", "") <= as_of_date]

    # Accumulate totals per account code (normalize to string)
    totals = {}
    for entry in entries:
        for line in entry.get("lines", []):
            code = str(line.get("account_code", ""))
            if code not in totals:
                totals[code] = {"debit_total": 0, "credit_total": 0}
            totals[code]["debit_total"] += line.get("debit", 0)
            totals[code]["credit_total"] += line.get("credit", 0)

    # Build result with account info
    accounts = get_chart_of_accounts()
    acct_info = {}
    for a in accounts:
        acct_info[str(a["code"])] = a
        acct_info[a["code"]] = a
    result = {}
    for code, vals in totals.items():
        info = acct_info.get(code, acct_info.get(str(code), {}))
        debit_total = round(vals["debit_total"], 2)
        credit_total = round(vals["credit_total"], 2)
        balance = round(debit_total - credit_total, 2)
        result[str(code)] = {
            "name": info.get("name", "Unknown"),
            "type": info.get("account_type", "unknown"),
            "debit_total": debit_total,
            "credit_total": credit_total,
            "balance": balance,
        }
    return result


# ---------- Auto Journal Entry Helpers ----------

def create_sale_journal_entry(bill_data):
    """Auto-create journal entries for a sale/bill.
    DR: Cash/Bank/Accounts Receivable (total amount)
    CR: Sales Revenue (total amount)
    DR: Cost of Goods Sold (cost of items)
    CR: Inventory (cost of items)
    """
    total = bill_data.get("total_amount") or bill_data.get("grand_total", 0)
    payment_method = bill_data.get("payment_method", "Cash")
    bill_number = bill_data.get("bill_number", "")
    customer_name = bill_data.get("customer_name", "")
    description = f"Sale - {bill_number} to {customer_name}"

    # Determine debit account based on payment method
    if payment_method in ("Cash", "UPI"):
        debit_code = 1000  # Cash
    elif payment_method in ("Credit", "credit"):
        debit_code = 1100  # Accounts Receivable
    else:
        debit_code = 1010  # Bank

    lines = [
        {"account_code": debit_code, "debit": total, "credit": 0, "description": f"Payment via {payment_method}"},
        {"account_code": 4000, "debit": 0, "credit": total, "description": f"Sales revenue - {bill_number}"},
    ]

    # Calculate COGS from items if available
    cogs = 0
    for item in bill_data.get("items", []):
        purchase_price = item.get("purchase_price", 0)
        qty = item.get("qty", 0)
        cogs += purchase_price * qty
    if cogs > 0:
        cogs = round(cogs, 2)
        lines.append({"account_code": 5000, "debit": cogs, "credit": 0, "description": "Cost of goods sold"})
        lines.append({"account_code": 1200, "debit": 0, "credit": cogs, "description": "Inventory reduction"})

    entry = add_journal_entry(
        date=bill_data.get("created_at", datetime.now().strftime("%Y-%m-%d"))[:10],
        description=description,
        lines=lines,
        reference=bill_number,
        entry_type="auto",
        status="posted",
    )
    return entry


def create_expense_journal_entry(expense_data):
    """Auto-create journal entry for an expense.
    DR: Expense account (mapped from category)
    CR: Cash/Bank
    """
    amount = expense_data.get("amount", 0)
    category = expense_data.get("category", "")
    title = expense_data.get("title", "")
    description = f"Expense - {title} ({category})"

    # Map category to account code
    expense_code = EXPENSE_CATEGORY_ACCOUNT_MAP.get(category, 5900)
    payment_method = expense_data.get("payment_method", "Cash")
    credit_code = 1000 if payment_method in ("Cash", "UPI") else 1010

    lines = [
        {"account_code": expense_code, "debit": amount, "credit": 0, "description": title},
        {"account_code": credit_code, "debit": 0, "credit": amount, "description": f"Paid for {title}"},
    ]

    entry = add_journal_entry(
        date=expense_data.get("created_at", datetime.now().strftime("%Y-%m-%d"))[:10],
        description=description,
        lines=lines,
        reference=expense_data.get("id", ""),
        entry_type="auto",
        status="posted",
    )
    return entry


def create_payment_received_journal_entry(payment_data):
    """Auto-create journal entry for a payment received.
    DR: Cash/Bank
    CR: Accounts Receivable
    """
    amount = payment_data.get("amount", 0)
    payment_method = payment_data.get("payment_method", "Cash")
    payment_number = payment_data.get("payment_number", "")
    invoice_number = payment_data.get("invoice_number", "")
    customer_name = payment_data.get("customer_name", "")
    description = f"Payment received - {payment_number} from {customer_name}"

    debit_code = 1000 if payment_method in ("Cash", "UPI") else 1010

    lines = [
        {"account_code": debit_code, "debit": amount, "credit": 0, "description": f"Payment via {payment_method}"},
        {"account_code": 1100, "debit": 0, "credit": amount, "description": f"Receivable cleared - {invoice_number}"},
    ]

    entry = add_journal_entry(
        date=payment_data.get("created_at", datetime.now().strftime("%Y-%m-%d"))[:10],
        description=description,
        lines=lines,
        reference=invoice_number or payment_number,
        entry_type="auto",
        status="posted",
    )
    return entry


def create_purchase_journal_entry(purchase_data):
    """Auto-create journal entry for a purchase/stock purchase.
    DR: Inventory
    CR: Cash/Accounts Payable
    """
    total = purchase_data.get("total_amount") or purchase_data.get("grand_total", 0)
    supplier_name = purchase_data.get("supplier_name", "")
    purchase_id = purchase_data.get("purchase_number", purchase_data.get("id", ""))
    payment_status = purchase_data.get("payment_status", "paid")
    description = f"Purchase from {supplier_name} - {purchase_id}"

    # If paid, credit Cash/Bank; if unpaid, credit Accounts Payable
    if payment_status in ("paid", "cash"):
        credit_code = 1000  # Cash
    else:
        credit_code = 2000  # Accounts Payable

    lines = [
        {"account_code": 1200, "debit": total, "credit": 0, "description": f"Inventory from {supplier_name}"},
        {"account_code": credit_code, "debit": 0, "credit": total, "description": f"Purchase payment - {purchase_id}"},
    ]

    entry = add_journal_entry(
        date=purchase_data.get("created_at", datetime.now().strftime("%Y-%m-%d"))[:10],
        description=description,
        lines=lines,
        reference=str(purchase_id),
        entry_type="auto",
        status="posted",
    )
    return entry


# ---------- Bank Accounts & Transactions ----------

def get_bank_accounts():
    return _read_json(BANK_ACCOUNTS_FILE)


def add_bank_account(name, bank_name, account_number, ifsc="", balance=0, account_type="savings"):
    accounts = get_bank_accounts()
    # Check duplicate account number
    for acct in accounts:
        if acct["account_number"] == account_number:
            raise ValueError(f"Bank account {account_number} already exists")
    ba = {
        "id": _next_id(accounts),
        "name": name,
        "bank_name": bank_name,
        "account_number": account_number,
        "ifsc": ifsc,
        "balance": balance,
        "account_type": account_type,
        "is_active": True,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    accounts.append(ba)
    _write_json(BANK_ACCOUNTS_FILE, accounts)
    add_audit_log("bank_account_added", f"Bank account '{name}' at {bank_name} (****{account_number[-4:]}) added")
    return ba


def update_bank_account(ba_id, updates):
    accounts = get_bank_accounts()
    for acct in accounts:
        if acct["id"] == ba_id:
            acct.update(updates)
            break
    _write_json(BANK_ACCOUNTS_FILE, accounts)
    add_audit_log("bank_account_updated", f"Bank account ID {ba_id} updated")


def get_bank_transactions(bank_account_id=None, from_date=None, to_date=None, reconciled=None):
    txns = _read_json(BANK_TRANSACTIONS_FILE)
    if bank_account_id is not None:
        txns = [t for t in txns if t.get("bank_account_id") == bank_account_id]
    if from_date:
        txns = [t for t in txns if t.get("date", "") >= from_date]
    if to_date:
        txns = [t for t in txns if t.get("date", "") <= to_date]
    if reconciled is not None:
        txns = [t for t in txns if t.get("reconciled") == reconciled]
    return txns


def add_bank_transaction(bank_account_id, date, description, amount, txn_type, reference=""):
    valid_types = ("deposit", "withdrawal", "transfer")
    if txn_type not in valid_types:
        raise ValueError(f"txn_type must be one of {valid_types}")

    txns = _read_json(BANK_TRANSACTIONS_FILE)
    txn = {
        "id": _next_id(txns),
        "bank_account_id": bank_account_id,
        "date": date,
        "description": description,
        "amount": amount,
        "txn_type": txn_type,
        "reference": reference,
        "reconciled": False,
        "journal_entry_id": None,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    txns.append(txn)
    _write_json(BANK_TRANSACTIONS_FILE, txns)

    # Update bank account balance
    accounts = get_bank_accounts()
    for acct in accounts:
        if acct["id"] == bank_account_id:
            if txn_type == "deposit":
                acct["balance"] = round(acct.get("balance", 0) + amount, 2)
            elif txn_type == "withdrawal":
                acct["balance"] = round(acct.get("balance", 0) - amount, 2)
            break
    _write_json(BANK_ACCOUNTS_FILE, accounts)

    add_audit_log("bank_transaction_added", f"Bank txn: {txn_type} of {amount} on account {bank_account_id} - {description}")
    return txn


def reconcile_transaction(txn_id, journal_entry_id=None):
    txns = _read_json(BANK_TRANSACTIONS_FILE)
    for txn in txns:
        if txn["id"] == txn_id:
            txn["reconciled"] = True
            txn["journal_entry_id"] = journal_entry_id
            txn["reconciled_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            add_audit_log("bank_transaction_reconciled", f"Bank txn ID {txn_id} reconciled (JE: {journal_entry_id})")
            break
    _write_json(BANK_TRANSACTIONS_FILE, txns)


def get_reconciliation_summary(bank_account_id):
    # Bank balance from bank account record
    accounts = get_bank_accounts()
    bank_balance = 0
    for acct in accounts:
        if acct["id"] == bank_account_id:
            bank_balance = acct.get("balance", 0)
            break

    # Book balance from reconciled transactions
    txns = get_bank_transactions(bank_account_id=bank_account_id)
    book_balance = 0
    unreconciled_count = 0
    for txn in txns:
        if txn.get("reconciled"):
            if txn["txn_type"] == "deposit":
                book_balance += txn.get("amount", 0)
            elif txn["txn_type"] == "withdrawal":
                book_balance -= txn.get("amount", 0)
        else:
            unreconciled_count += 1

    return {
        "bank_balance": round(bank_balance, 2),
        "book_balance": round(book_balance, 2),
        "unreconciled_count": unreconciled_count,
        "difference": round(bank_balance - book_balance, 2),
    }


# ---------- Recurring Invoices ----------

def get_recurring_invoices():
    return _read_json(RECURRING_INVOICES_FILE)


def add_recurring_invoice(customer_name, customer_phone, items, subtotal, discount,
                          grand_total, frequency, next_date, end_date=None, notes=""):
    valid_frequencies = ("weekly", "biweekly", "monthly", "quarterly", "yearly")
    if frequency not in valid_frequencies:
        raise ValueError(f"frequency must be one of {valid_frequencies}")

    invoices = get_recurring_invoices()
    ri = {
        "id": _next_id(invoices),
        "customer_name": customer_name,
        "customer_phone": customer_phone,
        "items": items,
        "subtotal": subtotal,
        "discount": discount,
        "grand_total": grand_total,
        "frequency": frequency,
        "next_date": next_date,
        "end_date": end_date,
        "notes": notes,
        "status": "active",  # active, paused, completed
        "invoices_generated": 0,
        "last_generated": None,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    invoices.append(ri)
    _write_json(RECURRING_INVOICES_FILE, invoices)
    add_audit_log("recurring_invoice_created", f"Recurring invoice for {customer_name}, {frequency}, next: {next_date}")
    return ri


def update_recurring_invoice(ri_id, updates):
    invoices = get_recurring_invoices()
    for ri in invoices:
        if ri["id"] == ri_id:
            ri.update(updates)
            break
    _write_json(RECURRING_INVOICES_FILE, invoices)
    add_audit_log("recurring_invoice_updated", f"Recurring invoice ID {ri_id} updated")


def delete_recurring_invoice(ri_id):
    invoices = get_recurring_invoices()
    invoices = [ri for ri in invoices if ri["id"] != ri_id]
    _write_json(RECURRING_INVOICES_FILE, invoices)
    add_audit_log("recurring_invoice_deleted", f"Recurring invoice ID {ri_id} deleted")


def calculate_next_date(current_date_str, frequency):
    """Calculate the next occurrence date based on frequency."""
    current = datetime.strptime(current_date_str, "%Y-%m-%d")
    if frequency == "weekly":
        next_dt = current + timedelta(weeks=1)
    elif frequency == "biweekly":
        next_dt = current + timedelta(weeks=2)
    elif frequency == "monthly":
        # Add one month
        month = current.month + 1
        year = current.year
        if month > 12:
            month = 1
            year += 1
        day = min(current.day, 28)  # Safe day for all months
        next_dt = current.replace(year=year, month=month, day=day)
    elif frequency == "quarterly":
        # Add three months
        month = current.month + 3
        year = current.year
        while month > 12:
            month -= 12
            year += 1
        day = min(current.day, 28)
        next_dt = current.replace(year=year, month=month, day=day)
    elif frequency == "yearly":
        next_dt = current.replace(year=current.year + 1)
    else:
        next_dt = current + timedelta(days=30)  # Fallback
    return next_dt.strftime("%Y-%m-%d")


def process_recurring_invoices():
    """Check all active recurring invoices and generate invoices for any where next_date <= today."""
    recurring = get_recurring_invoices()
    today = datetime.now().strftime("%Y-%m-%d")
    generated = []

    for ri in recurring:
        if ri.get("status") != "active":
            continue
        if ri.get("end_date") and ri["end_date"] < today:
            ri["status"] = "completed"
            continue
        if ri.get("next_date", "") > today:
            continue

        # Generate invoice
        inv = add_invoice(
            customer_name=ri["customer_name"],
            customer_phone=ri.get("customer_phone", ""),
            items=ri.get("items", []),
            subtotal=ri.get("subtotal", 0),
            discount=ri.get("discount", 0),
            grand_total=ri.get("grand_total", 0),
            notes=ri.get("notes", "") + f" (Recurring - auto-generated)",
            reference=f"RI-{ri['id']:05d}",
        )
        generated.append(inv)

        # Update recurring invoice tracking
        ri["invoices_generated"] = ri.get("invoices_generated", 0) + 1
        ri["last_generated"] = today
        ri["next_date"] = calculate_next_date(ri["next_date"], ri["frequency"])

        # Check if end_date reached after updating next_date
        if ri.get("end_date") and ri["next_date"] > ri["end_date"]:
            ri["status"] = "completed"

    _write_json(RECURRING_INVOICES_FILE, recurring)
    if generated:
        add_audit_log("recurring_invoices_processed", f"Generated {len(generated)} invoice(s) from recurring templates")
    return generated


# ---------- GST Settings ----------

def get_gst_settings():
    """Returns GST configuration for the store."""
    data = _read_json_dict(GST_SETTINGS_FILE)
    if not data:
        data = {
            "gstin": "",
            "state_code": "33",
            "gst_enabled": False,
            "default_gst_rate": 0,
            "place_of_supply": "Tamil Nadu",
        }
        _write_json(GST_SETTINGS_FILE, data)
    return data


def save_gst_settings(settings):
    """Save GST settings."""
    _write_json(GST_SETTINGS_FILE, settings)
    add_audit_log("gst_settings_updated", f"GST settings updated. GSTIN: {settings.get('gstin', '')}, Enabled: {settings.get('gst_enabled', False)}")


# ---------- HSN Code Management ----------

DEFAULT_HSN_CODES = [
    {"code": "1006", "description": "Rice", "gst_rate": 5},
    {"code": "0713", "description": "Dried pulses", "gst_rate": 5},
    {"code": "0910", "description": "Spices", "gst_rate": 5},
    {"code": "1701", "description": "Sugar", "gst_rate": 5},
    {"code": "1101", "description": "Wheat flour", "gst_rate": 0},
    {"code": "0401", "description": "Milk", "gst_rate": 0},
    {"code": "1704", "description": "Sugar confectionery", "gst_rate": 18},
    {"code": "1905", "description": "Bread/bakery", "gst_rate": 5},
    {"code": "2106", "description": "Food preparations", "gst_rate": 18},
    {"code": "1517", "description": "Cooking oil", "gst_rate": 5},
    {"code": "3401", "description": "Soap", "gst_rate": 18},
    {"code": "3402", "description": "Detergent", "gst_rate": 18},
    {"code": "4818", "description": "Tissue/napkins", "gst_rate": 18},
    {"code": "2201", "description": "Water", "gst_rate": 18},
    {"code": "2202", "description": "Beverages", "gst_rate": 28},
    {"code": "8528", "description": "Electronics", "gst_rate": 18},
]


def get_hsn_codes():
    """Returns list of HSN codes. Initializes with common grocery HSN codes if empty."""
    codes = _read_json(HSN_CODES_FILE)
    if not codes:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for i, hsn in enumerate(DEFAULT_HSN_CODES, start=1):
            codes.append({
                "id": i,
                "code": hsn["code"],
                "description": hsn["description"],
                "gst_rate": hsn["gst_rate"],
                "created_at": now,
            })
        _write_json(HSN_CODES_FILE, codes)
    return codes


def add_hsn_code(code, description, gst_rate):
    """Add a custom HSN code."""
    codes = get_hsn_codes()
    hsn = {
        "id": _next_id(codes),
        "code": str(code),
        "description": description,
        "gst_rate": float(gst_rate),
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    codes.append(hsn)
    _write_json(HSN_CODES_FILE, codes)
    add_audit_log("hsn_code_added", f"HSN {code} - {description} ({gst_rate}%) added")
    return hsn


def update_hsn_code(hsn_id, updates):
    """Update an existing HSN code."""
    codes = get_hsn_codes()
    for c in codes:
        if c["id"] == hsn_id:
            c.update(updates)
            break
    _write_json(HSN_CODES_FILE, codes)
    add_audit_log("hsn_code_updated", f"HSN ID {hsn_id} updated")


def delete_hsn_code(hsn_id):
    """Delete an HSN code."""
    codes = get_hsn_codes()
    codes = [c for c in codes if c["id"] != hsn_id]
    _write_json(HSN_CODES_FILE, codes)
    add_audit_log("hsn_code_deleted", f"HSN ID {hsn_id} deleted")


def get_hsn_by_code(code):
    """Lookup HSN by code string."""
    codes = get_hsn_codes()
    for c in codes:
        if c["code"] == str(code):
            return c
    return None


# ---------- GST Calculation Helpers ----------

def calculate_gst(amount, gst_rate, is_inter_state=False):
    """Calculate GST breakdown for a given amount and rate.

    For intra-state: split equally into CGST + SGST.
    For inter-state: full IGST.

    Returns dict with taxable_amount, cgst/sgst/igst rates and amounts, total_gst, total_with_gst.
    """
    amount = float(amount)
    gst_rate = float(gst_rate)
    total_gst = round(amount * gst_rate / 100, 2)

    if is_inter_state:
        return {
            "taxable_amount": round(amount, 2),
            "cgst_rate": 0,
            "cgst_amount": 0,
            "sgst_rate": 0,
            "sgst_amount": 0,
            "igst_rate": gst_rate,
            "igst_amount": total_gst,
            "total_gst": total_gst,
            "total_with_gst": round(amount + total_gst, 2),
        }
    else:
        half_rate = round(gst_rate / 2, 2)
        cgst_amount = round(amount * half_rate / 100, 2)
        sgst_amount = round(total_gst - cgst_amount, 2)  # Avoid rounding mismatch
        return {
            "taxable_amount": round(amount, 2),
            "cgst_rate": half_rate,
            "cgst_amount": cgst_amount,
            "sgst_rate": half_rate,
            "sgst_amount": sgst_amount,
            "igst_rate": 0,
            "igst_amount": 0,
            "total_gst": total_gst,
            "total_with_gst": round(amount + total_gst, 2),
        }


def calculate_invoice_gst(items, discount=0, is_inter_state=False):
    """Calculate GST for an entire invoice.

    Args:
        items: list of dicts with at least {total, gst_rate}
        discount: total discount amount
        is_inter_state: True for IGST, False for CGST+SGST

    Returns dict with items_with_gst, subtotal, discount, taxable_amount,
    total_cgst, total_sgst, total_igst, total_gst, grand_total.
    """
    subtotal = sum(float(item.get("total", 0)) for item in items)
    discount = float(discount)
    taxable_amount = round(subtotal - discount, 2)

    # Distribute discount proportionally across items
    items_with_gst = []
    total_cgst = 0
    total_sgst = 0
    total_igst = 0
    total_gst = 0

    for item in items:
        item_total = float(item.get("total", 0))
        gst_rate = float(item.get("gst_rate", 0))

        # Proportional discount for this item
        if subtotal > 0:
            item_discount = round(discount * item_total / subtotal, 2)
        else:
            item_discount = 0
        item_taxable = round(item_total - item_discount, 2)

        gst_breakdown = calculate_gst(item_taxable, gst_rate, is_inter_state)

        item_with_gst = dict(item)
        item_with_gst.update({
            "taxable_amount": item_taxable,
            "cgst_rate": gst_breakdown["cgst_rate"],
            "cgst_amount": gst_breakdown["cgst_amount"],
            "sgst_rate": gst_breakdown["sgst_rate"],
            "sgst_amount": gst_breakdown["sgst_amount"],
            "igst_rate": gst_breakdown["igst_rate"],
            "igst_amount": gst_breakdown["igst_amount"],
            "gst_amount": gst_breakdown["total_gst"],
        })
        items_with_gst.append(item_with_gst)

        total_cgst += gst_breakdown["cgst_amount"]
        total_sgst += gst_breakdown["sgst_amount"]
        total_igst += gst_breakdown["igst_amount"]
        total_gst += gst_breakdown["total_gst"]

    total_cgst = round(total_cgst, 2)
    total_sgst = round(total_sgst, 2)
    total_igst = round(total_igst, 2)
    total_gst = round(total_gst, 2)
    grand_total = round(taxable_amount + total_gst, 2)

    return {
        "items_with_gst": items_with_gst,
        "subtotal": round(subtotal, 2),
        "discount": discount,
        "taxable_amount": taxable_amount,
        "total_cgst": total_cgst,
        "total_sgst": total_sgst,
        "total_igst": total_igst,
        "total_gst": total_gst,
        "grand_total": grand_total,
    }


def validate_gstin(gstin):
    """Basic GSTIN validation.

    Format: 2-digit state code + 10-char PAN + 1 entity code + 1 'Z' + 1 check digit
    Total 15 characters.

    Returns (is_valid: bool, message: str).
    """
    if not gstin:
        return False, "GSTIN cannot be empty"

    gstin = gstin.strip().upper()

    if len(gstin) != 15:
        return False, f"GSTIN must be 15 characters, got {len(gstin)}"

    # 2-digit state code (01-38)
    state_code = gstin[:2]
    if state_code not in INDIAN_STATES:
        return False, f"Invalid state code: {state_code}"

    # Characters 3-12: PAN format (5 letters + 4 digits + 1 letter)
    pan = gstin[2:12]
    pan_pattern = r'^[A-Z]{5}[0-9]{4}[A-Z]$'
    if not re.match(pan_pattern, pan):
        return False, f"Invalid PAN format in GSTIN (chars 3-12): {pan}"

    # Character 13: Entity number (1-9 or A-Z)
    entity = gstin[12]
    if not re.match(r'^[1-9A-Z]$', entity):
        return False, f"Invalid entity code (char 13): {entity}"

    # Character 14: Default 'Z'
    if gstin[13] != 'Z':
        return False, f"Character 14 should be 'Z', got '{gstin[13]}'"

    # Character 15: Check digit (alphanumeric)
    if not re.match(r'^[0-9A-Z]$', gstin[14]):
        return False, f"Invalid check digit (char 15): {gstin[14]}"

    return True, "Valid GSTIN"


def get_gst_report(from_date, to_date):
    """Generate GSTR-1 style summary from invoices in a date range.

    Returns dict with:
        invoices: list of invoices with GST breakdown
        summary: totals for taxable, cgst, sgst, igst, gst, invoice counts, b2b/b2c split
    """
    invoices = get_invoices()

    # Filter by date range
    filtered = []
    for inv in invoices:
        inv_date = inv.get("created_at", "")[:10]
        if inv.get("status") == "cancelled":
            continue
        if from_date and inv_date < from_date:
            continue
        if to_date and inv_date > to_date:
            continue
        filtered.append(inv)

    # Build report
    report_invoices = []
    total_taxable = 0
    total_cgst = 0
    total_sgst = 0
    total_igst = 0
    total_gst = 0
    b2b_invoices = []
    b2c_invoices = []

    for inv in filtered:
        cgst = float(inv.get("cgst", 0))
        sgst = float(inv.get("sgst", 0))
        igst = float(inv.get("igst", 0))
        gst = cgst + sgst + igst
        grand_total = float(inv.get("grand_total", 0))
        discount = float(inv.get("discount", 0))
        taxable = round(grand_total - gst, 2)

        inv_report = {
            "invoice_number": inv.get("invoice_number", ""),
            "date": inv.get("created_at", "")[:10],
            "customer_name": inv.get("customer_name", ""),
            "customer_gstin": inv.get("customer_gstin", ""),
            "place_of_supply": inv.get("place_of_supply", ""),
            "taxable_amount": taxable,
            "cgst": cgst,
            "sgst": sgst,
            "igst": igst,
            "total_gst": round(gst, 2),
            "grand_total": grand_total,
            "hsn_summary": inv.get("hsn_summary", []),
        }
        report_invoices.append(inv_report)

        total_taxable += taxable
        total_cgst += cgst
        total_sgst += sgst
        total_igst += igst
        total_gst += gst

        if inv.get("customer_gstin"):
            b2b_invoices.append(inv_report)
        else:
            b2c_invoices.append(inv_report)

    return {
        "invoices": report_invoices,
        "summary": {
            "total_taxable": round(total_taxable, 2),
            "total_cgst": round(total_cgst, 2),
            "total_sgst": round(total_sgst, 2),
            "total_igst": round(total_igst, 2),
            "total_gst": round(total_gst, 2),
            "total_invoices": len(filtered),
            "b2b_invoices": b2b_invoices,
            "b2c_invoices": b2c_invoices,
        },
    }