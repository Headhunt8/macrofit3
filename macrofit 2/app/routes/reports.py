"""
reports.py
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.services.report_service import ReportService

reports_bp   = Blueprint("reports", __name__)
report_svc   = ReportService()


@reports_bp.get("/weekly")
@jwt_required()
def weekly_report():
    user_id    = get_jwt_identity()
    week_start = request.args.get("week_start")  # YYYY-MM-DD (Monday)
    report, error = report_svc.get_or_generate(user_id, week_start)
    if error:
        return jsonify({"error": error}), 404
    return jsonify(report), 200


@reports_bp.get("/weekly/history")
@jwt_required()
def weekly_history():
    user_id = get_jwt_identity()
    limit   = min(int(request.args.get("limit", 8)), 52)
    reports = report_svc.list_reports(user_id, limit)
    return jsonify(reports), 200
