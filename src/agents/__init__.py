"""
双枢膳合 — 五智合璧，食养有方
Agent System

Multi-agent orchestration for personalized elderly dietary wellness management.

"双枢" = 中西医双引擎 | "五智" = 5-Agent 协作管道

Agent Pipeline:
  User Query → IntakeAgent → NutritionAgent → RecipeAgent → SafetyAgent → FeedbackAgent
                                                              ↑_______________↓
                                                              (feedback loop)
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Optional

from ..knowledge import get_knowledge_base, KnowledgeBase
from ..tools import (
    NutritionCalculator,
    RecipeMatcher,
    MealPlanner,
    HealthSafetyChecker,
)
from ..models import (
    UserProfile, UserQuery, AgentResponse, AgentMessage,
    WeeklyMealPlan, DailyMealPlan, Recipe, MealSlot, MealType,
    NutritionInfo, SafetyCheck, HealthCondition, DrugInfo, FoodPreference,
    UserFeedback,
)


# ── Agent Base ───────────────────────────────────────────────────────────────

class BaseAgent:
    """Base class for all specialized agents."""

    def __init__(self, name: str, role: str):
        self.name = name
        self.role = role

    def run(self, context: dict) -> AgentMessage:
        """Execute the agent's task. Override in subclasses."""
        raise NotImplementedError

    def _create_message(self, input_data: dict, output_data: dict, status: str = "completed", reasoning: str = "") -> AgentMessage:
        return AgentMessage(
            agent_name=self.name,
            agent_role=self.role,
            input_data=input_data,
            output_data=output_data,
            status=status,
            reasoning=reasoning,
        )


# ── Agent 1: Intake Agent (摄入理解Agent) ─────────────────────────────────────

class IntakeAgent(BaseAgent):
    """
    Understands user input: dietary needs, health conditions, preferences.
    Parses natural language queries into structured user intents.
    """

    def __init__(self, kb: Optional[KnowledgeBase] = None):
        super().__init__("IntakeAgent", "摄入理解")
        self.kb = kb or get_knowledge_base()

    def run(self, context: dict) -> AgentMessage:
        query: UserQuery = context.get("query")
        profile: UserProfile = context.get("profile")

        # Parse query intent
        query_type = self._classify_query(query.query_text)
        query.query_type = query_type

        # Extract key entities from query
        entities = self._extract_entities(query.query_text)

        # Determine what the user needs
        needs_summary = self._summarize_needs(profile, query, entities)

        return self._create_message(
            input_data={"query_text": query.query_text, "profile_user_id": profile.user_id},
            output_data={
                "query_type": query_type,
                "entities": entities,
                "needs_summary": needs_summary,
                "profile_snapshot": self._profile_snapshot(profile),
            },
            reasoning=f"用户查询分类为「{query_type}」，识别实体：{json.dumps(entities, ensure_ascii=False)}",
        )

    def _classify_query(self, text: str) -> str:
        """Classify user query intent."""
        text_lower = text.lower()
        if any(kw in text_lower for kw in ["食谱", "吃什么", "推荐", "建议", "菜"]):
            return "recipe_search"
        if any(kw in text_lower for kw in ["计划", "一周", "每日", "安排", "meal plan"]):
            return "meal_plan"
        if any(kw in text_lower for kw in ["营养", "热量", "蛋白质", "营养分析"]):
            return "nutrition_analysis"
        if any(kw in text_lower for kw in ["病", "血压", "血糖", "糖尿病", "健康建议", "能吃什么", "不能吃什么"]):
            return "health_advice"
        return "general"

    def _extract_entities(self, text: str) -> dict:
        """Extract key entities from user query."""
        entities = {"foods": [], "diseases": [], "meal_times": [], "preferences": []}

        # Match known diseases
        for disease in self.kb.all_diseases:
            if disease["name"] in text:
                entities["diseases"].append(disease["name"])

        # Match known foods
        for food in self.kb.all_foods:
            if food.name in text:
                entities["foods"].append(food.name)

        # Match meal times
        for mt in ["早餐", "午餐", "晚餐", "加餐", "下午茶"]:
            if mt in text:
                entities["meal_times"].append(mt)

        return entities

    def _summarize_needs(self, profile: UserProfile, query: UserQuery, entities: dict) -> str:
        parts = []
        if profile.health_conditions:
            diseases = [hc.name for hc in profile.health_conditions]
            parts.append(f"健康状况：{'、'.join(diseases)}")
        if profile.food_preferences.allergies:
            parts.append(f"过敏：{'、'.join(profile.food_preferences.allergies)}")
        if entities.get("diseases"):
            parts.append(f"关注疾病：{'、'.join(entities['diseases'])}")
        return "；".join(parts) if parts else "无特殊健康需求"

    def _profile_snapshot(self, profile: UserProfile) -> dict:
        return {
            "age": profile.age,
            "gender": profile.gender,
            "bmi": round(profile.weight_kg / ((profile.height_cm / 100) ** 2), 1) if profile.height_cm > 0 else 0,
            "health_conditions": [hc.name for hc in profile.health_conditions],
            "medications": [m.name for m in profile.medications],
            "allergies": profile.food_preferences.allergies,
            "activity_level": profile.activity_level,
        }


