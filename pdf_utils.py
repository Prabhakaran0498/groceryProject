"""
PDF generation utilities for QuickBill India.
Generates professional invoices, quotations, receipts, and statements using xhtml2pdf.
"""

from io import BytesIO
from datetime import datetime
try:
    from xhtml2pdf import pisa
except ImportError:
    pisa = None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _fmt_inr(amount):
    """Format a number as Indian currency string (e.g. 1,23,456.00)."""
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return "\u20b90.00"

    negative = amount < 0
    amount = abs(amount)
    integer_part = int(amount)
    decimal_part = f"{amount - integer_part:.2f}"[1:]  # ".xx"

    s = str(integer_part)
    if len(s) <= 3:
        formatted = s
    else:
        last3 = s[-3:]
        remaining = s[:-3]
        groups = []
        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        formatted = ",".join(groups) + "," + last3

    result = f"\u20b9{formatted}{decimal_part}"
    return f"-{result}" if negative else result


def _fmt_date(value):
    """Format a date string or datetime object to DD-MM-YYYY."""
    if not value:
        return ""
    if isinstance(value, datetime):
        return value.strftime("%d-%m-%Y")
    if isinstance(value, str):
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d",
                    "%d-%m-%Y", "%d/%m/%Y"):
            try:
                return datetime.strptime(value.strip()[:19], fmt).strftime("%d-%m-%Y")
            except ValueError:
                continue
    return str(value)


def _html_to_pdf(html_string):
    """Convert an HTML string to PDF bytes using xhtml2pdf."""
    if pisa is None:
        raise RuntimeError("xhtml2pdf is not installed. PDF generation is unavailable.")
    result = BytesIO()
    pisa_status = pisa.CreatePDF(html_string, dest=result)
    if pisa_status.err:
        raise RuntimeError(f"PDF generation failed with {pisa_status.err} error(s)")
    return result.getvalue()


def _safe(value, default=""):
    """Return value if truthy, else default."""
    return value if value else default


# ---------------------------------------------------------------------------
# Shared CSS / HTML snippets
# ---------------------------------------------------------------------------

_BASE_CSS_A4 = """
@page {
    size: A4;
    margin: 1.5cm;
}
body {
    font-family: Helvetica, Arial, sans-serif;
    font-size: 11px;
    color: #333;
    margin: 0;
    padding: 0;
    line-height: 1.5;
}
table {
    width: 100%;
    border-collapse: collapse;
}
.brand-color { color: #11998e; }
.header-bar {
    background-color: #11998e;
    color: #ffffff;
    padding: 18px 24px;
    margin: -1.5cm -1.5cm 0 -1.5cm;
    width: calc(100% + 3cm);
}
.header-bar h1 {
    margin: 0;
    font-size: 22px;
    color: #ffffff;
}
.header-bar p {
    margin: 2px 0 0 0;
    font-size: 10px;
    color: #e0f2f1;
}
.doc-title {
    font-size: 20px;
    font-weight: bold;
    color: #11998e;
    margin: 18px 0 12px 0;
    padding-bottom: 6px;
    border-bottom: 2px solid #11998e;
}
.meta-table td {
    padding: 3px 8px 3px 0;
    font-size: 10px;
    vertical-align: top;
}
.meta-table .label {
    font-weight: bold;
    color: #555;
    width: 100px;
}
.items-table {
    margin-top: 14px;
}
.items-table th {
    background-color: #11998e;
    color: #ffffff;
    padding: 7px 8px;
    font-size: 10px;
    text-align: left;
}
.items-table td {
    padding: 6px 8px;
    font-size: 10px;
    border-bottom: 1px solid #e0e0e0;
}
.items-table tr:nth-child(even) td {
    background-color: #f9fdfb;
}
.text-right { text-align: right; }
.text-center { text-align: center; }
.totals-table {
    width: 50%;
    margin-left: 50%;
    margin-top: 10px;
}
.totals-table td {
    padding: 4px 8px;
    font-size: 10px;
}
.totals-table .grand-total td {
    font-size: 14px;
    font-weight: bold;
    color: #11998e;
    border-top: 2px solid #11998e;
    padding-top: 8px;
}
.notes-section {
    margin-top: 20px;
    padding: 10px 12px;
    background-color: #f5faf9;
    border-left: 3px solid #11998e;
    font-size: 9px;
    color: #555;
}
.notes-section strong {
    color: #333;
}
.footer {
    margin-top: 30px;
    text-align: center;
    font-size: 9px;
    color: #999;
    border-top: 1px solid #e0e0e0;
    padding-top: 10px;
}
.status-badge {
    display: inline-block;
    padding: 3px 10px;
    font-size: 10px;
    font-weight: bold;
    border-radius: 4px;
    color: #ffffff;
}
.status-paid { background-color: #27ae60; }
.status-unpaid { background-color: #e74c3c; }
.status-partial { background-color: #f39c12; }
.status-overdue { background-color: #c0392b; }
"""


