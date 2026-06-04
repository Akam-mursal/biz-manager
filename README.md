# BizManager — Inventory & Accounting Management System

Professional inventory and accounting management system designed for small to medium African businesses. Built with Flask (Python) backend and vanilla HTML/CSS/JavaScript frontend.

![Dashboard](screenshots/dashboard.png)

## Features

### Core Modules
- **Inventory Management** — Products (name, SKU, barcode, category, buying/selling price, quantity, reorder level, expiry date), stock in/out history, low stock alerts, supplier linking
- **Purchases Management** — Purchase invoices, supplier tracking, item-level line items, automatic stock updates with moving-average cost calculation, paid/unpaid/partial status
- **Sales Management** — Customer invoices, product line items, discount support, COGS tracking per sale, payment status management
- **Supplier Debts** — Total/paid/remaining balances, payment history, supplier statements
- **Customer Debts** — Outstanding balances, partial payments, customer statements
- **Expenses** — Category-based expense tracking (cash/bank), date filtering

### Financial Engine
- **Tax (VAT)** — Configurable VAT % (default 18%), automatic input/output tax calculation, net tax payable reports
- **Profit & Loss** — Gross profit (sales - COGS), net profit (gross - expenses - tax), profit margin %, monthly reports
- **Cashflow** — Cash inflow/outflow tracking, separate cash and bank balances, net cashflow calculation
- **Smart Profit Allocation** — Automatic profit distribution: Reinvestment (50%), Emergency Reserve (20%), Operations (20%), Personal Use (10%) — all percentages configurable

### Reports & Export
- PDF reports (Profit & Loss, Inventory, Cashflow) via ReportLab
- Excel exports (Profit & Loss, Inventory, Sales) via openpyxl
- Downloadable from the Reports page

### Financial Intelligence
- Business health score (0–100)
- Most profitable products analysis
- Dead stock detection
- Expense optimization suggestions

### User Roles & Security
- **Admin** — Full access + user management + settings
- **Accountant** — Finance, expenses, reports, purchases, sales
- **Cashier** — Sales, customer management, payments
- **Storekeeper** — Inventory, purchases, supplier management
- JWT-based authentication
- Audit logging for all actions

## Tech Stack
- **Backend:** Python 3.12, Flask, SQLAlchemy, Flask-JWT-Extended
- **Database:** SQLite (easily switchable to PostgreSQL)
- **Frontend:** Vanilla HTML/CSS/JavaScript, Chart.js for charts
- **Reports:** ReportLab (PDF), openpyxl (Excel)

## Quick Start

```bash
# Clone & setup
git clone https://github.com/Akam-mursal/biz-manager.git
cd biz-manager
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Seed demo data (optional)
python seed.py

# Run
python app.py
# → Open http://localhost:5000
```

### Default Login
- **Admin:** `admin` / `admin123`
- **Accountant:** `accountant` / `pass123`
- **Cashier:** `cashier` / `pass123`
- **Storekeeper:** `store` / `pass123`

## Configuration

Settings are stored in-database and editable from the Settings page (Admin only):

| Setting | Default | Description |
|---------|---------|-------------|
| `vat_percent` | 18 | VAT percentage |
| `currency` | TSh | Display currency |
| `alloc_reinvestment` | 50 | Reinvestment allocation % |
| `alloc_emergency` | 20 | Emergency reserve allocation % |
| `alloc_operations` | 20 | Operations allocation % |
| `alloc_personal` | 10 | Personal use allocation % |

## API Endpoints

All endpoints prefixed with `/api/`. Authentication via `Authorization: Bearer <token>` header.

| Method | Path | Description |
|--------|------|-------------|
| POST | `/auth/login` | Login |
| GET | `/auth/me` | Current user |
| GET/POST | `/auth/users` | List/create users (admin) |
| GET/POST | `/products` | List/create products |
| GET/POST | `/categories` | List/create categories |
| GET/POST | `/suppliers` | List/create suppliers |
| GET/POST | `/customers` | List/create customers |
| GET/POST | `/purchases` | List/create purchases |
| GET/POST | `/sales` | List/create sales |
| GET/POST | `/expenses` | List/create expenses |
| POST | `/supplier-payments` | Record supplier payment |
| POST | `/customer-payments` | Record customer payment |
| GET | `/dashboard` | Dashboard analytics |
| GET | `/reports/tax` | Tax report |
| GET | `/reports/profit` | Profit & loss |
| GET | `/reports/cashflow` | Cashflow report |
| GET | `/reports/allocation` | Smart allocation |
| GET | `/reports/intelligence` | Financial intelligence |
| GET | `/settings` | Get settings |
| PUT | `/settings` | Update settings (admin) |

## License

MIT
