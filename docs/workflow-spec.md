# 工作流 DSL 规范（YAML）

本文档描述 camle-edge 的 YAML 工作流描述格式，面向 CLI 与 SDK 的互通。

## 基本结构
```yaml
name: <workflow_name>
version: 0.1
inputs:               # 可选，声明输入参数类型/默认值
  topic: str
  max_iters: {type: int, default: 3}
vars:                 # 可选，全局变量/常量
  style: "简洁严谨"
nodes:                # 必填，节点定义
  node_id:
    type: agent|tool|judge|router|map|reduce|prompt
    model: gpt-4o     # 当 type=agent/judge
    system: "..."     # 系统提示
    prompt: "..."     # 当 type=prompt
    tool: shell|http  # 当 type=tool
    params: {k: v}    # 自定义参数
    timeout_s: 60
    retries: {max: 2, backoff_s: 2}
edges:               # 可选，控制/数据流
  - from: node_a
    to: node_b
    when: "{{ ctx.iterations < inputs.max_iters }}"  # 表达式（Jinja）
outputs:             # 可选，工作流输出
  summary: "{{ node_x.summary }}"
artifacts:           # 可选，产物内容声明
  - name: debate_log
    from: "{{ node_x.log }}"
    path: "logs/debate.md"
```

## 变量与模板
- 模板引擎：Jinja（`{{ ... }}`）
- 作用域：
  - `inputs.*`：工作流入参
  - `vars.*`：全局变量
  - `ctx.*`：运行上下文（如 `iterations`、时间戳等）
  - `node_id.*`：某节点的输出字段

## 节点类型与约定
- `agent`：LLM 对话节点
  - 输入：`message` 或 `messages`，可从模板生成
  - 输出：`text`（主输出）、`usage`、`raw`
- `judge`：裁决/评分
  - 输入：`candidates` 或 `arguments`，`rubric`
  - 输出：`decision`、`score`
- `tool`：工具调用
  - 输入：`params`
  - 输出：由工具定义（如 `result`）
- `router`：路由/条件分发
  - 输入：`case` 或表达式
  - 输出：路由选择
- `map`/`reduce`：并行映射与归并

## 控制与错误处理
- `timeout_s`：节点超时
- `retries`：`{max, backoff_s, jitter}`
- `when`：边条件；为假时不触发该边
- `idempotency_key`：可选；用于幂等控制

## 示例：对辩 + 裁决
```yaml
name: debate_with_judge
version: 0.1
inputs:
  topic: str
  max_iters: {type: int, default: 3}
nodes:
  a:
    type: agent
    model: gpt-4o
    system: 你是支持方，请在3点内陈述，风格{{ vars.style }}
  b:
    type: agent
    model: claude-3-5
    system: 你是反对方，请在3点内陈述，风格{{ vars.style }}
  judge:
    type: judge
    model: gpt-4o-mini
    rubric: 从逻辑、事实支撑、清晰度三方面评分并给出裁决
edges:
  - {from: a, to: b, when: "{{ ctx.iterations < inputs.max_iters }}"}
  - {from: b, to: a, when: "{{ ctx.iterations < inputs.max_iters }}"}
  - {from: [a, b], to: judge}
outputs:
  verdict: "{{ judge.decision }}"
vars:
  style: 简洁严谨
```

## MVP 扩展：pipeline 顺序执行
- 在首个可用版本中，支持使用更简单的 `pipeline` 字段按顺序执行节点，无需显式定义 `edges`。
- 示例：
```yaml
name: self_media_rewrite
nodes:
  split: {type: split, input_key: text, chunk_size: 1200, overlap: 100}
  rewrite_map:
    type: map_agent
    model: gpt-4o
    system: 你是专业新媒体写作者...
    list_key: split
    item_template: "请改写：\n{item}"
  join: {type: join, list_key: rewrite_map, sep: "\n\n"}
pipeline: [split, rewrite_map, join]
```