# ── Agent 2: Nutrition Analysis Agent (营养分析Agent) ──────────────────────────

class NutritionAgent(BaseAgent):
    """
    Analyzes nutritional requirements based on user profile.
    Calculates daily needs, identifies nutrient gaps, and provides guidance.
    """

    def __init__(self, kb: Optional[KnowledgeBase] = None):
        super().__init__("NutritionAgent", "营养分析")
        self.kb = kb or get_knowledge_base()
        self.calculator = NutritionCalculator(kb)

    def run(self, context: dict) -> AgentMessage:
        profile: UserProfile = context.get("profile")

        # Calculate daily nutritional needs
        daily_needs = self.calculator.calculate_daily_needs(profile)

        # Get disease-specific nutrition guidance
        disease_guidance = self._get_disease_nutrition_guidance(profile)

        # Get seasonal nutrition guidance
        season = self.kb.get_current_season()
        seasonal_guide = self.kb.get_seasonal_guide(season)

        # Check for any existing meal plan to analyze gaps
        existing_plan: Optional[WeeklyMealPlan] = context.get("meal_plan")
        gaps = {}
        if existing_plan:
            avg_intake = self._average_intake(existing_plan)
            gaps = self.calculator.get_nutrition_gaps(avg_intake, daily_needs)

        return self._create_message(
            input_data={"profile_summary": f"年龄{profile.age}岁，{len(profile.health_conditions)}种健康状况"},
            output_data={
                "daily_needs": daily_needs.model_dump(),
                "disease_guidance": disease_guidance,
                "seasonal_principle": seasonal_guide.get("principle", ""),
                "seasonal_foods": [f.name for f in self.kb.get_seasonal_foods(season)],
                "nutrition_gaps": gaps,
            },
            reasoning=f"日需热量{daily_needs.calories:.0f}kcal，蛋白质{daily_needs.protein:.0f}g，"
                      f"应季原则：{seasonal_guide.get('principle', '')}",
        )

    def _get_disease_nutrition_guidance(self, profile: UserProfile) -> list[dict]:
        guidance = []
        for hc in profile.health_conditions:
            disease = self.kb.get_disease_diet(hc.name)
            if disease:
                guidance.append({
                    "disease": hc.name,
                    "principles": disease.get("dietary_principles", []),
                    "recommended": [self.kb.get_food(fid).name for fid in disease.get("recommended_foods", []) if self.kb.get_food(fid)],
                    "avoid": disease.get("foods_to_avoid", []),
                })
        return guidance

    def _average_intake(self, plan: WeeklyMealPlan) -> NutritionInfo:
        avg = NutritionInfo()
        n = max(len(plan.days), 1)
        for day in plan.days:
            for field in NutritionInfo.model_fields:
                setattr(avg, field, getattr(avg, field) + getattr(day.daily_nutrition, field, 0))
        for field in NutritionInfo.model_fields:
            setattr(avg, field, round(getattr(avg, field) / n, 1))
        return avg


# ── Agent 3: Recipe Agent (膳食生成Agent) ─────────────────────────────────────

class RecipeAgent(BaseAgent):
    """
    Generates personalized recipes and meal plans.
    Matches foods and recipes to user health profile, preferences, and season.
    """

    def __init__(self, kb: Optional[KnowledgeBase] = None):
        super().__init__("RecipeAgent", "膳食生成")
        self.kb = kb or get_knowledge_base()
        self.matcher = RecipeMatcher(kb)
        self.planner = MealPlanner(kb)

    def run(self, context: dict) -> AgentMessage:
        profile: UserProfile = context.get("profile")
        query: UserQuery = context.get("query")
        query_type = getattr(query, "query_type", "general") if query else "general"

        result = {}

        if query_type == "meal_plan":
            plan = self.planner.generate_weekly_plan(profile)
            result["meal_plan"] = plan.model_dump()
            result["recipe_count"] = sum(1 for d in plan.days for m in d.meals if m.recipe)
            reasoning = f"生成7天膳食计划，共{result['recipe_count']}道推荐食谱"
        elif query_type == "recipe_search":
            meal_type = ""
            if hasattr(query, 'context') and query.context:
                meal_type = query.context.get("meal_type", "")
            matched = self.matcher.match_for_user(profile, meal_type=meal_type, limit=5)
            result["recipes"] = [r.model_dump() for r, score in matched if score > 0]
            result["scores"] = [score for _, score in matched]
            reasoning = f"匹配到{len(result['recipes'])}道推荐食谱"
        else:
            # Default: provide both recipes and a daily plan
            matched = self.matcher.match_for_user(profile, limit=3)
            plan = self.planner.generate_weekly_plan(profile)
            result["recipes"] = [r.model_dump() for r, score in matched if score > 0]
            result["meal_plan"] = plan.model_dump()
            reasoning = f"生成综合膳食方案：{len(result.get('recipes', []))}道推荐食谱 + 7天膳食计划"

        return self._create_message(
            input_data={"query_type": query_type},
            output_data=result,
            reasoning=reasoning,
        )


