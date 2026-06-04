from datetime import datetime, date, timedelta

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func

from ..extensions import db
from ..models import (
    Sale, Purchase, Expense, Product, SupplierPayment, CustomerPayment,
    AuditLog,
)
from ..utils import (
    roles_required, log_action, get_float_setting, get_setting, set_setting,
)

bp = Blueprint("finance", __name__, url_prefix="/api")


def _parse_date(value, default=None):
    if not value:
        return default
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return default


def _date_range():
    start = _parse_date(request.args.get("from"), date(2000, 1, 1))
    end = _parse_date(request.args.get("to"), date.today())
    return start, end


# ---------- Expenses ----------
@bp.get("/expenses")
@jwt_required()
def list_expenses():
    start, end = _date_range()
    expenses = (Expense.query.filter(Expense.date >= start, Expense.date <= end)
                .order_by(Expense.date.desc()).all())
    return jsonify([e.to_dict() for e in expenses])


@bp.post("/expenses")
@roles_required("accountant")
def create_expense():
    data = request.get_json() or {}
    amount = float(data.get("amount") or 0)
    if amount <= 0:
        return jsonify({"error": "kiasi lazima kiwe zaidi ya 0"}), 400
    e = Expense(category=data.get("category", "General"),
                description=data.get("description"), amount=amount,
                date=_parse_date(data.get("date"), date.today()),
                method=data.get("method", "cash"))
    db.session.add(e)
    log_action(get_jwt_identity(), "create", "expense", detail=str(amount))
    db.session.commit()
    return jsonify(e.to_dict()), 201


# ---------- Tax report ----------
@bp.get("/reports/tax")
@jwt_required()
def tax_report():
    start, end = _date_range()
    output_tax = (db.session.query(func.coalesce(func.sum(Sale.tax_amount), 0))
                  .filter(Sale.date >= start, Sale.date <= end).scalar())
    input_tax = (db.session.query(func.coalesce(func.sum(Purchase.tax_amount), 0))
                 .filter(Purchase.date >= start, Purchase.date <= end).scalar())
    return jsonify({
        "vat_percent": get_float_setting("vat_percent", 18),
        "output_tax": round(output_tax, 2),
        "input_tax": round(input_tax, 2),
        "net_tax_payable": round(output_tax - input_tax, 2),
        "from": start.isoformat(),
        "to": end.isoformat(),
    })


# ---------- Profit & Loss ----------
def _profit_figures(start, end):
    sales = Sale.query.filter(Sale.date >= start, Sale.date <= end).all()
    gross_sales = sum(s.subtotal for s in sales)
    discounts = sum(s.discount for s in sales)
    net_sales = gross_sales - discounts
    cogs = sum(s.cogs for s in sales)
    gross_profit = net_sales - cogs
    expenses = (db.session.query(func.coalesce(func.sum(Expense.amount), 0))
                .filter(Expense.date >= start, Expense.date <= end).scalar())
    output_tax = sum(s.tax_amount for s in sales)
    input_tax = (db.session.query(func.coalesce(func.sum(Purchase.tax_amount), 0))
                 .filter(Purchase.date >= start, Purchase.date <= end).scalar())
    net_tax = max(output_tax - input_tax, 0)
    net_profit = gross_profit - expenses - net_tax
    margin = (net_profit / net_sales * 100) if net_sales else 0
    return {
        "gross_sales": round(gross_sales, 2),
        "discounts": round(discounts, 2),
        "net_sales": round(net_sales, 2),
        "cogs": round(cogs, 2),
        "gross_profit": round(gross_profit, 2),
        "expenses": round(expenses, 2),
        "net_tax": round(net_tax, 2),
        "net_profit": round(net_profit, 2),
        "profit_margin": round(margin, 2),
    }


@bp.get("/reports/profit")
@jwt_required()
def profit_report():
    start, end = _date_range()
    data = _profit_figures(start, end)
    data["from"] = start.isoformat()
    data["to"] = end.isoformat()
    return jsonify(data)


