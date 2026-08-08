"""
双枢膳合 (Shuangshu Shanhe) — 中西医双引擎驱动的银发膳食Agent系统
五智合璧，食养有方

Streamlit Web UI

Run with:
    streamlit run src/ui/app.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import streamlit as st

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.knowledge import get_knowledge_base
from src.models import (
    UserProfile, HealthCondition, DrugInfo, FoodPreference,
    MealType, MealSlot,
)
from src.agents.orchestrator import DietaryAgentOrchestrator

# ── Page Config ─────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="双枢膳合 - AI银发膳食管家",
    page_icon="\U0001F375",  # tea emoji
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ──────────────────────────────────────────────────────────────

st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 12px;
        color: white;
        margin-bottom: 1rem;
    }
    .main-header h1 { font-size: 2.2rem; margin: 0; }
    .main-header p { font-size: 0.95rem; opacity: 0.9; margin: 0.5rem 0 0 0; }
    .safety-pass { background: #d4edda; border-left: 4px solid #28a745; padding: 0.8rem; margin: 0.5rem 0; border-radius: 4px; }
    .safety-warn { background: #fff3cd; border-left: 4px solid #ffc107; padding: 0.8rem; margin: 0.5rem 0; border-radius: 4px; }
    .safety-critical { background: #f8d7da; border-left: 4px solid #dc3545; padding: 0.8rem; margin: 0.5rem 0; border-radius: 4px; }
    .recipe-card { border: 1px solid #e0e0e0; border-radius: 8px; padding: 1rem; margin: 0.5rem 0; }
    .recipe-card:hover { box-shadow: 0 4px 12px rgba(0,0,0,0.1); }
    .nutrition-badge { display: inline-block; background: #f0f0f0; padding: 0.2rem 0.6rem; border-radius: 12px; font-size: 0.8rem; margin: 0.2rem; }
    .footer { text-align: center; color: #999; font-size: 0.8rem; margin-top: 3rem; padding: 1rem; border-top: 1px solid #eee; }
</style>
""", unsafe_allow_html=True)


# ── Initialize System ───────────────────────────────────────────────────────

@st.cache_resource
def init_system():
    """Initialize knowledge base and orchestrator (cached)."""
    kb = get_knowledge_base()
    orch = DietaryAgentOrchestrator(kb)
    return kb, orch


kb, orchestrator = init_system()


def make_demo_profile():
    """Create a demo user profile."""
    return UserProfile(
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
            spice_tolerance="低",
        ),
        activity_level="轻度",
        living_region="杭州",
    )


# ── Sidebar ─────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("# \U0001F375 双枢膳合")
    st.caption("中西医双引擎 · 银发膳食Agent")
    st.caption("*五智合璧，食养有方*")

    st.divider()

    # User profile
    st.markdown("### \U0001F464 用户档案")

    if "profile" not in st.session_state:
        st.session_state.profile = make_demo_profile()

    profile: UserProfile = st.session_state.profile

    col1, col2 = st.columns(2)
    with col1:
        st.metric("年龄", f"{profile.age}岁")
        st.metric("身高", f"{profile.height_cm}cm")
    with col2:
        st.metric("体重", f"{profile.weight_kg}kg")
        bmi = round(profile.weight_kg / ((profile.height_cm / 100) ** 2), 1) if profile.height_cm > 0 else 0
        st.metric("BMI", str(bmi))

    if profile.health_conditions:
        st.markdown("**健康状况：**")
        for hc in profile.health_conditions:
            st.markdown(f"- {hc.name}（{hc.severity}）")

    if profile.medications:
        st.markdown("**用药情况：**")
        for med in profile.medications:
            st.markdown(f"- {med.name} {med.dosage}")

    if profile.food_preferences.allergies:
        st.markdown(f"**过敏：** {'、'.join(profile.food_preferences.allergies)}")

    st.divider()

    # Quick actions
    st.markdown("### ⚡ 快捷操作")
    st.selectbox("选择餐次", ["早餐", "午餐", "晚餐", "加餐"], key="meal_select")

    if st.button("\U0001F504 生成周膳食计划", use_container_width=True):
        with st.spinner("正在为您制定个性化膳食计划..."):
            st.session_state.current_response = orchestrator.process_query(
                profile, "帮我制定一周的膳食计划",
            )
        st.rerun()

    st.divider()

    # Season info
    season = kb.get_current_season()
    guide = kb.get_seasonal_guide(season)
    st.markdown(f"### \U0001F33F 当前季节：{season}")
    st.caption(guide.get('principle', ''))
    st.caption(guide.get('tcm_advice', ''))


# ── Main Header ─────────────────────────────────────────────────────────────

st.markdown("""
<div class="main-header">
    <h1>\U0001F375 双枢膳合</h1>
    <p>中西医双引擎驱动的银发膳食Agent系统</p>
    <p style="font-size:0.85rem;font-style:italic">"五智合璧，食养有方" — 五个专职Agent各司其职，让专业级膳食指导走进千家万户</p>
</div>
""", unsafe_allow_html=True)

# ── Chat Input ──────────────────────────────────────────────────────────────

st.markdown("### \U0001F4AC 告诉我您的需求")
query = st.chat_input("例如：推荐适合高血压老人的早餐、帮我做一周的食谱、有什么补钙的菜...")

