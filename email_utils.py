"""
Email utility for QuickBill India.
Supports sending emails via SMTP (Gmail, Outlook, custom SMTP).
Email config is stored in store.json under the "email_config" key.
"""

import smtplib
import os
import zipfile
import tempfile
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders


# ---- SMTP presets ----
SMTP_PRESETS = {
    "Gmail": {"host": "smtp.gmail.com", "port": 587},
    "Outlook": {"host": "smtp.office365.com", "port": 587},
    "Yahoo": {"host": "smtp.mail.yahoo.com", "port": 587},
    "Custom": {"host": "", "port": 587},
}


def get_email_config(store: dict) -> dict:
    """Return email config from store dict, or empty defaults."""
    return store.get("email_config", {
        "enabled": False,
        "provider": "Gmail",
        "smtp_host": "smtp.gmail.com",
        "smtp_port": 587,
        "sender_email": "",
        "sender_password": "",
        "owner_email": "",
    })


def save_email_config(store: dict, config: dict, save_fn):
    """Save email config into store dict and persist."""
    store["email_config"] = config
    save_fn(store)


def send_email(config: dict, to_email: str, subject: str, body_html: str,
               attachments: list = None) -> tuple:
    """
    Send an email using SMTP.

    Args:
        config: email_config dict with smtp_host, smtp_port, sender_email, sender_password
        to_email: recipient email address
        subject: email subject
        body_html: HTML body of the email
        attachments: list of file paths to attach (optional)

    Returns:
        (success: bool, message: str)
    """
    if not config.get("enabled"):
        return False, "Email is not configured. Go to Settings > Email Config."

    sender = config.get("sender_email", "")
    password = config.get("sender_password", "")
    host = config.get("smtp_host", "smtp.gmail.com")
    port = int(config.get("smtp_port", 587))

    if not sender or not password:
        return False, "Sender email or password not configured."

    try:
        msg = MIMEMultipart()
        msg["From"] = sender
        msg["To"] = to_email
        msg["Subject"] = subject

        msg.attach(MIMEText(body_html, "html"))

        # Attach files
        if attachments:
            for filepath in attachments:
                if os.path.exists(filepath):
                    with open(filepath, "rb") as f:
                        part = MIMEBase("application", "octet-stream")
                        part.set_payload(f.read())
                    encoders.encode_base64(part)
                    part.add_header("Content-Disposition",
                                    f"attachment; filename={os.path.basename(filepath)}")
                    msg.attach(part)

        server = smtplib.SMTP(host, port, timeout=30)
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(sender, password)
        server.sendmail(sender, to_email, msg.as_string())
        server.quit()

        return True, f"Email sent to {to_email}"

    except smtplib.SMTPAuthenticationError:
        return False, "Authentication failed. For Gmail, use an App Password (not your regular password)."
    except smtplib.SMTPException as e:
        return False, f"SMTP error: {str(e)}"
    except Exception as e:
        return False, f"Error: {str(e)}"


def create_backup_zip(data_dir: str) -> str:
    """Create a ZIP of all JSON data files. Returns path to ZIP."""
    from datetime import datetime
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_path = os.path.join(tempfile.gettempdir(), f"quickbill_backup_{ts}.zip")

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for fname in os.listdir(data_dir):
            if fname.endswith(".json"):
                fpath = os.path.join(data_dir, fname)
                zf.write(fpath, fname)

    return zip_path


