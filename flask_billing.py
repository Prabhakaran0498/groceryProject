"""
Flask-based Billing Page for QuickBill India
Replaces Streamlit billing with full autocomplete + cursor control
"""
from flask import Flask, render_template_string, jsonify, request
from db import (get_products, get_customers, add_bill, get_store, get_bills,
                get_product_by_code, add_loyalty_points)
from tamil_dict import translate_product_name, get_tamil_suggestions, TAMIL_GROCERY
from billing import number_to_words_inr

app = Flask(__name__)

# ──────────────── API Routes ────────────────

@app.route("/api/products")
def api_products():
    return jsonify(get_products())


@app.route("/api/search")
def api_search():
    q = request.args.get("q", "").lower().strip()
    if not q:
        return jsonify([])

    products = get_products()
    seen_ids = set()
    results = []

    # 1. Direct name search
    for p in products:
        if q in p["name"].lower():
            if p["id"] not in seen_ids:
                results.append(p)
                seen_ids.add(p["id"])

    # 2. Tamil dictionary search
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

    # Add tamil display name
    for r in results:
        r["display_name"] = translate_product_name(r["name"], "ta")

    return jsonify(results)


@app.route("/api/barcode/<code>")
def api_barcode(code):
    p = get_product_by_code(code)
    if p:
        p["display_name"] = translate_product_name(p["name"], "ta")
        return jsonify(p)
    return jsonify(None), 404


@app.route("/api/customers")
def api_customers():
    return jsonify(get_customers())


@app.route("/api/store")
def api_store():
    return jsonify(get_store())


@app.route("/api/save_bill", methods=["POST"])
def api_save_bill():
    data = request.json
    bill = add_bill(
        customer_name=data.get("customer_name", "Walk-in Customer"),
        items=data.get("items", []),
        subtotal=data.get("subtotal", 0),
        discount=data.get("discount", 0),
        gst=data.get("gst", 0),
        grand_total=data.get("grand_total", 0),
        payment_method=data.get("payment_method", "Cash"),
        bill_type=data.get("bill_type", "sales"),
        is_wholesale=data.get("is_wholesale", False),
    )
    # Loyalty points
    cust_name = data.get("customer_name", "Walk-in Customer")
    if cust_name != "Walk-in Customer":
        customers = get_customers()
        cust = next((c for c in customers if c["name"] == cust_name), None)
        if cust:
            add_loyalty_points(cust["id"], data.get("grand_total", 0))
    return jsonify(bill)


# ──────────────── Main Page ────────────────

