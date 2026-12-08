# QuickBill India - Feature Roadmap
## Beating Optech: 4-Phase Implementation Plan

---

## Phase 1: GST Compliance (Legal Priority)
> Target: Full GST-compliant billing for Indian retail

### 1.1 CGST/SGST/IGST Split
- [ ] Add `state_code` to store settings (place of supply)
- [ ] Add customer GSTIN field in Customers page
- [ ] Split GST into CGST + SGST (intra-state) or IGST (inter-state)
- [ ] Show CGST/SGST/IGST breakdown on printed bill
- [ ] Round-off to nearest rupee on bill

### 1.2 GST Reports for Filing
- [ ] GSTR-1 formatted report (B2B, B2CS, HSN summary)
- [ ] GSTR-3B summary (total taxable, CGST, SGST, IGST)
- [ ] HSN-wise summary with tax breakup
- [ ] Excel export in GST portal upload format
- [ ] Monthly/quarterly filing period filters

### 1.3 E-Invoicing (for turnover > 5 Cr)
- [ ] IRN (Invoice Reference Number) generation via NIC API
- [ ] QR code on bills with IRN details
- [ ] E-invoice JSON generation for portal upload
- [ ] Signed invoice storage

### 1.4 E-Way Bill
- [ ] E-way bill fields (transport mode, vehicle, distance)
- [ ] E-way bill generation for inter-state supply > 50K
- [ ] Print e-way bill with invoice

---

## Phase 2: Cloud & Multi-User
> Target: Multiple billing counters, remote access, data safety

### 2.1 Database Migration
- [ ] Migrate from JSON files to SQLite (local) or PostgreSQL (cloud)
- [ ] Schema design with proper relations and indexes
- [ ] Data migration script (JSON -> DB)
- [ ] Concurrent access support (file locking -> DB transactions)

### 2.2 Authentication & Authorization
- [ ] Hash passwords (bcrypt)
- [ ] Role-based access control:
  - Admin: Full access + settings + user management
  - Manager: Reports + inventory + credits (no settings)
  - Cashier: Billing only (no reports/inventory edit)
- [ ] Session timeout
- [ ] Login audit trail

### 2.3 Cloud Backup
- [ ] Google Drive auto-backup (daily)
- [ ] Backup scheduling (hourly/daily/weekly config)
- [ ] One-click cloud restore
- [ ] Backup integrity verification (checksum)
- [ ] Email notification on backup success/failure

### 2.4 Multi-Terminal
- [ ] Deploy as web app (Streamlit Cloud or self-hosted)
- [ ] Concurrent bill creation from multiple terminals
- [ ] Bill number sequence locking (no duplicates)
- [ ] Real-time stock sync across terminals

---

## Phase 3: Automation
> Target: Reduce manual work, prevent missed payments

### 3.1 Payment Reminders
- [ ] WhatsApp Business API integration (auto-send)
- [ ] SMS reminders via SMS gateway (MSG91/Twilio)
- [ ] Email reminders for overdue credits
- [ ] Reminder scheduling (3 days, 7 days, 15 days overdue)
- [ ] Reminder history log

### 3.2 Inventory Automation
- [ ] Auto purchase order from reorder suggestions (one-click PO)
- [ ] Low stock email/WhatsApp alerts to owner
- [ ] Expiry date tracking per product batch
- [ ] Expiry alert notifications (30/15/7 days before)
- [ ] Auto price update from supplier price lists

### 3.3 Scheduled Operations
- [ ] Auto daily summary email (cron/scheduler)
- [ ] Auto backup on schedule (no manual click)
- [ ] Recurring expense auto-entry (rent, salary, etc.)
- [ ] Auto cash counter close reminder at end of day

### 3.4 Workflow Automation
- [ ] Bill approval workflow for large discounts (>X%)
- [ ] Return approval for manager role
- [ ] Auto loyalty point calculation + redemption rules
- [ ] Auto-apply customer-specific discounts

---

## Phase 4: Reporting & Analytics
> Target: Business intelligence for growth decisions

### 4.1 Advanced Reports
- [ ] PDF report generation (ReportLab/WeasyPrint)
- [ ] Period comparison (this month vs last month/year)
- [ ] Profit margin analysis by product/category/supplier
- [ ] Dead stock report (no sales in X days)
- [ ] Customer purchase frequency analysis
- [ ] ABC analysis (products by revenue contribution)

### 4.2 Forecasting
- [ ] Sales trend projection (next 7/30 days)
- [ ] Stock requirement forecast based on sales velocity
- [ ] Seasonal demand patterns
- [ ] Revenue target tracking

### 4.3 Enhanced Dashboard
- [ ] Real-time KPI widgets with sparklines
- [ ] Customizable dashboard layout
- [ ] Year-over-year growth metrics
- [ ] Cash flow summary (inflows vs outflows)
- [ ] Profit per square foot (store area config)

### 4.4 Scheduled Reports
- [ ] Auto-email weekly sales summary
- [ ] Auto-email monthly P&L to owner
- [ ] Custom report builder (select columns, filters, date range)
- [ ] Report templates (save & reuse)

---

## Future Phases (After Core 4)

### Phase 5: Integrations
- [ ] Razorpay/PhonePe payment gateway
- [ ] UPI QR code generation on bills
- [ ] Tally XML export for accounting
- [ ] Zoho Books API sync
- [ ] WooCommerce/Shopify product sync

### Phase 6: Support & Infrastructure
- [ ] Auto-update checker + download
- [ ] Remote license validation server
- [ ] Complete data migration tool (import from Optech/other)
- [ ] Diagnostic/health check page
- [ ] In-app help/documentation

---

## Technical Debt (Fix During Development)
- [ ] Migrate plaintext passwords to bcrypt hashing
- [ ] Add input validation/sanitization across all forms
- [ ] Fix backup to include ALL entity files
- [ ] Add error logging (not just print/st.error)
- [ ] Add unit tests for billing calculations
- [ ] Schema versioning for data files

---

## Tech Stack Decisions
| Component | Current | Recommended |
|-----------|---------|-------------|
| Frontend | Streamlit | Streamlit (keep) or migrate to React+FastAPI for POS speed |
| Database | JSON files | SQLite (Phase 2.1) -> PostgreSQL (cloud) |
| Auth | Plaintext | bcrypt + JWT sessions |
| Reports | CSV only | PDF (WeasyPrint) + CSV + Excel |
| SMS | None | MSG91 API |
| WhatsApp | wa.me links | WhatsApp Business Cloud API |
| Email | SMTP manual | SMTP + scheduler (APScheduler) |
| Backup | Local folder | Local + Google Drive API |
| GST | Flat % | CGST/SGST/IGST + NIC e-invoice API |

---

*Created: Oct 2026*
*Priority order: GST > Cloud > Automation > Analytics*
