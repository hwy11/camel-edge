# Camel-Edge 开发者指南

## 快速开始

### 1. 环境准备

```bash
# 克隆项目
git clone <repository-url>
cd camel-edge

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 安装依赖
pip install -e .[dev,yaml]

# 验证安装
python -c "from camle_edge import Agent, Workflow; print('安装成功')"
```

### 2. 第一个工作流

```python
# example_simple.py
from camle_edge import Agent, Workflow
from camle_edge.nodes import SplitTextNode, AgentNode, JoinNode
from camle_edge.backends.null import NullBackend

# 创建工作流
workflow = Workflow("simple_processor", backend=NullBackend())

# 添加节点
workflow.add(SplitTextNode("split", chunk_size=100))
workflow.add(AgentNode("process", agent=Agent("null-model")))
workflow.add(JoinNode("join"))

# 执行
result = workflow.run(params={"text": "测试文本内容"})
print(f"结果: {result.outputs}")
```

## 核心 API 参考

### Agent 类

```python
from camle_edge import Agent
from camle_edge.backends.openai_compat import OpenAICompatBackend

# 创建 Agent
agent = Agent(
    model="gpt-4o",                    # 必需：模型名称
    system="你是专业的文本处理助手",    # 可选：系统提示词
    backend=OpenAICompatBackend(),     # 必需：后端适配器
    temperature=0.2,                   # 可选：生成温度
    max_tokens=2000                    # 可选：最大token数
)

# 调用 API
response = agent.call(
    message="请处理这段文本",           # 单轮对话
    # 或者
    messages=[                        # 多轮对话
        {"role": "system", "content": "系统提示"},
        {"role": "user", "content": "用户消息"}
    ]
)

print(response["text"])     # 生成文本
print(response["usage"])    # 使用统计
```

### Workflow 类

```python
from camle_edge import Workflow

# 创建工作流
workflow = Workflow(
    name="my_workflow",              # 工作流名称
    backend=backend                  # 默认后端
)

# 添加节点
workflow.add(node1)
workflow.add(node2)

# 执行工作流
result = workflow.run(
    params={"input": "data"},        # 输入参数
    artifacts={                      # 产物配置
        "output.txt": "{result}",
        "metadata.json": '{"run_id": "{run_id}"}'
    }
)

# 访问结果
print(f"运行ID: {result.run_id}")
print(f"输出: {result.outputs}")
print(f"产物路径: {result.artifacts}")
```

### 从 YAML 加载

```python
# workflow.yaml
name: text_processor
default_model: gpt-4o
system: "你是文本处理专家"

nodes:
  split:
    type: split
    input_key: text
    chunk_size: 1000

  process:
    type: agent
    input_key: split
    template: "处理: {input}"

  join:
    type: join
    list_key: process

pipeline: [split, process, join]

# Python 代码
workflow = Workflow.from_yaml("workflow.yaml", backend=backend)
result = workflow.run(params={"text": "长文本内容..."})
```

## 节子系统详解

### 1. SplitTextNode - 文本分割

```python
from camle_edge.nodes import SplitTextNode

split_node = SplitTextNode(
    name="split_text",
    input_key="text",          # 从上下文获取的字段名
    chunk_size=1200,           # 每块大小（字符数）
    overlap=100                # 重叠字符数
)

# 执行后上下文更新：
# ctx["split_text"] = {
#     "chunks": ["文本块1", "文本块2", ...],
#     "count": 3
# }
```

### 2. AgentNode - 单段处理

```python
from camle_edge.nodes import AgentNode
from camle_edge import Agent

agent_node = AgentNode(
    name="process_text",
    agent=Agent("gpt-4o", backend=backend),
    input_key="text",          # 输入字段
    template=None              # 可选模板
)

# 使用模板示例
agent_node_with_template = AgentNode(
    name="rewrite_text",
    agent=Agent("gpt-4o", backend=backend),
    input_key="original_text",
    template="""
    请改写以下文本，保持原意但改变表达方式：

    原文：{input}

    改写：
    """
)
```

### 3. MapAgentNode - 并行映射