BILLING_HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>QuickBill - Billing</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f0f2f5; color: #333; }

  .header { background: linear-gradient(135deg, #11998e, #38ef7d); color: #fff; padding: 18px 30px; display: flex; justify-content: space-between; align-items: center; }
  .header h1 { font-size: 1.5rem; }
  .header .store-name { font-size: 0.9rem; opacity: 0.9; }

  .container { max-width: 1200px; margin: 20px auto; padding: 0 20px; }

  /* ── Search Box ── */
  .search-section { position: relative; margin-bottom: 20px; }
  .search-row { display: flex; gap: 12px; }
  .search-row > div { flex: 1; }
  .search-row label { font-size: 0.8rem; font-weight: 600; color: #555; margin-bottom: 4px; display: block; }

  #searchInput {
    width: 100%; padding: 12px 16px; font-size: 16px; border: 2px solid #ddd;
    border-radius: 10px; outline: none; transition: border 0.2s;
  }
  #searchInput:focus { border-color: #11998e; box-shadow: 0 0 0 3px rgba(17,153,142,0.15); }

  #barcodeInput {
    width: 100%; padding: 12px 16px; font-size: 16px; border: 2px solid #ddd;
    border-radius: 10px; outline: none; transition: border 0.2s;
  }
  #barcodeInput:focus { border-color: #667eea; box-shadow: 0 0 0 3px rgba(102,126,234,0.15); }

  /* ── Autocomplete Dropdown ── */
  .autocomplete-list {
    position: absolute; top: 100%; left: 0; right: 0; z-index: 100;
    background: #fff; border: 1px solid #ddd; border-radius: 10px;
    max-height: 300px; overflow-y: auto; display: none;
    box-shadow: 0 8px 30px rgba(0,0,0,0.12);
  }
  .autocomplete-list.show { display: block; }
  .ac-item {
    padding: 10px 16px; cursor: pointer; display: flex; justify-content: space-between;
    align-items: center; border-bottom: 1px solid #f0f0f0; transition: background 0.1s;
  }
  .ac-item:last-child { border-bottom: none; }
  .ac-item:hover, .ac-item.active { background: #e8f5e9; }
  .ac-item .name { font-weight: 500; }
  .ac-item .meta { font-size: 0.85rem; color: #888; }
  .ac-item .price { font-weight: 600; color: #11998e; }

  /* ── Settings Row ── */
  .settings-row { display: flex; gap: 12px; margin-bottom: 16px; flex-wrap: wrap; }
  .settings-row select, .settings-row input[type="number"] {
    padding: 8px 12px; border: 1px solid #ddd; border-radius: 8px; font-size: 14px;
  }
  .settings-row label { font-size: 0.75rem; color: #666; display: block; margin-bottom: 2px; }

  /* ── Bill Table ── */
  .bill-table { width: 100%; border-collapse: collapse; margin-bottom: 16px; background: #fff; border-radius: 10px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }
  .bill-table thead { background: #f0f2f6; }
  .bill-table th { padding: 10px 12px; font-size: 0.8rem; font-weight: 600; color: #555; text-align: left; }
  .bill-table td { padding: 8px 12px; border-top: 1px solid #f0f0f0; font-size: 0.9rem; }
  .bill-table .qty-input { width: 70px; padding: 6px 8px; border: 1px solid #ddd; border-radius: 6px; text-align: center; font-size: 14px; }
  .bill-table .del-btn { background: #ff4444; color: #fff; border: none; padding: 6px 12px; border-radius: 6px; cursor: pointer; font-size: 0.85rem; }
  .bill-table .del-btn:hover { background: #cc0000; }

  .empty-bill { text-align: center; padding: 40px; background: #fff; border-radius: 10px; color: #aaa; border: 2px dashed #ddd; }

  /* ── Summary ── */
  .summary { display: flex; justify-content: space-between; align-items: center; background: #fff; padding: 16px 20px; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); margin-bottom: 16px; }
  .summary .total { font-size: 2rem; font-weight: 700; color: #11998e; }
  .summary .details { font-size: 0.9rem; color: #666; }

  /* ── Buttons ── */
  .btn-row { display: flex; gap: 10px; flex-wrap: wrap; }
  .btn { padding: 12px 24px; border: none; border-radius: 10px; font-size: 1rem; font-weight: 600; cursor: pointer; transition: transform 0.1s, box-shadow 0.2s; }
  .btn:hover { transform: translateY(-1px); box-shadow: 0 4px 12px rgba(0,0,0,0.15); }
  .btn-save { background: linear-gradient(135deg, #11998e, #38ef7d); color: #fff; }
  .btn-clear { background: #ff4444; color: #fff; }
  .btn-print { background: linear-gradient(135deg, #667eea, #764ba2); color: #fff; }

  .toast { position: fixed; bottom: 20px; right: 20px; padding: 12px 24px; background: #333; color: #fff; border-radius: 10px; font-size: 0.9rem; z-index: 999; opacity: 0; transition: opacity 0.3s; }
  .toast.show { opacity: 1; }

  .shortcut-hint { font-size: 0.7rem; color: #999; margin-top: 8px; }
</style>
</head>
<body>

<div class="header">
  <div>
    <h1>🧾 Billing Counter</h1>
    <span class="store-name" id="storeName"></span>
  </div>
  <div style="display:flex;gap:10px;align-items:center;">
    <a href="/" style="color:#fff;text-decoration:none;opacity:0.8;">← Back to Streamlit</a>
  </div>
</div>

<div class="container">
  <!-- Settings -->
  <div class="settings-row">
    <div>
      <label>Customer</label>
      <select id="customerSelect"><option>Walk-in Customer</option></select>
    </div>
    <div>
      <label>Payment</label>
      <select id="paymentMethod">
        <option>Cash</option><option>UPI</option><option>Card</option><option>Net Banking</option>
      </select>
    </div>
    <div>
      <label>Bill Discount %</label>
      <input type="number" id="discountPct" value="0" min="0" max="100" step="0.5">
    </div>
    <div style="display:flex;align-items:end;gap:4px;">
      <label><input type="checkbox" id="wholesaleCheck"> Wholesale</label>
    </div>
  </div>

  <!-- Search -->
  <div class="search-row">
    <div>
      <label>📷 Scan Barcode / Enter Code</label>
      <input type="text" id="barcodeInput" placeholder="Scan barcode..." autocomplete="off">
    </div>
    <div class="search-section">
      <label>🔍 Search Product (type to see suggestions)</label>
      <input type="text" id="searchInput" placeholder="Type product name..." autocomplete="off" autofocus>
      <div class="autocomplete-list" id="acList"></div>
    </div>
  </div>
  <div class="shortcut-hint">💡 Type to search → Arrow keys to navigate → Enter to add | Tab to switch to barcode</div>

  <!-- Bill Table -->
  <div id="billTableContainer"></div>

  <!-- Summary -->
  <div id="summaryContainer" style="display:none;"></div>

  <!-- Actions -->
  <div class="btn-row" id="actionButtons" style="display:none;">
    <button class="btn btn-save" onclick="saveBill()">💾 Save & Print</button>
    <button class="btn btn-print" onclick="printBill()">🖨️ Print Only</button>
    <button class="btn btn-clear" onclick="clearBill()">🗑️ Clear All</button>
  </div>
</div>

<div class="toast" id="toast"></div>

<script>
// ──────── State ────────
let billItems = [];
let allProducts = [];
let acIndex = -1;
let acResults = [];
let searchTimeout = null;

// ──────── Init ────────
async function init() {
  const [storeRes, productsRes, customersRes] = await Promise.all([
    fetch('/api/store'), fetch('/api/products'), fetch('/api/customers')
  ]);
  const store = await storeRes.json();
  allProducts = await productsRes.json();
  const customers = await customersRes.json();

  document.getElementById('storeName').textContent = store.name || '';

  const sel = document.getElementById('customerSelect');
  customers.forEach(c => {
    const opt = document.createElement('option');
    opt.value = c.name; opt.textContent = c.name;
    sel.appendChild(opt);
  });

  document.getElementById('searchInput').focus();
}

// ──────── Search with Autocomplete ────────
const searchInput = document.getElementById('searchInput');
const acList = document.getElementById('acList');

searchInput.addEventListener('input', function() {
  clearTimeout(searchTimeout);
  const q = this.value.trim();
  if (q.length < 1) { hideAC(); return; }
  searchTimeout = setTimeout(() => doSearch(q), 150);
});

searchInput.addEventListener('keydown', function(e) {
  if (e.key === 'ArrowDown') { e.preventDefault(); moveAC(1); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); moveAC(-1); }
  else if (e.key === 'Enter') {
    e.preventDefault();
    if (acIndex >= 0 && acResults[acIndex]) {
      addProduct(acResults[acIndex]);
    } else if (acResults.length > 0) {
      addProduct(acResults[0]);
    }
  }
  else if (e.key === 'Escape') { hideAC(); }
});

// Keep cursor here on focus loss from this input
searchInput.addEventListener('blur', function() {
  // Delay hiding to allow click on autocomplete item
  setTimeout(() => hideAC(), 200);
});

async function doSearch(q) {
  const res = await fetch('/api/search?q=' + encodeURIComponent(q));
  acResults = await res.json();
  acIndex = -1;
  renderAC();
}

function renderAC() {
  if (acResults.length === 0) { hideAC(); return; }
  const wholesale = document.getElementById('wholesaleCheck').checked;
  acList.innerHTML = acResults.map((p, i) => {
    const price = wholesale && p.wholesale_price ? p.wholesale_price : p.selling_price;
    const displayName = p.display_name || p.name;
    return `<div class="ac-item${i === acIndex ? ' active' : ''}" onmousedown="addProduct(acResults[${i}])">
      <div>
        <div class="name">${displayName}</div>
        <div class="meta">${p.name} | ${p.unit || 'piece'} | Stock: ${p.stock}</div>
      </div>
      <div class="price">₹${Number(price).toFixed(2)}</div>
    </div>`;
  }).join('');
  acList.classList.add('show');
}

function moveAC(dir) {
  if (acResults.length === 0) return;
  acIndex = Math.max(-1, Math.min(acResults.length - 1, acIndex + dir));
  renderAC();
}

function hideAC() { acList.classList.remove('show'); acIndex = -1; }

// ──────── Barcode ────────
document.getElementById('barcodeInput').addEventListener('keydown', async function(e) {
  if (e.key === 'Enter') {
    e.preventDefault();
    const code = this.value.trim();
    if (!code) return;
    try {
      const res = await fetch('/api/barcode/' + encodeURIComponent(code));
      if (res.ok) {
        const p = await res.json();
        addProduct(p);
      } else {
        showToast('❌ No product found for: ' + code);
      }
    } catch(err) { showToast('❌ Error scanning barcode'); }
    this.value = '';
    searchInput.focus();
  }
});

// ──────── Add Product ────────
function addProduct(product) {
  const wholesale = document.getElementById('wholesaleCheck').checked;
  const price = wholesale && product.wholesale_price ? product.wholesale_price : product.selling_price;
  const purchasePrice = product.purchase_price || 0;

  const existing = billItems.find(item => item.product_id === product.id);
  if (existing) {
    existing.qty += 1;
    existing.total = existing.qty * existing.price;
  } else {
    billItems.push({
      product_id: product.id,
      product: product.name,
      display_name: product.display_name || product.name,
      qty: 1,
      unit: product.unit || 'piece',
      price: price,
      purchase_price: purchasePrice,
      gst_rate: product.gst_rate || 0,
      hsn_code: product.hsn_code || '',
      total: price,
    });
  }

  // Clear search & refocus
  searchInput.value = '';
  hideAC();
  searchInput.focus();

  showToast('✅ Added: ' + product.name);
  renderBill();
}

// ──────── Render Bill ────────
function renderBill() {
  const container = document.getElementById('billTableContainer');
  const summary = document.getElementById('summaryContainer');
  const actions = document.getElementById('actionButtons');

  if (billItems.length === 0) {
    container.innerHTML = '<div class="empty-bill"><h3>🛒 No items in bill</h3><p>Search or scan products to add</p></div>';
    summary.style.display = 'none';
    actions.style.display = 'none';
    return;
  }

  let html = `<table class="bill-table"><thead><tr>
    <th>No</th><th>Product</th><th>Qty</th><th>Unit</th><th>Rate</th><th>Total</th><th>Del</th>
  </tr></thead><tbody>`;

  billItems.forEach((item, idx) => {
    html += `<tr>
      <td>${idx + 1}</td>
      <td>${item.display_name || item.product}</td>
      <td><input type="number" class="qty-input" value="${item.qty}" min="0.01" step="1"
           onchange="updateQty(${idx}, this.value)" onfocus="this.select()"></td>
      <td>${item.unit}</td>
      <td>₹${Number(item.price).toFixed(2)}</td>
      <td>₹${Number(item.total).toFixed(2)}</td>
      <td><button class="del-btn" onclick="removeItem(${idx})">🗑️</button></td>
    </tr>`;
  });
  html += '</tbody></table>';
  container.innerHTML = html;

  // Summary
  const discountPct = parseFloat(document.getElementById('discountPct').value) || 0;
  const subtotal = billItems.reduce((s, i) => s + i.total, 0);
  const discountAmt = subtotal * (discountPct / 100);
  const grandTotal = Math.round(subtotal - discountAmt);
  const roundOff = grandTotal - (subtotal - discountAmt);

  summary.style.display = 'flex';
  summary.className = 'summary';
  summary.innerHTML = `
    <div class="details">
      <strong>Subtotal:</strong> ₹${subtotal.toFixed(2)} |
      <strong>Items:</strong> ${billItems.length} |
      <strong>Qty:</strong> ${billItems.reduce((s, i) => s + i.qty, 0).toFixed(2)}
      ${discountPct > 0 ? ` | <strong>Disc (${discountPct}%):</strong> -₹${discountAmt.toFixed(2)}` : ''}
      ${roundOff !== 0 ? ` | <strong>Round:</strong> ₹${roundOff >= 0 ? '+' : ''}${roundOff.toFixed(2)}` : ''}
    </div>
    <div class="total">Grand Total: ₹${grandTotal.toFixed(2)}</div>
  `;
  actions.style.display = 'flex';
}

function updateQty(idx, val) {
  const qty = parseFloat(val);
  if (qty <= 0) { removeItem(idx); return; }
  billItems[idx].qty = qty;
  billItems[idx].total = qty * billItems[idx].price;
  renderBill();
  // Refocus search after qty change
  searchInput.focus();
}

function removeItem(idx) {
  billItems.splice(idx, 1);
  renderBill();
  searchInput.focus();
}

function clearBill() {
  if (billItems.length > 0 && !confirm('Clear all items?')) return;
  billItems = [];
  renderBill();
  searchInput.focus();
}

// ──────── Save Bill ────────
async function saveBill() {
  if (billItems.length === 0) { showToast('❌ No items to save'); return; }

  const discountPct = parseFloat(document.getElementById('discountPct').value) || 0;
  const subtotal = billItems.reduce((s, i) => s + i.total, 0);
  const discountAmt = subtotal * (discountPct / 100);
  const grandTotal = Math.round(subtotal - discountAmt);

  const data = {
    customer_name: document.getElementById('customerSelect').value,
    items: billItems,
    subtotal: subtotal,
    discount: discountAmt,
    gst: 0,
    grand_total: grandTotal,
    payment_method: document.getElementById('paymentMethod').value,
    bill_type: 'sales',
    is_wholesale: document.getElementById('wholesaleCheck').checked,
  };

  try {
    const res = await fetch('/api/save_bill', {
      method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)
    });
    const bill = await res.json();
    showToast('✅ Bill ' + bill.bill_number + ' saved!');
    printBillReceipt(bill, data);
    billItems = [];
    renderBill();
    searchInput.focus();
  } catch(err) {
    showToast('❌ Error saving bill');
  }
}

// ──────── Print ────────
function printBill() {
  if (billItems.length === 0) return;
  const discountPct = parseFloat(document.getElementById('discountPct').value) || 0;
  const subtotal = billItems.reduce((s, i) => s + i.total, 0);
  const grandTotal = Math.round(subtotal - subtotal * (discountPct / 100));
  printBillReceipt(null, { customer_name: document.getElementById('customerSelect').value, subtotal, grand_total: grandTotal });
}

function printBillReceipt(bill, data) {
  const storeName = document.getElementById('storeName').textContent;
  const now = new Date();
  const dateStr = now.toLocaleDateString('en-IN');
  const billNo = bill ? bill.bill_number : 'PREVIEW';

  let rows = billItems.map((item, i) =>
    `<tr><td>${i+1}.</td><td>${item.display_name || item.product}</td><td style="text-align:center">${item.qty}</td><td style="text-align:center">${item.unit}</td><td style="text-align:right">${item.total.toFixed(2)}</td></tr>`
  ).join('');

  const html = `<html><head><title>Bill</title>
    <style>@page{margin:0;size:80mm auto;}body{margin:0;padding:5px;font-family:Courier New,monospace;width:76mm;}table{width:100%;border-collapse:collapse;}td,th{padding:3px;font-size:12px;}</style>
    </head><body>
    <p style="text-align:center;font-weight:bold;font-size:14px;">${storeName}</p>
    <p style="text-align:center;font-size:18px;font-weight:bold;letter-spacing:3px;">CASH BILL</p>
    <p style="font-size:12px;">Bill No: ${billNo} <span style="float:right">Date: ${dateStr}</span></p>
    <hr style="border:1px dashed #000;">
    <table><tr><th>No</th><th>Item</th><th>Qty</th><th></th><th style="text-align:right">Amt</th></tr>${rows}</table>
    <hr style="border:1px dashed #000;">
    <table><tr><td style="font-size:14px;font-weight:bold;">NET AMOUNT</td><td style="font-size:22px;font-weight:bold;text-align:right;">${data.grand_total.toFixed(2)}</td></tr></table>
    <hr style="border:1px dashed #000;">
    <p style="font-size:11px;">Total Items: ${billItems.length} | Total Qty: ${billItems.reduce((s,i)=>s+i.qty,0).toFixed(2)}</p>
    </body></html>`;

  const w = window.open('', '_blank');
  w.document.write(html);
  w.document.close();
  w.print();
}

// ──────── Toast ────────
function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), 2000);
}

// ──────── Discount change rerenders ────────
document.getElementById('discountPct').addEventListener('change', renderBill);

// ──────── Init ────────
init();
renderBill();
</script>
</body>
</html>
"""


@app.route("/billing")
def billing_page():
    return render_template_string(BILLING_HTML)


@app.route("/")
def index():
    return '<h2>QuickBill India</h2><p><a href="/billing">Go to Billing Page</a></p>'


if __name__ == "__main__":
    app.run(debug=True, port=5000)
