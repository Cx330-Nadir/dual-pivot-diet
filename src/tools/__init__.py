"""
双枢膳合 — 五智合璧，食养有方
Tool Ecosystem

Provides the tool functions that agents can call during workflow orchestration:
- Nutrition calculation
- Recipe search & matching
- Meal planning
- Health safety checking
- Drug-food interaction verification
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Optional

from ..knowledge import get_knowledge_base, KnowledgeBase
from ..models import (
    Food, Recipe, MealSlot, MealType, DailyMealPlan, WeeklyMealPlan,
    NutritionInfo, UserProfile, HealthCondition, SafetyCheck,
    TCMProperties,
)


class NutritionCalculator:
    """Calculate nutritional values for foods, recipes, and meal plans."""

    def __init__(self, kb: Optional[KnowledgeBase] = None):
        self.kb = kb or get_knowledge_base()

    def calculate_food_nutrition(self, food_id: str, amount_g: float = 100) -> NutritionInfo:
        """Calculate nutrition for a given amount of a food."""
        food = self.kb.get_food(food_id)
        if not food:
            return NutritionInfo()
        factor = amount_g / 100.0
        base = food.per_100g
        return NutritionInfo(
            calories=round(base.calories * factor, 1),
            protein=round(base.protein * factor, 1),
            fat=round(base.fat * factor, 1),
            carbs=round(base.carbs * factor, 1),
            fiber=round(base.fiber * factor, 1),
            calcium=round(base.calcium * factor, 1),
            iron=round(base.iron * factor, 1),
            zinc=round(base.zinc * factor, 1),
            vitamin_a=round(base.vitamin_a * factor, 1),
            vitamin_c=round(base.vitamin_c * factor, 1),
            vitamin_d=round(base.vitamin_d * factor, 1),
            vitamin_b1=round(base.vitamin_b1 * factor, 1),
            vitamin_b2=round(base.vitamin_b2 * factor, 1),
            sodium=round(base.sodium * factor, 1),
        )

    def calculate_recipe_nutrition(self, recipe: Recipe) -> NutritionInfo:
        """Calculate total nutrition for one serving of a recipe."""
        if recipe.nutrition_per_serving.calories > 0:
            return recipe.nutrition_per_serving
        # Fallback: calculate from ingredients
        total = NutritionInfo()
        for ing in recipe.ingredients:
            food = self.kb.get_food_by_name(ing.name)
            if food:
                # Parse amount roughly
                factor = self._parse_amount_factor(ing.amount)
                n = NutritionInfo(
                    calories=food.per_100g.calories * factor,
                    protein=food.per_100g.protein * factor,
                    fat=food.per_100g.fat * factor,
                    carbs=food.per_100g.carbs * factor,
                    fiber=food.per_100g.fiber * factor,
                    calcium=food.per_100g.calcium * factor,
                    iron=food.per_100g.iron * factor,
                    zinc=food.per_100g.zinc * factor,
                    vitamin_a=food.per_100g.vitamin_a * factor,
                    vitamin_c=food.per_100g.vitamin_c * factor,
                    vitamin_d=food.per_100g.vitamin_d * factor,
                    vitamin_b1=food.per_100g.vitamin_b1 * factor,
                    vitamin_b2=food.per_100g.vitamin_b2 * factor,
                    sodium=food.per_100g.sodium * factor,
                )
                total = self._add_nutrition(total, n)
        per_serving_factor = 1.0 / max(recipe.servings, 1)
        return NutritionInfo(
            **{k: round(v * per_serving_factor, 1) for k, v in total.model_dump().items()}
        )

    def calculate_daily_nutrition(self, day_plan: DailyMealPlan) -> NutritionInfo:
        """Sum nutrition across all meals in a day."""
        total = NutritionInfo()
        for meal in day_plan.meals:
            if meal.recipe:
                n = self.calculate_recipe_nutrition(meal.recipe)
                total = self._add_nutrition(total, n)
        return total

    def calculate_daily_needs(self, profile: UserProfile) -> NutritionInfo:
        """Calculate recommended daily nutritional needs based on user profile."""
        # BMR using Mifflin-St Jeor Equation
        if profile.gender == "男":
            bmr = 10 * profile.weight_kg + 6.25 * profile.height_cm - 5 * profile.age + 5
        else:
            bmr = 10 * profile.weight_kg + 6.25 * profile.height_cm - 5 * profile.age - 161

        activity_multipliers = {"久坐": 1.2, "轻度": 1.375, "中度": 1.55, "重度": 1.725}
        tdee = bmr * activity_multipliers.get(profile.activity_level, 1.375)

        # Adjust for age (elderly need more protein, calcium)
        age_factor = 1.0
        if profile.age >= 65:
            age_factor = 1.15  # 15% more protein for elderly

        return NutritionInfo(
            calories=round(tdee, 0),
            protein=round(profile.weight_kg * 1.2 * age_factor, 1),
            fat=round(tdee * 0.25 / 9, 1),  # 25% calories from fat
            carbs=round(tdee * 0.55 / 4, 1),  # 55% from carbs
            fiber=25.0 if profile.age < 65 else 30.0,
            calcium=800.0 if profile.age < 65 else 1200.0,
            iron=12.0,
            zinc=11.0,
            vitamin_a=800.0,
            vitamin_c=100.0,
            vitamin_d=15.0,
            vitamin_b1=1.2,
            vitamin_b2=1.4,
            sodium=2000.0 if not self._has_hypertension(profile) else 1500.0,
        )

    def get_nutrition_gaps(self, actual: NutritionInfo, target: NutritionInfo) -> dict:
        """Identify nutritional gaps between actual and target intake."""
        gaps = {}
        for field in NutritionInfo.model_fields:
            actual_val = getattr(actual, field, 0)
            target_val = getattr(target, field, 0)
            if target_val > 0:
                ratio = actual_val / target_val
                if ratio < 0.7:
                    gaps[field] = {"status": "不足", "actual": actual_val, "target": target_val, "ratio": round(ratio, 2)}
                elif ratio > 1.5:
                    gaps[field] = {"status": "过量", "actual": actual_val, "target": target_val, "ratio": round(ratio, 2)}
        return gaps

    def _has_hypertension(self, profile: UserProfile) -> bool:
        return any("高血压" in hc.name for hc in profile.health_conditions)

    def _add_nutrition(self, a: NutritionInfo, b: NutritionInfo) -> NutritionInfo:
        return NutritionInfo(**{
            field: round(getattr(a, field, 0) + getattr(b, field, 0), 1)
            for field in NutritionInfo.model_fields
        })

    def _parse_amount_factor(self, amount: str) -> float:
        """Parse amount string like '100g' or '1个' to approximate 100g factor."""
        import re
        match = re.match(r'(\d+\.?\d*)\s*(g|克|ml|毫升)', amount)
        if match:
            value = float(match.group(1))
            return value / 100.0
        # Approximate for common units
        if '个' in amount or '颗' in amount or '根' in amount or '片' in amount:
            match = re.match(r'(\d+\.?\d*)', amount)
            if match:
                value = float(match.group(1))
                return value * 0.5  # rough approximation
        return 1.0  # assume ~100g


class RecipeMatcher:
    """Match recipes to user profiles, health conditions, and preferences."""

    def __init__(self, kb: Optional[KnowledgeBase] = None):
        self.kb = kb or get_knowledge_base()

    def match_for_user(
        self,
        profile: UserProfile,
        meal_type: str = "",
        max_time: int = 0,
        limit: int = 10,
    ) -> list[tuple[Recipe, float]]:
        """
        Return recipes with match scores for a given user.
        Score is based on: health suitability, preference alignment, seasonal fit.
        """
        recipes = self.kb.all_recipes
        scored = []

        for recipe in recipes:
            # Strict meal type filter: only include matching recipes
            if meal_type and meal_type not in recipe.meal_type:
                continue

            score = 0.0

            # Meal type match bonus
            if meal_type:
                score += 3.0

            # Health condition suitability
            disease_names = [hc.name for hc in profile.health_conditions]
            for disease in disease_names:
                if any(disease in s for s in recipe.suitable_for):
                    score += 5.0
                if any(disease in c for c in recipe.contraindications):
                    score -= 10.0

            # Check for allergy conflicts
            allergy_conflict = False
            for allergy in profile.food_preferences.allergies:
                for ing in recipe.ingredients:
                    if allergy in ing.name:
                        allergy_conflict = True
                        break
            if allergy_conflict:
                score -= 20.0
                continue  # skip recipes with allergies

            # Preference alignment
            for fav in profile.food_preferences.favorites:
                if any(fav in ing.name for ing in recipe.ingredients):
                    score += 2.0

            for dislike in profile.food_preferences.dislikes:
                if any(dislike in ing.name for ing in recipe.ingredients):
                    score -= 3.0

            # Cooking time preference
            if max_time > 0 and recipe.cooking_time <= max_time:
                score += 1.0

            # Tag bonuses for elderly-friendly
            elderly_tags = ["易消化", "低脂", "低GI", "高蛋白", "补钙", "降压", "降糖", "三高友好"]
            for tag in elderly_tags:
                if tag in recipe.tags:
                    score += 1.5

            scored.append((recipe, score))

        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:limit] if limit > 0 else scored

    def match_foods_for_disease(self, disease_name: str) -> list[Food]:
        """Get recommended foods for a specific disease."""
        return self.kb.get_disease_recommended_foods(disease_name)


class MealPlanner:
    """Generate personalized meal plans based on user profile and constraints."""

    def __init__(self, kb: Optional[KnowledgeBase] = None):
        self.kb = kb or get_knowledge_base()
        self.nutrition_calc = NutritionCalculator(kb)
        self.recipe_matcher = RecipeMatcher(kb)

    def generate_weekly_plan(
        self,
        profile: UserProfile,
        start_date: Optional[str] = None,
    ) -> WeeklyMealPlan:
        """Generate a 7-day meal plan for the user."""
        if start_date is None:
            start_date = datetime.now().strftime("%Y-%m-%d")

        start = datetime.strptime(start_date, "%Y-%m-%d")
        season = self.kb.get_current_season()
        seasonal_guide = self.kb.get_seasonal_guide(season)
        daily_needs = self.nutrition_calc.calculate_daily_needs(profile)

        days = []
        for i in range(7):
            date = start + timedelta(days=i)
            day_plan = self._generate_daily_plan(profile, date, seasonal_guide)
            days.append(day_plan)

        plan = WeeklyMealPlan(
            user_id=profile.user_id,
            week_start=start_date,
            days=days,
            weekly_nutrition_summary=self._summarize_weekly_nutrition(days, daily_needs),
        )
        return plan

    def _generate_daily_plan(
        self,
        profile: UserProfile,
        date: datetime,
        seasonal_guide: dict,
    ) -> DailyMealPlan:
        """Generate a single day's meal plan."""
        date_str = date.strftime("%Y-%m-%d")
        day_of_week = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][date.weekday()]

        meal_slots = []
        meal_configs = [
            (MealType.BREAKFAST, "早餐", "07:00-08:00", ["早餐", "粥品"], 30),
            (MealType.LUNCH, "午餐", "11:30-12:30", ["午餐", "主菜", "汤品"], 45),
            (MealType.DINNER, "晚餐", "17:30-18:30", ["晚餐", "主菜", "汤品", "粥品"], 40),
            (MealType.SNACK, "加餐", "15:00-16:00", ["加餐", "甜品/羹汤", "零食/小食"], 20),
        ]

        for meal_type, _, time_range, meal_cats, max_time in meal_configs:
            recipes = self.recipe_matcher.match_for_user(
                profile,
                meal_type=meal_type.value,
                max_time=max_time,
                limit=5,
            )
            selected_recipe = recipes[0][0] if recipes else None

            meal_slots.append(MealSlot(
                meal_type=meal_type,
                time=time_range,
                recipe=selected_recipe,
                recipe_id=selected_recipe.id if selected_recipe else "",
                notes="",
            ))

        # Calculate daily totals
        daily_nutrition = NutritionInfo()
        for slot in meal_slots:
            if slot.recipe:
                n = self.nutrition_calc.calculate_recipe_nutrition(slot.recipe)
                daily_nutrition = self.nutrition_calc._add_nutrition(daily_nutrition, n)

        tcm_note = seasonal_guide.get("tcm_advice", "")
        seasonal_note = seasonal_guide.get("principle", "")

        return DailyMealPlan(
            date=date_str,
            day_of_week=day_of_week,
            meals=meal_slots,
            daily_nutrition=daily_nutrition,
            tcm_note=tcm_note,
            seasonal_note=seasonal_note,
        )

    def _summarize_weekly_nutrition(self, days: list[DailyMealPlan], daily_needs: NutritionInfo) -> str:
        """Create a summary of the week's nutrition vs. needs."""
        avg = NutritionInfo()
        for d in days:
            for field in NutritionInfo.model_fields:
                setattr(avg, field, getattr(avg, field) + getattr(d.daily_nutrition, field, 0))

        n_days = max(len(days), 1)
        for field in NutritionInfo.model_fields:
            setattr(avg, field, round(getattr(avg, field) / n_days, 1))

        gaps = self.nutrition_calc.get_nutrition_gaps(avg, daily_needs)
        if not gaps:
            return "本周平均营养摄入基本满足需求"
        gap_msgs = [f"{field}: {info['status']}" for field, info in list(gaps.items())[:5]]
        return "营养缺口：" + "；".join(gap_msgs)


