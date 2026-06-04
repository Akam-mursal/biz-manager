from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt, verify_jwt_in_request

from .extensions import db
from .models import Setting, AuditLog, User

DEFAULT_SETTINGS = {
    "vat_percent": "18",
    "currency": "TSh",
    "business_name": "My Business",
    "alloc_reinvestment": "50",
    "alloc_emergency": "20",
    "alloc_operations": "20",
    "alloc_personal": "10",
}


def get_setting(key, default=None):
    s = db.session.get(Setting, key)
    if s is not None:
        return s.value
    return DEFAULT_SETTINGS.get(key, default)


def get_float_setting(key, default=0.0):
    try:
        return float(get_setting(key, default))
    except (TypeError, ValueError):
        return default


def set_setting(key, value):
    s = db.session.get(Setting, key)
    if s is None:
        s = Setting(key=key, value=str(value))
        db.session.add(s)
    else:
        s.value = str(value)


def ensure_default_settings():
    for k, v in DEFAULT_SETTINGS.items():
        if db.session.get(Setting, k) is None:
            db.session.add(Setting(key=k, value=v))
    db.session.commit()


def roles_required(*roles):
    """Allow access only to users whose role is in `roles`. Admin always allowed."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            role = claims.get("role")
            if role != "admin" and role not in roles:
                return jsonify({"error": "Huna ruhusa kwa kitendo hiki"}), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def log_action(user_identity, action, entity, entity_id=None, detail=""):
    username = None
    user_id = None
    if user_identity is not None:
        user = db.session.get(User, int(user_identity))
        if user:
            username = user.username
            user_id = user.id
    db.session.add(
        AuditLog(
            user_id=user_id,
            username=username,
            action=action,
            entity=entity,
            entity_id=entity_id,
            detail=detail,
        )
    )
