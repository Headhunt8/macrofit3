"""
macros.py — Nutrition goal management
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models import NutritionGoal

macros_bp = Blueprint("macros", __name__)


@macros_bp.get("/goals")
@jwt_required()
def get_goals():
    user_id = get_jwt_identity()
    goals   = NutritionGoal.query.filter_by(user_id=user_id).first()
    if not goals:
        return jsonify({"error": "No goals set."}), 404
    return jsonify({
        "calories":   goals.calories,
        "protein_g":  goals.protein_g,
        "carbs_g":    goals.carbs_g,
        "fat_g":      goals.fat_g,
        "fiber_g":    goals.fiber_g,
        "water_ml":   goals.water_ml,
        "updated_at": goals.updated_at.isoformat(),
    }), 200


@macros_bp.put("/goals")
@jwt_required()
def set_goals():
    user_id = get_jwt_identity()
    data    = request.get_json(silent=True) or {}
    goals   = NutritionGoal.query.filter_by(user_id=user_id).first()

    if not goals:
        goals = NutritionGoal(user_id=user_id)
        db.session.add(goals)

    fields = ["calories", "protein_g", "carbs_g", "fat_g", "fiber_g", "water_ml"]
    for f in fields:
        if f in data:
            setattr(goals, f, float(data[f]))

    db.session.commit()
    return jsonify({"message": "Goals updated."}), 200