```python
from camle_edge.nodes import MapAgentNode

map_node = MapAgentNode(
    name="batch_process",
    agent=Agent("gpt-4o", backend=backend),
    list_key="chunks",         # 列表输入字段
    item_template=None         # 单项处理模板
)

# 使用模板示例
map_node_with_template = MapAgentNode(
    name="summarize_chunks",
    agent=Agent("gpt-4o", backend=backend,
                system="你擅长提取要点"),
    list_key="text_chunks",
    item_template="""
    请提取以下文本的核心要点（不超过50字）：

    {item}

    要点：
    """
)

# 执行后上下文更新：
# ctx["summarize_chunks"] = {
#     "items": ["要点1", "要点2", ...],
#     "count": 3
# }
```

### 4. JoinNode - 结果拼接

```python
from camle_edge.nodes import JoinNode

join_node = JoinNode(
    name="combine_results",
    list_key="processed_items", # 列表输入字段
    sep="\n\n"                  # 拼接分隔符
)

# 执行后上下文更新：
# ctx["combine_results"] = {
#     "text": "拼接后的完整文本"
# }
```

## 自定义节点开发

### 基础自定义节点

```python
from camle_edge.nodes import Node
from typing import Dict, Any

class CustomTransformNode(Node):
    def __init__(self, name: str, **config):
        super().__init__(name)
        self.input_key = config.get('input_key', 'input')
        self.output_key = config.get('output_key', 'output')
        self.transform_func = config.get('transform_func')

    def run(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        # 获取输入数据
        input_data = ctx.get(self.input_key)

        if input_data is None:
            raise ValueError(f"缺少输入字段: {self.input_key}")

        # 执行转换
        if self.transform_func:
            output_data = self.transform_func(input_data)
        else:
            output_data = self.default_transform(input_data)

        # 更新上下文
        ctx[self.name] = {self.output_key: output_data}
        return ctx[self.name]

    def default_transform(self, data):
        # 默认转换逻辑
        return str(data).upper()

# 使用示例
def custom_transform(text):
    return text.replace("\n", " ").strip()

node = CustomTransformNode(
    name="clean_text",
    input_key="raw_text",
    transform_func=custom_transform
)
```

### 高级自定义节点（带状态）

```python
import time
from dataclasses import dataclass, field

@dataclass
class ProcessingState:
    processed_count: int = 0
    total_time: float = 0.0
    errors: list = field(default_factory=list)

class StatefulProcessingNode(Node):
    def __init__(self, name: str, **config):
        super().__init__(name)
        self.state = ProcessingState()
        self.batch_size = config.get('batch_size', 10)

    def run(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        items = ctx.get('items', [])
        results = []

        for i in range(0, len(items), self.batch_size):
            batch = items[i:i + self.batch_size]
            start_time = time.time()

            try:
                batch_results = self.process_batch(batch)
                results.extend(batch_results)

                self.state.processed_count += len(batch)
                self.state.total_time += time.time() - start_time

            except Exception as e:
                self.state.errors.append({
                    'batch_index': i // self.batch_size,
                    'error': str(e),
                    'timestamp': time.time()
                })

        ctx[self.name] = {
            'results': results,
            'state': {
                'processed_count': self.state.processed_count,
                'total_time': self.state.total_time,
                'error_count': len(self.state.errors)
            }
        }
        return ctx[self.name]

    def process_batch(self, batch):
        # 批处理逻辑
        return [f"processed_{item}" for item in batch]
```

## 后端开发

### 创建自定义后端

```python
from camle_edge.backends.base import LLMBackend
from typing import List, Dict, Any, Optional
import requests

class CustomLLMBackend(LLMBackend):
    def __init__(self, api_key: str, base_url: str):
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')

    def chat(self, *, messages: List[Dict[str, str]],
             model: str, temperature: float = 0.2,
             max_tokens: Optional[int] = None,
             stop: Optional[List[str]] = None,
             **kwargs: Any) -> Dict[str, Any]:

        # 构建请求
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stop": stop
        }

        # 发送请求
        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            },
            json=payload,
            timeout=30
        )

        response.raise_for_status()
        data = response.json()

        # 标准化返回格式
        return {
            "text": data["choices"][0]["message"]["content"],
            "usage": data.get("usage"),
            "raw": data
        }

# 使用自定义后端
custom_backend = CustomLLMBackend(
    api_key="your-api-key",
    base_url="https://your-api-endpoint.com"
)

agent = Agent("custom-model", backend=custom_backend)
```

### 后端配置管理

