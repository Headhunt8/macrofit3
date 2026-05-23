"""
MealService — CRUD + macro aggregation for meals and food items.
"""

from datetime import datetime, timezone
from app import db
from app.models import Meal, FoodItem


class MealService:

    def get_meals(self, user_id: str, log_date: str, meal_type: str | None):
        start = datetime.fromisoformat(f"{log_date}T00:00:00").replace(tzinfo=timezone.utc)
        end   = datetime.fromisoformat(f"{log_date}T23:59:59").replace(tzinfo=timezone.utc)
        q = Meal.query.filter(
            Meal.user_id == user_id,
            Meal.logged_at.between(start, end),
        )
        if meal_type:
            q = q.filter_by(meal_type=meal_type)
        return q.order_by(Meal.logged_at).all()

    def get_meal(self, user_id: str, meal_id: str):
        return Meal.query.filter_by(id=meal_id, user_id=user_id).first()

    def create_meal(self, user_id: str, data: dict):
        name      = data.get("name", "").strip()
        meal_type = data.get("meal_type", "snack")
        if not name:
            return None, "Meal name is required."

        meal = Meal(
            user_id=user_id,
            name=name,
            meal_type=meal_type,
            notes=data.get("notes"),
            image_url=data.get("image_url"),
        )
        db.session.add(meal)

        for item_data in data.get("food_items", []):
            item = self._build_food_item(meal, item_data)
            db.session.add(item)

        self._recalc_totals(meal)
        db.session.commit()
        return meal, None

    def update_meal(self, user_id: str, meal_id: str, data: dict):
        meal = self.get_meal(user_id, meal_id)
        if not meal:
            return None, "Meal not found."
        for field in ["name", "meal_type", "notes", "image_url"]:
            if field in data:
                setattr(meal, field, data[field])
        db.session.commit()
        return meal, None

    def delete_meal(self, user_id: str, meal_id: str):
        meal = self.get_meal(user_id, meal_id)
        if not meal:
            return False, "Meal not found."
        db.session.delete(meal)
        db.session.commit()
        return True, None

    def add_food_item(self, user_id: str, meal_id: str, data: dict):
        meal = self.get_meal(user_id, meal_id)
        if not meal:
            return None, "Meal not found."
        item = self._build_food_item(meal, data)
        db.session.add(item)
        self._recalc_totals(meal)
        db.session.commit()
        return item, None

    def remove_food_item(self, user_id: str, meal_id: str, item_id: str):
        meal = self.get_meal(user_id, meal_id)
        if not meal:
            return False, "Meal not found."
        item = FoodItem.query.filter_by(id=item_id, meal_id=meal_id).first()
        if not item:
            return False, "Food item not found."
        db.session.delete(item)
        self._recalc_totals(meal)
        db.session.commit()
        return True, None

    def daily_summary(self, user_id: str, log_date: str) -> dict:
        meals = self.get_meals(user_id, log_date, None)
        return {
            "date":       log_date,
            "calories":   sum(m.total_calories  for m in meals),
            "protein_g":  sum(m.total_protein_g for m in meals),
            "carbs_g":    sum(m.total_carbs_g   for m in meals),
            "fat_g":      sum(m.total_fat_g     for m in meals),
            "fiber_g":    sum(m.total_fiber_g   for m in meals),
            "meal_count": len(meals),
        }

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _build_food_item(self, meal: Meal, data: dict) -> FoodItem:
        return FoodItem(
            meal_id=meal.id,
            name=data.get("name", "Unknown"),
            brand=data.get("brand"),
            serving_size_g=float(data.get("serving_size_g", 100)),
            servings=float(data.get("servings", 1)),
            calories=float(data.get("calories", 0)),
            protein_g=float(data.get("protein_g", 0)),
            carbs_g=float(data.get("carbs_g", 0)),
            fat_g=float(data.get("fat_g", 0)),
            fiber_g=float(data.get("fiber_g", 0)),
            sugar_g=float(data.get("sugar_g", 0)),
            sodium_mg=float(data.get("sodium_mg", 0)),
            barcode=data.get("barcode"),
            source=data.get("source", "manual"),
        )

    def _recalc_totals(self, meal: Meal):
        """Denormalise macro totals onto the Meal row."""
        meal.total_calories  = sum(i.calories  * i.servings for i in meal.food_items)
        meal.total_protein_g = sum(i.protein_g * i.servings for i in meal.food_items)
        meal.total_carbs_g   = sum(i.carbs_g   * i.servings for i in meal.food_items)
        meal.total_fat_g     = sum(i.fat_g     * i.servings for i in meal.food_items)
        meal.total_fiber_g   = sum(i.fiber_g   * i.servings for i in meal.food_items)