# ── Agent 4: Safety Verification Agent (安全校验Agent) ────────────────────────

class SafetyAgent(BaseAgent):
    """
    Verifies dietary safety: checks allergies, drug interactions, disease contraindications.
    Acts as a safety gate before recommendations reach the user.
    """

    def __init__(self, kb: Optional[KnowledgeBase] = None):
        super().__init__("SafetyAgent", "安全校验")
        self.kb = kb or get_knowledge_base()
        self.checker = HealthSafetyChecker(kb)

    def run(self, context: dict) -> AgentMessage:
        profile: UserProfile = context.get("profile")
        recipe_data = context.get("recipes", [])
        meal_plan_data = context.get("meal_plan", {})

        all_checks: list[SafetyCheck] = []

        # Check individual recipes
        for r_data in recipe_data:
            recipe = Recipe(**r_data) if isinstance(r_data, dict) else r_data
            checks = self.checker.check_recipe_safety(recipe, profile)
            all_checks.extend(checks)

        # Check meal plan
        if meal_plan_data:
            plan = WeeklyMealPlan(**meal_plan_data) if isinstance(meal_plan_data, dict) else meal_plan_data
            plan_checks = self.checker.check_meal_plan_safety(plan, profile)
            all_checks.extend(plan_checks)

        critical_issues = [c for c in all_checks if not c.passed and c.severity == "critical"]
        warnings = [c for c in all_checks if not c.passed and c.severity == "warning"]
        passed = [c for c in all_checks if c.passed]

        overall_safe = len(critical_issues) == 0

        return self._create_message(
            input_data={"recipe_count": len(recipe_data), "has_meal_plan": bool(meal_plan_data)},
            output_data={
                "overall_safe": overall_safe,
                "critical_issues": [c.model_dump() for c in critical_issues],
                "warnings": [c.model_dump() for c in warnings],
                "passed_checks": len(passed),
                "all_checks": [c.model_dump() for c in all_checks],
            },
            reasoning=f"安全检查{'通过' if overall_safe else '未通过'}："
                      f"{len(critical_issues)}严重问题，{len(warnings)}条警告",
        )


# ── Agent 5: Feedback Agent (反馈优化Agent) ───────────────────────────────────

class FeedbackAgent(BaseAgent):
    """
    Collects user feedback and iteratively improves recommendations.
    Tracks adherence, preferences, and adjusts future plans.
    """

    def __init__(self, kb: Optional[KnowledgeBase] = None):
        super().__init__("FeedbackAgent", "反馈优化")
        self.kb = kb or get_knowledge_base()
        self._feedback_history: list[UserFeedback] = []

    def run(self, context: dict) -> AgentMessage:
        feedback: Optional[UserFeedback] = context.get("feedback")
        previous_plan: Optional[WeeklyMealPlan] = context.get("previous_plan")

        if feedback:
            self._feedback_history.append(feedback)
            adjustments = self._generate_adjustments(feedback, previous_plan)
            return self._create_message(
                input_data={"rating": feedback.rating, "comments": feedback.comments},
                output_data={
                    "adjustments": adjustments,
                    "learned_preferences": self._summarize_learned(),
                    "feedback_count": len(self._feedback_history),
                },
                reasoning=f"收到评分{feedback.rating}/5，生成{len(adjustments)}条调整建议",
            )

        # If no feedback yet, provide default optimization advice
        return self._create_message(
            input_data={"status": "no_feedback_yet"},
            output_data={
                "adjustments": [],
                "message": "等待用户反馈以优化推荐",
            },
            reasoning="首次使用，无历史反馈数据",
        )

    def _generate_adjustments(self, feedback: UserFeedback, plan: Optional[WeeklyMealPlan]) -> list[dict]:
        adjustments = []
        if feedback.rating <= 2:
            adjustments.append({"type": "recipe_replacement", "reason": "满意度低，建议更换食谱类型"})
            if feedback.comments:
                adjustments.append({"type": "preference_update", "reason": f"根据反馈：{feedback.comments}"})
        if feedback.adjustments_requested:
            for key, value in feedback.adjustments_requested.items():
                adjustments.append({"type": key, "value": value, "reason": "用户主动要求调整"})
        if feedback.adherence == "未遵守":
            adjustments.append({"type": "simplify", "reason": "用户未遵守计划，建议简化食谱"})
        return adjustments

    def _summarize_learned(self) -> dict:
        return {
            "total_feedback": len(self._feedback_history),
            "avg_rating": round(sum(f.rating for f in self._feedback_history) / max(len(self._feedback_history), 1), 1),
            "common_adjustments": list(set(
                adj for f in self._feedback_history
                for adj in (f.adjustments_requested.keys() if f.adjustments_requested else [])
            )),
        }
