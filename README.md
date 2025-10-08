# camle-edge

一个面向 CAMEL 智能体生态的“轻量级工作流与多智能体编排”Python 项目规划。目标是封装智能体与工作流的搭建，简化配置与运行，聚焦以下使用场景：

- 多模型/多智能体互相推理与评析（自辩/对辩/评审）
- 以工作流为单位的可重复执行与观测（顺序、条件、并行、循环）
- 与 CAMEL（camel-ai）生态适配，也支持其他 LLM/工具后端

当前仓库阶段：文档先行（技术设计与开发计划）。

## 当前完成的功能（MVP）
- 轻量 Agent 封装：`Agent(model, system, backend)`，默认 NullBackend 可离线跑通
- 工作流执行：顺序 `pipeline`（YAML）装载与执行，输出结果与 artifacts
- 核心节点：文本拆分（SplitTextNode）、并行映射改写（MapAgentNode）、拼接（JoinNode）、单段改写（AgentNode）
- CLI：`camle run`（执行并产出 artifacts）、`camle plan`（查看步骤）
- Run 管理：按 `runs/<run_id>/artifacts/` 落地产物
- 多后端适配：Null / OpenAI-compatible / Gemini / 智谱(GLM) / Kimi(Moonshot)
- 示例工作流：`examples/self_media_rewrite.yaml`（长文拆分→多段改写→拼接）

## 核心能力（规划）
- 统一智能体抽象：Agent、Tool、Memory、Judge/Evaluator 插槽化
- 工作流引擎：节点/边 DSL，支持分支、并行、循环、超时/重试
- 多智能体编排：对辩与裁决、合议、投票、RAG 评测等模式模板化
- 观测与可追踪：结构化日志、事件总线、运行记录与产物（artifacts）
- 可扩展后端：OpenAI/Claude/本地推理（OpenAI-compatible）、CAMEL 适配器
- 开发者体验：Python SDK + CLI + YAML 配置模板

## 文档
- docs/technical-design.md：总体架构、模块与扩展点、SDK/CLI 草案、与 CAMEL 适配
- docs/development-plan.md：里程碑、验收标准、风险与依赖
- docs/workflow-spec.md：YAML 工作流 DSL 规范与示例

## 计划中的项目结构
- src/camle_edge/：核心库（后续落地）
- examples/：示例工作流与模板（后续补充）
- docs/：设计与计划文档（已提供）

## 下一步
- 确认文档与范围后，按里程碑 M1 实现最小可用版本（SDK+CLI 核心）

## 快速开始（MVP）
- 安装（包含 YAML 支持）：`pip install -e .[yaml]`
- 规划步骤预览：`camle plan examples/self_media_rewrite.yaml`
- 运行（从文件读取长文）：
  - `camle run examples/self_media_rewrite.yaml -i path/to/article.txt`
  - 结果输出保存至 `runs/<run_id>/artifacts/output.txt`

说明：默认使用 NullBackend（离线 mock），用于验证工作流与编排逻辑。

使用真实模型
- OpenAI 兼容：
  - 环境变量：`OPENAI_API_KEY`（必需），`OPENAI_BASE_URL`（可选，默认 https://api.openai.com）
  - 命令：`camle run examples/self_media_rewrite.yaml -i article.txt --backend openai`
- Gemini：
  - 环境变量：`GEMINI_API_KEY`（必需），`GEMINI_BASE_URL`（可选，默认 https://generativelanguage.googleapis.com）
  - 常用模型：`gemini-1.5-flash`、`gemini-1.5-pro`（可在 YAML 的 `model` 字段指定）
  - 命令：`camle run examples/self_media_rewrite.yaml -i article.txt --backend gemini`
- 智谱（GLM）：
  - 环境变量：`ZHIPU_API_KEY`（必需），`ZHIPU_BASE_URL`（可选，默认 https://open.bigmodel.cn）
  - 常用模型：`glm-4`、`glm-4-air` 等
  - 命令：`camle run examples/self_media_rewrite.yaml -i article.txt --backend zhipu`
- Kimi（Moonshot）：
  - 环境变量：`KIMI_API_KEY`（必需），`KIMI_BASE_URL`（可选，默认 https://api.moonshot.cn）
  - 常用模型：`moonshot-v1-8k`、`moonshot-v1-32k` 等
  - 命令：`camle run examples/self_media_rewrite.yaml -i article.txt --backend kimi`