def send_backup_email(store: dict, data_dir: str) -> tuple:
    """Create backup ZIP and email it to the owner."""
    config = get_email_config(store)
    owner = config.get("owner_email", "")
    if not owner:
        return False, "Owner email not configured. Go to Settings > Email Config."

    zip_path = create_backup_zip(data_dir)

    from datetime import datetime
    today = datetime.now().strftime("%d %B %Y, %I:%M %p")

    body = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto;">
        <div style="background:linear-gradient(135deg,#2c3e50,#3498db);color:white;padding:20px;border-radius:12px 12px 0 0;">
            <h2 style="margin:0;color:white;">📦 QuickBill Backup</h2>
            <p style="margin:5px 0 0;opacity:0.9;color:white;">{store.get('name', 'Store')}</p>
        </div>
        <div style="background:#f8f9fa;padding:20px;border:1px solid #ddd;border-radius:0 0 12px 12px;">
            <p>Your data backup is attached as a ZIP file.</p>
            <p><strong>Date:</strong> {today}</p>
            <p><strong>Contains:</strong> Products, Bills, Customers, Credits, Expenses, Suppliers, Purchases, and more.</p>
            <hr>
            <p style="font-size:12px;color:#888;">To restore: Extract the ZIP and copy files to the data/ folder.</p>
        </div>
    </div>
    """

    result = send_email(config, owner, f"📦 QuickBill Backup — {today}", body, [zip_path])

    # Cleanup temp file
    try:
        os.remove(zip_path)
    except OSError:
        pass

    return result


def send_daily_summary_email(store: dict, summary_data: dict) -> tuple:
    """Email the daily summary to the owner."""
    config = get_email_config(store)
    owner = config.get("owner_email", "")
    if not owner:
        return False, "Owner email not configured."

    from datetime import date
    today = date.today().strftime("%d %B %Y")

    # Build payment breakdown rows
    pay_rows = ""
    for method, amount in summary_data.get("payment_methods", {}).items():
        pay_rows += f"<tr><td style='padding:6px;'>{method}</td><td style='text-align:right;padding:6px;'>₹{amount:,.2f}</td></tr>"

    # Build top sellers rows
    top_rows = ""
    for name, qty in summary_data.get("top_sellers", []):
        top_rows += f"<tr><td style='padding:4px;'>{name}</td><td style='text-align:right;padding:4px;'>{qty:.0f}</td></tr>"

    profit = summary_data.get("net_profit", 0)
    profit_color = "#27ae60" if profit >= 0 else "#e74c3c"
    profit_label = "Net Profit" if profit >= 0 else "Net Loss"

    body = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto;">
        <div style="background:linear-gradient(135deg,#11998e,#38ef7d);color:white;padding:20px;border-radius:12px 12px 0 0;">
            <h2 style="margin:0;color:white;">📋 Daily Summary</h2>
            <p style="margin:5px 0 0;opacity:0.9;color:white;">{store.get('name', 'Store')} — {today}</p>
        </div>
        <div style="background:#fff;padding:20px;border:1px solid #ddd;">
            <table style="width:100%;border-collapse:collapse;font-size:14px;">
                <tr style="background:#e8f5e9;"><td style="padding:8px;"><strong>💰 Total Sales</strong></td><td style="text-align:right;padding:8px;"><strong>₹{summary_data.get('total_sales', 0):,.2f}</strong></td></tr>
                <tr><td style="padding:8px;">📊 Bills Count</td><td style="text-align:right;padding:8px;">{summary_data.get('bills_count', 0)}</td></tr>
                <tr><td style="padding:8px;">📦 Cost of Goods</td><td style="text-align:right;padding:8px;">₹{summary_data.get('cogs', 0):,.2f}</td></tr>
                <tr style="background:#e3f2fd;"><td style="padding:8px;"><strong>📈 Gross Profit</strong></td><td style="text-align:right;padding:8px;"><strong>₹{summary_data.get('gross_profit', 0):,.2f}</strong></td></tr>
                <tr style="background:#fce4ec;"><td style="padding:8px;"><strong>💸 Expenses</strong></td><td style="text-align:right;padding:8px;"><strong>₹{summary_data.get('expenses', 0):,.2f}</strong></td></tr>
                <tr style="background:{profit_color}20;"><td style="padding:8px;font-size:16px;"><strong>{profit_label}</strong></td><td style="text-align:right;padding:8px;font-size:18px;color:{profit_color};"><strong>₹{abs(profit):,.2f}</strong></td></tr>
            </table>
        </div>
        <div style="background:#f8f9fa;padding:15px;border:1px solid #ddd;">
            <p style="font-weight:bold;margin:0 0 8px;">💳 Payment Breakdown</p>
            <table style="width:100%;font-size:13px;">{pay_rows}</table>
        </div>
        <div style="background:#fff;padding:15px;border:1px solid #ddd;">
            <p style="font-weight:bold;margin:0 0 8px;">🔥 Top Sellers</p>
            <table style="width:100%;font-size:13px;">{top_rows}</table>
        </div>
        <div style="background:#f8f9fa;padding:15px;border:1px solid #ddd;border-radius:0 0 12px 12px;">
            <table style="width:100%;font-size:13px;">
                <tr><td style="padding:4px;">🔴 Pending Credits</td><td style="text-align:right;padding:4px;">₹{summary_data.get('pending_credits', 0):,.2f} ({summary_data.get('credit_count', 0)} debts)</td></tr>
                <tr><td style="padding:4px;">⚠️ Low Stock Items</td><td style="text-align:right;padding:4px;">{summary_data.get('low_stock_count', 0)}</td></tr>
            </table>
        </div>
    </div>
    """

    return send_email(config, owner, f"📋 Daily Summary — {store.get('name', 'Store')} — {today}", body)