def _store_header_html(store):
    """Render the teal store header bar."""
    name = _safe(store.get("name"), "Store")
    address = _safe(store.get("address"))
    phone = _safe(store.get("phone"))
    gst = _safe(store.get("gst_number"))

    details = []
    if address:
        details.append(address)
    if phone:
        details.append(f"Phone: {phone}")
    if gst:
        details.append(f"GSTIN: {gst}")

    details_html = " | ".join(details) if details else ""
    return f"""
    <div class="header-bar">
        <h1>{name}</h1>
        <p>{details_html}</p>
    </div>
    """


def _payment_status_badge(status):
    """Return a coloured badge span for payment status."""
    if not status:
        return ""
    s = str(status).lower()
    cls = "status-paid"
    if s in ("unpaid", "pending"):
        cls = "status-unpaid"
    elif s == "partial":
        cls = "status-partial"
    elif s == "overdue":
        cls = "status-overdue"
    return f'<span class="status-badge {cls}">{status.upper()}</span>'


# ===================================================================
# 1. INVOICE PDF
# ===================================================================

def generate_invoice_pdf(store, invoice_data):
    """
    Generate a professional A4 invoice PDF.

    Parameters
    ----------
    store : dict
        Keys: name, address, phone, gst_number (optional)
    invoice_data : dict
        Keys: invoice_number, customer_name, customer_phone, customer_email,
              items (list of {name, qty, price, total, hsn_code, gst_rate}),
              subtotal, discount, grand_total, cgst, sgst, igst,
              amount_paid, balance_due, due_date, created_at,
              notes, terms, reference, payment_status

    Returns
    -------
    bytes
        PDF file content.
    """
    d = invoice_data

    # --- Items rows ---
    has_hsn = any(item.get("hsn_code") for item in d.get("items", []))
    has_gst_rate = any(item.get("gst_rate") for item in d.get("items", []))

    header_cols = "<th>#</th><th>Item</th>"
    if has_hsn:
        header_cols += "<th>HSN</th>"
    header_cols += '<th class="text-center">Qty</th><th class="text-right">Rate</th>'
    if has_gst_rate:
        header_cols += '<th class="text-right">GST %</th>'
    header_cols += '<th class="text-right">Amount</th>'

    items_html = ""
    for idx, item in enumerate(d.get("items", []), 1):
        row = f"<td>{idx}</td>"
        row += f"<td>{_safe(item.get('name'))}</td>"
        if has_hsn:
            row += f"<td>{_safe(item.get('hsn_code'))}</td>"
        row += f'<td class="text-center">{item.get("qty", 0)}</td>'
        row += f'<td class="text-right">{_fmt_inr(item.get("price", 0))}</td>'
        if has_gst_rate:
            gst_rate = item.get("gst_rate", 0)
            row += f'<td class="text-right">{gst_rate}%</td>'
        row += f'<td class="text-right">{_fmt_inr(item.get("total", 0))}</td>'
        items_html += f"<tr>{row}</tr>"

    # --- Totals ---
    subtotal = d.get("subtotal", 0)
    discount = d.get("discount", 0)
    cgst = d.get("cgst", 0)
    sgst = d.get("sgst", 0)
    igst = d.get("igst", 0)
    grand_total = d.get("grand_total", 0)
    amount_paid = d.get("amount_paid", 0)
    balance_due = d.get("balance_due", 0)

    totals_rows = f'<tr><td>Subtotal</td><td class="text-right">{_fmt_inr(subtotal)}</td></tr>'
    if discount:
        totals_rows += f'<tr><td>Discount</td><td class="text-right" style="color:#e74c3c;">-{_fmt_inr(discount)}</td></tr>'
    if cgst:
        totals_rows += f'<tr><td>CGST</td><td class="text-right">{_fmt_inr(cgst)}</td></tr>'
    if sgst:
        totals_rows += f'<tr><td>SGST</td><td class="text-right">{_fmt_inr(sgst)}</td></tr>'
    if igst:
        totals_rows += f'<tr><td>IGST</td><td class="text-right">{_fmt_inr(igst)}</td></tr>'
    totals_rows += f'<tr class="grand-total"><td>Grand Total</td><td class="text-right">{_fmt_inr(grand_total)}</td></tr>'
    if amount_paid:
        totals_rows += f'<tr><td>Amount Paid</td><td class="text-right" style="color:#27ae60;">{_fmt_inr(amount_paid)}</td></tr>'
    if balance_due:
        totals_rows += f'<tr><td><strong>Balance Due</strong></td><td class="text-right"><strong>{_fmt_inr(balance_due)}</strong></td></tr>'

    # --- Notes / Terms ---
    extras_html = ""
    if d.get("notes"):
        extras_html += f'<div class="notes-section"><strong>Notes:</strong> {d["notes"]}</div>'
    if d.get("terms"):
        extras_html += f'<div class="notes-section" style="margin-top:8px;"><strong>Terms &amp; Conditions:</strong> {d["terms"]}</div>'

    # --- Status badge ---
    status_html = _payment_status_badge(d.get("payment_status"))

    # --- Reference ---
    ref_row = ""
    if d.get("reference"):
        ref_row = f"""
        <tr>
            <td class="label">Reference:</td>
            <td>{d['reference']}</td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><style>{_BASE_CSS_A4}</style></head>
<body>
    {_store_header_html(store)}

    <div class="doc-title">INVOICE {status_html}</div>

    <table style="width:100%; margin-bottom:10px;">
        <tr>
            <td style="width:50%; vertical-align:top;">
                <table class="meta-table">
                    <tr><td class="label">Invoice No:</td><td><strong>{_safe(d.get('invoice_number'))}</strong></td></tr>
                    <tr><td class="label">Date:</td><td>{_fmt_date(d.get('created_at'))}</td></tr>
                    <tr><td class="label">Due Date:</td><td>{_fmt_date(d.get('due_date'))}</td></tr>
                    {ref_row}
                </table>
            </td>
            <td style="width:50%; vertical-align:top;">
                <table class="meta-table">
                    <tr><td class="label">Bill To:</td><td><strong>{_safe(d.get('customer_name'))}</strong></td></tr>
                    <tr><td class="label">Phone:</td><td>{_safe(d.get('customer_phone'))}</td></tr>
                    <tr><td class="label">Email:</td><td>{_safe(d.get('customer_email'))}</td></tr>
                </table>
            </td>
        </tr>
    </table>

    <table class="items-table">
        <thead><tr>{header_cols}</tr></thead>
        <tbody>{items_html}</tbody>
    </table>

    <table class="totals-table">
        {totals_rows}
    </table>

    {extras_html}

    <div class="footer">
        Thank you for your business!<br/>
        {_safe(store.get('name'))} | {_safe(store.get('phone'))}
    </div>
</body>
</html>"""

    return _html_to_pdf(html)


