"""
Meals routes — CRUD for meals and their food items.
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import date
from app import db
from app.models import Meal, FoodItem
from app.services.meal_service import MealService

meals_bp = Blueprint("meals", __name__)
meal_service = MealService()


@meals_bp.get("/")
@jwt_required()
def list_meals():
    user_id = get_jwt_identity()
    log_date = request.args.get("date", str(date.today()))   # YYYY-MM-DD
    meal_type = request.args.get("type")                     # optional filter

    meals = meal_service.get_meals(user_id, log_date, meal_type)
    return jsonify([m.to_dict() for m in meals]), 200


@meals_bp.post("/")
@jwt_required()
def create_meal():
    user_id = get_jwt_identity()
    data = request.get_json(silent=True) or {}

    meal, error = meal_service.create_meal(user_id, data)
    if error:
        return jsonify({"error": error}), 422
    return jsonify(meal.to_dict()), 201


@meals_bp.get("/<meal_id>")
@jwt_required()
def get_meal(meal_id):
    user_id = get_jwt_identity()
    meal = meal_service.get_meal(user_id, meal_id)
    if not meal:
        return jsonify({"error": "Meal not found."}), 404
    return jsonify(meal.to_dict()), 200


@meals_bp.patch("/<meal_id>")
@jwt_required()
def update_meal(meal_id):
    user_id = get_jwt_identity()
    data = request.get_json(silent=True) or {}
    meal, error = meal_service.update_meal(user_id, meal_id, data)
    if error:
        return jsonify({"error": error}), 404
    return jsonify(meal.to_dict()), 200


@meals_bp.delete("/<meal_id>")
@jwt_required()
def delete_meal(meal_id):
    user_id = get_jwt_identity()
    ok, error = meal_service.delete_meal(user_id, meal_id)
    if not ok:
        return jsonify({"error": error}), 404
    return jsonify({"message": "Meal deleted."}), 200


# ── Food items within a meal ──────────────────────────────────────────────────

@meals_bp.post("/<meal_id>/items")
@jwt_required()
def add_food_item(meal_id):
    user_id = get_jwt_identity()
    data = request.get_json(silent=True) or {}
    item, error = meal_service.add_food_item(user_id, meal_id, data)
    if error:
        return jsonify({"error": error}), 422
    return jsonify(item.to_dict()), 201


@meals_bp.delete("/<meal_id>/items/<item_id>")
@jwt_required()
def remove_food_item(meal_id, item_id):
    user_id = get_jwt_identity()
    ok, error = meal_service.remove_food_item(user_id, meal_id, item_id)
    if not ok:
        return jsonify({"error": error}), 404
    return jsonify({"message": "Food item removed."}), 200


# ── Daily macro summary ───────────────────────────────────────────────────────

@meals_bp.get("/summary/daily")
@jwt_required()
def daily_summary():
    user_id  = get_jwt_identity()
    log_date = request.args.get("date", str(date.today()))
    summary  = meal_service.daily_summary(user_id, log_date)
    return jsonify(summary), 200
