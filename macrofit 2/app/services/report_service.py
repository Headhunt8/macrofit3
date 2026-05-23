"""
ReportService — generate or retrieve weekly nutrition reports.
"""

from datetime import date, datetime, timedelta, timezone
from app import db
from app.models import WeeklyReport, Meal, WaterLog


class ReportService:

    def get_or_generate(self, user_id: str, week_start_str: str | None):
        week_start = self._resolve_week_start(week_start_str)
        week_end   = week_start + timedelta(days=6)

        existing = WeeklyReport.query.filter_by(
            user_id=user_id, week_start=week_start
        ).first()

        if existing:
            return self._serialise(existing), None

        report = self._generate(user_id, week_start, week_end)
        return self._serialise(report), None

    def list_reports(self, user_id: str, limit: int = 8):
        reports = (
            WeeklyReport.query
            .filter_by(user_id=user_id)
            .order_by(WeeklyReport.week_start.desc())
            .limit(limit)
            .all()
        )
        return [self._serialise(r) for r in reports]

    # ── Generation ─────────────────────────────────────────────────────────────

    def _generate(self, user_id: str, week_start: date, week_end: date) -> WeeklyReport:
        start_dt = datetime.combine(week_start, datetime.min.time()).replace(tzinfo=timezone.utc)
        end_dt   = datetime.combine(week_end,   datetime.max.time()).replace(tzinfo=timezone.utc)

        meals = Meal.query.filter(
            Meal.user_id == user_id,
            Meal.logged_at.between(start_dt, end_dt),
        ).all()

        water_logs = WaterLog.query.filter(
            WaterLog.user_id == user_id,
            WaterLog.logged_at.between(start_dt, end_dt),
        ).all()

        days_with_meals = len({m.logged_at.date() for m in meals}) or 1

        report = WeeklyReport(
            user_id=user_id,
            week_start=week_start,
            week_end=week_end,
            avg_calories  = sum(m.total_calories  for m in meals) / days_with_meals,
            avg_protein_g = sum(m.total_protein_g for m in meals) / days_with_meals,
            avg_carbs_g   = sum(m.total_carbs_g   for m in meals) / days_with_meals,
            avg_fat_g     = sum(m.total_fat_g     for m in meals) / days_with_meals,
            avg_fiber_g   = sum(m.total_fiber_g   for m in meals) / days_with_meals,
            avg_water_ml  = sum(w.amount_ml for w in water_logs) / 7,
            total_meals_logged = len(meals),
            total_water_logs   = len(water_logs),
        )
        db.session.add(report)
        db.session.commit()
        return report

    # ── Helpers ────────────────────────────────────────────────────────────────

    @staticmethod
    def _resolve_week_start(week_start_str: str | None) -> date:
        if week_start_str:
            d = date.fromisoformat(week_start_str)
        else:
            d = date.today()
        # Roll back to Monday
        return d - timedelta(days=d.weekday())

    @staticmethod
    def _serialise(r: WeeklyReport) -> dict:
        return {
            "id":                 r.id,
            "week_start":         r.week_start.isoformat(),
            "week_end":           r.week_end.isoformat(),
            "avg_calories":       round(r.avg_calories, 1),
            "avg_protein_g":      round(r.avg_protein_g, 1),
            "avg_carbs_g":        round(r.avg_carbs_g, 1),
            "avg_fat_g":          round(r.avg_fat_g, 1),
            "avg_fiber_g":        round(r.avg_fiber_g, 1),
            "avg_water_ml":       round(r.avg_water_ml, 1),
            "total_meals_logged": r.total_meals_logged,
            "total_water_logs":   r.total_water_logs,
            "adherence_pct":      r.adherence_pct,
            "ai_insights":        r.ai_insights,
            "generated_at":       r.generated_at.isoformat(),
        }