class HealthSafetyChecker:
    """Verify dietary safety: allergies, drug interactions, disease conflicts."""

    def __init__(self, kb: Optional[KnowledgeBase] = None):
        self.kb = kb or get_knowledge_base()

    def check_recipe_safety(self, recipe: Recipe, profile: UserProfile) -> list[SafetyCheck]:
        """Run all safety checks on a recipe for a user."""
        checks = []
        checks.extend(self._check_allergies(recipe, profile))
        checks.extend(self._check_disease_contraindications(recipe, profile))
        checks.extend(self._check_drug_interactions(recipe, profile))
        return checks

    def check_meal_plan_safety(self, plan: WeeklyMealPlan, profile: UserProfile) -> list[SafetyCheck]:
        """Run safety checks on an entire meal plan."""
        all_checks = []
        seen_recipe_ids = set()
        for day in plan.days:
            for meal in day.meals:
                if meal.recipe and meal.recipe.id not in seen_recipe_ids:
                    seen_recipe_ids.add(meal.recipe.id)
                    all_checks.extend(self.check_recipe_safety(meal.recipe, profile))
        return all_checks

    def _check_allergies(self, recipe: Recipe, profile: UserProfile) -> list[SafetyCheck]:
        checks = []
        for allergy in profile.food_preferences.allergies:
            for ing in recipe.ingredients:
                if allergy in ing.name:
                    food = self.kb.get_food_by_name(ing.name)
                    is_allergen = food.common_allergen if food else False
                    checks.append(SafetyCheck(
                        check_type="allergy",
                        passed=False,
                        severity="critical",
                        message=f"食谱「{recipe.name}」含有过敏原「{ing.name}」",
                        conflicting_item=ing.name,
                        recommendation=f"请移除或替换「{ing.name}」，选择不含「{allergy}」的替代食材",
                    ))
        if not checks:
            checks.append(SafetyCheck(
                check_type="allergy",
                passed=True,
                message=f"食谱「{recipe.name}」未检测到已知过敏原",
            ))
        return checks

    def _check_disease_contraindications(self, recipe: Recipe, profile: UserProfile) -> list[SafetyCheck]:
        checks = []
        for hc in profile.health_conditions:
            for contra in recipe.contraindications:
                if hc.name in contra:
                    checks.append(SafetyCheck(
                        check_type="disease_conflict",
                        passed=False,
                        severity="warning",
                        message=f"食谱「{recipe.name}」与健康状况「{hc.name}」存在潜在冲突",
                        conflicting_item=contra,
                        recommendation=f"请根据「{hc.name}」的饮食原则调整食材或选择替代食谱",
                    ))
        if not checks:
            checks.append(SafetyCheck(
                check_type="disease_conflict",
                passed=True,
                message="未检测到与健康状况的冲突",
            ))
        return checks

    def _check_drug_interactions(self, recipe: Recipe, profile: UserProfile) -> list[SafetyCheck]:
        checks = []
        for med in profile.medications:
            for ing in recipe.ingredients:
                for disease in self.kb.all_diseases:
                    for interaction in disease.get("drug_interactions", []):
                        if med.name in interaction.get("drug", "") and ing.name in interaction.get("food", ""):
                            checks.append(SafetyCheck(
                                check_type="drug_interaction",
                                passed=False,
                                severity="warning",
                                message=f"药物「{med.name}」与食材「{ing.name}」存在相互作用",
                                conflicting_item=ing.name,
                                recommendation=interaction.get("advice", "请咨询医生"),
                            ))
        if not checks:
            checks.append(SafetyCheck(
                check_type="drug_interaction",
                passed=True,
                message="未检测到药物-食物相互作用",
            ))
        return checks