# ===================================================================
# 2. QUOTATION PDF
# ===================================================================

def generate_quotation_pdf(store, quotation_data):
    """
    Generate a professional A4 quotation PDF.

    Parameters
    ----------
    store : dict
        Keys: name, address, phone, gst_number (optional)
    quotation_data : dict
        Keys: quote_number, customer_name, customer_phone,
              items (list of {name, qty, price, total}),
              subtotal, discount, grand_total,
              valid_until, created_at, notes, terms

    Returns
    -------
    bytes
        PDF file content.
    """
    d = quotation_data

    # --- Items rows ---
    items_html = ""
    for idx, item in enumerate(d.get("items", []), 1):
        items_html += f"""<tr>
            <td>{idx}</td>
            <td>{_safe(item.get('name'))}</td>
            <td class="text-center">{item.get('qty', 0)}</td>
            <td class="text-right">{_fmt_inr(item.get('price', 0))}</td>
            <td class="text-right">{_fmt_inr(item.get('total', 0))}</td>
        </tr>"""

    # --- Totals ---
    subtotal = d.get("subtotal", 0)
    discount = d.get("discount", 0)
    grand_total = d.get("grand_total", 0)

    totals_rows = f'<tr><td>Subtotal</td><td class="text-right">{_fmt_inr(subtotal)}</td></tr>'
    if discount:
        totals_rows += f'<tr><td>Discount</td><td class="text-right" style="color:#e74c3c;">-{_fmt_inr(discount)}</td></tr>'
    totals_rows += f'<tr class="grand-total"><td>Grand Total</td><td class="text-right">{_fmt_inr(grand_total)}</td></tr>'

    # --- Notes / Terms ---
    extras_html = ""
    if d.get("notes"):
        extras_html += f'<div class="notes-section"><strong>Notes:</strong> {d["notes"]}</div>'
    if d.get("terms"):
        extras_html += f'<div class="notes-section" style="margin-top:8px;"><strong>Terms &amp; Conditions:</strong> {d["terms"]}</div>'

    html = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><style>{_BASE_CSS_A4}</style></head>