# ---------- Smart allocation ----------
@bp.get("/reports/allocation")
@jwt_required()
def allocation_report():
    start, end = _date_range()
    net_profit = _profit_figures(start, end)["net_profit"]
    base = max(net_profit, 0)
    alloc = {
        "reinvestment": get_float_setting("alloc_reinvestment", 50),
        "emergency": get_float_setting("alloc_emergency", 20),
        "operations": get_float_setting("alloc_operations", 20),
        "personal": get_float_setting("alloc_personal", 10),
    }
    result = {k: round(base * v / 100, 2) for k, v in alloc.items()}
    return jsonify({
        "net_profit": round(net_profit, 2),
        "percentages": alloc,
        "allocation": result,
    })


# ---------- Cashflow ----------
@bp.get("/reports/cashflow")
@jwt_required()
def cashflow_report():
    start, end = _date_range()
    cust_pay = CustomerPayment.query.filter(CustomerPayment.date >= start,
                                            CustomerPayment.date <= end).all()
    supp_pay = SupplierPayment.query.filter(SupplierPayment.date >= start,
                                            SupplierPayment.date <= end).all()
    expenses = Expense.query.filter(Expense.date >= start, Expense.date <= end).all()

    inflow = sum(p.amount for p in cust_pay)
    outflow = sum(p.amount for p in supp_pay) + sum(e.amount for e in expenses)

    def by_method(items, method):
        return sum(i.amount for i in items if i.method == method)

    cash_in = by_method(cust_pay, "cash")
    cash_out = by_method(supp_pay, "cash") + by_method(expenses, "cash")
    bank_in = by_method(cust_pay, "bank")
    bank_out = by_method(supp_pay, "bank") + by_method(expenses, "bank")

    return jsonify({
        "inflow": round(inflow, 2),
        "outflow": round(outflow, 2),
        "net_cashflow": round(inflow - outflow, 2),
        "cash_balance": round(cash_in - cash_out, 2),
        "bank_balance": round(bank_in - bank_out, 2),
        "from": start.isoformat(),
        "to": end.isoformat(),
    })


# ---------- Dashboard ----------
@bp.get("/dashboard")
@jwt_required()
def dashboard():
    today = date.today()
    month_start = today.replace(day=1)

    all_sales = Sale.query.all()
    all_purchases = Purchase.query.all()

    total_sales = sum(s.total for s in all_sales)
    total_purchases = sum(p.total_amount for p in all_purchases)
    debts_receivable = sum(s.balance for s in all_sales)
    debts_payable = sum(p.balance for p in all_purchases)

    products = Product.query.all()
    inventory_value = sum(p.stock_value for p in products)
    low_stock = [p.to_dict() for p in products if p.low_stock]

    profit = _profit_figures(month_start, today)

    cust_pay = CustomerPayment.query.all()
    supp_pay = SupplierPayment.query.all()
    expenses_all = Expense.query.all()
    cash_available = (sum(p.amount for p in cust_pay)
                      - sum(p.amount for p in supp_pay)
                      - sum(e.amount for e in expenses_all))

    output_tax = sum(s.tax_amount for s in all_sales)
    input_tax = sum(p.tax_amount for p in all_purchases)

    # Sales trend (last 6 months)
    trend = _monthly_series(all_sales, lambda s: s.total, "date")
    purchase_trend = _monthly_series(all_purchases, lambda p: p.total_amount, "date")

    sales_today = sum(s.total for s in all_sales if s.date == today)
    week_start = today - timedelta(days=today.weekday())
    sales_week = sum(s.total for s in all_sales if s.date >= week_start)
    sales_month = sum(s.total for s in all_sales if s.date >= month_start)

    return jsonify({
        "total_sales": round(total_sales, 2),
        "total_purchases": round(total_purchases, 2),
        "net_profit": profit["net_profit"],
        "gross_profit": profit["gross_profit"],
        "cash_available": round(cash_available, 2),
        "debts_receivable": round(debts_receivable, 2),
        "debts_payable": round(debts_payable, 2),
        "tax_payable": round(output_tax - input_tax, 2),
        "inventory_value": round(inventory_value, 2),
        "low_stock_count": len(low_stock),
        "low_stock": low_stock[:10],
        "sales_today": round(sales_today, 2),
        "sales_week": round(sales_week, 2),
        "sales_month": round(sales_month, 2),
        "sales_trend": trend,
        "purchase_trend": purchase_trend,
    })


