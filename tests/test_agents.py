"""
桑榆膳养 - System Tests

Tests for the agent pipeline, knowledge base, tools, and API.
"""
import json
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from src.models import (
    UserProfile, HealthCondition, DrugInfo, FoodPreference,
    NutritionInfo, UserQuery, Recipe, MealType,
)
from src.knowledge import KnowledgeBase
from src.tools import NutritionCalculator, RecipeMatcher, MealPlanner, HealthSafetyChecker
from src.agents import IntakeAgent, NutritionAgent, RecipeAgent, SafetyAgent, FeedbackAgent
from src.agents.orchestrator import DietaryAgentOrchestrator


# ── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def kb():
    return KnowledgeBase()


@pytest.fixture
def demo_profile():
    return UserProfile(
        user_id="test_001",
        name="测试用户",
        age=70,
        gender="女",
        height_cm=160,
        weight_kg=60,
        health_conditions=[
            HealthCondition(disease_id="disease_001", name="高血压", severity="轻度"),
        ],
        medications=[
            DrugInfo(name="氨氯地平", dosage="5mg", frequency="每日1次"),
        ],
        food_preferences=FoodPreference(
            allergies=["海鲜"],
            dislikes=["苦瓜"],
            favorites=["山药", "豆腐"],
        ),
        activity_level="轻度",
        living_region="杭州",
    )


@pytest.fixture
def orchestrator(kb):
    return DietaryAgentOrchestrator(kb)


# ── Knowledge Base Tests ─────────────────────────────────────────────────────

class TestKnowledgeBase:
    def test_load_foods(self, kb):
        assert len(kb.all_foods) > 0
        food = kb.get_food("food_001")
        assert food is not None
        assert food.name == "小米"
        assert food.per_100g.calories > 0

    def test_load_recipes(self, kb):
        assert len(kb.all_recipes) > 0
        recipe = kb.get_recipe("recipe_001")
        assert recipe is not None
        assert "山药" in recipe.name
        assert len(recipe.steps) > 0

    def test_load_diseases(self, kb):
        assert len(kb.all_diseases) > 0
        disease = kb.get_disease_diet("高血压")
        assert disease is not None
        assert len(disease["dietary_principles"]) > 0

    def test_search_foods(self, kb):
        results = kb.search_foods(keyword="山药")
        assert len(results) > 0
        assert any("山药" in r.name for r in results)

    def test_search_recipes(self, kb):
        results = kb.search_recipes(meal_type="早餐")
        assert len(results) > 0
        assert all("早餐" in r.meal_type for r in results)

    def test_seasonal_foods(self, kb):
        foods = kb.get_seasonal_foods("冬")
        assert len(foods) > 0

    def test_disease_foods(self, kb):
        foods = kb.get_disease_recommended_foods("高血压")
        assert len(foods) > 0

    def test_current_season(self, kb):
        season = kb.get_current_season()
        assert season in ["春", "夏", "秋", "冬"]


# ── Tools Tests ──────────────────────────────────────────────────────────────

class TestNutritionCalculator:
    def test_food_nutrition(self, kb):
        calc = NutritionCalculator(kb)
        n = calc.calculate_food_nutrition("food_001", amount_g=200)
        assert n.calories > 0
        assert n.protein > 0

    def test_daily_needs(self, kb, demo_profile):
        calc = NutritionCalculator(kb)
        needs = calc.calculate_daily_needs(demo_profile)
        assert needs.calories > 0
        assert needs.protein > 0
        assert needs.calcium >= 1000  # elderly need more calcium

    def test_nutrition_gaps(self, kb):
        calc = NutritionCalculator(kb)
        actual = NutritionInfo(calories=1000, protein=30, calcium=400)
        target = NutritionInfo(calories=1800, protein=60, calcium=1000)
        gaps = calc.get_nutrition_gaps(actual, target)
        assert len(gaps) > 0


class TestRecipeMatcher:
    def test_match_for_user(self, kb, demo_profile):
        matcher = RecipeMatcher(kb)
        results = matcher.match_for_user(demo_profile, limit=5)
        assert len(results) > 0
        recipe, score = results[0]
        assert score > 0

    def test_meal_type_filter(self, kb, demo_profile):
        matcher = RecipeMatcher(kb)
        # Use MealType enum value to avoid encoding issues on Windows terminals
        meal_type_str = MealType.BREAKFAST.value  # "早餐"
        results = matcher.match_for_user(demo_profile, meal_type=meal_type_str, limit=5)
        assert len(results) > 0
        recipe, _ = results[0]
        assert meal_type_str in recipe.meal_type


class TestMealPlanner:
    def test_generate_weekly_plan(self, kb, demo_profile):
        planner = MealPlanner(kb)
        plan = planner.generate_weekly_plan(demo_profile)
        assert len(plan.days) == 7
        for day in plan.days:
            assert len(day.meals) == 4  # 4 meal slots per day

    def test_daily_nutrition_tracking(self, kb, demo_profile):
        planner = MealPlanner(kb)
        plan = planner.generate_weekly_plan(demo_profile)
        for day in plan.days:
            assert day.daily_nutrition is not None


