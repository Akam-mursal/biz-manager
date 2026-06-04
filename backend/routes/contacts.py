from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from ..extensions import db
from ..models import (
    Supplier, Customer, Purchase, Sale, SupplierPayment, CustomerPayment,
)
from ..utils import roles_required, log_action

bp = Blueprint("contacts", __name__, url_prefix="/api")


# ---------- Suppliers ----------
@bp.get("/suppliers")
@jwt_required()
def list_suppliers():
    out = []
    for s in Supplier.query.order_by(Supplier.name).all():
        purchases = Purchase.query.filter_by(supplier_id=s.id).all()
        debt = sum(p.balance for p in purchases)
        d = s.to_dict()
        d["total_debt"] = round(debt, 2)
        out.append(d)
    return jsonify(out)


@bp.post("/suppliers")
@roles_required("storekeeper", "accountant")
def create_supplier():
    data = request.get_json() or {}
    if not data.get("name"):
        return jsonify({"error": "jina linahitajika"}), 400
    s = Supplier(name=data["name"], phone=data.get("phone"),
                 email=data.get("email"), address=data.get("address"))
    db.session.add(s)
    log_action(get_jwt_identity(), "create", "supplier", detail=s.name)
    db.session.commit()
    return jsonify(s.to_dict()), 201


@bp.put("/suppliers/<int:sid>")
@roles_required("storekeeper", "accountant")
def update_supplier(sid):
    s = db.session.get(Supplier, sid)
    if not s:
        return jsonify({"error": "Msambazaji hayupo"}), 404
    data = request.get_json() or {}
    for f in ["name", "phone", "email", "address"]:
        if f in data:
            setattr(s, f, data[f])
    db.session.commit()
    return jsonify(s.to_dict())


@bp.get("/suppliers/<int:sid>/statement")
@jwt_required()
def supplier_statement(sid):
    s = db.session.get(Supplier, sid)
    if not s:
        return jsonify({"error": "Msambazaji hayupo"}), 404
    purchases = Purchase.query.filter_by(supplier_id=sid).order_by(Purchase.date).all()
    payments = SupplierPayment.query.filter_by(supplier_id=sid).order_by(SupplierPayment.date).all()
    total_purchases = sum(p.total_amount for p in purchases)
    total_paid = sum(p.paid_amount for p in purchases)
    return jsonify({
        "supplier": s.to_dict(),
        "purchases": [p.to_dict() for p in purchases],
        "payments": [p.to_dict() for p in payments],
        "total_purchases": round(total_purchases, 2),
        "total_paid": round(total_paid, 2),
        "balance": round(total_purchases - total_paid, 2),
    })


# ---------- Customers ----------
@bp.get("/customers")
@jwt_required()
def list_customers():
    out = []
    for c in Customer.query.order_by(Customer.name).all():
        sales = Sale.query.filter_by(customer_id=c.id).all()
        debt = sum(s.balance for s in sales)
        d = c.to_dict()
        d["total_debt"] = round(debt, 2)
        out.append(d)
    return jsonify(out)


@bp.post("/customers")
@roles_required("cashier", "accountant")
def create_customer():
    data = request.get_json() or {}
    if not data.get("name"):
        return jsonify({"error": "jina linahitajika"}), 400
    c = Customer(name=data["name"], phone=data.get("phone"),
                 email=data.get("email"), address=data.get("address"))
    db.session.add(c)
    log_action(get_jwt_identity(), "create", "customer", detail=c.name)
    db.session.commit()
    return jsonify(c.to_dict()), 201


@bp.put("/customers/<int:cid>")
@roles_required("cashier", "accountant")
def update_customer(cid):
    c = db.session.get(Customer, cid)
    if not c:
        return jsonify({"error": "Mteja hayupo"}), 404
    data = request.get_json() or {}
    for f in ["name", "phone", "email", "address"]:
        if f in data:
            setattr(c, f, data[f])
    db.session.commit()
    return jsonify(c.to_dict())


@bp.get("/customers/<int:cid>/statement")
@jwt_required()
def customer_statement(cid):
    c = db.session.get(Customer, cid)
    if not c:
        return jsonify({"error": "Mteja hayupo"}), 404
    sales = Sale.query.filter_by(customer_id=cid).order_by(Sale.date).all()
    payments = CustomerPayment.query.filter_by(customer_id=cid).order_by(CustomerPayment.date).all()
    total_sales = sum(s.total for s in sales)
    total_paid = sum(s.paid_amount for s in sales)
    return jsonify({
        "customer": c.to_dict(),
        "sales": [s.to_dict() for s in sales],
        "payments": [p.to_dict() for p in payments],
        "total_sales": round(total_sales, 2),
        "total_paid": round(total_paid, 2),
        "balance": round(total_sales - total_paid, 2),
    })
