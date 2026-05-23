"""
admin.py — Admin-only dashboard endpoints.
"""

from functools import wraps
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import User, Meal, WeeklyReport, AdminAuditLog, AIAnalysisCache
from sqlalchemy import func

admin_bp = Blueprint("admin", __name__)


# ── Admin guard decorator ─────────────────────────────────────────────────────

def admin_required(fn):
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        user = db.session.get(User, get_jwt_identity())
        if not user or not user.is_admin:
            return jsonify({"error": "Admin access required."}), 403
        return fn(*args, **kwargs)
    return wrapper


# ── Dashboard stats ───────────────────────────────────────────────────────────

@admin_bp.get("/stats")
@admin_required
def stats():
    total_users    = db.session.query(func.count(User.id)).scalar()
    verified_users = db.session.query(func.count(User.id)).filter_by(is_verified=True).scalar()
    total_meals    = db.session.query(func.count(Meal.id)).scalar()
    ai_cache_size  = db.session.query(func.count(AIAnalysisCache.id)).scalar()

    return jsonify({
        "total_users":    total_users,
        "verified_users": verified_users,
        "total_meals":    total_meals,
        "ai_cache_size":  ai_cache_size,
    }), 200


# ── User management ───────────────────────────────────────────────────────────

@admin_bp.get("/users")
@admin_required
def list_users():
    page     = int(request.args.get("page", 1))
    per_page = min(int(request.args.get("per_page", 20)), 100)
    query    = User.query.order_by(User.created_at.desc())
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "users":   [{"id": u.id, "email": u.email, "username": u.username,
                     "is_active": u.is_active, "is_verified": u.is_verified,
                     "is_admin": u.is_admin, "created_at": u.created_at.isoformat()}
                    for u in paginated.items],
        "total":   paginated.total,
        "pages":   paginated.pages,
        "page":    page,
    }), 200


@admin_bp.patch("/users/<user_id>")
@admin_required
def update_user(user_id):
    admin_id = get_jwt_identity()
    user     = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found."}), 404

    data = request.get_json(silent=True) or {}
    for field in ["is_active", "is_admin", "is_verified"]:
        if field in data:
            setattr(user, field, bool(data[field]))

    log = AdminAuditLog(
        admin_id=admin_id,
        action="update_user",
        target_type="user",
        target_id=user_id,
        details=str(data),
        ip_address=request.remote_addr,
    )
    db.session.add(log)
    db.session.commit()
    return jsonify({"message": "User updated."}), 200


@admin_bp.delete("/users/<user_id>")
@admin_required
def delete_user(user_id):
    admin_id = get_jwt_identity()
    user     = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found."}), 404

    db.session.delete(user)
    log = AdminAuditLog(
        admin_id=admin_id,
        action="delete_user",
        target_type="user",
        target_id=user_id,
        ip_address=request.remote_addr,
    )
    db.session.add(log)
    db.session.commit()
    return jsonify({"message": "User deleted."}), 200


# ── AI cache management ───────────────────────────────────────────────────────

@admin_bp.delete("/ai-cache")
@admin_required
def purge_ai_cache():
    admin_id = get_jwt_identity()
    count    = db.session.query(AIAnalysisCache).delete()
    log = AdminAuditLog(admin_id=admin_id, action="purge_ai_cache",
                        details=f"Deleted {count} entries", ip_address=request.remote_addr)
    db.session.add(log)
    db.session.commit()
    return jsonify({"message": f"Purged {count} cache entries."}), 200


# ── Audit log ─────────────────────────────────────────────────────────────────

@admin_bp.get("/audit-log")
@admin_required
def audit_log():
    page  = int(request.args.get("page", 1))
    logs  = AdminAuditLog.query.order_by(AdminAuditLog.created_at.desc()).paginate(
        page=page, per_page=50, error_out=False)
    return jsonify({
        "logs": [{"id": l.id, "admin_id": l.admin_id, "action": l.action,
                  "target_type": l.target_type, "target_id": l.target_id,
                  "created_at": l.created_at.isoformat()} for l in logs.items],
        "total": logs.total,
    }), 200
