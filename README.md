# 🍵 双枢膳合 — 中西医双引擎驱动的银发膳食Agent系统

> **"五智合璧，食养有方"** — 以开源AI守护长者健康

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10+-green.svg)](https://www.python.org/)
[![GOAI 2026](https://img.shields.io/badge/GOAI-2026_Boundless_Agents-orange.svg)](https://goaihz.com)

**双枢膳合** 是一个面向老年人群体的AI智能膳食管理Agent系统。"双枢"指现代营养学与中医食疗两大知识引擎并驾齐驱，"膳合"意味着以膳食为媒介，融合中西医智慧，为长者提供个性化、安全、可执行的饮食方案。

> 🏆 本项目为 **GOAI 2026 世界人工智能开源大赛 · Boundless Agents（无界应用）赛道** 参赛作品。
>
> 👥 **团队**：桑榆膳养 | **作品**：双枢膳合 | **赛道**：无界应用 · AI + 健康养老
>
> **Slogan**：五智合璧，食养有方

---

## 🎯 为什么设计这个产品？

### 真实痛点

中国60岁以上人口已达 **2.97亿**（占总人口21.1%），其中：

- **75%** 的老年人至少患有一种需要饮食管理的慢性病（高血压、糖尿病、高血脂等）
- **68%** 的老年人缺乏个性化的营养指导，饮食安排主要靠"经验"
- 子女/照护者平均每周花费 **15+小时** 为老人规划和准备膳食
- 市面上缺乏同时兼顾**营养科学、中医智慧、个性化健康**的膳食管理工具

### 团队愿景

"桑榆"出自成语"失之东隅，收之桑榆"，喻指晚年时光；"膳养"意为通过饮食调养身心。我们相信：

> **科技向善不应忽视银发一族。用开源AI让每位长者都能享受到专业、安全、温暖的膳食关怀。**

---

## 🧠 为什么产品是有效的？

### 多智能体协作架构

桑榆膳养采用 **5-Agent 协作系统**，每个Agent专注一个环节：

```
用户查询 → IntakeAgent → NutritionAgent → RecipeAgent → SafetyAgent → FeedbackAgent
              ↑                                                            ↓
              └──────────────── 反馈优化循环 ─────────────────────────────┘
```

| Agent | 职能 | 核心能力 |
|-------|------|---------|
| **IntakeAgent** 摄入理解 | 理解用户需求 | 自然语言意图分类、实体提取、需求结构化 |
| **NutritionAgent** 营养分析 | 评估营养需求 | 个性化日需计算、疾病饮食指导、营养缺口分析 |
| **RecipeAgent** 膳食生成 | 生成膳食方案 | 食谱匹配打分、周计划生成、偏好适配 |
| **SafetyAgent** 安全校验 | 安全把关 | 过敏检测、药物-食物相互作用、疾病禁忌检查 |
| **FeedbackAgent** 反馈优化 | 持续优化 | 偏好学习、满意度追踪、调整建议生成 |

### 双知识引擎

1. **现代营养学引擎**：基于中国食物成分表的精准营养计算（热量、蛋白、微量元素、GI值等）
2. **中医食疗引擎**：基于药食同源理论的食材性味归经、功效禁忌、四季养生原则

### 完整任务闭环

依据GOAI参赛手册要求，系统实现了完整闭环：

- ✅ **用户输入**：支持自然语言查询（文字/语音），适配老年用户习惯
- ✅ **任务理解**：IntakeAgent 自动识别意图、提取关键实体
- ✅ **流程编排**：Orchestrator 协调5个Agent有序执行
- ✅ **知识库/工具调用**：Food数据库、Recipe匹配器、营养计算器、安全校验器
- ✅ **结果交付**：个性化周膳食计划 + 食谱详情 + 营养分析报告
- ✅ **异常处理**：过敏告警、药物冲突检测、疾病禁忌拦截
- ✅ **效果验证**：FeedbackAgent 收集用户评分与反馈，持续优化推荐

---

## 🚀 快速开始

### 安装

```bash
# 克隆仓库
git clone https://github.com/sangyu-shanyang/sangyu-shanyang.git
cd sangyu-shanyang

# 安装依赖
pip install -r requirements.txt
```

### 运行API服务

```bash
# 启动FastAPI后端
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

访问 http://localhost:8000/docs 查看API文档和交互式测试页面。

### 运行UI

```bash
# 启动Streamlit前端
streamlit run src/ui/app.py
```

### 运行测试

```bash
# 运行全部测试
pytest tests/ -v

# 带覆盖率
pytest tests/ -v --cov=src --cov-report=html
```

---

## 📁 项目结构

```
sangyu-shanyang/
├── README.md                    # 项目说明（本文件）
├── LICENSE                      # Apache 2.0 开源许可证
├── requirements.txt             # Python依赖
├── docs/
│   ├── ARCHITECTURE.md          # 系统架构设计文档
│   ├── COMPETITION.md           # GOAI参赛说明文档
│   └── USER_GUIDE.md            # 用户使用指南
├── data/                        # 知识数据库
│   ├── foods.json               # 食材数据库（含营养+TCM属性）
│   ├── recipes.json             # 食谱数据库
│   └── chronic_disease_diet.json # 慢性病饮食指南+四季养生
├── src/
│   ├── __init__.py
│   ├── main.py                  # FastAPI 后端入口
│   ├── models/                  # Pydantic数据模型
│   │   └── __init__.py
│   ├── knowledge/               # 知识库访问层
│   │   └── __init__.py
│   ├── tools/                   # 工具生态
│   │   └── __init__.py          # 营养计算、食谱匹配、膳食规划、安全检查
│   ├── agents/                  # 智能体系统
│   │   ├── __init__.py          # 5个专业Agent
│   │   └── orchestrator.py      # 编排引擎
│   └── ui/                      # 用户界面
│       └── app.py               # Streamlit Web UI
└── tests/
    └── test_agents.py           # 系统测试
```

---

## 🌟 核心特性

### 1. 个性化健康档案
- 慢性病管理（高血压、糖尿病、高血脂、骨质疏松、冠心病、胃炎等）
- 药物记录与食物相互作用检测
- 过敏原管理
- 口味偏好学习

### 2. 智能膳食计划
- 7天个性化周膳食计划
- 每日4餐（早/午/晚/加餐）科学搭配
- 营养摄入自动计算与缺口分析
- 一键生成采购清单

### 3. 药食同源智慧
- 20+种药食同源食材的性味归经数据库
- 四季养生原则（春养肝、夏养心、秋润肺、冬补肾）
- 中医食疗方推荐

### 4. 安全把关
- 食物过敏原自动检测
- 药物-食物相互作用提醒
- 疾病饮食禁忌检查

### 5. 持续优化
- 用户满意度评分
- 偏好自动学习
- 食谱迭代优化

---

## 🔓 开源承诺

本项目完全开源（Apache 2.0），我们承诺：

- ✅ 核心算法全部开源
- ✅ 知识库数据全部开放
- ✅ 模型可替换（支持接入开源LLM）
- ✅ 文档完整，可独立部署
- ✅ 社区友好，欢迎贡献

### 扩展方向

- [ ] 接入开源LLM（如Qwen、DeepSeek）增强自然语言理解
- [ ] 添加语音交互接口（适配老年用户）
- [ ] 社区食谱贡献与审核机制
- [ ] 智能硬件集成（智能冰箱、健康手环）
- [ ] 多语言支持（英语、日语等）
- [ ] 照护者协作功能（家庭共享膳食计划）

---

## 👥 团队

**桑榆膳养** — 我们是一支关注老龄化社会问题的技术团队。作品**双枢膳合**以"五智合璧，食养有方"为核心理念：五个专职Agent各司其职、协作互补，中西医双引擎融会贯通，让专业级膳食指导走进千家万户。

---

## 📄 许可证

本项目采用 [Apache License 2.0](LICENSE) 开源许可证。

---

## 🔗 相关链接

- GOAI大赛官网：https://goaihz.com
- 项目仓库：https://github.com/sangyu-shanyang/sangyu-shanyang

---

> *"五智合璧，食养有方" —— 双枢膳合*
