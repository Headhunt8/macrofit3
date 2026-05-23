"""
ai.py — AI-powered meal analysis endpoints.
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import limiter
from app.services.ai_service import AIService

ai_bp  = Blueprint("ai", __name__)
ai_svc = AIService()


@ai_bp.post("/analyze-meal")
@jwt_required()
@limiter.limit("30 per hour")
def analyze_meal():
    """
    Accept a meal description (text or image URL) and return
    estimated macros via the AI service (with caching).
    """
    user_id = get_jwt_identity()
    data    = request.get_json(silent=True) or {}
    description = data.get("description", "").strip()
    image_url   = data.get("image_url", "").strip()

    if not description and not image_url:
        return jsonify({"error": "Provide a meal description or image_url."}), 422

    result, error = ai_svc.analyze_meal(user_id, description, image_url)
    if error:
        return jsonify({"error": error}), 500
    return jsonify(result), 200


@ai_bp.post("/generate-insights")
@jwt_required()
@limiter.limit("10 per hour")
def generate_insights():
    """Generate personalised weekly nutrition insights."""
    user_id = get_jwt_identity()
    data    = request.get_json(silent=True) or {}
    week_start = data.get("week_start")

    result, error = ai_svc.generate_weekly_insights(user_id, week_start)
    if error:
        return jsonify({"error": error}), 500
    return jsonify(result), 200