class TestHealthSafetyChecker:
    def test_check_recipe_safety(self, kb, demo_profile):
        checker = HealthSafetyChecker(kb)
        recipe = kb.get_recipe("recipe_001")  # 山药枸杞小米粥
        checks = checker.check_recipe_safety(recipe, demo_profile)
        assert len(checks) >= 3  # allergy, disease, drug checks

    def test_meal_plan_safety(self, kb, demo_profile):
        checker = HealthSafetyChecker(kb)
        planner = MealPlanner(kb)
        plan = planner.generate_weekly_plan(demo_profile)
        checks = checker.check_meal_plan_safety(plan, demo_profile)
        assert len(checks) > 0


# ── Agent Tests ──────────────────────────────────────────────────────────────

class TestAgents:
    def test_intake_agent(self, kb, demo_profile):
        agent = IntakeAgent(kb)
        query = UserQuery(
            user_id="test_001",
            query_text="推荐适合高血压的早餐食谱",
        )
        msg = agent.run({"query": query, "profile": demo_profile})
        assert msg.status == "completed"
        assert msg.output_data["query_type"] == "recipe_search"

    def test_nutrition_agent(self, kb, demo_profile):
        agent = NutritionAgent(kb)
        msg = agent.run({"profile": demo_profile})
        assert msg.status == "completed"
        assert "daily_needs" in msg.output_data

    def test_recipe_agent(self, kb, demo_profile):
        agent = RecipeAgent(kb)
        query = UserQuery(
            user_id="test_001",
            query_text="帮我制定一周膳食计划",
            query_type="meal_plan",
        )
        msg = agent.run({"profile": demo_profile, "query": query})
        assert msg.status == "completed"
        assert "meal_plan" in msg.output_data

    def test_safety_agent(self, kb, demo_profile):
        agent = SafetyAgent(kb)
        recipe = kb.get_recipe("recipe_001")
        msg = agent.run({
            "profile": demo_profile,
            "recipes": [recipe.model_dump()],
        })
        assert msg.status == "completed"
        assert "overall_safe" in msg.output_data

    def test_feedback_agent(self, kb, demo_profile):
        agent = FeedbackAgent(kb)
        msg = agent.run({"profile": demo_profile})
        assert msg.status == "completed"


# ── Orchestrator Tests ───────────────────────────────────────────────────────

class TestOrchestrator:
    def test_process_query(self, orchestrator, demo_profile):
        response = orchestrator.process_query(
            demo_profile,
            "推荐适合高血压老人的早餐",
        )
        assert response.user_id == "test_001"
        assert len(response.agent_trace) == 5
        assert response.summary != ""

    def test_meal_plan_query(self, orchestrator, demo_profile):
        response = orchestrator.process_query(
            demo_profile,
            "帮我制定一周的膳食计划",
        )
        assert response.meal_plan is not None
        assert len(response.meal_plan.days) == 7

    def test_recipe_search_query(self, orchestrator, demo_profile):
        response = orchestrator.process_query(
            demo_profile,
            "有什么补钙的菜推荐吗？",
        )
        assert len(response.recipes) > 0

    def test_complete_closed_loop(self, orchestrator, demo_profile):
        """Verify the complete closed-loop: input → understanding → plan →
           safety → delivery → feedback"""
        # Step 1: User input & understanding
        response = orchestrator.process_query(demo_profile, "推荐适合高血压的晚餐")
        assert len(response.agent_trace) == 5
        intake_msg = response.agent_trace[0]
        assert intake_msg.agent_name == "IntakeAgent"

        # Step 2: Nutrition analysis
        nutrition_msg = response.agent_trace[1]
        assert nutrition_msg.agent_name == "NutritionAgent"
        assert "daily_needs" in nutrition_msg.output_data

        # Step 3: Recipe generation
        recipe_msg = response.agent_trace[2]
        assert recipe_msg.agent_name == "RecipeAgent"

        # Step 4: Safety verification
        safety_msg = response.agent_trace[3]
        assert safety_msg.agent_name == "SafetyAgent"
        assert "overall_safe" in safety_msg.output_data

        # Step 5: Feedback mechanism
        feedback_msg = response.agent_trace[4]
        assert feedback_msg.agent_name == "FeedbackAgent"

        # Verify result delivery
        assert response.summary != ""
        assert response.nutrition_analysis != ""

        # Step 6: Submit feedback (effectiveness verification)
        feedback_response = orchestrator.process_feedback(
            demo_profile,
            response.query_id,
            rating=4,
            comments="食谱很好，就是山药有点多",
        )
        assert feedback_response.user_id == "test_001"


# ── Run ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