def send_bill_email(store: dict, to_email: str, bill_data: dict) -> tuple:
    """Email a bill to a customer."""
    config = get_email_config(store)

    bill_num = bill_data.get("bill_number", "BILL")
    customer = bill_data.get("customer_name", "Customer")

    # Build items rows
    items_rows = ""
    for item in bill_data.get("items", []):
        items_rows += f"""
        <tr style="border-bottom:1px solid #eee;">
            <td style="padding:8px;">{item.get('product', '')}</td>
            <td style="text-align:center;padding:8px;">{item.get('qty', 1)} {item.get('unit', '')}</td>
            <td style="text-align:right;padding:8px;">₹{item.get('price', 0):.2f}</td>
            <td style="text-align:right;padding:8px;">₹{item.get('total', 0):.2f}</td>
        </tr>"""

    body = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto;">
        <div style="background:linear-gradient(135deg,#667eea,#764ba2);color:white;padding:20px;border-radius:12px 12px 0 0;text-align:center;">
            <h2 style="margin:0;color:white;">{store.get('name', 'Store')}</h2>
            <p style="margin:4px 0;font-size:13px;opacity:0.9;color:white;">{store.get('address', '')}</p>
            <p style="margin:4px 0;font-size:13px;opacity:0.9;color:white;">Ph: {store.get('phone', '')} {('| GST: ' + store.get('gst_number', '')) if store.get('gst_number') else ''}</p>
        </div>
        <div style="background:#fff;padding:20px;border:1px solid #ddd;">
            <table style="width:100%;font-size:13px;margin-bottom:12px;">
                <tr><td><strong>Bill No:</strong> {bill_num}</td><td style="text-align:right;"><strong>Date:</strong> {bill_data.get('created_at', '')}</td></tr>
                <tr><td><strong>Customer:</strong> {customer}</td><td style="text-align:right;"><strong>Payment:</strong> {bill_data.get('payment_method', 'Cash')}</td></tr>
            </table>
            <table style="width:100%;border-collapse:collapse;font-size:13px;">
                <tr style="background:#667eea;color:white;">
                    <th style="padding:8px;text-align:left;">Item</th>
                    <th style="padding:8px;text-align:center;">Qty</th>
                    <th style="padding:8px;text-align:right;">Rate</th>
                    <th style="padding:8px;text-align:right;">Amount</th>
                </tr>
                {items_rows}
            </table>
            <hr style="border:1px solid #ddd;">
            <table style="width:100%;font-size:14px;">
                <tr><td style="padding:4px;">Subtotal</td><td style="text-align:right;padding:4px;">₹{bill_data.get('subtotal', 0):,.2f}</td></tr>
                {"<tr><td style='padding:4px;'>Discount</td><td style='text-align:right;padding:4px;'>-₹" + f"{bill_data.get('discount', 0):,.2f}" + "</td></tr>" if bill_data.get('discount', 0) > 0 else ""}
                {"<tr><td style='padding:4px;'>GST</td><td style='text-align:right;padding:4px;'>+₹" + f"{bill_data.get('gst', 0):,.2f}" + "</td></tr>" if bill_data.get('gst', 0) > 0 else ""}
                <tr style="font-size:18px;color:#667eea;"><td style="padding:8px;"><strong>Total</strong></td><td style="text-align:right;padding:8px;"><strong>₹{bill_data.get('total_amount', 0):,.2f}</strong></td></tr>
            </table>
        </div>
        <div style="background:#f8f9fa;padding:15px;border:1px solid #ddd;border-radius:0 0 12px 12px;text-align:center;">
            <p style="color:#888;font-size:12px;margin:0;">Thank you for shopping with us! 🙏</p>
            <p style="color:#aaa;font-size:11px;margin:4px 0 0;">Visit again | {store.get('name', 'Store')}</p>
        </div>
    </div>
    """

    return send_email(config, to_email, f"🧾 Bill {bill_num} — {store.get('name', 'Store')}", body)


def send_invoice_email(store: dict, to_email: str, invoice_data: dict) -> tuple:
    """Email a formal invoice to a customer."""
    config = get_email_config(store)

    inv_num = invoice_data.get("invoice_number", "INV")
    customer = invoice_data.get("customer_name", "Customer")
    due_date = invoice_data.get("due_date", "")

    items_rows = ""
    for item in invoice_data.get("items", []):
        name = item.get("name", item.get("product", ""))
        qty = item.get("qty", 1)
        price = item.get("price", 0)
        total = item.get("total", qty * price)
        items_rows += f"""
        <tr style="border-bottom:1px solid #eee;">
            <td style="padding:8px;">{name}</td>
            <td style="text-align:center;padding:8px;">{qty}</td>
            <td style="text-align:right;padding:8px;">₹{price:,.2f}</td>
            <td style="text-align:right;padding:8px;">₹{total:,.2f}</td>
        </tr>"""

    body = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:auto;">
        <div style="background:linear-gradient(135deg,#11998e,#38ef7d);color:white;padding:20px;border-radius:12px 12px 0 0;">
            <h2 style="margin:0;color:white;">{store.get('name', 'Store')}</h2>
            <p style="margin:4px 0;font-size:13px;opacity:0.9;color:white;">{store.get('address', '')}</p>
            <p style="margin:4px 0;font-size:13px;opacity:0.9;color:white;">Ph: {store.get('phone', '')}</p>
        </div>
        <div style="background:#fff;padding:20px;border:1px solid #ddd;">
            <div style="background:#f0faf8;padding:14px;border-radius:8px;margin-bottom:16px;">
                <h3 style="margin:0;color:#11998e;">INVOICE {inv_num}</h3>
            </div>
            <table style="width:100%;font-size:13px;margin-bottom:12px;">
                <tr><td><strong>Bill To:</strong> {customer}</td><td style="text-align:right;"><strong>Date:</strong> {invoice_data.get('created_at', '')[:10]}</td></tr>
                <tr><td><strong>Phone:</strong> {invoice_data.get('customer_phone', '')}</td><td style="text-align:right;"><strong>Due Date:</strong> {due_date}</td></tr>
                {"<tr><td><strong>Reference:</strong> " + invoice_data.get('reference', '') + "</td><td></td></tr>" if invoice_data.get('reference') else ""}
            </table>
            <table style="width:100%;border-collapse:collapse;font-size:13px;">
                <tr style="background:#11998e;color:white;">
                    <th style="padding:8px;text-align:left;">Item</th>
                    <th style="padding:8px;text-align:center;">Qty</th>
                    <th style="padding:8px;text-align:right;">Rate</th>
                    <th style="padding:8px;text-align:right;">Amount</th>
                </tr>
                {items_rows}
            </table>
            <hr style="border:1px solid #ddd;">
            <table style="width:100%;font-size:14px;">
                <tr><td style="padding:4px;">Subtotal</td><td style="text-align:right;padding:4px;">₹{invoice_data.get('subtotal', 0):,.2f}</td></tr>
                {"<tr><td style='padding:4px;'>Discount</td><td style='text-align:right;padding:4px;color:#dc3545;'>-₹" + f"{invoice_data.get('discount', 0):,.2f}" + "</td></tr>" if invoice_data.get('discount', 0) > 0 else ""}
                <tr style="font-size:18px;color:#11998e;"><td style="padding:8px;"><strong>Total Due</strong></td><td style="text-align:right;padding:8px;"><strong>₹{invoice_data.get('balance_due', invoice_data.get('grand_total', 0)):,.2f}</strong></td></tr>
                {"<tr><td style='padding:4px;color:#2e7d32;'>Amount Paid</td><td style='text-align:right;padding:4px;color:#2e7d32;'>₹" + f"{invoice_data.get('amount_paid', 0):,.2f}" + "</td></tr>" if invoice_data.get('amount_paid', 0) > 0 else ""}
            </table>
            {"<div style='margin-top:12px;padding:10px;background:#fafafa;border-radius:6px;font-size:12px;color:#666;'><strong>Notes:</strong> " + invoice_data.get('notes', '') + "</div>" if invoice_data.get('notes') else ""}
            {"<div style='margin-top:8px;padding:10px;background:#fafafa;border-radius:6px;font-size:12px;color:#666;'><strong>Terms:</strong> " + invoice_data.get('terms', '') + "</div>" if invoice_data.get('terms') else ""}
        </div>
        <div style="background:#f8f9fa;padding:15px;border:1px solid #ddd;border-radius:0 0 12px 12px;text-align:center;">
            <p style="color:#555;font-size:13px;margin:0;">Payment due by <strong>{due_date}</strong></p>
            <p style="color:#aaa;font-size:11px;margin:8px 0 0;">{store.get('name', 'Store')} | {store.get('phone', '')}</p>
        </div>
    </div>
    """

    return send_email(config, to_email, f"📄 Invoice {inv_num} — {store.get('name', 'Store')}", body)
