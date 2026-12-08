"""
QuickBill India - Multi-language support
Supports: English, Tamil, Hindi, Telugu
"""

LANGUAGES = {
    "English": "en",
    "தமிழ் (Tamil)": "ta",
    "हिन्दी (Hindi)": "hi",
    "తెలుగు (Telugu)": "te",
}

TRANSLATIONS = {
    # ==================== COMMON ====================
    "app_title": {
        "en": "QuickBill India",
        "ta": "குயிக்பில் இந்தியா",
        "hi": "क्विकबिल इंडिया",
        "te": "క్విక్‌బిల్ ఇండియా",
    },
    "login": {
        "en": "Login",
        "ta": "உள்நுழை",
        "hi": "लॉगिन",
        "te": "లాగిన్",
    },
    "logout": {
        "en": "Logout",
        "ta": "வெளியேறு",
        "hi": "लॉगआउट",
        "te": "లాగ్అవుట్",
    },
    "username": {
        "en": "Username",
        "ta": "பயனர் பெயர்",
        "hi": "उपयोगकर्ता नाम",
        "te": "వినియోగదారు పేరు",
    },
    "password": {
        "en": "Password",
        "ta": "கடவுச்சொல்",
        "hi": "पासवर्ड",
        "te": "పాస్‌వర్డ్",
    },
    "login_to_continue": {
        "en": "Login to continue",
        "ta": "தொடர உள்நுழையவும்",
        "hi": "जारी रखने के लिए लॉगिन करें",
        "te": "కొనసాగించడానికి లాగిన్ చేయండి",
    },
    "invalid_credentials": {
        "en": "Invalid username or password.",
        "ta": "தவறான பயனர் பெயர் அல்லது கடவுச்சொல்.",
        "hi": "गलत उपयोगकर्ता नाम या पासवर्ड।",
        "te": "చెల్లని వినియోగదారు పేరు లేదా పాస్‌వర్డ్.",
    },
    "enter_both": {
        "en": "Please enter both username and password.",
        "ta": "பயனர் பெயர் மற்றும் கடவுச்சொல் இரண்டையும் உள்ளிடவும்.",
        "hi": "कृपया उपयोगकर्ता नाम और पासवर्ड दोनों दर्ज करें।",
        "te": "దయచేసి వినియోగదారు పేరు మరియు పాస్‌వర్డ్ రెండూ నమోదు చేయండి.",
    },

    # ==================== DASHBOARD ====================
    "dashboard": {
        "en": "Dashboard",
        "ta": "டாஷ்போர்டு",
        "hi": "डैशबोर्ड",
        "te": "డాష్‌బోర్డ్",
    },
    "todays_summary": {
        "en": "Today's Summary",
        "ta": "இன்றைய சுருக்கம்",
        "hi": "आज का सारांश",
        "te": "నేటి సారాంశం",
    },
    "total_sales": {
        "en": "Total Sales",
        "ta": "மொத்த விற்பனை",
        "hi": "कुल बिक्री",
        "te": "మొత్తం అమ్మకాలు",
    },
    "total_profit": {
        "en": "Total Profit",
        "ta": "மொத்த லாபம்",
        "hi": "कुल लाभ",
        "te": "మొత్తం లాభం",
    },
    "bills_today": {
        "en": "Bills Today",
        "ta": "இன்றைய பில்கள்",
        "hi": "आज के बिल",
        "te": "నేటి బిల్లులు",
    },
    "low_stock_alerts": {
        "en": "Low Stock Alerts",
        "ta": "குறைந்த கையிருப்பு எச்சரிக்கைகள்",
        "hi": "कम स्टॉक अलर्ट",
        "te": "తక్కువ స్టాక్ హెచ్చరికలు",
    },
    "pending_credits": {
        "en": "Pending Credits",
        "ta": "நிலுவை கடன்கள்",
        "hi": "लंबित उधार",
        "te": "పెండింగ్ క్రెడిట్లు",
    },
    "top_sellers": {
        "en": "Top Sellers",
        "ta": "அதிக விற்பனையாளர்கள்",
        "hi": "शीर्ष विक्रेता",
        "te": "టాప్ సెల్లర్లు",
    },

    # ==================== BILLING ====================
    "new_bill": {
        "en": "New Bill",
        "ta": "புதிய பில்",
        "hi": "नया बिल",
        "te": "కొత్త బిల్లు",
    },
    "held_bills": {
        "en": "Held Bills",
        "ta": "நிறுத்தப்பட்ட பில்கள்",
        "hi": "रोके गए बिल",
        "te": "హోల్డ్ బిల్లులు",
    },
    "sale_returns": {
        "en": "Sale Returns",
        "ta": "விற்பனை திரும்புதல்",
        "hi": "बिक्री वापसी",
        "te": "సేల్ రిటర్న్స్",
    },
    "cancel_bill": {
        "en": "Cancel Bill",
        "ta": "பில் ரத்து",
        "hi": "बिल रद्द करें",
        "te": "బిల్లు రద్దు",
    },
    "bill_search": {
        "en": "Bill Search",
        "ta": "பில் தேடல்",
        "hi": "बिल खोज",
        "te": "బిల్లు శోధన",
    },
    "customer": {
        "en": "Customer",
        "ta": "வாடிக்கையாளர்",
        "hi": "ग्राहक",
        "te": "కస్టమర్",
    },
    "payment": {
        "en": "Payment",
        "ta": "பணம் செலுத்துதல்",
        "hi": "भुगतान",
        "te": "చెల్లింపు",
    },
    "cash": {
        "en": "Cash",
        "ta": "பணம்",
        "hi": "नकद",
        "te": "నగదు",
    },
    "bill_discount": {
        "en": "Bill Discount %",
        "ta": "பில் தள்ளுபடி %",
        "hi": "बिल छूट %",
        "te": "బిల్లు డిస్కౌంట్ %",
    },
    "wholesale_rate": {
        "en": "Wholesale Rate",
        "ta": "மொத்த விலை",
        "hi": "थोक दर",
        "te": "హోల్‌సేల్ రేటు",
    },
    "scan_barcode": {
        "en": "Scan Barcode / Enter Code",
        "ta": "பார்கோடு ஸ்கேன் / குறியீடு உள்ளிடு",
        "hi": "बारकोड स्कैन / कोड दर्ज करें",
        "te": "బార్‌కోడ్ స్కాన్ / కోడ్ నమోదు",
    },
    "search_product": {
        "en": "Search Product (select or press Enter to add)",
        "ta": "பொருள் தேடு (தேர்வு செய்யவும் அல்லது Enter அழுத்தவும்)",
        "hi": "उत्पाद खोजें (चुनें या Enter दबाएं)",
        "te": "ఉత్పత్తి శోధించండి (ఎంచుకోండి లేదా Enter నొక్కండి)",
    },
    "type_to_search": {
        "en": "Type to search...",
        "ta": "தேட தட்டச்சு செய்க...",
        "hi": "खोजने के लिए टाइप करें...",
        "te": "శోధించడానికి టైప్ చేయండి...",
    },
    "product": {
        "en": "Product",
        "ta": "பொருள்",
        "hi": "उत्पाद",
        "te": "ఉత్పత్తి",
    },
    "qty": {
        "en": "Qty",
        "ta": "அளவு",
        "hi": "मात्रा",
        "te": "పరిమాణం",
    },
    "unit": {
        "en": "Unit",
        "ta": "அலகு",
        "hi": "इकाई",
        "te": "యూనిట్",
    },
    "rate": {
        "en": "Rate",
        "ta": "விலை",
        "hi": "दर",
        "te": "రేటు",
    },
    "discount": {
        "en": "Disc %",
        "ta": "தள்ளுபடி %",
        "hi": "छूट %",
        "te": "డిస్కౌంట్ %",
    },
    "gst": {
        "en": "GST %",
        "ta": "ஜிஎஸ்டி %",
        "hi": "जीएसटी %",
        "te": "జిఎస్‌టి %",
    },
    "total": {
        "en": "Total",
        "ta": "மொத்தம்",
        "hi": "कुल",
        "te": "మొత్తం",
    },
    "delete": {
        "en": "Del",
        "ta": "நீக்கு",
        "hi": "हटाएं",
        "te": "తొలగించు",
    },
    "subtotal": {
        "en": "Subtotal",
        "ta": "உப மொத்தம்",
        "hi": "उप-कुल",
        "te": "ఉప మొత్తం",
    },
    "items": {
        "en": "Items",
        "ta": "பொருட்கள்",
        "hi": "वस्तुएं",
        "te": "వస్తువులు",
    },
    "grand_total": {
        "en": "Grand Total",
        "ta": "மொத்த தொகை",
        "hi": "कुल योग",
        "te": "గ్రాండ్ టోటల్",
    },
    "save_bill": {
        "en": "Save & Print Bill",
        "ta": "பில் சேமி & அச்சிடு",
        "hi": "बिल सहेजें और प्रिंट करें",
        "te": "బిల్లు సేవ్ & ప్రింట్",
    },
    "save_only": {
        "en": "Save (No Print)",
        "ta": "சேமி (அச்சிடாமல்)",
        "hi": "सहेजें (प्रिंट नहीं)",
        "te": "సేవ్ (ప్రింట్ లేదు)",
    },
    "hold_bill": {
        "en": "Hold Bill",
        "ta": "பில் நிறுத்து",
        "hi": "बिल रोकें",
        "te": "బిల్లు హోల్డ్",
    },
    "estimate": {
        "en": "Estimate",
        "ta": "மதிப்பீடு",
        "hi": "अनुमान",
        "te": "అంచనా",
    },
    "clear_all": {
        "en": "Clear All",
        "ta": "அனைத்தையும் நீக்கு",
        "hi": "सब हटाएं",
        "te": "అన్నీ తొలగించు",
    },
    "no_items_in_bill": {
        "en": "No items in bill",
        "ta": "பில்லில் பொருட்கள் இல்லை",
        "hi": "बिल में कोई वस्तु नहीं",
        "te": "బిల్లులో వస్తువులు లేవు",
    },
    "scan_or_search": {
        "en": "Scan barcode, enter product code, or search to add items",
        "ta": "பார்கோடு ஸ்கேன், பொருள் குறியீடு உள்ளிடு அல்லது தேடி சேர்க்கவும்",
        "hi": "बारकोड स्कैन करें, उत्पाद कोड दर्ज करें, या खोजकर जोड़ें",
        "te": "బార్‌కోడ్ స్కాన్ చేయండి, ప్రోడక్ట్ కోడ్ నమోదు చేయండి లేదా శోధించి జోడించండి",
    },

    # ==================== INVENTORY ====================
    "inventory": {
        "en": "Inventory",
        "ta": "சரக்கு",
        "hi": "इन्वेंट्री",
        "te": "ఇన్వెంటరీ",
    },
    "add_product": {
        "en": "Add Product",
        "ta": "பொருள் சேர்",
        "hi": "उत्पाद जोड़ें",
        "te": "ఉత్పత్తి జోడించు",
    },
    "view_inventory": {
        "en": "View Inventory",
        "ta": "சரக்கு பார்",
        "hi": "इन्वेंट्री देखें",
        "te": "ఇన్వెంటరీ చూడు",
    },
    "edit_delete": {
        "en": "Edit / Delete",
        "ta": "திருத்து / நீக்கு",
        "hi": "संपादित / हटाएं",
        "te": "సవరించు / తొలగించు",
    },
    "stock_adjustment": {
        "en": "Stock Adjustment",
        "ta": "கையிருப்பு சரிசெய்",
        "hi": "स्टॉक समायोजन",
        "te": "స్టాక్ సర్దుబాటు",
    },
    "stock_log": {
        "en": "Stock Log",
        "ta": "கையிருப்பு பதிவு",
        "hi": "स्टॉक लॉग",
        "te": "స్టాక్ లాగ్",
    },
    "wastage": {
        "en": "Wastage",
        "ta": "வீணானவை",
        "hi": "बर्बादी",
        "te": "వేస్టేజ్",
    },
    "barcode_labels": {
        "en": "Barcode Labels",
        "ta": "பார்கோடு லேபிள்கள்",
        "hi": "बारकोड लेबल",
        "te": "బార్‌కోడ్ లేబుల్స్",
    },
    "analysis": {
        "en": "Analysis",
        "ta": "பகுப்பாய்வு",
        "hi": "विश्लेषण",
        "te": "విశ్లేషణ",
    },
    "import_export": {
        "en": "Import/Export",
        "ta": "இறக்குமதி/ஏற்றுமதி",
        "hi": "आयात/निर्यात",
        "te": "దిగుమతి/ఎగుమతి",
    },

    # ==================== REPORTS ====================
    "reports": {
        "en": "Reports",
        "ta": "அறிக்கைகள்",
        "hi": "रिपोर्ट",
        "te": "రిపోర్ట్‌లు",
    },
    "sales_report": {
        "en": "Sales Report",
        "ta": "விற்பனை அறிக்கை",
        "hi": "बिक्री रिपोर्ट",
        "te": "అమ్మకాల రిపోర్ట్",
    },
    "profit_report": {
        "en": "Profit Report",
        "ta": "லாப அறிக்கை",
        "hi": "लाभ रिपोर्ट",
        "te": "లాభం రిపోర్ట్",
    },

    # ==================== SETTINGS ====================
    "settings": {
        "en": "Settings",
        "ta": "அமைப்புகள்",
        "hi": "सेटिंग्स",
        "te": "సెట్టింగ్‌లు",
    },
    "store_profile": {
        "en": "Store Profile",
        "ta": "கடை விவரம்",
        "hi": "स्टोर प्रोफाइल",
        "te": "స్టోర్ ప్రొఫైల్",
    },
    "billing_config": {
        "en": "Billing Config",
        "ta": "பில்லிங் அமைப்பு",
        "hi": "बिलिंग कॉन्फ़िग",
        "te": "బిల్లింగ్ కాన్ఫిగ్",
    },
    "users": {
        "en": "Users",
        "ta": "பயனர்கள்",
        "hi": "उपयोगकर्ता",
        "te": "వినియోగదారులు",
    },
    "cash_counter": {
        "en": "Cash Counter",
        "ta": "பண கவுண்டர்",
        "hi": "कैश काउंटर",
        "te": "క్యాష్ కౌంటర్",
    },
    "backup_restore": {
        "en": "Backup & Restore",
        "ta": "காப்பு & மீட்டல்",
        "hi": "बैकअप और रीस्टोर",
        "te": "బ్యాకప్ & రీస్టోర్",
    },
    "license": {
        "en": "License",
        "ta": "உரிமம்",
        "hi": "लाइसेंस",
        "te": "లైసెన్స్",
    },
    "about": {
        "en": "About",
        "ta": "பற்றி",
        "hi": "के बारे में",
        "te": "గురించి",
    },
    "language": {
        "en": "Language",
        "ta": "மொழி",
        "hi": "भाषा",
        "te": "భాష",
    },

    # ==================== NAVIGATION / SIDEBAR ====================
    "billing": {
        "en": "Billing",
        "ta": "பில்லிங்",
        "hi": "बिलिंग",
        "te": "బిల్లింగ్",
    },
    "customers": {
        "en": "Customers",
        "ta": "வாடிக்கையாளர்கள்",
        "hi": "ग्राहक",
        "te": "కస్టమర్లు",
    },
    "expenses": {
        "en": "Expenses",
        "ta": "செலவுகள்",
        "hi": "खर्च",
        "te": "ఖర్చులు",
    },
    "credits": {
        "en": "Credits",
        "ta": "கடன்கள்",
        "hi": "उधार",
        "te": "క్రెడిట్లు",
    },
    "suppliers": {
        "en": "Suppliers",
        "ta": "சப்ளையர்கள்",
        "hi": "आपूर्तिकर्ता",
        "te": "సరఫరాదారులు",
    },
    "backup": {
        "en": "Backup",
        "ta": "காப்பு",
        "hi": "बैकअप",
        "te": "బ్యాకప్",
    },

    # ==================== MISC ====================
    "no_product_found": {
        "en": "No product found for code:",
        "ta": "குறியீட்டிற்கு பொருள் கிடைக்கவில்லை:",
        "hi": "इस कोड के लिए कोई उत्पाद नहीं मिला:",
        "te": "కోడ్ కోసం ఉత్పత్తి కనుగొనబడలేదు:",
    },
    "stock": {
        "en": "Stock",
        "ta": "கையிருப்பு",
        "hi": "स्टॉक",
        "te": "స్టాక్",
    },
    "date": {
        "en": "Date",
        "ta": "தேதி",
        "hi": "तारीख",
        "te": "తేదీ",
    },
    "save": {
        "en": "Save",
        "ta": "சேமி",
        "hi": "सहेजें",
        "te": "సేవ్",
    },
    "cancel": {
        "en": "Cancel",
        "ta": "ரத்து",
        "hi": "रद्द करें",
        "te": "రద్దు",
    },
    "resume": {
        "en": "Resume",
        "ta": "தொடரு",
        "hi": "जारी रखें",
        "te": "కొనసాగించు",
    },
    "print": {
        "en": "Print",
        "ta": "அச்சிடு",
        "hi": "प्रिंट",
        "te": "ప్రింట్",
    },
    "trial_days_remaining": {
        "en": "Free Trial: {days} day(s) remaining",
        "ta": "இலவச சோதனை: {days} நாள்(கள்) மீதம்",
        "hi": "फ्री ट्रायल: {days} दिन बाकी",
        "te": "ఉచిత ట్రయల్: {days} రోజు(లు) మిగిలి ఉన్నాయి",
    },
    "trial_expiring": {
        "en": "Trial: {days} day(s) remaining. Activate your license in Settings to continue using after trial.",
        "ta": "சோதனை: {days} நாள்(கள்) மீதம். சோதனைக்குப் பிறகும் பயன்படுத்த அமைப்புகளில் உரிமத்தை செயல்படுத்தவும்.",
        "hi": "ट्रायल: {days} दिन बाकी। ट्रायल के बाद उपयोग जारी रखने के लिए सेटिंग्स में लाइसेंस सक्रिय करें।",
        "te": "ట్రయల్: {days} రోజు(లు) మిగిలి ఉన్నాయి. ట్రయల్ తర్వాత కొనసాగించడానికి సెట్టింగ్‌లలో లైసెన్స్ యాక్టివేట్ చేయండి.",
    },
}


def t(key, lang="en", **kwargs):
    """
    Get translated string.
    Usage: t("product", lang)  →  "பொருள்" (if lang="ta")
           t("trial_days_remaining", lang, days=25)  →  "Free Trial: 25 day(s) remaining"
    """
    entry = TRANSLATIONS.get(key, {})
    text = entry.get(lang, entry.get("en", key))
    if kwargs:
        text = text.format(**kwargs)
    return text
