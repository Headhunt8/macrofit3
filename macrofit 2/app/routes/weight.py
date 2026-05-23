from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import WeightLog

weight_bp = Blueprint("weight", __name__)


@weight_bp.get("/")
@jwt_required()
def list_weight():
    user_id = get_jwt_identity()
    limit   = min(int(request.args.get("limit", 30)), 365)

    logs = (
        WeightLog.query
        .filter_by(user_id=user_id)
        .order_by(WeightLog.logged_at.desc())
        .limit(limit)
        .all()
    )
    return jsonify([{
        "id":           l.id,
        "weight_kg":    l.weight_kg,
        "body_fat_pct": l.body_fat_pct,
        "logged_at":    l.logged_at.isoformat(),
        "notes":        l.notes,
    } for l in logs]), 200


@weight_bp.post("/")
@jwt_required()
def log_weight():
    user_id   = get_jwt_identity()
    data      = request.get_json(silent=True) or {}
    weight_kg = data.get("weight_kg")

    if not weight_kg or float(weight_kg) <= 0:
        return jsonify({"error": "weight_kg must be a positive number."}), 422

    entry = WeightLog(
        user_id=user_id,
        weight_kg=float(weight_kg),
        body_fat_pct=data.get("body_fat_pct"),
        notes=data.get("notes"),
    )
    db.session.add(entry)
    db.session.commit()
    return jsonify({"id": entry.id, "weight_kg": entry.weight_kg}), 201


@weight_bp.delete("/<log_id>")
@jwt_required()
def delete_weight(log_id):
    user_id = get_jwt_identity()
    entry   = WeightLog.query.filter_by(id=log_id, user_id=user_id).first()
    if not entry:
        return jsonify({"error": "Log not found."}), 404
    db.session.delete(entry)
    db.session.commit()
    return jsonify({"message": "Deleted."}), 200
