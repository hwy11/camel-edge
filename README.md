# Camel-Edge

一个面向 CAMEL 智能体生态的轻量级工作流与多智能体编排 Python 框架。

[![Python Version](https://img.shields.io/badge/python-3.8+-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)](https://github.com/your-org/camel-edge)

## ✨ 特性

- **🚀 轻量易用**：最小化配置，快速启动
- **🔧 多模型支持**：统一接口适配 OpenAI、Gemini、智谱、Kimi 等主流 LLM 服务
- **📝 YAML 配置**：声明式工作流定义，易于理解和维护
- **⚡ 并行处理**：支持批量文本并行处理，提升效率
- **📊 可观测性**：完整的运行记录和产物管理
- **🛡️ 生产就绪**：包含完整的部署、监控和安全方案

## 🎯 适用场景

- **文档处理**：长文档拆分、改写、摘要、翻译
- **内容生成**：批量生成问答对、关键词提取、内容优化
- **数据分析**：文本分类、情感分析、实体识别
- **多智能体协作**：自辩、对辩、评审等复杂推理任务

## 🚀 快速开始

### 安装

```bash
# 基础安装
pip install camel-edge

# 包含 YAML 支持
pip install -e .[yaml]
```

### 第一个工作流

1. **创建工作流配置** (`rewrite.yaml`)：

```yaml
name: article_rewrite
default_model: gpt-4o

nodes:
  split:
    type: split
    input_key: text
    chunk_size: 1200
    overlap: 100

  rewrite:
    type: map_agent
    system: |
      你是专业的新媒体写作者，请改写输入段落：
      - 保持事实不变
      - 使用更自然的表达
      - 输出中文，不加解释
    list_key: split
    item_template: "请改写以下段落：\n{item}"

  join:
    type: join
    list_key: rewrite

pipeline: [split, rewrite, join]
```

2. **准备输入文件** (`article.txt`)：

```txt
这是一篇需要改写的长文章内容...
```

3. **执行工作流**：

```bash
# 使用 OpenAI 服务
export OPENAI_API_KEY="your-api-key"
camle run rewrite.yaml -i article.txt --backend openai

# 查看结果
cat runs/*/artifacts/output.txt
```

## 📖 文档

### 用户文档
- [用户使用手册](docs/user-manual.md) - 详细的使用指南和示例
- [快速开始教程](docs/quickstart.md) - 15 分钟上手指南
- [常见问题解答](docs/faq.md) - 常见问题和解决方案

### 开发文档
- [开发者指南](docs/developer-guide.md) - API 参考和扩展开发
- [技术架构文档](docs/complete-technical-documentation.md) - 完整的技术架构说明
- [贡献指南](CONTRIBUTING.md) - 如何参与项目开发

### 运维文档
- [部署与运维指南](docs/deployment-guide.md) - 生产环境部署方案
- [监控与日志](docs/monitoring.md) - 系统监控和日志管理
- [故障排除](docs/troubleshooting.md) - 常见故障诊断和解决

## 🏗️ 项目架构

```
camel-edge/
├── src/camle_edge/           # 核心代码
│   ├── agents.py            # Agent 抽象
│   ├── workflow.py          # 工作流引擎
│   ├── nodes.py             # 节点系统
│   ├── backends/            # 后端适配器
│   │   ├── base.py         # 抽象接口
│   │   ├── openai_compat.py # OpenAI 兼容
│   │   ├── gemini.py       # Google Gemini
│   │   ├── zhipu.py        # 智谱 GLM
│   │   ├── kimi.py         # 月之暗面 Kimi
│   │   └── null.py         # 空实现（测试）
│   ├── runtime.py           # 运行时管理
│   └── cli.py              # 命令行接口
├── examples/                # 示例工作流
├── docs/                   # 文档
└── tests/                  # 测试用例
```

## 🔧 核心 API

### Python SDK

```python
from camle_edge import Agent, Workflow
from camle_edge.backends.openai_compat import OpenAICompatBackend
from camle_edge.nodes import SplitTextNode, MapAgentNode, JoinNode

# 创建后端和智能体
backend = OpenAICompatBackend()
agent = Agent("gpt-4o", system="你是文本处理专家", backend=backend)

# 构建工作流
workflow = Workflow("text_processor", backend=backend)
workflow.add(SplitTextNode("split", chunk_size=1000))
workflow.add(MapAgentNode("process", agent=agent, item_template="处理：{item}"))
workflow.add(JoinNode("join"))

# 执行工作流
result = workflow.run(
    params={"text": "长文本内容..."},
    artifacts={"output.txt": "{result}"}
)

print(f"运行ID: {result.run_id}")
print(f"输出: {result.outputs}")
```

### CLI 工具

```bash
# 预览工作流步骤
camle plan workflow.yaml

# 执行工作流
camle run workflow.yaml -i input.txt --backend openai

# 传递参数
camle run workflow.yaml -p chunk_size=1500 -p model=gpt-4o

# 查看帮助
camle --help
```

## 🔌 支持的后端

| 后端 | 状态 | 环境变量 | 支持模型 |
|------|------|----------|----------|
| OpenAI 兼容 | ✅ | `OPENAI_API_KEY` | GPT-3.5, GPT-4 等 |
| Google Gemini | ✅ | `GEMINI_API_KEY` | Gemini Pro, Gemini Flash |
| 智谱 GLM | ✅ | `ZHIPU_API_KEY` | GLM-4, GLM-3 等 |
| 月之暗面 Kimi | ✅ | `KIMI_API_KEY` | Moonshot-v1 等 |
| Null（测试） | ✅ | - | Mock 响应 |

## 📦 部署方式

### Docker 部署

```bash
# 构建镜像
docker build -t camel-edge .

# 运行容器
docker run -v $(pwd)/workflows:/app/workflows \
           -v $(pwd)/runs:/app/runs \
           -e OPENAI_API_KEY=your-key \
           camel-edge camle run workflow.yaml --backend openai
```

### Kubernetes 部署

```bash
# 部署到 Kubernetes
kubectl apply -f k8s/
```

### 云平台部署

支持 AWS ECS、Google Cloud Run、Azure Container Instances 等云平台部署。

## 🧪 测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_workflow.py

# 生成覆盖率报告
pytest --cov=camle_edge --cov-report=html
```

## 🤝 贡献

我们欢迎各种形式的贡献！请查看 [贡献指南](CONTRIBUTING.md) 了解详细信息。

### 贡献方式

- 🐛 报告 Bug
- 💡 提出新功能建议
- 📝 改进文档
- 🔧 提交代码修复
- ✨ 开发新功能

### 开发流程

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🙏 致谢

- [CAMEL-AI](https://github.com/camel-ai/camel) - 灵感来源和生态支持
- [OpenAI](https://openai.com/) - 强大的语言模型支持
- 所有贡献者和用户的支持

## 📞 联系我们

- 📧 Email: team@camel-edge.org
- 💬 讨论: [GitHub Discussions](https://github.com/your-org/camel-edge/discussions)
- 🐛 问题反馈: [GitHub Issues](https://github.com/your-org/camel-edge/issues)
- 📖 文档: [https://camel-edge.readthedocs.io](https://camel-edge.readthedocs.io)

---

<div align="center">
  <p>Made with ❤️ by the Camel-Edge Team</p>
  <p>如果这个项目对你有帮助，请给我们一个 ⭐️</p>
</div>