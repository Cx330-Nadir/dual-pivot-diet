"""
双枢膳合 (Shuangshu Shanhe) — 中西医双引擎驱动的银发膳食Agent系统
五智合璧，食养有方

FastAPI Backend Server

Provides REST API for the dietary wellness agent system.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .knowledge import get_knowledge_base
from .models import UserProfile, HealthCondition, DrugInfo, FoodPreference, MealType
from .agents.orchestrator import DietaryAgentOrchestrator


# ── Global state ─────────────────────────────────────────────────────────────

orchestrator: Optional[DietaryAgentOrchestrator] = None
user_profiles: dict[str, UserProfile] = {}


def _get_orchestrator() -> DietaryAgentOrchestrator:
    """Lazy-init the orchestrator singleton."""
    global orchestrator
    if orchestrator is None:
        kb = get_knowledge_base()
        orchestrator = DietaryAgentOrchestrator(kb)
    return orchestrator


def _ensure_demo_user():
    if "demo_001" not in user_profiles:
        _init_demo_user()


@asynccontextmanager
async def lifespan(app: FastAPI):
    global orchestrator
    kb = get_knowledge_base()
    orchestrator = DietaryAgentOrchestrator(kb)
    # Pre-load a demo user
    _init_demo_user()
    yield


def _init_demo_user():
    demo = UserProfile(
        user_id="demo_001",
        name="张奶奶",
        age=72,
        gender="女",
        height_cm=158,
        weight_kg=62,
        health_conditions=[
            HealthCondition(disease_id="disease_001", name="高血压", severity="轻度"),
            HealthCondition(disease_id="disease_004", name="骨质疏松", severity="中度"),
        ],
        medications=[
            DrugInfo(name="氨氯地平", dosage="5mg", frequency="每日1次"),
        ],
        food_preferences=FoodPreference(
            allergies=["海鲜"],
            dislikes=["苦瓜", "韭菜"],
            favorites=["山药", "红枣", "豆腐", "鱼肉"],
            dietary_restrictions=[],
            spice_tolerance="低",
        ),
        activity_level="轻度",
        living_region="杭州",
    )
    user_profiles["demo_001"] = demo


app = FastAPI(
    title="双枢膳合 API",
    description="中西医双引擎驱动的银发膳食Agent系统 - 五智合璧，食养有方 | GOAI 2026 Boundless Agents",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request/Response Models ──────────────────────────────────────────────────

class QueryRequest(BaseModel):
    user_id: str = "demo_001"
    query_text: str
    context: dict = Field(default_factory=dict)


class FeedbackRequest(BaseModel):
    user_id: str
    query_id: str = ""
    rating: int = Field(ge=1, le=5)
    comments: str = ""
    adjustments: dict = Field(default_factory=dict)


class ProfileCreateRequest(BaseModel):
    user_id: str
    name: str = ""
    age: int = 65
    gender: str = "女"
    height_cm: float = 160.0
    weight_kg: float = 60.0
    health_conditions: list[dict] = Field(default_factory=list)
    medications: list[dict] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    favorites: list[str] = Field(default_factory=list)
    dislikes: list[str] = Field(default_factory=list)
    activity_level: str = "轻度"
    living_region: str = ""


class HealthConditionResponse(BaseModel):
    name: str
    principles: list[str]
    recommended_foods: list[str]
    foods_to_avoid: list[str]


# ── Health Check ─────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return {
        "name": "双枢膳合 API",
        "version": "0.1.0",
        "slogan": "五智合璧，食养有方",
        "description": "中西医双引擎驱动的银发膳食Agent系统",
        "docs": "/docs",
    }


@app.get("/api/health")
async def health_check():
    kb = get_knowledge_base()
    return {
        "status": "healthy",
        "foods_count": len(kb.all_foods),
        "recipes_count": len(kb.all_recipes),
        "diseases_count": len(kb.all_diseases),
    }


# ── User Profile APIs ────────────────────────────────────────────────────────

@app.get("/api/profile/{user_id}")
async def get_profile(user_id: str):
    """Get a user's profile."""
    if user_id not in user_profiles:
        raise HTTPException(status_code=404, detail="用户不存在")
    return user_profiles[user_id].model_dump()


@app.post("/api/profile")
async def create_profile(req: ProfileCreateRequest):
    """Create a new user profile."""
    hcs = [HealthCondition(**hc) for hc in req.health_conditions]
    meds = [DrugInfo(**m) for m in req.medications]

    profile = UserProfile(
        user_id=req.user_id,
        name=req.name,
        age=req.age,
        gender=req.gender,
        height_cm=req.height_cm,
        weight_kg=req.weight_kg,
        health_conditions=hcs,
        medications=meds,
        food_preferences=FoodPreference(
            allergies=req.allergies,
            favorites=req.favorites,
            dislikes=req.dislikes,
        ),
        activity_level=req.activity_level,
        living_region=req.living_region,
    )
    user_profiles[req.user_id] = profile
    return {"status": "created", "user_id": req.user_id}


@app.put("/api/profile/{user_id}")
async def update_profile(user_id: str, req: ProfileCreateRequest):
    """Update an existing user profile."""
    if user_id not in user_profiles:
        raise HTTPException(status_code=404, detail="用户不存在")
    # Rebuild profile
    return await create_profile(req)


# ── Agent Query APIs ─────────────────────────────────────────────────────────

