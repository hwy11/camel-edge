# 开发计划（Development Plan）

本文档给出分阶段里程碑、交付物、验收标准与风险。

## 范围确认
- 首期聚焦：本地/容器可运行、文件持久化、OpenAI-compatible API、CAMEL 适配
- 次期扩展：更丰富评测器、可视化/简易 UI、外部存储与监控集成

## 里程碑与交付
- M0（本次）：技术方案与计划文档
  - 交付：README、technical-design、workflow-spec、development-plan
  - 验收：需求与范围确认
- M1：最小可用版本（MVP）
  - SDK：Workflow/Node/AgentAdapter 最小闭环；本地 RunStore
  - CLI：run/plan/runs list/show；基础日志与 artifacts 落地
  - LLM 后端：OpenAI-compatible；简单限流与重试
  - 验收：可运行示例（顺序/并行/条件），单机稳定
- M2：CAMEL 适配与多智能体模板
  - CamelAgentAdapter/CamelToolAdapter；Debate/Judge 模板
  - 评测与投票聚合；YAML 模板库
  - 验收：3 套示例工作流通过
- M3：观测性与持久化增强
  - 结构化事件总线；Prometheus 指标导出；可选 SQLite/JSONL
  - 运行追踪与可视化导出（dot/png）
  - 验收：关键指标可观测，历史可回放
- M4：健壮性与扩展
  - 超时/重试策略细化、断路器；缓存；并发执行优化
  - 外部工具集成（检索/数据库）；内置安全过滤器
  - 验收：稳定性与吞吐达标

## 验收标准（MVP）
- 可通过 CLI 运行 YAML 工作流（顺序/条件/并行）
- 多智能体对辩+裁决模板可运行并生成 artifacts
- 失败可重试并记录；日志可溯源；Run 有唯一 ID

## 时间与角色（建议）
- M1：1–1.5 周（1 人）
- M2：1 周（并行补样例）
- M3：0.5–1 周
- M4：0.5–1 周（按需求裁剪）

## 关键风险与缓解
- 模型限流与配额：实现细粒度速率限制与重试；支持多 key 轮转
- 提示词/评审鲁棒性：rubric/模板抽象化，支持 A/B 与回归
- 扩展复杂度：接口稳定优先，适配器示例完善，单测覆盖核心路径
- 可观测性不足：事件与结构化日志从 MVP 开始就内建

## 依赖与环境
- Python 3.10+
- OpenAI-compatible API（或本地推理服务）
- 仅文件系统持久化（默认）

## 测试策略
- 单元：引擎/节点/模板/适配器接口
- 集成：示例工作流端到端
- 回归：固定输入与期望 artifact 快照比对

