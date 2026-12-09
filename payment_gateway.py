"""
Payment Gateway integration for QuickBill India.
Supports Razorpay for online invoice payments.
Config stored in store.json under "payment_config" key.
"""

try:
    import razorpay
except ImportError:
    razorpay = None
import hmac
import hashlib


def get_payment_config(store: dict) -> dict:
    """Return payment gateway config from store dict."""
    return store.get("payment_config", {
        "enabled": False,
        "provider": "razorpay",
        "key_id": "",
        "key_secret": "",
        "webhook_secret": "",
        "auto_capture": True,
        "currency": "INR",
    })


def save_payment_config(store: dict, config: dict, save_fn):
    """Save payment config into store dict and persist."""
    store["payment_config"] = config
    save_fn(store)


def get_razorpay_client(config: dict):
    """Create Razorpay client from config."""
    key_id = config.get("key_id", "")
    key_secret = config.get("key_secret", "")
    if not key_id or not key_secret:
        return None
    if razorpay is None:
        return None
    return razorpay.Client(auth=(key_id, key_secret))


def create_payment_order(config: dict, invoice_data: dict) -> tuple:
    """
    Create a Razorpay order for an invoice.

    Args:
        config: payment_config dict
        invoice_data: dict with invoice_number, grand_total (or balance_due), customer_name, customer_email, customer_phone

    Returns:
        (success: bool, order_data_or_error: dict/str)
    """
    if not config.get("enabled"):
        return False, "Payment gateway not configured. Go to Settings."

    client = get_razorpay_client(config)
    if not client:
        return False, "Razorpay API keys not configured."

    amount = invoice_data.get("balance_due") or invoice_data.get("grand_total", 0)
    amount_paise = int(round(amount * 100))  # Razorpay expects paise

    if amount_paise <= 0:
        return False, "Invalid payment amount."

    try:
        order = client.order.create({
            "amount": amount_paise,
            "currency": config.get("currency", "INR"),
            "receipt": invoice_data.get("invoice_number", ""),
            "notes": {
                "invoice_number": invoice_data.get("invoice_number", ""),
                "customer_name": invoice_data.get("customer_name", ""),
            },
            "payment_capture": 1 if config.get("auto_capture", True) else 0,
        })
        return True, {
            "order_id": order["id"],
            "amount": amount_paise,
            "amount_display": amount,
            "currency": config.get("currency", "INR"),
            "key_id": config.get("key_id", ""),
            "invoice_number": invoice_data.get("invoice_number", ""),
            "customer_name": invoice_data.get("customer_name", ""),
            "customer_email": invoice_data.get("customer_email", ""),
            "customer_phone": invoice_data.get("customer_phone", ""),
        }
    except (razorpay.errors.BadRequestError if razorpay else Exception) as e:
        return False, f"Razorpay error: {str(e)}"
    except Exception as e:
        return False, f"Payment error: {str(e)}"


def verify_payment_signature(config: dict, razorpay_order_id: str,
                              razorpay_payment_id: str, razorpay_signature: str) -> bool:
    """
    Verify Razorpay payment signature to confirm payment is genuine.
    """
    key_secret = config.get("key_secret", "")
    if not key_secret:
        return False

    message = f"{razorpay_order_id}|{razorpay_payment_id}"
    expected_signature = hmac.new(
        key_secret.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(expected_signature, razorpay_signature)


def fetch_payment_details(config: dict, payment_id: str) -> tuple:
    """Fetch payment details from Razorpay."""
    client = get_razorpay_client(config)
    if not client:
        return False, "Razorpay not configured."

    try:
        payment = client.payment.fetch(payment_id)
        return True, {
            "payment_id": payment["id"],
            "amount": payment["amount"] / 100,  # Convert paise to rupees
            "currency": payment["currency"],
            "status": payment["status"],
            "method": payment.get("method", ""),
            "email": payment.get("email", ""),
            "contact": payment.get("contact", ""),
            "order_id": payment.get("order_id", ""),
            "description": payment.get("description", ""),
            "captured": payment.get("captured", False),
        }
    except Exception as e:
        return False, f"Error fetching payment: {str(e)}"


def create_payment_link(config: dict, invoice_data: dict, store: dict) -> tuple:
    """
    Create a Razorpay payment link that can be shared via WhatsApp/email.

    Returns:
        (success: bool, link_data_or_error: dict/str)
    """
    if not config.get("enabled"):
        return False, "Payment gateway not configured."

    client = get_razorpay_client(config)
    if not client:
        return False, "Razorpay API keys not configured."

    amount = invoice_data.get("balance_due") or invoice_data.get("grand_total", 0)
    amount_paise = int(round(amount * 100))

    if amount_paise <= 0:
        return False, "Invalid payment amount."

    try:
        link = client.payment_link.create({
            "amount": amount_paise,
            "currency": config.get("currency", "INR"),
            "description": f"Payment for {invoice_data.get('invoice_number', 'Invoice')} - {store.get('name', 'Store')}",
            "customer": {
                "name": invoice_data.get("customer_name", ""),
                "email": invoice_data.get("customer_email", ""),
                "contact": invoice_data.get("customer_phone", ""),
            },
            "notify": {
                "sms": bool(invoice_data.get("customer_phone")),
                "email": bool(invoice_data.get("customer_email")),
            },
            "reminder_enable": True,
            "notes": {
                "invoice_number": invoice_data.get("invoice_number", ""),
                "store": store.get("name", ""),
            },
            "callback_url": "",
            "callback_method": "",
        })
        return True, {
            "link_id": link["id"],
            "short_url": link["short_url"],
            "amount": amount,
            "status": link["status"],
            "invoice_number": invoice_data.get("invoice_number", ""),
        }
    except Exception as e:
        return False, f"Error creating payment link: {str(e)}"
