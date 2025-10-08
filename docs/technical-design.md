# 技术设计（Technical Design）

本文档定义 camle-edge 的总体架构、模块边界、扩展点与对外接口（SDK/CLI/DSL），以“可插拔、可观测、易扩展”为设计原则，对 CAMEL（camel-ai）生态进行友好适配，并支持多模型与多智能体编排。

## 目标与非目标
- 目标
  - 用最少代码搭建稳定可重复的智能体工作流
  - 支持多智能体推理/对辩/评审等编排模式与模板
  - 兼容 CAMEL 智能体与工具生态，同时抽象为通用接口
  - 提供 Python SDK + CLI + YAML DSL 三种开发体验
  - 提供执行可观测性：结构化日志、事件、运行产物
- 非目标（首期不做）
  - 重造 UI 工作台（首期以 CLI/文件为主）
  - 沉重分布式调度（首期以内置并行与本机/容器优先）

## 核心术语
- Agent：智能体，封装模型、技能（Tools）、提示词与记忆
- Tool：工具函数/外部能力（检索、计算、数据库等）
- Memory：对话/上下文记忆与持久化
- Workflow：由节点（Node）和边（Edge）构成的有向图
- Node：计算单元（Agent 轮次、Tool 调用、Router、Judge 等）
- Edge：节点之间的数据与控制流，支持条件
- Run：一次工作流执行实例，包含日志与产物（artifacts）
- Event：执行过程中的关键事件（开始、完成、重试、错误）

## 架构总览
模块分层：
1) 接口层（SDK/CLI/DSL）
2) 编排层（Workflow Engine、Router、Scheduler）
3) 智能体层（Agent/Tool/Memory/Judge 抽象与适配器）
4) 基础设施层（LLM 后端、存储、缓存、事件总线、限流/重试）

### 组件清单
- `Engine`：工作流执行引擎，解析 DSL，编排节点与边
- `NodeRuntime`：节点执行器，支持超时、重试、幂等与并行
- `AgentAdapter`：对接 CAMEL 与其他框架（LangChain、OpenAI API 等）
- `ToolAdapter`：工具调用层，支持同步/异步与资源控制
- `Judge/Evaluator`：裁决/评测组件，支持多路投票与聚合
- `MemoryStore`：记忆与上下文持久化接口（本地/Redis/向量库）
- `EventBus`：事件推送与订阅，连接日志、指标、UI（预留）
- `RunStore`：执行记录、元数据与产物落库（文件/JSONLines/DB）
- `RateLimiter`：模型与工具调用的限流、退避与重试策略

## 与 CAMEL 的适配
- `CamelAgentAdapter`：封装 camel-ai 的 Agent/Role/Task 机制
- `CamelDialogue`：复用 CAMEL 的对话与角色设定风格
- `CamelToolAdapter`：与 CAMEL 工具生态的统一调用接口
- `CamelEvaluator`：引入 CAMEL 的评测方法（如自反思/自检）
说明：保持接口层稳定，CAMEL 仅作为一个后端适配器之一，便于替换。

## LLM 后端适配（MVP 实装）
- NullBackend：离线可重复、调试用 mock
- OpenAICompatBackend：标准 `/v1/chat/completions`
- GeminiBackend：`/v1beta/models/{model}:generateContent`（Google Generative Language）
- ZhipuBackend：`/api/paas/v4/chat/completions`（智谱 GLM）
- KimiBackend：`/v1/chat/completions`（Moonshot/Kimi）

## 工作流引擎与 DSL 要点
- 运行时支持：顺序、条件、并行（fan-out/fan-in）、循环（map/reduce）
- 控制策略：超时、重试（退避策略）、断路器、幂等 key
- 变量与模板：内置 Jinja 模板；输入/上下文变量作用域清晰
- 产物管理：中间与最终结果均可声明为 artifacts 便于复用
- 事件模型：节点开始/完成/失败/重试/跳过等事件统一上报

## 多智能体编排模式
- 自辩（Self-Debate）：同一模型不同提示策略互辩并归纳
- 对辩（Debate）：A/B 两方交替辩论，Judge 裁决
- 合议（Panel）：多 Agent 独立给出方案，投票/聚合
- 评测（Evaluation）：生成-评测闭环，支持自动回归

## SDK 草案（Python）
```python
from camle_edge import Workflow, Agent, Judge, Tool

writer = Agent(model="gpt-4o", system="你是严谨的技术写作者")
critic = Agent(model="claude-3-5", system="你是严格的代码评审")
judge = Judge(model="gpt-4o-mini", rubric="可读性/正确性/完整性")

flow = (
    Workflow("code_review")
    .step("draft", writer.call, inputs={"topic": "RAG pipeline 设计"})
    .step("critique", critic.review, inputs={"text": "{{ draft.output }}"})
    .step("verdict", judge.vote, inputs={
        "candidates": ["{{ draft.output }}", "{{ critique.suggestions }}"],
    })
)

run = flow.run(params={"topic": "向量检索召回优化"})
print(run.artifacts["verdict"])  # 最终裁决
```

## CLI 草案
```bash
# 运行工作流（YAML DSL）
camle run workflows/debate.yaml --params topic="向量检索对比"

# 列出与查看历史运行
camle runs list
camle runs show <run_id>

# 干跑与可视化
camle plan workflows/debate.yaml --dry-run
camle viz workflows/debate.yaml -o graph.png
```

## YAML DSL 片段（更多见 workflow-spec.md）
```yaml
name: debate_with_judge
inputs:
  topic: str
nodes:
  a: {type: agent, model: gpt-4o, system: 你是支持方}
  b: {type: agent, model: claude-3-5, system: 你是反对方}
  judge: {type: judge, model: gpt-4o-mini, rubric: 逻辑/事实/清晰}
edges:
  - from: a
    to: b
    when: iterations < 3
  - from: b
    to: a
    when: iterations < 3
  - from: [a, b]
    to: judge
outputs:
  verdict: "{{ judge.decision }}"
```

## 观测与存储
- 日志：结构化 JSON（节点级别）、可选文本摘要
- 事件：通过 `EventBus` 发往控制台/文件/HTTP 钩子
- 产物：以 `runs/<run_id>/artifacts/` 目录落地（JSON/Markdown）
- 指标：调用数、时延、成功率、重试率（预留 Prometheus 接口）

## 弹性与可靠性
- 超时控制：节点级 `timeout_s`
- 重试策略：指数退避+抖动，按错误类型分类
- 限流与配额：按模型/工具维度限速
- 幂等：基于 `idempotency_key` 与输入哈希

## 安全与合规（基础）
- 敏感信息管理：从环境变量/密钥管理器读取
- 内容安全：可插拔过滤器（关键词/向量/第三方）
- 审计追踪：Run 与节点执行日志不可变存档（WORM 目录）

## 扩展点接口概览
- `LLMBackend`: chat/stream/batch
- `AgentAdapter`: send/receive, tools, memory
- `ToolAdapter`: sync/async invoke
- `MemoryStore`: put/get/search
- `Judge`: vote/score/aggregate
- `RunStore`: create/update/attach_artifact

## 非功能性指标（首期目标）
- 单 Run 上限节点数：500（基于事件流与分页日志）
- 吞吐：单机并发 64 节点/秒（I/O 受模型 API 限制）
- 可移植性：无外部 DB 必需；文件与环境变量即可运行