```python
from dataclasses import dataclass
from typing import Optional
import os

@dataclass
class BackendConfig:
    api_key: str
    base_url: Optional[str] = None
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0

class ConfigurableBackend(OpenAICompatBackend):
    def __init__(self, config: BackendConfig):
        self.config = config
        super().__init__()

    def _get_api_key(self):
        return self.config.api_key

    def _get_base_url(self):
        return self.config.base_url or os.getenv("API_BASE_URL")

# 从环境变量加载配置
def load_backend_config(backend_type: str) -> BackendConfig:
    if backend_type == "openai":
        return BackendConfig(
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL")
        )
    elif backend_type == "custom":
        return BackendConfig(
            api_key=os.getenv("CUSTOM_API_KEY"),
            base_url=os.getenv("CUSTOM_BASE_URL")
        )
    else:
        raise ValueError(f"未知后端类型: {backend_type}")

# 使用
config = load_backend_config("openai")
backend = ConfigurableBackend(config)
```

## 测试指南

### 单元测试

```python
import pytest
from camle_edge import Agent, Workflow
from camle_edge.nodes import SplitTextNode, JoinNode
from camle_edge.backends.null import NullBackend

class TestWorkflow:
    def setup_method(self):
        self.backend = NullBackend()
        self.workflow = Workflow("test", backend=self.backend)

    def test_basic_workflow(self):
        # 添加节点
        self.workflow.add(SplitTextNode("split", chunk_size=10))
        self.workflow.add(JoinNode("join"))

        # 执行
        result = self.workflow.run(params={"text": "测试文本内容"})

        # 断言
        assert result.run_id is not None
        assert "split" in result.outputs
        assert "join" in result.outputs
        assert result.outputs["join"]["text"] == "测试文本内容"

    def test_agent_node(self):
        from camle_edge.nodes import AgentNode
        agent = Agent("test-model", backend=self.backend)
        self.workflow.add(AgentNode("process", agent=agent))

        result = self.workflow.run(params={"text": "输入"})

        assert "process" in result.outputs
        assert "text" in result.outputs["process"]

class TestCustomNode:
    def test_custom_transform_node(self):
        node = CustomTransformNode("transform")
        ctx = {"input": "hello world"}

        result = node.run(ctx)

        assert result["output"] == "HELLO WORLD"
        assert "transform" in ctx
```

### 集成测试

```python
import tempfile
import yaml
from pathlib import Path

class TestYAMLWorkflow:
    def test_yaml_workflow_loading(self):
        # 创建临时 YAML 文件
        workflow_config = {
            "name": "test_workflow",
            "default_model": "gpt-4o",
            "nodes": {
                "split": {
                    "type": "split",
                    "input_key": "text",
                    "chunk_size": 100
                },
                "join": {
                    "type": "join",
                    "list_key": "split"
                }
            },
            "pipeline": ["split", "join"]
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(workflow_config, f)
            temp_path = f.name

        try:
            # 加载工作流
            workflow = Workflow.from_yaml(temp_path, backend=NullBackend())

            assert workflow.name == "test_workflow"
            assert len(workflow.nodes) == 2
            assert workflow.nodes[0].name == "split"
            assert workflow.nodes[1].name == "join"

            # 执行测试
            result = workflow.run(params={"text": "测试内容"})
            assert result.run_id is not None

        finally:
            # 清理临时文件
            Path(temp_path).unlink()

    def test_backend_integration(self):
        # 测试真实后端集成（需要API密钥）
        if not os.getenv("OPENAI_API_KEY"):
            pytest.skip("需要 OPENAI_API_KEY 环境变量")

        from camle_edge.backends.openai_compat import OpenAICompatBackend

        backend = OpenAICompatBackend()
        agent = Agent("gpt-3.5-turbo", backend=backend)

        response = agent.call(message="说 'hello'")

        assert "text" in response
        assert isinstance(response["text"], str)
        assert len(response["text"]) > 0
```

### 性能测试

