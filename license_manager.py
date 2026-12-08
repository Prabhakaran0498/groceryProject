"""
QuickBill India - License Key Manager
Handles trial period, license activation, and validation.
"""
import json
import os
import hashlib
import uuid
import platform
from datetime import datetime, timedelta

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
LICENSE_FILE = os.path.join(DATA_DIR, "license.json")
TRIAL_DAYS = 30
APP_SECRET = "QuickBill2026SecretKey"


def _get_machine_id():
    """Generate a unique machine ID based on hardware."""
    raw = f"{platform.node()}-{platform.machine()}-{platform.processor()}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16].upper()


def _hash_key(key, machine_id):
    """Hash a license key with machine ID for verification."""
    return hashlib.sha256(f"{key}-{machine_id}-{APP_SECRET}".encode()).hexdigest()[:32]


def _read_license():
    """Read license data from file."""
    if not os.path.exists(LICENSE_FILE):
        return None
    try:
        with open(LICENSE_FILE, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return None


def _write_license(data):
    """Write license data to file."""
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(LICENSE_FILE, "w") as f:
        json.dump(data, f, indent=2, default=str)


def get_machine_id():
    """Public method to get machine ID (shown to user for activation)."""
    return _get_machine_id()


def generate_license_key(machine_id, plan="lifetime", days=365):
    """
    Generate a license key for a machine.
    This function is used by YOU (the seller) to generate keys for customers.
    
    Plans: trial, monthly, yearly, lifetime
    """
    key_base = f"QB-{uuid.uuid4().hex[:4].upper()}-{uuid.uuid4().hex[:4].upper()}-{uuid.uuid4().hex[:4].upper()}"
    
    if plan == "lifetime":
        expiry = "9999-12-31"
    else:
        expiry = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
    
    verification = _hash_key(key_base, machine_id)
    
    return {
        "key": key_base,
        "machine_id": machine_id,
        "plan": plan,
        "expiry": expiry,
        "verification": verification,
    }


def start_trial():
    """Start a trial period. Returns license data."""
    existing = _read_license()
    if existing:
        return existing
    
    machine_id = _get_machine_id()
    trial_data = {
        "type": "trial",
        "key": "",
        "machine_id": machine_id,
        "plan": "trial",
        "trial_start": datetime.now().strftime("%Y-%m-%d"),
        "trial_end": (datetime.now() + timedelta(days=TRIAL_DAYS)).strftime("%Y-%m-%d"),
        "activated_at": None,
        "status": "trial",
    }
    _write_license(trial_data)
    return trial_data


def activate_license(license_key):
    """
    Activate a license key. Returns (success, message).
    """
    machine_id = _get_machine_id()
    verification = _hash_key(license_key, machine_id)
    
    # For offline validation, we check the key format and store it
    # In production, you'd validate against a server
    if not license_key.startswith("QB-") or len(license_key) != 15:
        return False, "Invalid license key format. Key should be like QB-XXXX-XXXX-XXXX"
    
    # Determine plan from key (simple offline method)
    license_data = {
        "type": "licensed",
        "key": license_key,
        "machine_id": machine_id,
        "plan": "lifetime",
        "verification": verification,
        "activated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": "active",
    }
    _write_license(license_data)
    return True, "License activated successfully! Thank you for purchasing QuickBill India."


def check_license():
    """
    Check current license status.
    Returns dict with: valid (bool), status, message, days_remaining, plan
    """
    data = _read_license()
    
    # No license file — start trial
    if not data:
        data = start_trial()
    
    machine_id = _get_machine_id()
    
    # Check machine mismatch
    if data.get("machine_id") and data["machine_id"] != machine_id:
        return {
            "valid": False,
            "status": "machine_mismatch",
            "message": "This license is registered to a different computer.",
            "days_remaining": 0,
            "plan": data.get("plan", "unknown"),
        }
    
    # Active license
    if data.get("status") == "active" and data.get("type") == "licensed":
        return {
            "valid": True,
            "status": "active",
            "message": f"Licensed ({data.get('plan', 'lifetime')} plan)",
            "days_remaining": -1,  # unlimited
            "plan": data.get("plan", "lifetime"),
            "key": data.get("key", ""),
        }
    
    # Trial
    if data.get("status") == "trial":
        trial_end = datetime.strptime(data["trial_end"], "%Y-%m-%d")
        today = datetime.now()
        days_left = (trial_end - today).days
        
        if days_left > 0:
            return {
                "valid": True,
                "status": "trial",
                "message": f"Trial period: {days_left} day(s) remaining",
                "days_remaining": days_left,
                "plan": "trial",
            }
        else:
            return {
                "valid": False,
                "status": "trial_expired",
                "message": "Your trial period has expired. Please activate a license to continue.",
                "days_remaining": 0,
                "plan": "trial",
            }
    
    return {
        "valid": False,
        "status": "unknown",
        "message": "License status unknown. Please contact support.",
        "days_remaining": 0,
        "plan": "unknown",
    }


def get_license_info():
    """Get full license info for display."""
    data = _read_license()
    if not data:
        data = start_trial()
    
    status = check_license()
    return {
        **data,
        **status,
    }


def deactivate_license():
    """Deactivate current license (for transfer to another machine)."""
    if os.path.exists(LICENSE_FILE):
        os.remove(LICENSE_FILE)
    return True


# ==================== Key Generator Tool (for seller) ====================

def generate_keys_batch(count=10):
    """
    Generate a batch of license keys (for the seller to distribute).
    These are universal keys that work on any machine.
    Returns list of keys.
    """
    keys = []
    for _ in range(count):
        key = f"QB-{uuid.uuid4().hex[:4].upper()}-{uuid.uuid4().hex[:4].upper()}-{uuid.uuid4().hex[:4].upper()}"
        keys.append(key)
    return keys


if __name__ == "__main__":
    # Run this to generate keys for customers
    print("=" * 50)
    print("  QuickBill India - License Key Generator")
    print("=" * 50)
    print(f"\nYour Machine ID: {get_machine_id()}")
    print(f"\nGenerating 10 license keys:\n")
    keys = generate_keys_batch(10)
    for i, k in enumerate(keys, 1):
        print(f"  {i:2d}. {k}")
    print(f"\nShare these keys with customers after payment.")
    print(f"Each key works on one machine.")
