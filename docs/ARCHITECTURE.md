# 双枢膳合 — 系统架构设计文档

## 1. 概述

**双枢膳合**是一款面向老年人的AI膳食管理智能体系统。"双枢"指现代营养学与中医食疗两大知识引擎并驾齐驱，"膳合"意味着以膳食为媒介融合中西医智慧。本文档详细描述系统的技术架构、设计决策和可扩展性规划。

## 2. 架构全景

```
┌─────────────────────────────────────────────────────────────┐
│                        用户交互层                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  Streamlit   │  │  FastAPI      │  │  Voice I/F   │      │
│  │  Web UI      │  │  REST API     │  │  (planned)   │      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘      │
└─────────┼──────────────────┼──────────────────┼─────────────┘
          │                  │                  │
          └──────────────────┼──────────────────┘
                             │
┌────────────────────────────┼─────────────────────────────────┐
│                    编排引擎层                                  │
│              ┌─────────────┴─────────────┐                   │
│              │  DietaryAgentOrchestrator │                   │
│              │  · 流程编排 · 状态管理 ·    │                   │
│              │  · 异常处理 · 追踪日志 ·    │                   │
│              └─────────────┬─────────────┘                   │
└────────────────────────────┼─────────────────────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
        ▼                    ▼                    ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│  IntakeAgent  │   │ NutritionAgent│   │  RecipeAgent  │
│  摄入理解     │──▶│  营养分析     │──▶│  膳食生成     │
└───────────────┘   └───────────────┘   └───────────────┘
                                                  │
                          ┌───────────────────────┘
                          ▼
┌───────────────┐   ┌───────────────┐
│  SafetyAgent  │◀──│FeedbackAgent  │
│  安全校验     │──▶│  反馈优化     │
└───────────────┘   └───────────────┘
        │                    │
        └────────────────────┘
                 │
┌────────────────┼──────────────────────────────────────────┐
│                   工具生态层                               │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐    │
│  │ Nutrition │ │ Recipe   │ │ Meal     │ │ Health   │    │
│  │Calculator │ │ Matcher  │ │ Planner  │ │ Safety   │    │
│  └─────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘    │
└────────┼─────────────┼────────────┼────────────┼─────────┘
         │             │            │            │
┌────────┼─────────────┼────────────┼────────────┼─────────┐
│                   知识库层                                 │
│  ┌─────────────────────────────────────────────────────┐  │
│  │                 KnowledgeBase (Unified)              │  │
│  │  · 食物营养库    · 食谱库    · 疾病饮食指南          │  │
│  │  · TCM食疗库    · 四季养生库 · 药物相互作用库        │  │
│  └─────────────────────────────────────────────────────┘  │
│                                                            │
│  ┌──────────┐ ┌──────────┐ ┌──────────────────┐          │
│  │ foods.   │ │ recipes. │ │ chronic_disease_ │          │
│  │ json     │ │ json     │ │ diet.json        │          │
│  └──────────┘ └──────────┘ └──────────────────┘          │
└──────────────────────────────────────────────────────────┘
```

## 3. 关键设计决策

### 3.1 为什么是5-Agent架构？

| 设计决策 | 理由 |
|---------|------|
| **5个专职Agent而非1个全能Agent** | 职责分离：每个Agent可独立测试、独立优化、独立替换；安全Agent独立运行确保不被绕过 |
| **顺序管道而非并行执行** | 任务有严格依赖：必须先理解需求，再分析营养，才能生成食谱，最后安全检查 |
| **反馈Agent独立** | 反馈优化是跨会话的持续过程，需要独立的状态管理 |

### 3.2 为什么用JSON文件而非数据库？

- **开源友好**：JSON可直接阅读、编辑、版本控制
- **零依赖部署**：无需安装数据库
- **数据透明**：社区可直接贡献食材和食谱数据
- **规模适配**：当前数据规模（数十种食材、数十道食谱）完全适合文件存储

未来可平滑迁移到 PostgreSQL + pgvector 或 MongoDB 以支持更大规模。

