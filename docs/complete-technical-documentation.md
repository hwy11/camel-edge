# Camel-Edge 完整技术文档

## 1. 项目概述

### 1.1 项目定位
Camel-Edge 是一个面向 CAMEL 智能体生态的轻量级工作流与多智能体编排 Python 框架。它专注于简化智能体与工作流的搭建，提供可重复执行与观测的能力。

### 1.2 核心价值
- **轻量级封装**：最小化配置，快速启动
- **多模型支持**：统一接口适配主流 LLM 服务
- **工作流编排**：YAML 配置的声明式流程定义
- **可观测性**：完整的运行记录和产物管理
- **开发者友好**：Python SDK + CLI 双重接口

### 1.3 技术栈
- **语言**：Python 3.8+
- **核心依赖**：PyYAML（可选）、requests、数据类
- **支持后端**：OpenAI、Gemini、智谱GLM、Kimi、Null（测试）

## 2. 系统架构

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────────┐
│                    Camel-Edge 架构                          │
├─────────────────────────────────────────────────────────────┤
│  CLI 接口层                                                │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐           │
│  │   camle     │ │   camle     │ │  future     │           │
│  │   run       │ │   plan      │ │  commands   │           │
│  └─────────────┘ └─────────────┘ └─────────────┘           │
├─────────────────────────────────────────────────────────────┤
│  工作流引擎层                                              │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐           │
│  │  Workflow   │ │   Node      │ │  Pipeline   │           │
│  │  Manager    │ │  Executor   │ │  Sequencer  │           │
│  └─────────────┘ └─────────────┘ └─────────────┘           │
├─────────────────────────────────────────────────────────────┤
│  抽象接口层                                                │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐           │
│  │    Agent    │ │ LLMBackend  │ │ RunStore    │           │
│  │  Interface  │ │  Interface  │ │  Interface  │           │
│  └─────────────┘ └─────────────┘ └─────────────┘           │
├─────────────────────────────────────────────────────────────┤
│  后端适配层                                                │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐           │
│  │   OpenAI    │ │   Gemini    │ │    Zhipu    │           │
│  │  Backend    │ │  Backend    │ │   Backend   │           │
│  └─────────────┘ └─────────────┘ └─────────────┘           │
│  ┌─────────────┐ ┌─────────────┐                           │
│  │    Kimi     │ │    Null     │                           │
│  │  Backend    │ │  Backend    │                           │
│  └─────────────┘ └─────────────┘                           │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 核心模块

#### 2.2.1 Agent 模块 (`agents.py`)
```python
@dataclass
class Agent:
    model: str                    # 模型名称
    system: str = ""             # 系统提示词
    backend: Optional[LLMBackend] = None  # 后端适配器
    temperature: float = 0.2     # 生成温度
    max_tokens: Optional[int] = None  # 最大token数
```

**职责**：
- 统一的智能体接口封装
- 模型参数管理
- 后端适配器绑定
- 消息处理与响应格式化

#### 2.2.2 Workflow 模块 (`workflow.py`)
```python
class Workflow:
    name: str                     # 工作流名称
    backend: LLMBackend          # 默认后端
    nodes: List[Node]            # 节点列表

    # 核心方法
    def add(node: Node) -> "Workflow"
    def run(params, artifacts) -> WorkflowResult
    def from_yaml(path, backend) -> "Workflow"
```

**职责**：
- 工作流生命周期管理
- 节点编排与执行控制
- YAML DSL 解析
- 产物持久化

#### 2.2.3 Node 节点系统 (`nodes.py`)
框架提供四种核心节点类型：

**SplitTextNode** - 文本分割节点
```python
SplitTextNode(
    name="split",
    input_key="text",      # 输入键名
    chunk_size=1200,       # 分块大小
    overlap=100           # 重叠字数
)
```

**AgentNode** - 单段处理节点
```python
AgentNode(
    name="process",
    agent=agent,
    input_key="text",
    template="处理以下内容：{input}"  # 可选模板
)
```