```python
import time
import psutil
import pytest

class TestPerformance:
    def test_large_text_processing(self):
        """测试大文本处理性能"""
        # 生成大文本
        large_text = "测试内容。" * 10000  # 约50000字符

        backend = NullBackend()
        workflow = Workflow("performance_test", backend=backend)
        workflow.add(SplitTextNode("split", chunk_size=1000))
        workflow.add(JoinNode("join"))

        # 监控性能
        process = psutil.Process()
        start_memory = process.memory_info().rss
        start_time = time.time()

        result = workflow.run(params={"text": large_text})

        end_time = time.time()
        end_memory = process.memory_info().rss

        # 性能断言
        processing_time = end_time - start_time
        memory_used = (end_memory - start_memory) / 1024 / 1024  # MB

        assert processing_time < 5.0  # 处理时间应小于5秒
        assert memory_used < 100      # 内存使用应小于100MB

        print(f"处理时间: {processing_time:.2f}秒")
        print(f"内存使用: {memory_used:.2f}MB")

    @pytest.mark.parametrize("chunk_size", [500, 1000, 2000])
    def test_chunk_size_performance(self, chunk_size):
        """测试不同分块大小的性能"""
        text = "测试内容。" * 5000

        backend = NullBackend()
        workflow = Workflow("chunk_test", backend=backend)
        workflow.add(SplitTextNode("split", chunk_size=chunk_size))
        workflow.add(JoinNode("join"))

        start_time = time.time()
        result = workflow.run(params={"text": text})
        end_time = time.time()

        processing_time = end_time - start_time
        chunk_count = result.outputs["split"]["count"]

        print(f"分块大小: {chunk_size}, 分块数量: {chunk_count}, 处理时间: {processing_time:.3f}秒")

        # 记录性能数据用于优化
        assert processing_time > 0
```

## 错误处理与调试

### 错误处理最佳实践

```python
class RobustAgentNode(AgentNode):
    def run(self, ctx: Dict[str, Any]) -> Dict[str, Any]:
        try:
            return super().run(ctx)
        except Exception as e:
            # 错误恢复策略
            error_info = {
                "node": self.name,
                "error_type": type(e).__name__,
                "error_message": str(e),
                "timestamp": time.time()
            }

            # 记录错误
            if "errors" not in ctx:
                ctx["errors"] = []
            ctx["errors"].append(error_info)

            # 返回默认结果或重新抛出异常
            if self.fallback_mode == "skip":
                ctx[self.name] = {"text": "", "skipped": True}
                return ctx[self.name]
            elif self.fallback_mode == "retry":
                return self.retry_with_backoff(ctx)
            else:
                raise

    def retry_with_backoff(self, ctx, max_retries=3):
        for attempt in range(max_retries):
            try:
                time.sleep(2 ** attempt)  # 指数退避
                return super().run(ctx)
            except Exception:
                if attempt == max_retries - 1:
                    raise
```

### 调试工具

```python
import logging
from functools import wraps

# 配置日志
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def debug_node_execution(func):
    """节点执行调试装饰器"""
    @wraps(func)
    def wrapper(self, ctx):
        logger = logging.getLogger(f"node.{self.name}")

        logger.debug(f"开始执行节点 {self.name}")
        logger.debug(f"上下文键: {list(ctx.keys())}")

        if hasattr(self, 'input_key'):
            input_data = ctx.get(self.input_key)
            if input_data is not None:
                logger.debug(f"输入类型: {type(input_data)}")
                logger.debug(f"输入大小: {len(str(input_data))}")

        try:
            result = func(self, ctx)
            logger.debug(f"节点 {self.name} 执行成功")
            return result
        except Exception as e:
            logger.error(f"节点 {self.name} 执行失败: {e}")
            raise

    return wrapper

# 应用调试装饰器
class DebugSplitTextNode(SplitTextNode):
    @debug_node_execution
    def run(self, ctx):
        return super().run(ctx)

# 上下文检查工具
def inspect_context(ctx, label="Context"):
    """打印上下文内容用于调试"""
    print(f"\n=== {label} ===")
    for key, value in ctx.items():
        if isinstance(value, str):
            print(f"{key}: {value[:100]}{'...' if len(value) > 100 else ''}")
        elif isinstance(value, (list, dict)):
            print(f"{key}: {type(value).__name__} (长度: {len(value)})")
        else:
            print(f"{key}: {type(value).__name__}: {value}")
    print("=" * len(label) + 6 + "\n")
```

## 部署建议

### 生产环境配置