@app.post("/api/query")
async def process_query(req: QueryRequest):
    """
    Submit a dietary query to the agent system.
    Returns personalized meal plans, recipes, and safety checks.
    """
    if req.user_id not in user_profiles:
        raise HTTPException(status_code=404, detail="用户不存在，请先创建档案")

    profile = user_profiles[req.user_id]
    response = _get_orchestrator().process_query(
        profile=profile,
        query_text=req.query_text,
        query_context=req.context,
    )
    return response.model_dump()


@app.post("/api/feedback")
async def submit_feedback(req: FeedbackRequest):
    """Submit feedback on a previous recommendation."""
    if req.user_id not in user_profiles:
        raise HTTPException(status_code=404, detail="用户不存在")

    profile = user_profiles[req.user_id]
    response = _get_orchestrator().process_feedback(
        profile=profile,
        query_id=req.query_id,
        rating=req.rating,
        comments=req.comments,
        adjustments=req.adjustments,
    )
    return response.model_dump()


@app.get("/api/meal-plan/{user_id}")
async def get_meal_plan(user_id: str, start_date: Optional[str] = None):
    """Generate a weekly meal plan for a user."""
    if user_id not in user_profiles:
        raise HTTPException(status_code=404, detail="用户不存在")

    profile = user_profiles[user_id]
    response = _get_orchestrator().process_query(
        profile=profile,
        query_text="帮我制定一周的膳食计划",
        query_context={"start_date": start_date} if start_date else {},
    )
    return response.model_dump()


# ── Knowledge APIs ───────────────────────────────────────────────────────────

@app.get("/api/foods")
async def list_foods(category: str = "", season: str = "", keyword: str = ""):
    """Search the food knowledge base."""
    kb = get_knowledge_base()
    foods = kb.search_foods(keyword=keyword, category=category, season=season)
    return {
        "total": len(foods),
        "foods": [
            {
                "id": f.id,
                "name": f.name,
                "category": f.category,
                "tcm_nature": f.tcm_properties.nature,
                "tcm_flavor": f.tcm_properties.flavor,
                "seasonal": f.seasonal,
                "suitable_for": f.tcm_properties.suitable_for,
                "calories_per_100g": f.per_100g.calories,
                "protein_per_100g": f.per_100g.protein,
            }
            for f in foods[:20]
        ],
    }


@app.get("/api/recipes")
async def list_recipes(
    meal_type: str = "",
    keyword: str = "",
    tag: str = "",
    max_time: int = 0,
):
    """Search the recipe database."""
    kb = get_knowledge_base()
    tags = [tag] if tag else None
    recipes = kb.search_recipes(
        keyword=keyword,
        meal_type=meal_type,
        tags=tags,
        max_cooking_time=max_time,
    )
    return {
        "total": len(recipes),
        "recipes": [
            {
                "id": r.id,
                "name": r.name,
                "category": r.category,
                "meal_type": r.meal_type,
                "cooking_time": r.cooking_time,
                "difficulty": r.difficulty,
                "tcm_benefits": r.tcm_benefits,
                "suitable_for": r.suitable_for,
                "tags": r.tags,
                "calories": r.nutrition_per_serving.calories,
                "protein": r.nutrition_per_serving.protein,
            }
            for r in recipes[:20]
        ],
    }


@app.get("/api/diseases")
async def list_diseases():
    """List known chronic diseases with dietary guidance."""
    kb = get_knowledge_base()
    diseases = kb.all_diseases
    return {
        "total": len(diseases),
        "diseases": [
            {
                "name": d["name"],
                "name_en": d.get("name_en", ""),
                "principles": d.get("dietary_principles", []),
                "key_nutrients": d.get("key_nutrients", []),
            }
            for d in diseases
        ],
    }


@app.get("/api/disease/{disease_name}")
async def get_disease_info(disease_name: str):
    """Get dietary guidance for a specific disease."""
    kb = get_knowledge_base()
    disease = kb.get_disease_diet(disease_name)
    if not disease:
        raise HTTPException(status_code=404, detail="未找到该疾病信息")
    return {
        "name": disease["name"],
        "description": disease.get("description", ""),
        "principles": disease.get("dietary_principles", []),
        "recommended_foods": [
            {"name": f.name, "id": f.id}
            for f in kb.get_disease_recommended_foods(disease_name)
        ],
        "foods_to_avoid": disease.get("foods_to_avoid", []),
        "key_nutrients": disease.get("key_nutrients", []),
        "drug_interactions": disease.get("drug_interactions", []),
    }


@app.get("/api/seasonal")
async def get_seasonal_info():
    """Get current seasonal dietary guidance."""
    kb = get_knowledge_base()
    season = kb.get_current_season()
    guide = kb.get_seasonal_guide(season)
    foods = kb.get_seasonal_foods(season)
    return {
        "current_season": season,
        "principle": guide.get("principle", ""),
        "tcm_advice": guide.get("tcm_advice", ""),
        "recommended_foods": [f.name for f in foods],
    }


# ── Demo / Quick Start ───────────────────────────────────────────────────────

@app.get("/api/demo")
async def demo():
    """Run a demo query with the pre-loaded demo user."""
    _ensure_demo_user()
    orch = _get_orchestrator()
    profile = user_profiles["demo_001"]
    response = orch.process_query(
        profile=profile,
        query_text="我最近血压有点高，帮我推荐适合的食谱",
    )
    return response.model_dump()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)