**MapAgentNode** - 并行映射节点
```python
MapAgentNode(
    name="map_process",
    agent=agent,
    list_key="chunks",        # 列表输入键
    item_template="改写：{item}"  # 单项模板
)
```

**JoinNode** - 结果拼接节点
```python
JoinNode(
    name="join",
    list_key="items",     # 列表输入键
    sep="\n\n"           # 拼接分隔符
)
```

#### 2.2.4 LLMBackend 系统 (`backends/`)
抽象接口：
```python
class LLMBackend:
    def chat(self, *, messages, model, temperature=0.2,
             max_tokens=None, stop=None, **kwargs) -> Dict[str, Any]
```

**返回格式**：
```python
{
    "text": str,              # 生成文本
    "usage": Optional[dict],  # 使用统计
    "raw": Optional[dict]     # 原始响应
}
```

**具体实现**：
- `NullBackend`: 空实现，用于测试和离线验证
- `OpenAICompatBackend`: OpenAI 兼容接口
- `GeminiBackend`: Google Gemini 适配器
- `ZhipuBackend`: 智谱 GLM 适配器
- `KimiBackend`: 月之暗面 Kimi 适配器

#### 2.2.5 Runtime 运行时 (`runtime.py`)
```python
class RunStore:
    def create(meta) -> Dict          # 创建运行记录
    def write_artifact(run, name, content) -> str  # 写入产物
```

**职责**：
- 运行实例管理
- 产物存储与索引
- 执行历史追踪

## 3. YAML DSL 规范

### 3.1 工作流定义结构

```yaml
name: workflow_name              # 工作流名称
version: 0.1                     # 版本号
default_model: gpt-4o           # 默认模型
system: |                       # 默认系统提示词
  全局系统提示词内容

nodes:                          # 节点定义
  node_id:
    type: node_type             # 节点类型
    # 节点特定配置

pipeline: [node1, node2, node3] # 执行顺序（可选）
```

### 3.2 节点配置详解

#### 3.2.1 分割节点 (split)
```yaml
split_text:
  type: split
  input_key: text              # 输入字段
  chunk_size: 1200             # 分块大小
  overlap: 100                 # 重叠字数
```

#### 3.2.2 智能体节点 (agent)
```yaml
process_text:
  type: agent
  model: gpt-4o                # 模型（可选，覆盖默认）
  system: |                    # 系统提示词（可选）
    专门的系统提示词
  input_key: text              # 输入字段
  template: |                  # 提示词模板（可选）
    请处理以下内容：{input}
```

#### 3.2.3 映射节点 (map_agent)
```yaml
map_process:
  type: map_agent
  model: gpt-4o                # 模型
  system: |                    # 系统提示词
    处理逻辑说明
  list_key: chunks             # 列表输入字段
  item_template: |             # 单项处理模板
    处理第{index}项：{item}
```

#### 3.2.4 拼接节点 (join)
```yaml
join_results:
  type: join
  list_key: items              # 列表输入字段
  sep: "\n\n"                  # 拼接分隔符
```

### 3.3 完整示例

```yaml
name: document_summarizer
version: 0.1
default_model: gpt-4o
system: |
  你是专业的文档处理助手

nodes:
  split:
    type: split
    input_key: document
    chunk_size: 1500
    overlap: 150

  extract_key_points:
    type: map_agent
    system: |
      提取段落核心要点，每点不超过20字
    list_key: split
    item_template: |
      提取以下段落的核心要点：
      {item}

  summarize:
    type: agent
    system: |
      基于要点生成简洁摘要
    input_key: extract_key_points
    template: |
      基于以下要点生成摘要：
      {input}

pipeline: [split, extract_key_points, summarize]
```

## 4. API 参考文档

### 4.1 Python SDK

#### 4.1.1 基础用法

