from datetime import datetime, date

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from ..extensions import db
from ..models import (
    Sale, SaleItem, Product, StockMovement, CustomerPayment,
)
from ..utils import roles_required, log_action, get_float_setting

bp = Blueprint("sales", __name__, url_prefix="/api")


def _parse_date(value):
    if not value:
        return date.today()
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return date.today()


@bp.get("/sales")
@jwt_required()
def list_sales():
    q = Sale.query
    status = request.args.get("status")
    sales = q.order_by(Sale.date.desc(), Sale.id.desc()).all()
    if status in ("paid", "unpaid", "partial"):
        sales = [s for s in sales if s.payment_status == status]
    return jsonify([s.to_dict() for s in sales])


@bp.get("/sales/<int:sid>")
@jwt_required()
def get_sale(sid):
    s = db.session.get(Sale, sid)
    if not s:
        return jsonify({"error": "Mauzo hayapo"}), 404
    return jsonify(s.to_dict(with_items=True))


@bp.post("/sales")
@roles_required("cashier", "accountant")
def create_sale():
    data = request.get_json() or {}
    items = data.get("items") or []
    if not items:
        return jsonify({"error": "Ongeza angalau bidhaa moja"}), 400

    sale = Sale(
        invoice_number=data.get("invoice_number") or _gen_invoice(),
        customer_id=data.get("customer_id") or None,
        date=_parse_date(data.get("date")),
        discount=float(data.get("discount") or 0),
        note=data.get("note"),
    )
    db.session.add(sale)
    db.session.flush()

    subtotal = 0.0
    cogs = 0.0
    for item in items:
        product = db.session.get(Product, item.get("product_id"))
        if not product:
            continue
        qty = float(item.get("quantity") or 0)
        unit_price = float(item.get("unit_price") if item.get("unit_price") is not None
                           else (product.selling_price or 0))
        cost_price = product.buying_price or 0
        subtotal += qty * unit_price
        cogs += qty * cost_price
        db.session.add(SaleItem(sale_id=sale.id, product_id=product.id, quantity=qty,
                                unit_price=unit_price, cost_price=cost_price))
        product.quantity = (product.quantity or 0) - qty
        db.session.add(StockMovement(product_id=product.id, movement_type="out",
                                     quantity=qty, reference=sale.invoice_number,
                                     note="Mauzo"))

    sale.subtotal = round(subtotal, 2)
    sale.cogs = round(cogs, 2)
    taxable = subtotal - sale.discount

    apply_tax = data.get("apply_tax", False)
    vat = get_float_setting("vat_percent", 18)
    if apply_tax:
        if data.get("tax_inclusive"):
            sale.tax_amount = round(taxable - taxable / (1 + vat / 100), 2)
            sale.total = round(taxable, 2)
        else:
            sale.tax_amount = round(taxable * vat / 100, 2)
            sale.total = round(taxable + sale.tax_amount, 2)
    else:
        sale.tax_amount = 0
        sale.total = round(taxable, 2)

    paid = float(data.get("paid_amount") or 0)
    sale.paid_amount = paid
    if paid > 0:
        db.session.add(CustomerPayment(
            customer_id=sale.customer_id, sale_id=sale.id, amount=paid,
            date=sale.date, method=data.get("method", "cash"),
            note="Malipo ya awali"))

    log_action(get_jwt_identity(), "create", "sale", sale.id, sale.invoice_number)
    db.session.commit()
    return jsonify(sale.to_dict(with_items=True)), 201


@bp.post("/customer-payments")
@roles_required("cashier", "accountant")
def add_customer_payment():
    data = request.get_json() or {}
    amount = float(data.get("amount") or 0)
    if amount <= 0:
        return jsonify({"error": "kiasi lazima kiwe zaidi ya 0"}), 400
    sale_id = data.get("sale_id") or None
    customer_id = data.get("customer_id") or None
    if sale_id:
        sale = db.session.get(Sale, sale_id)
        if sale:
            sale.paid_amount = (sale.paid_amount or 0) + amount
            customer_id = sale.customer_id
    pay = CustomerPayment(customer_id=customer_id, sale_id=sale_id, amount=amount,
                          date=_parse_date(data.get("date")),
                          method=data.get("method", "cash"), note=data.get("note"))
    db.session.add(pay)
    log_action(get_jwt_identity(), "payment", "customer", customer_id, str(amount))
    db.session.commit()
    return jsonify(pay.to_dict()), 201


@bp.get("/customer-payments")
@jwt_required()
def list_customer_payments():
    payments = CustomerPayment.query.order_by(CustomerPayment.date.desc()).all()
    return jsonify([p.to_dict() for p in payments])


def _gen_invoice():
    n = Sale.query.count() + 1
    return f"INV-{date.today().strftime('%Y%m')}-{n:04d}"
