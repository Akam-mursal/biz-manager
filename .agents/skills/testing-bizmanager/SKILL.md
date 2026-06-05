---
name: testing-bizmanager
description: Test the BizManager Inventory & Accounting app end-to-end. Use when verifying sales, purchases, inventory, reports, or dashboard changes.
---

# Testing BizManager

## Setup

```bash
cd /home/ubuntu/repos/biz-manager
source .venv/bin/activate
python seed.py          # reset demo data if needed
python app.py           # starts on http://localhost:5000
```

Login: `admin` / `admin123`

Other test accounts (all password `pass123`): `accountant`, `cashier`, `storekeeper` — each has restricted role permissions.

## App Structure

Sidebar modules:
- **Dashboard** — 12 KPIs + 6-month trend charts
- **Bohari (Inventory)** — product list with stock levels, Edit/Stock buttons
- **Manunuzi** — purchase orders, supplier debt tracking
- **Mauzo** — sales invoices, customer debt tracking
- **Wasambazaji / Wateja** — supplier/customer lists with debt totals, clickable for statements
- **Matumizi** — expense tracking
- **Ripoti & Kodi** — Tax (VAT 18%), Cashflow, Smart Allocation (50/20/20/10), report downloads
- **Akili ya Fedha** — financial intelligence (health score, top products, dead stock)
- **Watumiaji / Mipangilio / Audit Log** — admin modules

## Known UI Quirk: Multi-Digit Input in Line Items

The sale/purchase line-items forms re-render the entire DOM on every keystroke (`oninput` → `renderItems()`). This causes focus loss after the first character — typing "45000" only registers "4".

**Workarounds:**
- For sales: quantity of 1 digit works; unit price auto-fills from product's selling_price
- For purchases: use the API directly as a fallback:
  ```bash
  TOKEN=$(curl -s http://localhost:5000/api/auth/login \
    -H 'Content-Type: application/json' \
    -d '{"username":"admin","password":"admin123"}' | python3 -c "import sys,json;print(json.load(sys.stdin)['token'])")
  
  curl -s http://localhost:5000/api/purchases \
    -H "Authorization: Bearer $TOKEN" \
    -H 'Content-Type: application/json' \
    -d '{"supplier_id":2,"paid_amount":0,"items":[{"product_id":1,"quantity":10,"unit_cost":45000}]}'
  ```
- Then verify the result in the UI by navigating to the relevant module

This bug might be fixed in future — try the UI first before falling back to API.

## Core Test Flow (Sale → verify downstream)

1. Note baseline: Bohari stock for target product, Wateja debt for target customer, Dashboard KPIs
2. Mauzo → + Mauzo Mapya → select customer, set paid amount, add product (single-digit qty), save
3. Verify:
   - New sale row: correct Jumla, Imelipwa, Salio, status (paid/partial/unpaid)
   - Bohari: stock decreased by sold quantity
   - Wateja: customer debt increased by unpaid balance
   - Dashboard: Madeni (Unadai) increased, Mauzo Leo/Wiki/Mwezi updated

## Core Test Flow (Purchase → verify downstream)

1. Note baseline: Bohari stock, Wasambazaji debt for target supplier
2. Create purchase (UI or API fallback)
3. Verify:
   - New purchase row with correct totals
   - Bohari: stock increased by purchased quantity
   - Wasambazaji: supplier debt increased by unpaid amount

## Smart Allocation Verification

Ripoti & Kodi page shows "Ugawaji wa Faida" section. Verify:
- Reinvestment = 50% of Faida halisi
- Emergency Reserve = 20%
- Operations = 20%
- Personal Use = 10%
- Sum of all four = Faida halisi (net profit)

## Report Exports

Ripoti & Kodi → "Pakua Ripoti" section has buttons for PDF and Excel. Verify downloads produce non-zero files.

## API Endpoints (for verification)

All require `Authorization: Bearer <token>` header. Login returns `{"token": "...", "user": {...}}`.

- `GET /api/products` — product list with stock
- `GET /api/customers` / `GET /api/suppliers` — contact lists with debt
- `GET /api/customers/<id>/statement` — customer transaction history
- `GET /api/reports/allocation` — smart allocation data
- `GET /api/dashboard` — all 12 KPIs
- `GET /api/reports/tax` — VAT breakdown

## Devin Secrets Needed

None — app uses local SQLite with hardcoded demo credentials.