if query:
    with st.chat_message("user"):
        st.write(query)

    with st.chat_message("assistant"):
        with st.spinner("桑榆膳养正在为您准备..."):
            response = orchestrator.process_query(profile, query)
            st.session_state.current_response = response
            st.write(response.summary)

            if response.safety_warnings:
                for w in response.safety_warnings:
                    cls = "safety-critical" if w.severity == "critical" else "safety-warn"
                    st.markdown(
                        f'<div class="{cls}">⚠️ <b>{w.check_type}</b>: {w.message}'
                        f'<br><small>建议：{w.recommendation}</small></div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.markdown(
                    '<div class="safety-pass">✅ 安全校验通过，推荐方案适合您的健康状况</div>',
                    unsafe_allow_html=True,
                )
    st.rerun()

# ── Results Display ─────────────────────────────────────────────────────────

if "current_response" in st.session_state:
    response = st.session_state.current_response

    tab1, tab2, tab3, tab4 = st.tabs([
        "\U0001F4C5 膳食计划",
        "\U0001F37D️ 推荐食谱",
        "\U0001F4CA 营养分析",
        "\U0001F512 安全检查",
    ])

    with tab1:
        st.markdown("### \U0001F4C5 个性化膳食计划")
        if response.seasonal_advice:
            st.caption(response.seasonal_advice)

        if response.meal_plan:
            plan = response.meal_plan
            cols = st.columns(7)

            for i, day in enumerate(plan.days[:7]):
                with cols[i]:
                    st.markdown(f"**{day.day_of_week}**")
                    for meal in day.meals:
                        if meal.recipe:
                            st.caption(meal.meal_type.value)
                            st.markdown(f"\U0001F372 {meal.recipe.name}")
                            cal = meal.recipe.nutrition_per_serving.calories
                            st.caption(f"{cal:.0f}kcal")
                    st.divider()
        else:
            st.info("发送消息以生成膳食计划")

    with tab2:
        st.markdown("### \U0001F37D️ 推荐食谱")
        if response.recipes:
            cols = st.columns(min(len(response.recipes), 2))
            for i, recipe in enumerate(response.recipes):
                with cols[i % 2]:
                    tags_html = ' '.join(
                        f'<span class="nutrition-badge">{tag}</span>'
                        for tag in recipe.tags[:4]
                    )
                    st.markdown(f"""
                    <div class="recipe-card">
                        <h4>{recipe.name}</h4>
                        <p>{tags_html}</p>
                        <p>⏱️ {recipe.cooking_time}分钟 | \U0001F4CA {recipe.difficulty} | \U0001F465 {recipe.servings}人份</p>
                        <p>\U0001F525 {recipe.nutrition_per_serving.calories:.0f}kcal | \U0001F4AA {recipe.nutrition_per_serving.protein:.1f}g 蛋白质</p>
                        <p><b>食材：</b>{'、'.join(ing.name for ing in recipe.ingredients[:5])}</p>
                        <p><b>中医功效：</b>{recipe.tcm_benefits}</p>
                        <p><b>适合人群：</b>{'、'.join(recipe.suitable_for)}</p>
                    </div>
                    """, unsafe_allow_html=True)

                    with st.expander(f"查看{recipe.name}做法"):
                        for j, step in enumerate(recipe.steps, 1):
                            st.markdown(f"{j}. {step}")
        else:
            st.info("发送消息以获取食谱推荐")

    with tab3:
        st.markdown("### \U0001F4CA 营养分析")
        st.markdown(response.nutrition_analysis)

        if response.meal_plan:
            plan = response.meal_plan
            daily_calories = []
            daily_protein = []
            for day in plan.days:
                cal = sum(m.recipe.nutrition_per_serving.calories if m.recipe else 0 for m in day.meals)
                prot = sum(m.recipe.nutrition_per_serving.protein if m.recipe else 0 for m in day.meals)
                daily_calories.append(cal)
                daily_protein.append(prot)

            st.markdown("#### 一周热量摄入趋势")
            import pandas as pd
            df = pd.DataFrame({
                "日期": ["周一", "周二", "周三", "周四", "周五", "周六", "周日"],
                "热量(kcal)": daily_calories,
                "蛋白质(g)": daily_protein,
            })
            st.bar_chart(df, x="日期", y=["热量(kcal)", "蛋白质(g)"])

    with tab4:
        st.markdown("### \U0001F512 安全检查报告")
        if response.safety_warnings:
            for w in response.safety_warnings:
                cls = "safety-critical" if w.severity == "critical" else "safety-warn"
                icon = "\U0001F534" if w.severity == "critical" else "⚠️"
                st.markdown(f"""
                <div class="{cls}">
                    <b>{icon} {w.check_type}</b>
                    <p>{w.message}</p>
                    <p><small>建议：{w.recommendation}</small></p>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.success("✅ 所有安全检查通过！当前膳食方案适合您的健康状况。")

        st.markdown("#### Agent执行追踪")
        for msg in response.agent_trace:
            status_icon = "✅" if msg.status == "completed" else "❌"
            with st.expander(f"{status_icon} {msg.agent_name} ({msg.agent_role})"):
                st.markdown(f"**推理：** {msg.reasoning}")
                st.json(msg.output_data)

    # Feedback
    st.divider()
    st.markdown("### \U0001F49D 这个方案对您有帮助吗？")
    cols = st.columns(5)
    for i, col in enumerate(cols, 1):
        with col:
            if st.button("⭐" * i, key=f"rating_{i}", use_container_width=True):
                orchestrator.process_feedback(
                    profile, response.query_id, rating=i, comments=f"评分{i}分"
                )
                st.success("感谢您的反馈！")

# ── Footer ──────────────────────────────────────────────────────────────────

st.markdown("""
<div class="footer">
    <p>\U0001F375 双枢膳合 — 中西医双引擎驱动的银发膳食Agent系统 | GOAI 2026 · Boundless Agents</p>
    <p>五智合璧，食养有方 — 以开源AI守护长者健康</p>
</div>
""", unsafe_allow_html=True)