```python
# config.py
import os
from dataclasses import dataclass
from typing import Optional

@dataclass
class ProductionConfig:
    # API 配置
    api_key: str = os.getenv("CAMEL_EDGE_API_KEY")
    base_url: Optional[str] = os.getenv("CAMEL_EDGE_BASE_URL")

    # 性能配置
    max_concurrent_requests: int = int(os.getenv("MAX_CONCURRENT", "5"))
    request_timeout: int = int(os.getenv("REQUEST_TIMEOUT", "30"))

    # 日志配置
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    log_file: str = os.getenv("LOG_FILE", "/var/log/camel-edge/app.log")

    # 存储配置
    runs_dir: str = os.getenv("RUNS_DIR", "/var/lib/camel-edge/runs")
    max_run_history: int = int(os.getenv("MAX_RUN_HISTORY", "1000"))

# 生产环境工作流工厂
class ProductionWorkflowFactory:
    def __init__(self, config: ProductionConfig):
        self.config = config
        self.backend = self._create_backend()

    def _create_backend(self):
        if self.config.base_url and "openai" in self.config.base_url:
            from camle_edge.backends.openai_compat import OpenAICompatBackend
            return OpenAICompatBackend()
        # 其他后端配置...

    def create_workflow(self, workflow_config: dict) -> Workflow:
        workflow = Workflow.from_config(workflow_config, backend=self.backend)
        # 添加生产环境增强
        self._add_monitoring(workflow)
        self._add_error_handling(workflow)
        return workflow

    def _add_monitoring(self, workflow):
        # 添加监控节点
        pass

    def _add_error_handling(self, workflow):
        # 添加错误处理
        pass
```

### Docker 部署

```dockerfile
# Dockerfile
FROM python:3.9-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制代码
COPY . .

# 安装项目
RUN pip install -e .[yaml]

# 创建运行目录
RUN mkdir -p /app/runs /app/logs

# 设置环境变量
ENV PYTHONPATH=/app
ENV CAMEL_EDGE_RUNS_DIR=/app/runs
ENV CAMEL_EDGE_LOG_FILE=/app/logs/app.log

# 暴露端口（如果有Web服务）
EXPOSE 8000

# 设置入口点
ENTRYPOINT ["python", "-m", "camle_edge.cli"]
CMD ["--help"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  camel-edge:
    build: .
    volumes:
      - ./workflows:/app/workflows:ro
      - ./runs:/app/runs
      - ./logs:/app/logs
      - ./config:/app/config:ro
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - LOG_LEVEL=INFO
      - MAX_CONCURRENT=10
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "python", "-c", "from camle_edge import Agent; print('OK')"]
      interval: 30s
      timeout: 10s
      retries: 3
```

## 扩展开发

### 插件系统

```python
from abc import ABC, abstractmethod
from typing import Dict, Any, Type

class NodePlugin(ABC):
    """节点插件基类"""

    @abstractmethod
    def get_node_class(self) -> Type[Node]:
        """返回节点类"""
        pass

    @abstractmethod
    def get_node_type(self) -> str:
        """返回节点类型标识"""
        pass

class CustomSplitPlugin(NodePlugin):
    def get_node_class(self):
        return CustomSplitNode

    def get_node_type(self):
        return "custom_split"

class PluginRegistry:
    def __init__(self):
        self._plugins: Dict[str, NodePlugin] = {}

    def register(self, plugin: NodePlugin):
        self._plugins[plugin.get_node_type()] = plugin

    def get_node_class(self, node_type: str) -> Type[Node]:
        if node_type not in self._plugins:
            raise ValueError(f"未知节点类型: {node_type}")
        return self._plugins[node_type].get_node_class()

    def list_plugins(self):
        return list(self._plugins.keys())

# 全局插件注册表
registry = PluginRegistry()
registry.register(CustomSplitPlugin())

# 在 YAML 解析器中使用插件
class PluginAwareWorkflow(Workflow):
    @staticmethod
    def from_yaml(path: str, *, backend=None, plugin_registry=None):
        if plugin_registry is None:
            plugin_registry = registry

        # 加载 YAML 配置
        with open(path, 'r') as f:
            spec = yaml.safe_load(f)

        workflow = Workflow(spec.get('name', 'workflow'), backend=backend)

        # 使用插件创建节点
        for node_id, node_config in spec.get('nodes', {}).items():
            node_type = node_config.get('type')

            if node_type in ['split', 'agent', 'map_agent', 'join']:
                # 内置节点类型
                node = create_builtin_node(node_id, node_config, backend)
            else:
                # 插件节点类型
                node_class = plugin_registry.get_node_class(node_type)
                node = node_class(node_id, **node_config)

            workflow.add(node)

        return workflow
```

这个开发者指南提供了从基础使用到高级扩展的完整开发参考，帮助开发者快速上手并深度定制 Camel-Edge 框架。