"""
AIService — Claude-powered meal analysis with SHA-256 response caching.
"""

import hashlib
import json
from datetime import datetime, timedelta, timezone

import anthropic

from app import db
from app.models import AIAnalysisCache
from flask import current_app


class AIService:

    def _client(self) -> anthropic.Anthropic:
        return anthropic.Anthropic(api_key=current_app.config["ANTHROPIC_API_KEY"])

    # ── Meal analysis ──────────────────────────────────────────────────────────

    def analyze_meal(self, user_id: str, description: str, image_url: str):
        prompt = self._meal_prompt(description, image_url)
        cache_key = self._cache_key("meal_analysis", prompt)

        cached = self._get_cache(cache_key)
        if cached:
            return cached, None

        try:
            client = self._client()
            message = client.messages.create(
                model="claude-opus-4-5",
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}],
            )
            raw = message.content[0].text
            result = json.loads(raw)
            self._set_cache(cache_key, result, tokens=message.usage.input_tokens + message.usage.output_tokens)
            return result, None
        except Exception as e:
            current_app.logger.error(f"AI meal analysis error: {e}")
            return None, "AI analysis failed. Please try again."

    # ── Weekly insights ────────────────────────────────────────────────────────

    def generate_weekly_insights(self, user_id: str, week_start: str | None):
        from app.services.report_service import ReportService
        report_svc = ReportService()
        report, error = report_svc.get_or_generate(user_id, week_start)
        if error:
            return None, error

        prompt = self._insights_prompt(report)
        cache_key = self._cache_key("weekly_insights", prompt)

        cached = self._get_cache(cache_key)
        if cached:
            return cached, None

        try:
            client = self._client()
            message = client.messages.create(
                model="claude-opus-4-5",
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}],
            )
            result = {"insights": message.content[0].text}
            self._set_cache(cache_key, result, tokens=message.usage.input_tokens + message.usage.output_tokens)
            return result, None
        except Exception as e:
            current_app.logger.error(f"AI insights error: {e}")
            return None, "AI insights failed. Please try again."

    # ── Prompts ────────────────────────────────────────────────────────────────

    def _meal_prompt(self, description: str, image_url: str) -> str:
        base = (
            "Analyse the following meal and return a JSON object with this exact structure:\n"
            '{"name": "...", "estimated_calories": 0, "protein_g": 0, '
            '"carbs_g": 0, "fat_g": 0, "fiber_g": 0, "food_items": []}\n\n'
        )
        if description:
            base += f"Meal description: {description}\n"
        if image_url:
            base += f"Image URL: {image_url}\n"
        base += "\nRespond ONLY with the JSON object, no additional text."
        return base

    def _insights_prompt(self, report: dict) -> str:
        return (
            "You are a nutrition coach. Based on the following weekly nutrition summary, "
            "write 3–5 concise, actionable insights to help the user improve their diet.\n\n"
            f"Weekly data:\n{json.dumps(report, indent=2)}\n\n"
            "Be encouraging, specific, and science-based."
        )

    # ── Cache helpers ──────────────────────────────────────────────────────────

    def _cache_key(self, prefix: str, content: str) -> str:
        h = hashlib.sha256(content.encode()).hexdigest()
        return f"{prefix}:{h}"

    def _get_cache(self, cache_key: str):
        record = AIAnalysisCache.query.filter_by(cache_key=cache_key).first()
        if not record:
            return None
        if record.expires_at < datetime.now(timezone.utc):
            db.session.delete(record)
            db.session.commit()
            return None
        return json.loads(record.response_json)

    def _set_cache(self, cache_key: str, result: dict, tokens: int = 0):
        ttl     = current_app.config.get("AI_CACHE_TTL_SECONDS", 86400)
        expires = datetime.now(timezone.utc) + timedelta(seconds=ttl)
        h       = hashlib.sha256(cache_key.encode()).hexdigest()

        record = AIAnalysisCache(
            cache_key=cache_key,
            prompt_hash=h,
            response_json=json.dumps(result),
            model_used="claude-opus-4-5",
            tokens_used=tokens,
            expires_at=expires,
        )
        db.session.add(record)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
