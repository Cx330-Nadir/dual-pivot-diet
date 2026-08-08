"""
桑榆膳养 (Sangyu Shanyang) - AI银发膳食管家
Data Models & Schemas

Defines all core data structures for the dietary wellness agent system.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ── Enums ────────────────────────────────────────────────────────────────────

class MealType(str, Enum):
    BREAKFAST = "早餐"
    LUNCH = "午餐"
    DINNER = "晚餐"
    SNACK = "加餐"
    AFTERNOON_TEA = "下午茶"


class Season(str, Enum):
    SPRING = "春"
    SUMMER = "夏"
    AUTUMN = "秋"
    WINTER = "冬"


class Difficulty(str, Enum):
    EASY = "简单"
    MEDIUM = "中等"
    HARD = "困难"


class TCMNature(str, Enum):
    COLD = "寒"
    COOL = "凉"
    NEUTRAL = "平"
    WARM = "温"
    HOT = "热"


# ── User Profile ─────────────────────────────────────────────────────────────

class HealthCondition(BaseModel):
    """A health condition the user has that affects dietary needs."""
    disease_id: str
    name: str
    diagnosed_date: Optional[str] = None
    severity: str = "轻度"  # 轻度/中度/重度
    notes: str = ""


class DrugInfo(BaseModel):
    """Medication that may interact with food."""
    name: str
    dosage: str = ""
    frequency: str = ""
    food_interactions: list[str] = Field(default_factory=list)


class FoodPreference(BaseModel):
    """User's food preferences and restrictions."""
    allergies: list[str] = Field(default_factory=list)
    dislikes: list[str] = Field(default_factory=list)
    favorites: list[str] = Field(default_factory=list)
    dietary_restrictions: list[str] = Field(default_factory=list)  # e.g. vegetarian, halal
    spice_tolerance: str = "中"  # 低/中/高


class UserProfile(BaseModel):
    """Complete user profile for dietary planning."""
    user_id: str
    name: str = ""
    age: int = 65
    gender: str = ""  # 男/女
    height_cm: float = 0.0
    weight_kg: float = 0.0
    health_conditions: list[HealthCondition] = Field(default_factory=list)
    medications: list[DrugInfo] = Field(default_factory=list)
    food_preferences: FoodPreference = Field(default_factory=FoodPreference)
    activity_level: str = "轻度"  # 久坐/轻度/中度/重度
    living_region: str = ""  # for seasonal/local food recommendations
    caregiver_contact: str = ""
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now().isoformat())


# ── Food & Nutrition ─────────────────────────────────────────────────────────

class NutritionInfo(BaseModel):
    calories: float = 0.0
    protein: float = 0.0
    fat: float = 0.0
    carbs: float = 0.0
    fiber: float = 0.0
    calcium: float = 0.0
    iron: float = 0.0
    zinc: float = 0.0
    vitamin_a: float = 0.0
    vitamin_c: float = 0.0
    vitamin_d: float = 0.0
    vitamin_b1: float = 0.0
    vitamin_b2: float = 0.0
    sodium: float = 0.0


class TCMProperties(BaseModel):
    nature: str = ""  # 寒/凉/平/温/热
    flavor: str = ""  # 甘/苦/辛/酸/咸
    meridians: list[str] = Field(default_factory=list)
    effects: list[str] = Field(default_factory=list)
    suitable_for: list[str] = Field(default_factory=list)
    contraindications: list[str] = Field(default_factory=list)


class Food(BaseModel):
    id: str
    name: str
    name_en: str = ""
    category: str = ""
    per_100g: NutritionInfo = Field(default_factory=NutritionInfo)
    tcm_properties: TCMProperties = Field(default_factory=TCMProperties)
    seasonal: list[str] = Field(default_factory=list)
    glycemic_index: Optional[float] = None
    common_allergen: bool = False


# ── Recipe & Meal Plan ───────────────────────────────────────────────────────

class Ingredient(BaseModel):
    food_id: str = ""
    name: str
    amount: str


class Recipe(BaseModel):
    id: str
    name: str
    category: str = ""
    meal_type: list[str] = Field(default_factory=list)
    cooking_time: int = 0
    difficulty: str = Difficulty.EASY
    servings: int = 2
    ingredients: list[Ingredient] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)
    nutrition_per_serving: NutritionInfo = Field(default_factory=NutritionInfo)
    tcm_benefits: str = ""
    suitable_for: list[str] = Field(default_factory=list)
    contraindications: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class MealSlot(BaseModel):
    meal_type: MealType
    time: str = ""  # e.g. "07:00-08:00"
    recipe: Optional[Recipe] = None
    recipe_id: str = ""
    notes: str = ""


class DailyMealPlan(BaseModel):
    date: str
    day_of_week: str = ""
    meals: list[MealSlot] = Field(default_factory=list)
    daily_nutrition: NutritionInfo = Field(default_factory=NutritionInfo)
    tcm_note: str = ""
    seasonal_note: str = ""


class WeeklyMealPlan(BaseModel):
    user_id: str
    week_start: str
    days: list[DailyMealPlan] = Field(default_factory=list)
    weekly_nutrition_summary: str = ""
    generated_at: str = Field(default_factory=lambda: datetime.now().isoformat())


# ── Agent Communication ──────────────────────────────────────────────────────

class AgentMessage(BaseModel):
    """Message passed between agents in the orchestration pipeline."""
    agent_name: str
    agent_role: str
    input_data: dict = Field(default_factory=dict)
    output_data: dict = Field(default_factory=dict)
    status: str = "pending"  # pending/in_progress/completed/error
    error_message: str = ""
    reasoning: str = ""
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


class SafetyCheck(BaseModel):
    """Result of a safety verification check."""
    check_type: str  # allergy/drug_interaction/disease_conflict/general
    passed: bool
    severity: str = "info"  # info/warning/critical
    message: str = ""
    conflicting_item: str = ""
    recommendation: str = ""


class UserQuery(BaseModel):
    """A user's dietary query."""
    user_id: str
    query_text: str = ""
    query_type: str = ""  # meal_plan/recipe_search/nutrition_analysis/health_advice
    context: dict = Field(default_factory=dict)
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


class AgentResponse(BaseModel):
    """Final response from the agent system to the user."""
    user_id: str
    query_id: str = ""
    response_type: str = ""
    summary: str = ""
    meal_plan: Optional[WeeklyMealPlan] = None
    recipes: list[Recipe] = Field(default_factory=list)
    nutrition_analysis: str = ""
    safety_warnings: list[SafetyCheck] = Field(default_factory=list)
    tcm_advice: str = ""
    seasonal_advice: str = ""
    agent_trace: list[AgentMessage] = Field(default_factory=list)
    generated_at: str = Field(default_factory=lambda: datetime.now().isoformat())


# ── Feedback ─────────────────────────────────────────────────────────────────

class UserFeedback(BaseModel):
    """User feedback on a meal plan or recommendation."""
    user_id: str
    query_id: str = ""
    rating: int = 0  # 1-5
    comments: str = ""
    adjustments_requested: dict = Field(default_factory=dict)
    adherence: str = ""  # 完全遵守/部分遵守/未遵守
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
