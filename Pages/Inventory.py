import streamlit as st
import pandas as pd
import io
import base64
import barcode
from barcode.writer import SVGWriter
from db import (get_products, add_product, update_product, delete_product,
                get_low_stock_products, CATEGORIES, UNITS, get_stock_logs,
                adjust_stock, get_bills, get_suppliers, add_wastage, get_wastage)
from tamil_dict import get_tamil_suggestions

st.set_page_config(page_title="Inventory", layout="wide")

st.markdown("""
<style>
    .inv-header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 1.5rem; border-radius: 12px; margin-bottom: 1rem; }
    .inv-header h1 { color: white; margin: 0; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="inv-header"><h1>📦 Inventory Management</h1></div>', unsafe_allow_html=True)

products = get_products()
low_stock = get_low_stock_products()

s1, s2, s3, s4 = st.columns(4)
with s1:
    st.metric("Total Products", len(products))
with s2:
    total_value = sum(p["selling_price"] * p["stock"] for p in products)
    st.metric("Inventory Value", f"₹{total_value:,.0f}")
with s3:
    st.metric("Low Stock Items", len(low_stock), delta=f"-{len(low_stock)}" if low_stock else None, delta_color="inverse")
with s4:
    categories_used = len(set(p.get("category", "Others") for p in products))
    st.metric("Categories", categories_used)

st.markdown("---")

tab_add, tab_view, tab_edit, tab_stock_adj, tab_stock_log, tab_wastage, tab_barcode, tab_analysis, tab_excel = st.tabs([
    "➕ Add Product", "📋 View Inventory", "✏️ Edit / Delete",
    "🔧 Stock Adjustment", "📊 Stock Log", "🗑️ Wastage", "🏷️ Barcode Labels", "📈 Analysis", "📥 Import/Export"
])

# ==================== ADD PRODUCT ====================
with tab_add:
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("Product Details")
        typed_name = st.text_input("Product Name (type in English or Tamil)")

        suggestions = get_tamil_suggestions(typed_name)
        if suggestions:
            options = [s["display"] for s in suggestions]
            selected = st.selectbox("Tamil Suggestion", options)
            selected_tamil = next(s["tamil"] for s in suggestions if s["display"] == selected)
            product_name = selected_tamil
            st.success(f"Selected: **{product_name}**")
        elif typed_name:
            product_name = typed_name
        else:
            product_name = ""

        category = st.selectbox("Category", CATEGORIES)
        bc_col1, bc_col2 = st.columns([3, 1])
        with bc_col1:
            barcode_val = st.text_input("Barcode / SKU (optional)", value=st.session_state.get("gen_barcode_add", ""))
        with bc_col2:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("🔄 Generate", key="gen_bc_add", use_container_width=True):
                import random
                generated = str(random.randint(2000000000000, 2999999999999))
                st.session_state["gen_barcode_add"] = generated
                st.rerun()
        suppliers = get_suppliers()
        supplier_opts = ["None"] + [f"{s['name']} (ID: {s['id']})" for s in suppliers]
        supplier_sel = st.selectbox("Supplier", supplier_opts)
        supplier_id = int(supplier_sel.split("ID: ")[1].rstrip(")")) if supplier_sel != "None" else None

    with col_right:
        st.subheader("Pricing & Stock")
        p_col1, p_col2, p_col3 = st.columns(3)
        with p_col1:
            purchase_price = st.number_input("Purchase Price (₹)", min_value=0.0, format="%.2f")
        with p_col2:
            selling_price = st.number_input("Retail Price (₹)", min_value=0.0, format="%.2f")
        with p_col3:
            wholesale_price = st.number_input("Wholesale Price (₹)", min_value=0.0, format="%.2f")

        p2_col1, p2_col2, p2_col3 = st.columns(3)
        with p2_col1:
            mrp = st.number_input("MRP (₹)", min_value=0.0, format="%.2f")
        with p2_col2:
            dealer_price = st.number_input("Dealer Price (₹)", min_value=0.0, format="%.2f")
        with p2_col3:
            gst_rate = st.number_input("GST Rate (%)", min_value=0.0, max_value=100.0, value=0.0, step=0.5)

        if selling_price > 0 and purchase_price > 0:
            margin = ((selling_price - purchase_price) / purchase_price) * 100
            st.markdown(f"**Profit Margin: {margin:.1f}%** {'✅' if margin > 0 else '⚠️'}")

        u_col, s_col, m_col = st.columns(3)
        with u_col:
            unit = st.selectbox("Unit", UNITS)
        with s_col:
            stock = st.number_input(f"Stock ({unit})", min_value=0.0, format="%f")
        with m_col:
            min_stock = st.number_input(f"Min Stock ({unit})", min_value=0.0, value=5.0, format="%f")

        code_col1, code_col2 = st.columns(2)
        with code_col1:
            product_code = st.text_input("Product Code (auto if blank)")
        with code_col2:
            hsn_code = st.text_input("HSN Code (for GST)")

    if st.button("💾 Save Product", type="primary", use_container_width=True):
        if not product_name:
            st.error("Please enter a product name.")
        elif selling_price <= 0:
            st.error("Selling price must be greater than 0.")
        else:
            add_product(product_name, purchase_price, selling_price, stock, unit, category, barcode_val, min_stock, wholesale_price, supplier_id,
                        product_code=product_code, hsn_code=hsn_code, gst_rate=gst_rate, mrp=mrp, dealer_price=dealer_price)
            st.success(f"Product '{product_name}' saved successfully!")
            st.rerun()

# ==================== VIEW INVENTORY ====================
with tab_view:
    if not products:
        st.info("No products in inventory yet.")
    else:
        # Top warnings
        out_of_stock_prods = [p for p in products if p["stock"] == 0]
        if out_of_stock_prods:
            st.markdown(f'<div style="background:#ffcccc;border:2px solid #ff4444;border-radius:8px;padding:10px 14px;margin-bottom:8px;"><strong>🚨 {len(out_of_stock_prods)} product(s) OUT OF STOCK: {", ".join(p["name"] for p in out_of_stock_prods[:5])}{"..." if len(out_of_stock_prods)>5 else ""}</strong></div>', unsafe_allow_html=True)
        if low_stock and len(low_stock) != len(out_of_stock_prods):
            low_only = [p for p in low_stock if p["stock"] > 0]
            if low_only:
                st.markdown(f'<div style="background:#fff3cd;border:2px solid #ffc107;border-radius:8px;padding:10px 14px;margin-bottom:8px;"><strong>⚠️ {len(low_only)} product(s) LOW STOCK: {", ".join(p["name"] for p in low_only[:5])}{"..." if len(low_only)>5 else ""}</strong></div>', unsafe_allow_html=True)

        # Non-moving stock check
        all_bills = get_bills()
        sold_names = set()
        for b in all_bills:
            if b.get("status", "active") == "active":
                for item in b.get("items", []):
                    sold_names.add(item.get("product", ""))
        non_moving = [p for p in products if p["name"] not in sold_names and p["stock"] > 0]
        if non_moving:
            nm_value = sum(p["purchase_price"] * p["stock"] for p in non_moving)
            st.markdown(f'<div style="background:#e8e8ff;border:2px solid #667eea;border-radius:8px;padding:10px 14px;margin-bottom:8px;"><strong>🚫 {len(non_moving)} non-moving product(s) (never sold) — ₹{nm_value:,.0f} blocked capital</strong></div>', unsafe_allow_html=True)

        filter_col1, filter_col2, filter_col3 = st.columns(3)
        with filter_col1:
            search = st.text_input("🔍 Search products", key="search_prod")
        with filter_col2:
            cat_filter = st.selectbox("Filter by Category", ["All"] + CATEGORIES, key="cat_filter")
        with filter_col3:
            stock_filter = st.selectbox("Stock Status", ["All", "Low Stock", "In Stock", "Out of Stock", "Non-Moving"], key="stock_filter")

        df = pd.DataFrame(products)

        if search:
            df = df[df["name"].str.contains(search, case=False, na=False)]
        if cat_filter != "All" and "category" in df.columns:
            df = df[df["category"] == cat_filter]
        if stock_filter == "Low Stock" and "min_stock" in df.columns:
            df = df[df["stock"] <= df["min_stock"]]
        elif stock_filter == "Out of Stock":
            df = df[df["stock"] == 0]
        elif stock_filter == "In Stock":
            df = df[df["stock"] > 0]
        elif stock_filter == "Non-Moving":
            nm_names = set(p["name"] for p in non_moving)
            df = df[df["name"].isin(nm_names)]

        if not df.empty:
            display_cols = ["id", "product_code", "name", "category", "purchase_price", "selling_price", "wholesale_price", "mrp", "gst_rate", "stock", "unit", "min_stock", "barcode", "hsn_code"]
            available_cols = [c for c in display_cols if c in df.columns]
            display_df = df[available_cols].sort_values("name")
            display_df.index = range(1, len(display_df) + 1)

            def highlight_stock(row):
                if row.get("stock", 0) == 0:
                    return ["background-color: #ffcccc"] * len(row)
                elif row.get("stock", 0) <= row.get("min_stock", 5):
                    return ["background-color: #fff3cd"] * len(row)
                return [""] * len(row)

            styled = display_df.style.apply(highlight_stock, axis=1)
            st.dataframe(styled, use_container_width=True, height=500)
            st.caption(f"Showing {len(display_df)} products | 🔴 Out of stock | 🟡 Low stock")

            st.download_button("📥 Download Inventory CSV", data=display_df.to_csv(index=False), file_name="inventory.csv", mime="text/csv")
        else:
            st.warning("No products match your filters.")

# ==================== EDIT / DELETE ====================
with tab_edit:
    if not products:
        st.info("No products to edit.")
    else:
        product_names = [f"{p['name']} (ID: {p['id']})" for p in products]
        selected_edit = st.selectbox("Select Product to Edit", product_names, key="edit_select")
        sel_id = int(selected_edit.split("ID: ")[1].rstrip(")"))
        sel_product = next(p for p in products if p["id"] == sel_id)

        # Generate barcode button (outside form since forms can't have regular buttons)
        if not sel_product.get("barcode"):
            if st.button(f"🔄 Generate Barcode for {sel_product['name']}", key="gen_bc_edit"):
                import random
                generated = str(random.randint(2000000000000, 2999999999999))
                st.session_state[f"gen_barcode_edit_{sel_id}"] = generated
                st.rerun()

        with st.form("edit_form"):
            st.subheader(f"Editing: {sel_product['name']}")
            e_col1, e_col2 = st.columns(2)
            with e_col1:
                new_name = st.text_input("Name", value=sel_product["name"])
                new_cat = st.selectbox("Category", CATEGORIES, index=CATEGORIES.index(sel_product.get("category", "Others")) if sel_product.get("category", "Others") in CATEGORIES else len(CATEGORIES) - 1)
                new_purchase = st.number_input("Purchase Price", value=float(sel_product["purchase_price"]), format="%.2f")
                new_wholesale = st.number_input("Wholesale Price", value=float(sel_product.get("wholesale_price", sel_product["selling_price"])), format="%.2f")
                new_mrp = st.number_input("MRP", value=float(sel_product.get("mrp", sel_product["selling_price"])), format="%.2f")
                new_dealer = st.number_input("Dealer Price", value=float(sel_product.get("dealer_price", sel_product["purchase_price"])), format="%.2f")
            with e_col2:
                new_selling = st.number_input("Selling Price", value=float(sel_product["selling_price"]), format="%.2f")
                new_unit = st.selectbox("Unit", UNITS, index=UNITS.index(sel_product.get("unit", "piece")) if sel_product.get("unit", "piece") in UNITS else 0)
                new_stock = st.number_input("Stock", value=float(sel_product["stock"]), format="%f")
                new_min = st.number_input("Min Stock", value=float(sel_product.get("min_stock", 0)), format="%f")
                new_gst_rate = st.number_input("GST Rate (%)", value=float(sel_product.get("gst_rate", 0)), min_value=0.0, max_value=100.0, step=0.5)
                new_hsn = st.text_input("HSN Code", value=sel_product.get("hsn_code", ""))
                new_code = st.text_input("Product Code", value=sel_product.get("product_code", ""))
                new_barcode = st.text_input("Barcode", value=st.session_state.get(f"gen_barcode_edit_{sel_id}", sel_product.get("barcode", "")))

            btn_col1, btn_col2 = st.columns(2)
            with btn_col1:
                submitted = st.form_submit_button("💾 Update Product", type="primary", use_container_width=True)
            with btn_col2:
                deleted = st.form_submit_button("🗑️ Delete Product", use_container_width=True)

            if submitted:
                update_product(sel_id, {
                    "name": new_name, "category": new_cat, "purchase_price": new_purchase,
                    "selling_price": new_selling, "wholesale_price": new_wholesale,
                    "mrp": new_mrp, "dealer_price": new_dealer,
                    "gst_rate": new_gst_rate, "hsn_code": new_hsn,
                    "product_code": new_code, "barcode": new_barcode,
                    "unit": new_unit, "stock": new_stock, "min_stock": new_min,
                })
                st.success(f"Updated '{new_name}'!")
                st.rerun()
            if deleted:
                delete_product(sel_id)
                st.success(f"Deleted '{sel_product['name']}'!")
                st.rerun()

# ==================== STOCK ADJUSTMENT ====================
with tab_stock_adj:
    st.subheader("🔧 Physical Stock Adjustment")
    st.caption("Use this to correct stock after physical count.")

    if not products:
        st.info("No products.")
    else:
        adj_prod = st.selectbox("Select Product", [f"{p['name']} (ID: {p['id']}) — Current: {p['stock']} {p.get('unit','')}" for p in products], key="adj_prod")
        adj_id = int(adj_prod.split("ID: ")[1].split(")")[0])
        adj_p = next(p for p in products if p["id"] == adj_id)

        ac1, ac2 = st.columns(2)
        with ac1:
            st.markdown(f"**Current Stock:** {adj_p['stock']} {adj_p.get('unit','')}")
        with ac2:
            new_stock_val = st.number_input("New Stock Count", min_value=0.0, value=float(adj_p["stock"]), format="%f", key="adj_new")

        adj_reason = st.text_input("Reason", value="Physical stock count", key="adj_reason")
        if st.button("✅ Adjust Stock", type="primary", use_container_width=True):
            adjust_stock(adj_id, new_stock_val, adj_reason)
            diff = new_stock_val - adj_p["stock"]
            st.success(f"Stock adjusted for {adj_p['name']}: {adj_p['stock']} → {new_stock_val} (diff: {diff:+.2f})")
            st.rerun()

# ==================== STOCK LOG ====================
with tab_stock_log:
    st.subheader("📊 Stock Movement History")

    logs = get_stock_logs()
    if not logs:
        st.info("No stock movements recorded yet.")
    else:
        log_filter = st.selectbox("Filter by Product", ["All"] + list(set(l["product_name"] for l in logs)), key="log_filter")
        if log_filter != "All":
            logs = [l for l in logs if l["product_name"] == log_filter]

        ldf = pd.DataFrame(logs)
        display_cols = ["product_name", "type", "qty_change", "new_stock", "note", "created_at"]
        avail = [c for c in display_cols if c in ldf.columns]
        ldf = ldf[avail].sort_values("created_at", ascending=False)
        ldf.index = range(1, len(ldf) + 1)

        def color_log(row):
            if row.get("qty_change", 0) > 0:
                return ["background-color: #ccffcc"] * len(row)
            elif row.get("qty_change", 0) < 0:
                return ["background-color: #ffcccc"] * len(row)
            return [""] * len(row)

        styled = ldf.style.apply(color_log, axis=1)
        st.dataframe(styled, use_container_width=True, height=500)
        st.download_button("📥 Download Stock Log CSV", data=ldf.to_csv(index=False), file_name="stock_log.csv", mime="text/csv")

# ==================== WASTAGE ====================
with tab_wastage:
    st.subheader("🗑️ Wastage / Damage Tracking")
    st.caption("Record product wastage, damage, or expiry. Stock will be automatically deducted.")

    if not products:
        st.info("No products.")
    else:
        w_prod = st.selectbox(
            "Select Product",
            [f"{p['name']} (ID: {p['id']}) — Stock: {p['stock']} {p.get('unit','')}" for p in products],
            key="wastage_prod"
        )
        w_id = int(w_prod.split("ID: ")[1].split(")")[0])
        w_p = next(p for p in products if p["id"] == w_id)

        wc1, wc2 = st.columns(2)
        with wc1:
            w_qty = st.number_input("Wastage Qty", min_value=0.01, max_value=float(w_p["stock"]) if w_p["stock"] > 0 else 9999.0, value=1.0, format="%f")
        with wc2:
            w_reason = st.selectbox("Reason", ["Expired", "Damaged", "Spoiled", "Broken", "Theft", "Other"])

        w_note = st.text_input("Additional Note (optional)", key="wastage_note")

        if st.button("🗑️ Record Wastage", type="primary", use_container_width=True):
            reason_text = f"{w_reason}: {w_note}" if w_note else w_reason
            add_wastage(w_id, w_p["name"], w_qty, w_p.get("unit", "piece"), reason_text)
            cost = w_qty * w_p["purchase_price"]
            st.success(f"Recorded {w_qty} {w_p.get('unit','')} of {w_p['name']} as wastage. Loss: ₹{cost:.2f}")
            st.rerun()

    st.markdown("---")
    st.markdown("### Wastage History")
    wastage_logs = get_wastage()
    if wastage_logs:
        wdf = pd.DataFrame(wastage_logs)
        w_cols = [c for c in ["product_name", "qty", "unit", "reason", "created_at"] if c in wdf.columns]
        wdf = wdf[w_cols].sort_values("created_at", ascending=False)
        wdf.index = range(1, len(wdf) + 1)
        st.dataframe(wdf, use_container_width=True, height=400)

        total_wastage_cost = 0
        for w in wastage_logs:
            p = next((p for p in products if p["id"] == w["product_id"]), None)
            if p:
                total_wastage_cost += w["qty"] * p["purchase_price"]
        st.markdown(f"**Total Wastage Loss: ₹{total_wastage_cost:,.2f}**")
    else:
        st.info("No wastage recorded yet.")

# ==================== BARCODE LABELS ====================
with tab_barcode:
    st.subheader("🏷️ Barcode Label Generator & Printer")
    st.caption("Generate and print barcode stickers using your printer (thermal / A4 sheet).")

    if not products:
        st.info("No products in inventory.")
    else:
        # --- Label size config ---
        lc1, lc2, lc3 = st.columns(3)
        with lc1:
            label_size = st.selectbox("Label Size", [
                "38 x 25 mm (small sticker)",
                "50 x 25 mm (standard)",
                "50 x 38 mm (medium)",
                "A4 sheet (grid)",
            ], key="label_size")
        with lc2:
            show_price = st.checkbox("Show price on label", value=True, key="show_price_lbl")
        with lc3:
            show_storename = st.checkbox("Show store name", value=False, key="show_store_lbl")

        # Size mapping (width_mm, height_mm)
        size_map = {
            "38 x 25 mm (small sticker)": (38, 25),
            "50 x 25 mm (standard)": (50, 25),
            "50 x 38 mm (medium)": (50, 38),
            "A4 sheet (grid)": (50, 30),
        }
        lbl_w, lbl_h = size_map[label_size]
        is_a4 = "A4" in label_size

        store_name = ""
        if show_storename:
            from db import get_store
            store_name = get_store().get("name", "")

        def generate_barcode_b64(value):
            """Generate barcode as base64-encoded SVG."""
            clean_val = "".join(c for c in str(value) if c.isdigit() or c.isalpha())
            if not clean_val:
                clean_val = "0000000"
            try:
                bc = barcode.get("code128", clean_val, writer=SVGWriter())
            except Exception:
                bc = barcode.get("code128", str(1000 + hash(value) % 9000), writer=SVGWriter())
            svg_buf = io.BytesIO()
            bc.write(svg_buf, {"module_width": 0.25, "module_height": 8, "font_size": 7, "text_distance": 1, "quiet_zone": 2})
            svg_bytes = svg_buf.getvalue()
            b64 = base64.b64encode(svg_bytes).decode("utf-8")
            return b64

        def make_label_html(product_name, b64_svg, price, barcode_num):
            """Build one label as HTML."""
            store_html = f'<div style="font-size:6px;color:#666;">{store_name}</div>' if show_storename and store_name else ''
            price_html = f'<div style="font-size:10px;font-weight:bold;">₹{price:.2f}</div>' if show_price else ''
            return f'''<div class="lbl">
                {store_html}
                <div style="font-size:8px;font-weight:bold;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;max-width:100%;">{product_name}</div>
                <img src="data:image/svg+xml;base64,{b64_svg}" style="width:90%;height:auto;"/>
                {price_html}
            </div>'''

        # --- Single Product ---
        st.markdown("---")
        st.markdown("### Single Product Label")
        bp_col1, bp_col2 = st.columns([3, 1])
        with bp_col1:
            barcode_prod = st.selectbox(
                "Select Product",
                [f"{p['name']} (Code: {p.get('product_code','N/A')}) | Barcode: {p.get('barcode','—')}" for p in products],
                key="barcode_prod_sel"
            )
        bp_idx = [f"{p['name']} (Code: {p.get('product_code','N/A')}) | Barcode: {p.get('barcode','—')}" for p in products].index(barcode_prod)
        bp = products[bp_idx]
        with bp_col2:
            label_qty = st.number_input("No. of Labels", min_value=1, max_value=200, value=1, key="label_qty")

        barcode_value = bp.get("barcode", "") or bp.get("product_code", "") or str(1000 + bp["id"])

        if not bp.get("barcode"):
            st.info(f"No barcode set. Using product code **{barcode_value}**.")
            if st.button("Save as product barcode", key="save_bc_single"):
                update_product(bp["id"], {"barcode": barcode_value})
                st.success(f"Barcode '{barcode_value}' saved!")
                st.rerun()

        b64 = generate_barcode_b64(barcode_value)
        one_label = make_label_html(bp["name"], b64, bp["selling_price"], barcode_value)

        # Preview (max 6)
        preview_n = min(label_qty, 6)
        preview_labels = one_label * preview_n
        label_css = f".lbl{{display:inline-block;text-align:center;border:1px dashed #ccc;padding:4px;margin:3px;background:#fff;border-radius:3px;width:{lbl_w}mm;height:{lbl_h}mm;overflow:hidden;box-sizing:border-box;vertical-align:top;}}"
        st.markdown(f'<style>{label_css}</style><div style="display:flex;flex-wrap:wrap;gap:2px;">{preview_labels}</div>', unsafe_allow_html=True)
        if label_qty > 6:
            st.caption(f"Showing 6 of {label_qty} labels")

        # Print button — builds full HTML page with all labels
        all_labels = one_label * label_qty

        page_css = f"""
            body{{margin:0;padding:2mm;}}
            .lbl{{display:inline-block;text-align:center;border:1px dashed #ccc;padding:3px;margin:1mm;background:#fff;width:{lbl_w}mm;height:{lbl_h}mm;overflow:hidden;box-sizing:border-box;vertical-align:top;page-break-inside:avoid;}}
            @media print{{body{{margin:0;padding:1mm;}} .lbl{{border:0.5px solid #ddd;}}}}
        """
        full_page = f"<html><head><style>{page_css}</style></head><body>{all_labels}</body></html>"
        full_b64 = base64.b64encode(full_page.encode("utf-8")).decode("utf-8")

        print_btn_html = f'''
        <button onclick="
            var w=window.open('','_blank');
            var html=atob('{full_b64}');
            w.document.write(html);
            w.document.close();
            setTimeout(function(){{w.print();}},500);
        " style="background:linear-gradient(135deg,#667eea,#764ba2);color:white;padding:12px 24px;font-size:15px;border:none;border-radius:8px;cursor:pointer;font-weight:bold;width:100%;">
        🖨️ Print {label_qty} Label(s)
        </button>'''
        st.components.v1.html(print_btn_html, height=55)

        # Download as HTML file
        st.download_button(
            "📥 Download Labels as HTML",
            data=full_page,
            file_name=f"barcode_labels_{bp['name'].replace(' ','_')}.html",
            mime="text/html",
        )

        # --- Bulk Print ---
        st.markdown("---")
        st.markdown("### Bulk Label Print")
        st.caption("Select multiple products and print all labels at once.")

        bulk_products = st.multiselect(
            "Select Products",
            [f"{p['name']} (Code: {p.get('product_code','N/A')})" for p in products],
            key="bulk_barcode_sel"
        )
        bulk_labels_per = st.number_input("Labels per product", min_value=1, max_value=50, value=1, key="bulk_labels_per")

        if bulk_products:
            bulk_all = ""
            bulk_count = 0
            for sel in bulk_products:
                prod_name = sel.split(" (Code:")[0]
                prod = next((p for p in products if p["name"] == prod_name), None)
                if prod:
                    bval = prod.get("barcode", "") or prod.get("product_code", "") or str(1000 + prod["id"])
                    b64_bulk = generate_barcode_b64(bval)
                    lbl = make_label_html(prod["name"], b64_bulk, prod["selling_price"], bval)
                    bulk_all += lbl * bulk_labels_per
                    bulk_count += bulk_labels_per

            # Preview
            st.markdown(f'<style>{label_css}</style><div style="display:flex;flex-wrap:wrap;gap:2px;">{bulk_all[:5000]}</div>', unsafe_allow_html=True)
            if bulk_count > 10:
                st.caption(f"Total: {bulk_count} labels")

            bulk_page = f"<html><head><style>{page_css}</style></head><body>{bulk_all}</body></html>"
            bulk_b64 = base64.b64encode(bulk_page.encode("utf-8")).decode("utf-8")

            bulk_btn = f'''
            <button onclick="
                var w=window.open('','_blank');
                var html=atob('{bulk_b64}');
                w.document.write(html);
                w.document.close();
                setTimeout(function(){{w.print();}},500);
            " style="background:linear-gradient(135deg,#667eea,#764ba2);color:white;padding:12px 24px;font-size:15px;border:none;border-radius:8px;cursor:pointer;font-weight:bold;width:100%;">
            🖨️ Print All {bulk_count} Labels
            </button>'''
            st.components.v1.html(bulk_btn, height=55)

            st.download_button(
                "📥 Download Bulk Labels as HTML",
                data=bulk_page,
                file_name="barcode_labels_bulk.html",
                mime="text/html",
            )

        # --- Auto-assign barcodes ---
        st.markdown("---")
        st.markdown("### Auto-Assign Barcodes")
        no_barcode = [p for p in products if not p.get("barcode")]
        if no_barcode:
            st.warning(f"{len(no_barcode)} product(s) have no barcode assigned.")
            if st.button(f"Auto-assign product codes as barcodes for {len(no_barcode)} products", type="primary", use_container_width=True):
                for p in no_barcode:
                    code = p.get("product_code", "") or str(1000 + p["id"])
                    update_product(p["id"], {"barcode": code})
                st.success(f"Barcodes assigned to {len(no_barcode)} products!")
                st.rerun()
        else:
            st.success("All products have barcodes assigned!")

# ==================== ANALYSIS ====================
with tab_analysis:
    st.subheader("📈 Stock & Product Analysis")

    if not products:
        st.info("No products to analyze.")
    else:
        # Category-wise stock report
        st.markdown("### Category-wise Stock Report")
        pdf = pd.DataFrame(products)
        if "category" in pdf.columns:
            cat_report = pdf.groupby("category").agg(
                products=("id", "count"),
                total_stock=("stock", "sum"),
                total_value=("selling_price", lambda x: (x * pdf.loc[x.index, "stock"]).sum()),
            ).reset_index()
            cat_report.columns = ["Category", "Products", "Total Stock", "Value (₹)"]
            st.dataframe(cat_report, use_container_width=True)

        # Fast/Slow moving products
        bills = get_bills()
        if bills:
            st.markdown("### Fast & Slow Moving Products")
            all_items = []
            for b in bills:
                if b.get("status", "active") == "active":
                    for item in b.get("items", []):
                        all_items.append(item)

            if all_items:
                idf = pd.DataFrame(all_items)
                sales_summary = idf.groupby("product").agg(
                    total_qty=("qty", "sum"),
                    total_revenue=("total", "sum"),
                    times_sold=("product", "count"),
                ).reset_index().sort_values("total_qty", ascending=False)

                fc1, fc2 = st.columns(2)
                with fc1:
                    st.markdown("**🔥 Fast Moving (Top 10)**")
                    fast = sales_summary.head(10)
                    fast.index = range(1, len(fast) + 1)
                    st.dataframe(fast, use_container_width=True)
                with fc2:
                    st.markdown("**🐢 Slow Moving (Bottom 10)**")
                    slow = sales_summary.tail(10)
                    slow.index = range(1, len(slow) + 1)
                    st.dataframe(slow, use_container_width=True)

                # Non-moving products
                sold_names = set(idf["product"].unique())
                non_moving = [p for p in products if p["name"] not in sold_names]
                if non_moving:
                    st.markdown(f"### 🚫 Non-Moving Products ({len(non_moving)})")
                    nmdf = pd.DataFrame(non_moving)[["name", "category", "stock", "unit", "selling_price"]]
                    nmdf.index = range(1, len(nmdf) + 1)
                    st.dataframe(nmdf, use_container_width=True)

        # Low stock alert
        if low_stock:
            st.markdown(f"### ⚠️ Low Stock Alert ({len(low_stock)} items)")
            lsdf = pd.DataFrame(low_stock)[["name", "stock", "min_stock", "unit", "category"]]
            lsdf.index = range(1, len(lsdf) + 1)
            st.dataframe(lsdf, use_container_width=True)

        # Smart Reorder Suggestions
        if bills:
            st.markdown("### 🔄 Smart Reorder Suggestions")
            st.caption("Based on last 30 days sales velocity — estimates when stock will run out and how much to order.")

            from datetime import datetime as _dt, timedelta as _td
            now_dt = _dt.now()
            thirty_days_ago = now_dt - _td(days=30)

            # Calculate daily sales rate per product
            recent_sales = {}
            for b in bills:
                if b.get("status", "active") != "active":
                    continue
                try:
                    bdate = _dt.strptime(b["created_at"], "%Y-%m-%d %H:%M:%S")
                except (ValueError, TypeError):
                    continue
                if bdate >= thirty_days_ago:
                    for item in b.get("items", []):
                        pname = item.get("product", "")
                        recent_sales[pname] = recent_sales.get(pname, 0) + item.get("qty", 0)

            reorder_list = []
            for p in products:
                daily_rate = recent_sales.get(p["name"], 0) / 30.0
                if daily_rate <= 0:
                    continue
                current_stock = p.get("stock", 0)
                days_left = current_stock / daily_rate if daily_rate > 0 else 999
                # Suggest reorder if stock will last < 15 days
                if days_left < 15:
                    # Suggest ordering 30 days worth of stock
                    suggested_qty = max(0, (daily_rate * 30) - current_stock)
                    reorder_list.append({
                        "Product": p["name"],
                        "Current Stock": f"{current_stock:.1f} {p.get('unit', '')}",
                        "Daily Sales": f"{daily_rate:.1f}",
                        "Days Left": f"{days_left:.0f}",
                        "Suggested Order": f"{suggested_qty:.0f} {p.get('unit', '')}",
                        "Est. Cost": f"₹{suggested_qty * p.get('purchase_price', 0):,.0f}",
                        "_urgency": days_left,
                    })

            if reorder_list:
                reorder_list.sort(key=lambda x: x["_urgency"])
                urgent = [r for r in reorder_list if r["_urgency"] <= 3]
                if urgent:
                    st.markdown(f'<div style="background:#ffcccc;border:2px solid #ff4444;border-radius:8px;padding:10px 14px;margin-bottom:8px;"><strong>🚨 {len(urgent)} product(s) will run out within 3 days!</strong></div>', unsafe_allow_html=True)

                rdf = pd.DataFrame(reorder_list)
                rdf = rdf.drop(columns=["_urgency"])
                rdf.index = range(1, len(rdf) + 1)

                def color_reorder(row):
                    days = float(row.get("Days Left", "999"))
                    if days <= 3:
                        return ["background-color: #ffcccc"] * len(row)
                    elif days <= 7:
                        return ["background-color: #fff3cd"] * len(row)
                    return ["background-color: #e8f5e9"] * len(row)

                styled = rdf.style.apply(color_reorder, axis=1)
                st.dataframe(styled, use_container_width=True)

                total_reorder_cost = sum(float(r["Est. Cost"].replace("₹", "").replace(",", "")) for r in reorder_list)
                st.markdown(f"**Total estimated reorder cost: ₹{total_reorder_cost:,.0f}**")
            else:
                st.success("All products have sufficient stock for the next 15 days based on current sales velocity!")

# ==================== EXCEL IMPORT/EXPORT ====================
with tab_excel:
    st.subheader("📥 Import / Export Products")

    # Export
    st.markdown("### Export Products to Excel")
    if products:
        exp_df = pd.DataFrame(products)
        export_cols = ["name", "category", "purchase_price", "selling_price", "wholesale_price", "stock", "unit", "min_stock", "barcode"]
        avail = [c for c in export_cols if c in exp_df.columns]
        exp_df = exp_df[avail]

        buffer = io.BytesIO()
        exp_df.to_excel(buffer, index=False, engine="openpyxl")
        buffer.seek(0)
        st.download_button("📥 Download Excel", data=buffer, file_name="products_export.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        st.caption(f"Exporting {len(exp_df)} products")
    else:
        st.info("No products to export.")

    st.markdown("---")

    # Import
    st.markdown("### Import Products from Excel")
    st.caption("Upload an Excel file with columns: name, category, purchase_price, selling_price, wholesale_price, stock, unit, min_stock, barcode")
    uploaded = st.file_uploader("Upload Excel (.xlsx)", type=["xlsx"], key="import_excel")

    if uploaded:
        try:
            imp_df = pd.read_excel(uploaded, engine="openpyxl")
            st.dataframe(imp_df, use_container_width=True)
            st.markdown(f"**{len(imp_df)} products found in file**")

            if st.button("📥 Import All Products", type="primary", use_container_width=True):
                imported = 0
                for _, row in imp_df.iterrows():
                    name = str(row.get("name", "")).strip()
                    if not name:
                        continue
                    add_product(
                        name=name,
                        purchase_price=float(row.get("purchase_price", 0)),
                        selling_price=float(row.get("selling_price", 0)),
                        stock=float(row.get("stock", 0)),
                        unit=str(row.get("unit", "piece")),
                        category=str(row.get("category", "Others")),
                        barcode=str(row.get("barcode", "")),
                        min_stock=float(row.get("min_stock", 0)),
                        wholesale_price=float(row.get("wholesale_price", 0)),
                    )
                    imported += 1
                st.success(f"Imported {imported} products!")
                st.rerun()
        except Exception as e:
            st.error(f"Error reading file: {e}")