```python
from camle_edge import Agent, Workflow
from camle_edge.backends.openai_compat import OpenAICompatBackend

# 初始化后端
backend = OpenAICompatBackend()

# 创建智能体
agent = Agent(
    model="gpt-4o",
    system="你是专业的文本处理助手",
    backend=backend
)

# 构建工作流
workflow = Workflow("text_processor", backend=backend)
workflow.add(SplitTextNode("split", chunk_size=1000))
workflow.add(MapAgentNode("process", agent=agent, item_template="改写：{item}"))
workflow.add(JoinNode("join"))

# 执行工作流
result = workflow.run(
    params={"text": "长文本内容..."},
    artifacts={"output.txt": "{result}"}
)

print(f"运行ID: {result.run_id}")
print(f"输出: {result.outputs}")
print(f"产物: {result.artifacts}")
```

#### 4.1.2 YAML 工作流

```python
# 从 YAML 文件加载
workflow = Workflow.from_yaml("workflow.yaml", backend=backend)

# 执行
result = workflow.run(
    params={"document": document_content},
    artifacts={"summary.txt": "{result}"}
)
```

### 4.2 CLI 接口

#### 4.2.1 基础命令

```bash
# 运行工作流
camle run workflow.yaml -i input.txt --backend openai

# 预览执行步骤
camle plan workflow.yaml

# 传递参数
camle run workflow.yaml -p chunk_size=1500 -p model=gpt-4o

# 指定后端
camle run workflow.yaml --backend gemini
```

#### 4.2.2 后端配置

**OpenAI 兼容**
```bash
export OPENAI_API_KEY="your-api-key"
export OPENAI_BASE_URL="https://api.openai.com"  # 可选
camle run workflow.yaml --backend openai
```

**Gemini**
```bash
export GEMINI_API_KEY="your-api-key"
export GEMINI_BASE_URL="https://generativelanguage.googleapis.com"  # 可选
camle run workflow.yaml --backend gemini
```

**智谱 GLM**
```bash
export ZHIPU_API_KEY="your-api-key"
export ZHIPU_BASE_URL="https://open.bigmodel.cn"  # 可选
camle run workflow.yaml --backend zhipu
```

**Kimi**
```bash
export KIMI_API_KEY="your-api-key"
export KIMI_BASE_URL="https://api.moonshot.cn"  # 可选
camle run workflow.yaml --backend kimi
```

## 5. 开发指南

### 5.1 环境配置

```bash
# 克隆项目
git clone <repository-url>
cd camel-edge

# 安装依赖
pip install -e .

# 安装 YAML 支持
pip install -e .[yaml]

# 开发模式
pip install -e .[dev,yaml]
```

### 5.2 扩展新节点

```python
from camle_edge.nodes import Node

class CustomNode(Node):
    def __init__(self, name: str, **config):
        super().__init__(name)
        self.config = config

    def run(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        # 实现节点逻辑
        input_data = ctx.get(self.config.get('input_key', 'input'))

        # 处理逻辑
        result = self.process(input_data)

        # 更新上下文
        ctx[self.name] = result
        return result

    def process(self, data):
        # 具体处理逻辑
        return processed_data
```

### 5.3 扩展新后端

```python
from camle_edge.backends.base import LLMBackend

class CustomBackend(LLMBackend):
    def chat(self, *, messages, model, temperature=0.2,
             max_tokens=None, stop=None, **kwargs):
        # 调用自定义 API
        response = self.call_api(
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens
        )

        # 标准化返回格式
        return {
            "text": response["content"],
            "usage": response.get("usage"),
            "raw": response
        }

    def call_api(self, *, messages, model, **kwargs):
        # 具体API调用逻辑
        pass
```

### 5.4 测试指南

```python
import pytest
from camle_edge import Agent, Workflow
from camle_edge.backends.null import NullBackend

def test_workflow_execution():
    # 使用 NullBackend 进行单元测试
    backend = NullBackend()
    workflow = Workflow("test", backend=backend)

    # 添加测试节点
    workflow.add(SplitTextNode("split", chunk_size=100))
    workflow.add(JoinNode("join"))

    # 执行测试
    result = workflow.run(params={"text": "测试文本"})

    # 断言
    assert result.run_id is not None
    assert "join" in result.outputs
```

## 6. 部署与运维

### 6.1 生产环境配置