### 3.3 为什么结合现代营养学与中医食疗？

- **差异化**：纯营养学方案与MyFitnessPal等无差异；加入TCM维度提供独特价值
- **文化适配**：中国老年人普遍认可中医食疗理念，降低接受门槛
- **互补性**：营养学提供"量化"准确，中医提供"体质"适配

### 3.4 为什么先用规则引擎而非LLM？

- **确定性**：安全校验不容出错（过敏→必须拦截，不能"概率性"拦截）
- **成本**：零推理成本，可离线运行
- **可审计**：所有决策可追溯、可解释
- **渐进增强**：架构支持后续接入LLM增强自然语言理解能力

## 4. 数据模型设计

### 4.1 UserProfile

```
UserProfile
├── 基本信息：age, gender, height, weight, activity_level
├── HealthCondition[]: disease_id, name, severity
├── DrugInfo[]: name, dosage, frequency, food_interactions
└── FoodPreference: allergies[], dislikes[], favorites[], dietary_restrictions[]
```

### 4.2 Food（食材）

```
Food
├── 营养数据 (per_100g): calories, protein, fat, carbs, fiber,
│   calcium, iron, zinc, vitamin_a/b/c/d, sodium
├── TCM属性: nature(寒凉平温热), flavor, meridians, effects,
│   suitable_for, contraindications
├── 季节适配: seasonal[]
└── 安全标记: glycemic_index, common_allergen
```

### 4.3 Recipe（食谱）

```
Recipe
├── 基本信息: name, category, meal_type[], cooking_time, difficulty
├── Ingredient[]: food_id, name, amount
├── 做法: steps[]
├── 营养: nutrition_per_serving
├── TCM功效: tcm_benefits, suitable_for[], contraindications[]
└── 标签: tags[]
```

## 5. Agent间通信协议

每个Agent通过 `AgentMessage` 传递上下文：

```python
class AgentMessage:
    agent_name: str          # 发送方Agent名称
    agent_role: str          # 发送方Agent角色
    input_data: dict         # 输入数据
    output_data: dict        # 输出数据（供下游Agent使用）
    status: str              # pending/in_progress/completed/error
    error_message: str       # 错误信息（如有）
    reasoning: str           # 决策理由（可解释性）
    timestamp: str           # 时间戳
```

下游Agent通过 `input_data` + `context` 获取上游结果。编排器负责组装context并调用各Agent。

## 6. 安全设计

### 多层安全机制

1. **过敏检测**（critical级别）：检测到已知过敏原→立即拦截
2. **药物相互作用**（warning级别）：检测到药物-食物冲突→警告用户
3. **疾病禁忌**（warning级别）：检测到禁忌症冲突→警告用户
4. **营养过量检测**（info级别）：单日某项营养超过推荐量150%→提示

### 安全不可绕过

SafetyAgent 在管道中位于结果交付之前，确保所有推荐都经过安全检查。即使未来增加更多Agent，安全校验仍保持为必经环节。

## 7. 扩展性

### 水平扩展
- 知识库层支持热加载新数据源
- Agent层支持新增专业化Agent（如购物清单Agent、运动建议Agent）

### 垂直扩展
- 规则引擎 → 混合LLM增强
- JSON文件 → 向量数据库（RAG）
- 单用户 → 多用户协同（家庭共享）

### 接口扩展
- REST API → WebSocket实时交互
- Text → Voice（语音输入输出）
- Web → Mobile App（React Native）

## 8. 部署方案

### 最小部署（当前）
```bash
pip install -r requirements.txt
uvicorn src.main:app
streamlit run src/ui/app.py
```

### 生产部署
```yaml
# docker-compose.yml
services:
  api:
    build: .
    command: uvicorn src.main:app --host 0.0.0.0 --port 8000
    ports: ["8000:8000"]
  ui:
    build: .
    command: streamlit run src/ui/app.py --server.port 8501
    ports: ["8501:8501"]
```

### 云端部署
- 阿里云函数计算（Serverless）
- 容器镜像部署
- API Gateway + 弹性伸缩