<body>
    {_store_header_html(store)}

    <div class="doc-title">QUOTATION</div>

    <table style="width:100%; margin-bottom:10px;">
        <tr>
            <td style="width:50%; vertical-align:top;">
                <table class="meta-table">
                    <tr><td class="label">Quote No:</td><td><strong>{_safe(d.get('quote_number'))}</strong></td></tr>
                    <tr><td class="label">Date:</td><td>{_fmt_date(d.get('created_at'))}</td></tr>
                    <tr><td class="label">Valid Until:</td><td>{_fmt_date(d.get('valid_until'))}</td></tr>
                </table>
            </td>
            <td style="width:50%; vertical-align:top;">
                <table class="meta-table">
                    <tr><td class="label">To:</td><td><strong>{_safe(d.get('customer_name'))}</strong></td></tr>
                    <tr><td class="label">Phone:</td><td>{_safe(d.get('customer_phone'))}</td></tr>
                </table>
            </td>
        </tr>
    </table>

    <table class="items-table">
        <thead>
            <tr>
                <th>#</th>
                <th>Item</th>
                <th class="text-center">Qty</th>
                <th class="text-right">Rate</th>
                <th class="text-right">Amount</th>
            </tr>
        </thead>
        <tbody>{items_html}</tbody>
    </table>

    <table class="totals-table">
        {totals_rows}
    </table>

    {extras_html}

    <div class="footer">
        This quotation is valid until <strong>{_fmt_date(d.get('valid_until'))}</strong>.<br/>
        Thank you for your business!<br/>
        {_safe(store.get('name'))} | {_safe(store.get('phone'))}
    </div>