```bash
# 1. 创建虚拟环境
python -m venv camel-edge-env
source camel-edge-env/bin/activate  # Linux/Mac
# camel-edge-env\Scripts\activate   # Windows

# 2. 安装依赖
pip install -e .[yaml]

# 3. 配置环境变量
export CAMEL_EDGE_LOG_LEVEL=INFO
export CAMEL_EDGE_RUNS_DIR="./runs"

# 4. 配置 API 密钥
export OPENAI_API_KEY="your-production-key"
```

### 6.2 Docker 部署

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY . .

RUN pip install -e .[yaml]

# 配置环境变量
ENV PYTHONUNBUFFERED=1
ENV CAMEL_EDGE_RUNS_DIR="/app/runs"

# 创建运行目录
RUN mkdir -p /app/runs

# 设置入口点
ENTRYPOINT ["camle"]
CMD ["--help"]
```

```yaml
# docker-compose.yml
version: '3.8'
services:
  camel-edge:
    build: .
    volumes:
      - ./workflows:/app/workflows
      - ./runs:/app/runs
      - ./config:/app/config
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - CAMEL_EDGE_RUNS_DIR=/app/runs
    working_dir: /app
```

### 6.3 监控与日志

```python
import logging
from camle_edge import configure_logging

# 配置日志
configure_logging(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# 自定义处理器
class CustomWorkflowHandler:
    def on_node_start(self, node_name, ctx):
        logging.info(f"开始执行节点: {node_name}")

    def on_node_complete(self, node_name, result):
        logging.info(f"节点完成: {node_name}")

    def on_workflow_error(self, error, ctx):
        logging.error(f"工作流执行错误: {error}")
```

## 7. 性能优化

### 7.1 并发处理

```python
from concurrent.futures import ThreadPoolExecutor
from camle_edge.nodes import MapAgentNode

class ParallelMapAgentNode(MapAgentNode):
    def run(self, ctx):
        items = ctx.get(self.list_key)

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = []
            for idx, item in enumerate(items):
                future = executor.submit(self.process_item, item, idx, ctx)
                futures.append(future)

            results = [f.result() for f in futures]

        ctx[self.name] = {"items": results, "count": len(results)}
        return ctx[self.name]
```

### 7.2 缓存策略

```python
from functools import lru_cache
import hashlib
import json

class CachedAgent(Agent):
    @lru_cache(maxsize=128)
    def _cached_call(self, messages_hash, **kwargs):
        return super().call(**kwargs)

    def call(self, *, message=None, messages=None, **kwargs):
        if messages is None:
            messages = []
            if self.system:
                messages.append({"role": "system", "content": self.system})
            if message:
                messages.append({"role": "user", "content": message})

        # 生成消息哈希作为缓存键
        messages_str = json.dumps(messages, sort_keys=True)
        messages_hash = hashlib.md5(messages_str.encode()).hexdigest()

        return self._cached_call(messages_hash, messages=messages, **kwargs)
```

### 7.3 资源管理

```python
import psutil
import threading
from contextlib import contextmanager

class ResourceManager:
    def __init__(self, max_memory_gb=4, max_cpu_percent=80):
        self.max_memory = max_memory_gb * 1024 * 1024 * 1024  # 转换为字节
        self.max_cpu = max_cpu_percent

    @contextmanager
    def monitor_resources(self):
        initial_memory = psutil.virtual_memory().used
        initial_cpu = psutil.cpu_percent()

        try:
            yield
        finally:
            current_memory = psutil.virtual_memory().used
            current_cpu = psutil.cpu_percent()

            memory_diff = current_memory - initial_memory
            if memory_diff > self.max_memory:
                logging.warning(f"内存使用超限: {memory_diff / 1024**3:.2f}GB")

            if current_cpu > self.max_cpu:
                logging.warning(f"CPU使用超限: {current_cpu}%")
```

## 8. 故障排除

### 8.1 常见问题

**Q1: 工作流执行失败，如何定位问题？**
```bash
# 1. 使用 plan 命令检查流程
camle plan workflow.yaml

# 2. 启用详细日志
export CAMEL_EDGE_LOG_LEVEL=DEBUG
camle run workflow.yaml --backend null

# 3. 检查节点配置
# 确认 input_key、output_key 等配置正确
```

**Q2: API 调用超时或失败？**
```python
# 在后端配置中添加重试机制
class RobustBackend(OpenAICompatBackend):
    def __init__(self, max_retries=3, timeout=30):
        super().__init__()
        self.max_retries = max_retries
        self.timeout = timeout

    def chat(self, **kwargs):
        for attempt in range(self.max_retries):
            try:
                return super().chat(timeout=self.timeout, **kwargs)
            except Exception as e:
                if attempt == self.max_retries - 1:
                    raise
                time.sleep(2 ** attempt)  # 指数退避
```

**Q3: 内存占用过高？**
```python
# 使用流式处理
class StreamingMapAgentNode(MapAgentNode):
    def run(self, ctx):
        items = ctx.get(self.list_key)
        results = []

        for idx, item in enumerate(items):
            result = self.process_item(item, idx, ctx)
            results.append(result)

            # 定期清理内存
            if idx % 10 == 0:
                import gc
                gc.collect()

        ctx[self.name] = {"items": results, "count": len(results)}
        return ctx[self.name]
```

### 8.2 调试工具

```python
# 调试装饰器
def debug_node(func):
    def wrapper(self, ctx):
        print(f"执行节点 {self.name} 前:")
        print(f"  上下文键: {list(ctx.keys())}")

        if self.input_key in ctx:
            input_data = ctx[self.input_key]
            print(f"  输入数据类型: {type(input_data)}")
            print(f"  输入数据大小: {len(str(input_data))}")

        result = func(self, ctx)

        print(f"执行节点 {self.name} 后:")
        print(f"  输出数据类型: {type(result)}")

        return result
    return wrapper

# 应用到节点
class DebugSplitTextNode(SplitTextNode):
    @debug_node
    def run(self, ctx):
        return super().run(ctx)
```

## 9. 最佳实践

### 9.1 工作流设计原则

1. **单一职责**：每个节点专注单一功能
2. **幂等性**：相同输入产生相同输出
3. **可观测**：适当的日志和中间产物
4. **可测试**：使用 NullBackend 进行单元测试

### 9.2 安全考虑

```python
# 输入验证
class SecureAgentNode(AgentNode):
    def run(self, ctx):
        input_text = str(ctx.get(self.input_key, ""))

        # 长度检查
        if len(input_text) > 100000:
            raise ValueError("输入文本过长")

        # 内容过滤
        forbidden_patterns = ['password', 'token', 'secret']
        for pattern in forbidden_patterns:
            if pattern in input_text.lower():
                raise ValueError(f"输入包含敏感词: {pattern}")

        return super().run(ctx)
```

### 9.3 扩展性设计

```python
# 插件系统
class PluginManager:
    def __init__(self):
        self.plugins = {}

    def register(self, name, plugin_class):
        self.plugins[name] = plugin_class

    def create_node(self, node_type, **config):
        if node_type not in self.plugins:
            raise ValueError(f"未知节点类型: {node_type}")
        return self.plugins[node_type](**config)

# 使用示例
plugin_manager = PluginManager()
plugin_manager.register('custom_split', CustomSplitNode)
node = plugin_manager.create_node('custom_split', chunk_size=500)
```

## 10. 路线图

### 10.1 短期计划（v0.2）
- [ ] 增加更多节点类型（条件、循环、并行）
- [ ] 支持子工作流嵌套
- [ ] 增强错误处理和重试机制
- [ ] 添加性能监控面板

### 10.2 中期计划（v0.3）
- [ ] 分布式执行支持
- [ ] 图形化工作流编辑器
- [ ] 版本控制和回滚
- [ ] 更多 LLM 后端支持

### 10.3 长期计划（v1.0）
- [ ] 与 CAMEL 生态深度集成
- [ ] 企业级权限管理
- [ ] 云原生部署方案
- [ ] 智能工作流推荐

---

本文档提供了 Camel-Edge 框架的完整技术参考，涵盖了从基础使用到高级扩展的各个方面。开发团队可以基于此文档进行产品交付和用户培训。