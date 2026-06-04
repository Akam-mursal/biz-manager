from datetime import datetime

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from ..extensions import db
from ..models import Product, Category, StockMovement
from ..utils import roles_required, log_action

bp = Blueprint("inventory", __name__, url_prefix="/api")


def _parse_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


# ---------- Categories ----------
@bp.get("/categories")
@jwt_required()
def list_categories():
    return jsonify([c.to_dict() for c in Category.query.order_by(Category.name).all()])


@bp.post("/categories")
@roles_required("storekeeper", "accountant")
def create_category():
    data = request.get_json() or {}
    if not data.get("name"):
        return jsonify({"error": "jina linahitajika"}), 400
    if Category.query.filter_by(name=data["name"]).first():
        return jsonify({"error": "kategoria tayari ipo"}), 400
    c = Category(name=data["name"])
    db.session.add(c)
    db.session.commit()
    return jsonify(c.to_dict()), 201


# ---------- Products ----------
@bp.get("/products")
@jwt_required()
def list_products():
    q = Product.query
    if request.args.get("low_stock") == "1":
        products = [p for p in q.all() if p.low_stock]
    else:
        search = request.args.get("search")
        if search:
            like = f"%{search}%"
            q = q.filter(db.or_(Product.name.ilike(like), Product.sku.ilike(like),
                                Product.barcode.ilike(like)))
        products = q.order_by(Product.name).all()
    return jsonify([p.to_dict() for p in products])


@bp.get("/products/<int:product_id>")
@jwt_required()
def get_product(product_id):
    p = db.session.get(Product, product_id)
    if not p:
        return jsonify({"error": "Bidhaa haipo"}), 404
    return jsonify(p.to_dict())


@bp.post("/products")
@roles_required("storekeeper", "accountant")
def create_product():
    data = request.get_json() or {}
    if not data.get("name"):
        return jsonify({"error": "jina la bidhaa linahitajika"}), 400
    p = Product(
        name=data["name"],
        sku=data.get("sku") or None,
        barcode=data.get("barcode"),
        category_id=data.get("category_id") or None,
        supplier_id=data.get("supplier_id") or None,
        buying_price=float(data.get("buying_price") or 0),
        selling_price=float(data.get("selling_price") or 0),
        quantity=float(data.get("quantity") or 0),
        reorder_level=float(data.get("reorder_level") or 0),
        expiry_date=_parse_date(data.get("expiry_date")),
    )
    db.session.add(p)
    db.session.flush()
    if p.quantity:
        db.session.add(StockMovement(product_id=p.id, movement_type="in",
                                     quantity=p.quantity, reference="opening",
                                     note="Hisa ya awali"))
    log_action(get_jwt_identity(), "create", "product", p.id, p.name)
    db.session.commit()
    return jsonify(p.to_dict()), 201


@bp.put("/products/<int:product_id>")
@roles_required("storekeeper", "accountant")
def update_product(product_id):
    p = db.session.get(Product, product_id)
    if not p:
        return jsonify({"error": "Bidhaa haipo"}), 404
    data = request.get_json() or {}
    for field in ["name", "sku", "barcode"]:
        if field in data:
            setattr(p, field, data[field])
    for field in ["category_id", "supplier_id"]:
        if field in data:
            setattr(p, field, data[field] or None)
    for field in ["buying_price", "selling_price", "reorder_level"]:
        if field in data:
            setattr(p, field, float(data[field] or 0))
    if "expiry_date" in data:
        p.expiry_date = _parse_date(data["expiry_date"])
    log_action(get_jwt_identity(), "update", "product", p.id, p.name)
    db.session.commit()
    return jsonify(p.to_dict())


@bp.delete("/products/<int:product_id>")
@roles_required("accountant")
def delete_product(product_id):
    p = db.session.get(Product, product_id)
    if not p:
        return jsonify({"error": "Bidhaa haipo"}), 404
    db.session.delete(p)
    log_action(get_jwt_identity(), "delete", "product", product_id, p.name)
    db.session.commit()
    return jsonify({"ok": True})


# ---------- Stock movements ----------
@bp.post("/products/<int:product_id>/stock")
@roles_required("storekeeper", "accountant")
def adjust_stock(product_id):
    p = db.session.get(Product, product_id)
    if not p:
        return jsonify({"error": "Bidhaa haipo"}), 404
    data = request.get_json() or {}
    mtype = data.get("movement_type", "in")
    qty = float(data.get("quantity") or 0)
    if qty <= 0:
        return jsonify({"error": "kiasi lazima kiwe zaidi ya 0"}), 400
    if mtype == "in":
        p.quantity = (p.quantity or 0) + qty
    elif mtype == "out":
        p.quantity = (p.quantity or 0) - qty
    else:  # adjust = set absolute value
        diff = qty - (p.quantity or 0)
        p.quantity = qty
        qty = abs(diff)
    db.session.add(StockMovement(product_id=p.id, movement_type=mtype, quantity=qty,
                                 reference=data.get("reference", "manual"),
                                 note=data.get("note")))
    log_action(get_jwt_identity(), "stock_" + mtype, "product", p.id, f"{qty}")
    db.session.commit()
    return jsonify(p.to_dict())


@bp.get("/stock-movements")
@jwt_required()
def list_movements():
    q = StockMovement.query
    pid = request.args.get("product_id")
    if pid:
        q = q.filter_by(product_id=pid)
    movements = q.order_by(StockMovement.created_at.desc()).limit(200).all()
    return jsonify([m.to_dict() for m in movements])
