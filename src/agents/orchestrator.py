"""
双枢膳合 — 五智合璧，食养有方
Agent Orchestrator

Central orchestration engine that coordinates the multi-agent pipeline:
  IntakeAgent → NutritionAgent → RecipeAgent → SafetyAgent → FeedbackAgent

The orchestrator ensures the complete task closed-loop required by GOAI:
  User Input → Task Understanding → Workflow Orchestration →
  Knowledge Base/Tool Calling → Result Delivery → Exception Handling →
  Effectiveness Verification
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from . import (
    IntakeAgent, NutritionAgent, RecipeAgent, SafetyAgent, FeedbackAgent,
)
from ..knowledge import get_knowledge_base, KnowledgeBase
from ..models import (
    UserProfile, UserQuery, AgentResponse, AgentMessage,
    WeeklyMealPlan, SafetyCheck, UserFeedback,
)


class DietaryAgentOrchestrator:
    """
    Orchestrates the full dietary wellness agent pipeline.

    Flow:
    1. IntakeAgent: Understand user query and profile
    2. NutritionAgent: Analyze nutritional needs
    3. RecipeAgent: Generate personalized recipes/meal plans
    4. SafetyAgent: Verify safety (allergies, drugs, diseases)
    5. FeedbackAgent: Collect feedback for iterative improvement
    """

    def __init__(self, kb: Optional[KnowledgeBase] = None):
        self.kb = kb or get_knowledge_base()
        self.intake = IntakeAgent(self.kb)
        self.nutrition = NutritionAgent(self.kb)
        self.recipe = RecipeAgent(self.kb)
        self.safety = SafetyAgent(self.kb)
        self.feedback = FeedbackAgent(self.kb)

    def process_query(
        self,
        profile: UserProfile,
        query_text: str,
        query_context: Optional[dict] = None,
    ) -> AgentResponse:
        """
        Process a complete user query through all agents.

        Args:
            profile: The user's health and preference profile
            query_text: Natural language query from the user
            query_context: Additional context (meal type, etc.)

        Returns:
            AgentResponse with meal plan, recipes, nutrition analysis, and safety checks
        """
        trace: list[AgentMessage] = []
        query_id = str(uuid.uuid4())[:8]

        # Build the query
        query = UserQuery(
            user_id=profile.user_id,
            query_text=query_text,
            context=query_context or {},
        )

        # ── Step 1: Intake Agent ──────────────────────────────────────────
        intake_msg = self.intake.run({"query": query, "profile": profile})
        trace.append(intake_msg)
        query.query_type = intake_msg.output_data.get("query_type", "general")

        # ── Step 2: Nutrition Analysis Agent ──────────────────────────────
        nutrition_msg = self.nutrition.run({"profile": profile})
        trace.append(nutrition_msg)

        # ── Step 3: Recipe Agent ──────────────────────────────────────────
        recipe_msg = self.recipe.run({
            "profile": profile,
            "query": query,
            "nutrition_data": nutrition_msg.output_data,
        })
        trace.append(recipe_msg)

        # ── Step 4: Safety Verification Agent ─────────────────────────────
        safety_msg = self.safety.run({
            "profile": profile,
            "recipes": recipe_msg.output_data.get("recipes", []),
            "meal_plan": recipe_msg.output_data.get("meal_plan", {}),
        })
        trace.append(safety_msg)

        # ── Step 5: Feedback Agent (initial, no feedback yet) ────────────
        feedback_msg = self.feedback.run({"profile": profile})
        trace.append(feedback_msg)

        # ── Build Response ────────────────────────────────────────────────
        meal_plan_data = recipe_msg.output_data.get("meal_plan")
        recipes_data = recipe_msg.output_data.get("recipes", [])

        # Parse meal plan
        meal_plan = None
        if meal_plan_data:
            meal_plan = WeeklyMealPlan(**meal_plan_data)

        # Parse recipes
        from ..models import Recipe
        recipes = []
        for r_data in recipes_data:
            try:
                recipes.append(Recipe(**r_data))
            except Exception:
                pass

        # Collect safety warnings
        all_warnings = safety_msg.output_data.get("all_checks", [])
        safety_warnings = [
            SafetyCheck(**w) for w in all_warnings
            if not w.get("passed", True)
        ]

        # Nutrition analysis text
        nutrition_needs = nutrition_msg.output_data.get("daily_needs", {})
        nutrition_text = self._format_nutrition_text(nutrition_needs)

        # TCM and seasonal advice
        tcm_advice = recipe_msg.reasoning
        seasonal_advice = nutrition_msg.output_data.get("seasonal_principle", "")

        # Build summary
        summary = self._build_summary(query, recipe_msg, safety_msg)

        return AgentResponse(
            user_id=profile.user_id,
            query_id=query_id,
            response_type=query.query_type,
            summary=summary,
            meal_plan=meal_plan,
            recipes=recipes,
            nutrition_analysis=nutrition_text,
            safety_warnings=safety_warnings,
            tcm_advice=tcm_advice,
            seasonal_advice=seasonal_advice,
            agent_trace=trace,
        )

    def process_feedback(
        self,
        profile: UserProfile,
        query_id: str,
        rating: int,
        comments: str = "",
        adjustments: Optional[dict] = None,
        previous_plan: Optional[WeeklyMealPlan] = None,
    ) -> AgentResponse:
        """
        Process user feedback to improve future recommendations.

        Args:
            profile: User profile
            query_id: The query this feedback refers to
            rating: 1-5 rating
            comments: User comments
            adjustments: Specific adjustments requested
            previous_plan: The meal plan being rated

        Returns:
            AgentResponse with adjustment suggestions
        """
        fb = UserFeedback(
            user_id=profile.user_id,
            query_id=query_id,
            rating=rating,
            comments=comments,
            adjustments_requested=adjustments or {},
            adherence="部分遵守",  # default
        )

        feedback_msg = self.feedback.run({
            "profile": profile,
            "feedback": fb,
            "previous_plan": previous_plan,
        })

        # If rating is low, regenerate with adjustments
        adjustments_list = feedback_msg.output_data.get("adjustments", [])
        if rating <= 2:
            return self.process_query(
                profile,
                query_text=f"根据以下反馈重新推荐：{comments}",
                query_context=adjustments or {},
            )

        return AgentResponse(
            user_id=profile.user_id,
            query_id=query_id,
            response_type="feedback",
            summary=f"感谢您的反馈（评分：{rating}/5）！系统已记录您的偏好并将在后续推荐中优化。",
            agent_trace=[feedback_msg],
        )

    def _format_nutrition_text(self, needs: dict) -> str:
        """Format nutrition needs into readable text."""
        if not needs:
            return "暂无营养需求数据"
        lines = [
            f"每日推荐热量：{needs.get('calories', 0):.0f} kcal",
            f"蛋白质：{needs.get('protein', 0):.0f}g",
            f"脂肪：{needs.get('fat', 0):.0f}g",
            f"碳水化合物：{needs.get('carbs', 0):.0f}g",
            f"膳食纤维：{needs.get('fiber', 0):.0f}g",
            f"钙：{needs.get('calcium', 0):.0f}mg",
            f"钠：{needs.get('sodium', 0):.0f}mg",
        ]
        return "；".join(lines)

    def _build_summary(self, query: UserQuery, recipe_msg: AgentMessage, safety_msg: AgentMessage) -> str:
        """Build a concise response summary."""
        parts = []
        query_type = getattr(query, "query_type", "general")

        if query_type == "meal_plan":
            parts.append("已为您生成一周个性化膳食计划")
        elif query_type == "recipe_search":
            recipe_count = len(recipe_msg.output_data.get("recipes", []))
            parts.append(f"为您找到{recipe_count}道适合的食谱")
        else:
            parts.append("已根据您的健康状况生成膳食建议")

        overall_safe = safety_msg.output_data.get("overall_safe", True)
        if overall_safe:
            parts.append("✅ 安全校验通过")
        else:
            critical_count = len(safety_msg.output_data.get("critical_issues", []))
            parts.append(f"⚠️ 发现{critical_count}个需注意的安全问题")

        return "。".join(parts)


class SimpleDietaryAgent:
    """
    Simplified agent interface for single-turn interactions.
    Used when full orchestration overhead is not needed.
    """

    def __init__(self, kb: Optional[KnowledgeBase] = None):
        self.orchestrator = DietaryAgentOrchestrator(kb)

    def chat(self, profile: UserProfile, message: str) -> AgentResponse:
        """Simple chat interface: one message in, one response out."""
        return self.orchestrator.process_query(profile, message)

    def generate_meal_plan(self, profile: UserProfile, start_date: Optional[str] = None) -> AgentResponse:
        """Generate a weekly meal plan."""
        return self.orchestrator.process_query(
            profile,
            "帮我制定一周的膳食计划",
            query_context={"start_date": start_date} if start_date else {},
        )

    def search_recipes(self, profile: UserProfile, meal_type: str = "", keyword: str = "") -> AgentResponse:
        """Search for recipes matching user profile."""
        return self.orchestrator.process_query(
            profile,
            f"推荐{keyword}食谱" if keyword else "推荐适合我的食谱",
            query_context={"meal_type": meal_type},
        )

    def analyze_nutrition(self, profile: UserProfile, recipe_name: str = "") -> AgentResponse:
        """Analyze nutritional content for a user or recipe."""
        return self.orchestrator.process_query(
            profile,
            f"分析{recipe_name}的营养成分" if recipe_name else "分析我的营养需求",
        )