</body>
</html>"""

    return _html_to_pdf(html)


# ===================================================================
# 3. RECEIPT PDF (POS / 80mm thermal style)
# ===================================================================

def generate_receipt_pdf(store, bill_data):
    """
    Generate a POS receipt-style PDF (80mm width).

    Parameters
    ----------
    store : dict
        Keys: name, address, phone, gst_number (optional)
    bill_data : dict
        Keys: bill_number, customer_name,
              items (list of {product, qty, price, total, unit}),
              subtotal, discount, grand_total,
              payment_method, created_at

    Returns
    -------
    bytes
        PDF file content.
    """
    d = bill_data
    store_name = _safe(store.get("name"), "Store")
    store_addr = _safe(store.get("address"))
    store_phone = _safe(store.get("phone"))
    store_gst = _safe(store.get("gst_number"))

    # --- Items rows ---
    items_html = ""
    for item in d.get("items", []):
        product = _safe(item.get("product"))
        qty = item.get("qty", 0)
        unit = _safe(item.get("unit"))
        price = item.get("price", 0)
        total = item.get("total", 0)
        qty_display = f"{qty} {unit}".strip()
        items_html += f"""<tr>
            <td style="padding:2px 0;">{product}</td>
            <td style="padding:2px 4px; text-align:center;">{qty_display}</td>
            <td style="padding:2px 0; text-align:right;">{_fmt_inr(price)}</td>
            <td style="padding:2px 0; text-align:right;">{_fmt_inr(total)}</td>
        </tr>"""

    # --- Totals ---
    subtotal = d.get("subtotal", 0)
    discount = d.get("discount", 0)
    grand_total = d.get("grand_total", 0)

    totals_html = f'<tr><td>Subtotal</td><td style="text-align:right;">{_fmt_inr(subtotal)}</td></tr>'
    if discount:
        totals_html += f'<tr><td>Discount</td><td style="text-align:right;">-{_fmt_inr(discount)}</td></tr>'
    totals_html += f"""<tr style="font-size:12px; font-weight:bold; border-top:1px dashed #333;">
        <td style="padding-top:4px;">TOTAL</td>
        <td style="padding-top:4px; text-align:right;">{_fmt_inr(grand_total)}</td>
    </tr>"""

    # --- GST line (if present) ---
    gst_line = ""
    if store_gst:
        gst_line = f'<p style="margin:2px 0;">GSTIN: {store_gst}</p>'

    receipt_css = """
    @page {
        size: 80mm 297mm;
        margin: 4mm;
    }
    body {
        font-family: Helvetica, Arial, sans-serif;
        font-size: 9px;
        color: #222;
        margin: 0;
        padding: 0;
        line-height: 1.4;
        width: 72mm;
    }
    table { width: 100%; border-collapse: collapse; }
    .receipt-header {
        text-align: center;
        border-bottom: 1px dashed #555;
        padding-bottom: 6px;
        margin-bottom: 6px;
    }
    .receipt-header h2 {
        margin: 0;
        font-size: 14px;
        color: #11998e;
    }
    .receipt-header p {
        margin: 1px 0;
        font-size: 8px;
        color: #555;
    }
    .dashed-line {
        border-top: 1px dashed #555;
        margin: 5px 0;
    }
    .receipt-footer {
        text-align: center;
        margin-top: 8px;
        padding-top: 6px;
        border-top: 1px dashed #555;
        font-size: 8px;
        color: #777;
    }
    """

    html = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><style>{receipt_css}</style></head>
<body>
    <div class="receipt-header">
        <h2>{store_name}</h2>
        <p>{store_addr}</p>
        <p>Ph: {store_phone}</p>
        {gst_line}
    </div>

    <table style="font-size:9px; margin-bottom:4px;">
        <tr>
            <td><strong>Bill:</strong> {_safe(d.get('bill_number'))}</td>
            <td style="text-align:right;">{_fmt_date(d.get('created_at'))}</td>
        </tr>
        <tr>
            <td><strong>Customer:</strong> {_safe(d.get('customer_name'), 'Walk-in')}</td>
            <td style="text-align:right;">{_safe(d.get('payment_method'), 'Cash')}</td>
        </tr>
    </table>

    <div class="dashed-line"></div>

    <table style="font-size:8px;">
        <thead>
            <tr style="border-bottom:1px solid #999;">
                <th style="text-align:left; padding:2px 0;">Item</th>
                <th style="text-align:center; padding:2px 4px;">Qty</th>
                <th style="text-align:right; padding:2px 0;">Rate</th>
                <th style="text-align:right; padding:2px 0;">Amt</th>
            </tr>
        </thead>
        <tbody>{items_html}</tbody>
    </table>

    <div class="dashed-line"></div>

    <table style="font-size:9px;">
        {totals_html}
    </table>

    <div class="receipt-footer">
        Thank you! Visit again.<br/>
        {store_name}
    </div>
</body>
</html>"""

    return _html_to_pdf(html)


