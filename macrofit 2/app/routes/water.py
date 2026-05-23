from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import date, datetime, timezone
from app import db
from app.models import WaterLog

water_bp = Blueprint("water", __name__)


@water_bp.get("/")
@jwt_required()
def list_water():
    user_id  = get_jwt_identity()
    log_date = request.args.get("date", str(date.today()))
    start    = datetime.fromisoformat(f"{log_date}T00:00:00").replace(tzinfo=timezone.utc)
    end      = datetime.fromisoformat(f"{log_date}T23:59:59").replace(tzinfo=timezone.utc)

    logs = WaterLog.query.filter(
        WaterLog.user_id == user_id,
        WaterLog.logged_at.between(start, end),
    ).order_by(WaterLog.logged_at).all()

    total = sum(l.amount_ml for l in logs)
    return jsonify({
        "date":     log_date,
        "total_ml": total,
        "logs":     [{"id": l.id, "amount_ml": l.amount_ml, "logged_at": l.logged_at.isoformat(), "notes": l.notes} for l in logs],
    }), 200


@water_bp.post("/")
@jwt_required()
def log_water():
    user_id   = get_jwt_identity()
    data      = request.get_json(silent=True) or {}
    amount_ml = data.get("amount_ml")

    if not amount_ml or float(amount_ml) <= 0:
        return jsonify({"error": "amount_ml must be a positive number."}), 422

    entry = WaterLog(
        user_id=user_id,
        amount_ml=float(amount_ml),
        notes=data.get("notes"),
    )
    db.session.add(entry)
    db.session.commit()
    return jsonify({"id": entry.id, "amount_ml": entry.amount_ml}), 201


@water_bp.delete("/<log_id>")
@jwt_required()
def delete_water(log_id):
    user_id = get_jwt_identity()
    entry   = WaterLog.query.filter_by(id=log_id, user_id=user_id).first()
    if not entry:
        return jsonify({"error": "Log not found."}), 404
    db.session.delete(entry)
    db.session.commit()
    return jsonify({"message": "Deleted."}), 200
