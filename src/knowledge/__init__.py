"""
双枢膳合 — 五智合璧，食养有方
Knowledge Base Access Layer

"双枢"之一：中西医双引擎的知识底座
Provides structured access to nutrition, food, recipe, disease-diet,
and TCM knowledge bases stored as JSON data files.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from ..models import Food, NutritionInfo, TCMProperties, Recipe, Ingredient, MealType

DATA_DIR = Path(__file__).parent.parent.parent / "data"


class KnowledgeBase:
    """Unified knowledge base providing access to all dietary/medical data."""

    def __init__(self):
        self._foods: dict[str, Food] = {}
        self._recipes: dict[str, Recipe] = {}
        self._disease_diet: dict = {}
        self._load_all()

    def _load_all(self):
        self._load_foods()
        self._load_recipes()
        self._load_disease_diet()

    def _load_foods(self):
        path = DATA_DIR / "foods.json"
        if not path.exists():
            return
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for item in data.get("foods", []):
            food = Food(
                id=item["id"],
                name=item["name"],
                name_en=item.get("name_en", ""),
                category=item.get("category", ""),
                per_100g=NutritionInfo(**item.get("per_100g", {})),
                tcm_properties=TCMProperties(**item.get("tcm_properties", {})),
                seasonal=item.get("seasonal", []),
                glycemic_index=item.get("glycemic_index"),
                common_allergen=item.get("common_allergen", False),
            )
            self._foods[food.id] = food

    def _load_recipes(self):
        path = DATA_DIR / "recipes.json"
        if not path.exists():
            return
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for item in data.get("recipes", []):
            ingredients = [
                Ingredient(**ing) for ing in item.get("ingredients", [])
            ]
            recipe = Recipe(
                id=item["id"],
                name=item["name"],
                category=item.get("category", ""),
                meal_type=item.get("meal_type", []),
                cooking_time=item.get("cooking_time", 0),
                difficulty=item.get("difficulty", "简单"),
                servings=item.get("servings", 2),
                ingredients=ingredients,
                steps=item.get("steps", []),
                nutrition_per_serving=NutritionInfo(**item.get("nutrition_per_serving", {})),
                tcm_benefits=item.get("tcm_benefits", ""),
                suitable_for=item.get("suitable_for", []),
                contraindications=item.get("contraindications", []),
                tags=item.get("tags", []),
            )
            self._recipes[recipe.id] = recipe

    def _load_disease_diet(self):
        path = DATA_DIR / "chronic_disease_diet.json"
        if not path.exists():
            return
        with open(path, "r", encoding="utf-8") as f:
            self._disease_diet = json.load(f)

    # ── Food queries ─────────────────────────────────────────────────────

    def get_food(self, food_id: str) -> Optional[Food]:
        return self._foods.get(food_id)

    def get_food_by_name(self, name: str) -> Optional[Food]:
        for food in self._foods.values():
            if food.name == name:
                return food
        return None

    def search_foods(self, keyword: str = "", category: str = "", season: str = "") -> list[Food]:
        results = list(self._foods.values())
        if keyword:
            results = [f for f in results if keyword in f.name or keyword in f.category]
        if category:
            results = [f for f in results if category in f.category]
        if season:
            results = [f for f in results if season in f.seasonal or "全年" in f.seasonal]
        return results

    def get_foods_by_ids(self, food_ids: list[str]) -> list[Food]:
        return [self._foods[fid] for fid in food_ids if fid in self._foods]

    def get_seasonal_foods(self, season: str) -> list[Food]:
        season_map = {"春": "spring", "夏": "summer", "秋": "autumn", "冬": "winter"}
        eng = season_map.get(season, season)
        guide = self._disease_diet.get("seasonal_guide", {}).get(eng, {})
        food_ids = guide.get("recommended_foods", [])
        return self.get_foods_by_ids(food_ids)

    # ── Recipe queries ───────────────────────────────────────────────────

    def get_recipe(self, recipe_id: str) -> Optional[Recipe]:
        return self._recipes.get(recipe_id)

    def search_recipes(
        self,
        keyword: str = "",
        meal_type: str = "",
        tags: list[str] | None = None,
        suitable_for: list[str] | None = None,
        max_cooking_time: int = 0,
    ) -> list[Recipe]:
        results = list(self._recipes.values())
        if keyword:
            results = [r for r in results
                       if keyword in r.name or keyword in r.category or
                       any(keyword in t for t in r.tags)]
        if meal_type:
            results = [r for r in results if meal_type in r.meal_type]
        if tags:
            results = [r for r in results if any(t in r.tags for t in tags)]
        if suitable_for:
            results = [r for r in results if any(s in r.suitable_for for s in suitable_for)]
        if max_cooking_time > 0:
            results = [r for r in results if r.cooking_time <= max_cooking_time]
        return results

    # ── Disease-diet queries ──────────────────────────────────────────────

    def get_disease_diet(self, disease_name: str) -> Optional[dict]:
        for d in self._disease_diet.get("diseases", []):
            if disease_name in d["name"] or disease_name in d.get("name_en", ""):
                return d
        return None

    def get_disease_recommended_foods(self, disease_name: str) -> list[Food]:
        disease = self.get_disease_diet(disease_name)
        if not disease:
            return []
        return self.get_foods_by_ids(disease.get("recommended_foods", []))

    def get_disease_foods_to_avoid(self, disease_name: str) -> list[str]:
        disease = self.get_disease_diet(disease_name)
        if not disease:
            return []
        return disease.get("foods_to_avoid", [])

    def get_disease_dietary_principles(self, disease_name: str) -> list[str]:
        disease = self.get_disease_diet(disease_name)
        if not disease:
            return []
        return disease.get("dietary_principles", [])

    def get_drug_interactions(self, disease_name: str) -> list[dict]:
        disease = self.get_disease_diet(disease_name)
        if not disease:
            return []
        return disease.get("drug_interactions", [])

    # ── Seasonal guidance ─────────────────────────────────────────────────

    def get_seasonal_guide(self, season: str) -> dict:
        season_map = {"春": "spring", "夏": "summer", "秋": "autumn", "冬": "winter"}
        eng = season_map.get(season, season)
        return self._disease_diet.get("seasonal_guide", {}).get(eng, {})

    def get_current_season(self) -> str:
        """Determine current season based on date (Northern Hemisphere)."""
        from datetime import datetime
        month = datetime.now().month
        if 3 <= month <= 5:
            return "春"
        elif 6 <= month <= 8:
            return "夏"
        elif 9 <= month <= 11:
            return "秋"
        else:
            return "冬"

    @property
    def all_foods(self) -> list[Food]:
        return list(self._foods.values())

    @property
    def all_recipes(self) -> list[Recipe]:
        return list(self._recipes.values())

    @property
    def all_diseases(self) -> list[dict]:
        return self._disease_diet.get("diseases", [])


# Singleton
_kb_instance: Optional[KnowledgeBase] = None


def get_knowledge_base() -> KnowledgeBase:
    global _kb_instance
    if _kb_instance is None:
        _kb_instance = KnowledgeBase()
    return _kb_instance