# ===================================================================
# 4. STATEMENT PDF
# ===================================================================

def generate_statement_pdf(store, customer_name, invoices, payments,
                           from_date, to_date):
    """
    Generate a customer account statement PDF (A4).

    Parameters
    ----------
    store : dict
        Keys: name, address, phone, gst_number (optional)
    customer_name : str
    invoices : list[dict]
        Each dict has: invoice_number, created_at, grand_total, amount_paid,
                       balance_due, payment_status
    payments : list[dict]
        Each dict has: payment_id / reference, date / created_at, amount, method
    from_date : str or datetime
    to_date : str or datetime

    Returns
    -------
    bytes
        PDF file content.
    """

    # Merge invoices and payments into a single timeline
    entries = []
    for inv in (invoices or []):
        entries.append({
            "date": inv.get("created_at", ""),
            "description": f"Invoice {inv.get('invoice_number', '')}",
            "type": "Invoice",
            "debit": inv.get("grand_total", 0),
            "credit": 0,
        })

    for pay in (payments or []):
        pay_date = pay.get("date", pay.get("created_at", ""))
        pay_ref = pay.get("reference", pay.get("payment_id", ""))
        method = pay.get("method", "")
        desc = f"Payment {pay_ref}"
        if method:
            desc += f" ({method})"
        entries.append({
            "date": pay_date,
            "description": desc,
            "type": "Payment",
            "debit": 0,
            "credit": pay.get("amount", 0),
        })

    # Sort by date
    def _sort_key(e):
        d = e.get("date", "")
        if isinstance(d, datetime):
            return d.isoformat()
        return str(d)

    entries.sort(key=_sort_key)

    # Build rows with running balance
    rows_html = ""
    running_balance = 0
    total_debit = 0
    total_credit = 0

    for e in entries:
        running_balance += e["debit"] - e["credit"]
        total_debit += e["debit"]
        total_credit += e["credit"]

        debit_str = _fmt_inr(e["debit"]) if e["debit"] else ""
        credit_str = _fmt_inr(e["credit"]) if e["credit"] else ""

        rows_html += f"""<tr>
            <td style="padding:5px 8px; font-size:10px;">{_fmt_date(e['date'])}</td>
            <td style="padding:5px 8px; font-size:10px;">{e['description']}</td>
            <td style="padding:5px 8px; font-size:10px;">{e['type']}</td>
            <td style="padding:5px 8px; font-size:10px; text-align:right;">{debit_str}</td>
            <td style="padding:5px 8px; font-size:10px; text-align:right;">{credit_str}</td>
            <td style="padding:5px 8px; font-size:10px; text-align:right; font-weight:bold;">{_fmt_inr(running_balance)}</td>
        </tr>"""

    # Summary row
    balance_color = "#e74c3c" if running_balance > 0 else "#27ae60"
    rows_html += f"""<tr style="background-color:#f0f0f0; font-weight:bold;">
        <td colspan="3" style="padding:6px 8px; font-size:10px; text-align:right;">Totals</td>
        <td style="padding:6px 8px; font-size:10px; text-align:right;">{_fmt_inr(total_debit)}</td>
        <td style="padding:6px 8px; font-size:10px; text-align:right;">{_fmt_inr(total_credit)}</td>
        <td style="padding:6px 8px; font-size:11px; text-align:right; color:{balance_color};">{_fmt_inr(running_balance)}</td>
    </tr>"""

    # --- Outstanding invoices summary ---
    outstanding_html = ""
    outstanding_invoices = [
        inv for inv in (invoices or [])
        if inv.get("balance_due", 0) > 0
    ]
    if outstanding_invoices:
        oi_rows = ""
        for inv in outstanding_invoices:
            status = _safe(inv.get("payment_status"), "Unpaid")
            oi_rows += f"""<tr>
                <td style="padding:4px 8px; font-size:9px;">{_safe(inv.get('invoice_number'))}</td>
                <td style="padding:4px 8px; font-size:9px;">{_fmt_date(inv.get('created_at'))}</td>
                <td style="padding:4px 8px; font-size:9px; text-align:right;">{_fmt_inr(inv.get('grand_total', 0))}</td>
                <td style="padding:4px 8px; font-size:9px; text-align:right;">{_fmt_inr(inv.get('amount_paid', 0))}</td>
                <td style="padding:4px 8px; font-size:9px; text-align:right; font-weight:bold;">{_fmt_inr(inv.get('balance_due', 0))}</td>
                <td style="padding:4px 8px; font-size:9px;">{status}</td>
            </tr>"""

        outstanding_html = f"""
        <div style="margin-top:20px;">
            <div style="font-size:12px; font-weight:bold; color:#11998e; margin-bottom:6px;
                        border-bottom:1px solid #11998e; padding-bottom:4px;">
                Outstanding Invoices
            </div>
            <table class="items-table">
                <thead>
                    <tr>
                        <th>Invoice #</th>
                        <th>Date</th>
                        <th class="text-right">Total</th>
                        <th class="text-right">Paid</th>
                        <th class="text-right">Balance</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>{oi_rows}</tbody>
            </table>
        </div>"""

    html = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><style>{_BASE_CSS_A4}</style></head>
