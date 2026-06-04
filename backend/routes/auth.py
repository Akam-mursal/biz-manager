from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity,
)

from ..extensions import db
from ..models import User
from ..utils import roles_required, log_action

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.post("/login")
def login():
    data = request.get_json() or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Jina au nenosiri si sahihi"}), 401
    if not user.active:
        return jsonify({"error": "Akaunti imezimwa"}), 403
    token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role, "name": user.name},
    )
    return jsonify({"token": token, "user": user.to_dict()})


@bp.get("/me")
@jwt_required()
def me():
    user = db.session.get(User, int(get_jwt_identity()))
    if not user:
        return jsonify({"error": "Mtumiaji hayupo"}), 404
    return jsonify(user.to_dict())


@bp.get("/users")
@roles_required()  # admin only
def list_users():
    return jsonify([u.to_dict() for u in User.query.order_by(User.id).all()])


@bp.post("/users")
@roles_required()  # admin only
def create_user():
    data = request.get_json() or {}
    if not data.get("username") or not data.get("password"):
        return jsonify({"error": "username na password zinahitajika"}), 400
    if User.query.filter_by(username=data["username"]).first():
        return jsonify({"error": "username tayari ipo"}), 400
    user = User(
        name=data.get("name", data["username"]),
        username=data["username"],
        role=data.get("role", "cashier"),
        active=data.get("active", True),
    )
    user.set_password(data["password"])
    db.session.add(user)
    log_action(get_jwt_identity(), "create", "user", detail=user.username)
    db.session.commit()
    return jsonify(user.to_dict()), 201


@bp.put("/users/<int:user_id>")
@roles_required()  # admin only
def update_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "Mtumiaji hayupo"}), 404
    data = request.get_json() or {}
    user.name = data.get("name", user.name)
    user.role = data.get("role", user.role)
    if "active" in data:
        user.active = bool(data["active"])
    if data.get("password"):
        user.set_password(data["password"])
    log_action(get_jwt_identity(), "update", "user", user.id, user.username)
    db.session.commit()
    return jsonify(user.to_dict())
