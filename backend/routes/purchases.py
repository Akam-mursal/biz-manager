from datetime import datetime, date

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from ..extensions import db
from ..models import (
    Purchase, PurchaseItem, Product, StockMovement, SupplierPayment,
)
from ..utils import roles_required, log_action, get_float_setting

bp = Blueprint("purchases", __name__, url_prefix="/api")


def _parse_date(value):
    if not value:
        return date.today()
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return date.today()


@bp.get("/purchases")
@jwt_required()
def list_purchases():
    purchases = Purchase.query.order_by(Purchase.date.desc(), Purchase.id.desc()).all()
    return jsonify([p.to_dict() for p in purchases])


@bp.get("/purchases/<int:pid>")
@jwt_required()
def get_purchase(pid):
    p = db.session.get(Purchase, pid)
    if not p:
        return jsonify({"error": "Manunuzi hayapo"}), 404
    return jsonify(p.to_dict(with_items=True))


@bp.post("/purchases")
@roles_required("storekeeper", "accountant")
def create_purchase():
    data = request.get_json() or {}
    items = data.get("items") or []
    if not items:
        return jsonify({"error": "Ongeza angalau bidhaa moja"}), 400

    purchase = Purchase(
        invoice_number=data.get("invoice_number") or _gen_invoice(),
        supplier_id=data.get("supplier_id") or None,
        date=_parse_date(data.get("date")),
        note=data.get("note"),
    )
    db.session.add(purchase)
    db.session.flush()

    subtotal = 0.0
    for item in items:
        product = db.session.get(Product, item.get("product_id"))
        if not product:
            continue
        qty = float(item.get("quantity") or 0)
        unit_cost = float(item.get("unit_cost") or 0)
        subtotal += qty * unit_cost
        db.session.add(PurchaseItem(purchase_id=purchase.id, product_id=product.id,
                                    quantity=qty, unit_cost=unit_cost))
        # update stock + moving-average buying price
        old_qty = product.quantity or 0
        new_qty = old_qty + qty
        if new_qty > 0 and unit_cost > 0:
            product.buying_price = round(
                ((old_qty * (product.buying_price or 0)) + (qty * unit_cost)) / new_qty, 2)
        product.quantity = new_qty
        db.session.add(StockMovement(product_id=product.id, movement_type="in",
                                     quantity=qty, reference=purchase.invoice_number,
                                     note="Manunuzi"))

    apply_tax = data.get("apply_tax", False)
    vat = get_float_setting("vat_percent", 18)
    if apply_tax:
        if data.get("tax_inclusive"):
            purchase.tax_amount = round(subtotal - subtotal / (1 + vat / 100), 2)
            purchase.total_amount = round(subtotal, 2)
            purchase.subtotal = round(subtotal - purchase.tax_amount, 2)
        else:
            purchase.subtotal = round(subtotal, 2)
            purchase.tax_amount = round(subtotal * vat / 100, 2)
            purchase.total_amount = round(subtotal + purchase.tax_amount, 2)
    else:
        purchase.subtotal = round(subtotal, 2)
        purchase.tax_amount = 0
        purchase.total_amount = round(subtotal, 2)

    paid = float(data.get("paid_amount") or 0)
    purchase.paid_amount = paid
    if paid > 0:
        db.session.add(SupplierPayment(
            supplier_id=purchase.supplier_id, purchase_id=purchase.id,
            amount=paid, date=purchase.date, method=data.get("method", "cash"),
            note="Malipo ya awali"))

    log_action(get_jwt_identity(), "create", "purchase", purchase.id,
               purchase.invoice_number)
    db.session.commit()
    return jsonify(purchase.to_dict(with_items=True)), 201


@bp.post("/supplier-payments")
@roles_required("accountant")
def add_supplier_payment():
    data = request.get_json() or {}
    amount = float(data.get("amount") or 0)
    if amount <= 0:
        return jsonify({"error": "kiasi lazima kiwe zaidi ya 0"}), 400
    purchase_id = data.get("purchase_id") or None
    supplier_id = data.get("supplier_id") or None
    if purchase_id:
        purchase = db.session.get(Purchase, purchase_id)
        if purchase:
            purchase.paid_amount = (purchase.paid_amount or 0) + amount
            supplier_id = purchase.supplier_id
    pay = SupplierPayment(supplier_id=supplier_id, purchase_id=purchase_id,
                          amount=amount, date=_parse_date(data.get("date")),
                          method=data.get("method", "cash"), note=data.get("note"))
    db.session.add(pay)
    log_action(get_jwt_identity(), "payment", "supplier", supplier_id, str(amount))
    db.session.commit()
    return jsonify(pay.to_dict()), 201


@bp.get("/supplier-payments")
@jwt_required()
def list_supplier_payments():
    payments = SupplierPayment.query.order_by(SupplierPayment.date.desc()).all()
    return jsonify([p.to_dict() for p in payments])


def _gen_invoice():
    n = Purchase.query.count() + 1
    return f"PO-{date.today().strftime('%Y%m')}-{n:04d}"