<body>
    {_store_header_html(store)}

    <div class="doc-title">STATEMENT OF ACCOUNT</div>

    <table style="width:100%; margin-bottom:14px;">
        <tr>
            <td style="width:50%; vertical-align:top;">
                <table class="meta-table">
                    <tr><td class="label">Customer:</td><td><strong>{_safe(customer_name)}</strong></td></tr>
                </table>
            </td>
            <td style="width:50%; vertical-align:top;">
                <table class="meta-table">
                    <tr><td class="label">Period:</td><td>{_fmt_date(from_date)} to {_fmt_date(to_date)}</td></tr>
                    <tr><td class="label">Balance:</td><td style="color:{balance_color}; font-weight:bold; font-size:12px;">{_fmt_inr(running_balance)}</td></tr>
                </table>
            </td>
        </tr>
    </table>

    <table class="items-table">
        <thead>
            <tr>
                <th>Date</th>
                <th>Description</th>
                <th>Type</th>
                <th class="text-right">Debit</th>
                <th class="text-right">Credit</th>
                <th class="text-right">Balance</th>
            </tr>
        </thead>
        <tbody>{rows_html}</tbody>
    </table>

    {outstanding_html}

    <div class="footer">
        This is a computer-generated statement and does not require a signature.<br/>
        Thank you for your business!<br/>
        {_safe(store.get('name'))} | {_safe(store.get('phone'))}
    </div>
</body>
</html>"""

    return _html_to_pdf(html)