def _monthly_series(items, value_fn, date_attr, months=6):
    today = date.today()
    buckets = []
    for i in range(months - 1, -1, -1):
        y = today.year
        m = today.month - i
        while m <= 0:
            m += 12
            y -= 1
        buckets.append((y, m))
    labels = [f"{y}-{m:02d}" for (y, m) in buckets]
    totals = {label: 0.0 for label in labels}
    for it in items:
        d = getattr(it, date_attr)
        if not d:
            continue
        label = f"{d.year}-{d.month:02d}"
        if label in totals:
            totals[label] += value_fn(it)
    return {"labels": labels, "values": [round(totals[l], 2) for l in labels]}


# ---------- Financial intelligence ----------
@bp.get("/reports/intelligence")
@jwt_required()
def intelligence():
    # most profitable products
    from ..models import SaleItem
    items = SaleItem.query.all()
    prod_profit = {}
    prod_qty = {}
    for it in items:
        p = (it.unit_price - it.cost_price) * it.quantity
        prod_profit[it.product_id] = prod_profit.get(it.product_id, 0) + p
        prod_qty[it.product_id] = prod_qty.get(it.product_id, 0) + it.quantity
    products = {p.id: p for p in Product.query.all()}
    top = sorted(prod_profit.items(), key=lambda x: x[1], reverse=True)[:5]
    most_profitable = [{
        "product": products[pid].name if pid in products else "?",
        "profit": round(val, 2),
        "qty_sold": prod_qty.get(pid, 0),
    } for pid, val in top]

    sold_ids = set(prod_qty.keys())
    dead_stock = [{
        "product": p.name, "quantity": p.quantity,
        "value": round(p.stock_value, 2),
    } for p in products.values() if p.id not in sold_ids and (p.quantity or 0) > 0]

    profit = _profit_figures(date(2000, 1, 1), date.today())
    # business health score (0-100)
    score = 50
    if profit["net_profit"] > 0:
        score += 20
    if profit["profit_margin"] >= 15:
        score += 15
    debts_receivable = sum(s.balance for s in Sale.query.all())
    debts_payable = sum(p.balance for p in Purchase.query.all())
    if debts_payable <= debts_receivable:
        score += 10
    if not dead_stock:
        score += 5
    score = min(score, 100)

    tips = []
    if profit["profit_margin"] < 10:
        tips.append("Faida margin iko chini ya 10% — angalia bei za kuuza au gharama.")
    if dead_stock:
        tips.append(f"Una bidhaa {len(dead_stock)} zisizouzwa (dead stock) — fikiria promosheni.")
    if debts_payable > debts_receivable:
        tips.append("Madeni unayodaiwa yamezidi unayodai — angalia cashflow.")
    if not tips:
        tips.append("Biashara iko kwenye hali nzuri. Endelea hivyo!")

    return jsonify({
        "health_score": score,
        "most_profitable": most_profitable,
        "dead_stock": dead_stock,
        "suggestions": tips,
    })


# ---------- Settings ----------
@bp.get("/settings")
@jwt_required()
def get_settings():
    keys = ["vat_percent", "currency", "business_name", "alloc_reinvestment",
            "alloc_emergency", "alloc_operations", "alloc_personal"]
    return jsonify({k: get_setting(k) for k in keys})


@bp.put("/settings")
@roles_required()  # admin only
def update_settings():
    data = request.get_json() or {}
    for k, v in data.items():
        set_setting(k, v)
    db.session.commit()
    return jsonify({"ok": True})


# ---------- Audit logs ----------
@bp.get("/audit-logs")
@roles_required("accountant")
def audit_logs():
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(200).all()
    return jsonify([l.to_dict() for l in logs])
