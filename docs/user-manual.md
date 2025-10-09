# Camel-Edge 用户手册

## 目录
1. [快速开始](#1-快速开始)
2. [基础概念](#2-基础概念)
3. [安装指南](#3-安装指南)
4. [CLI 使用指南](#4-cli-使用指南)
5. [YAML 工作流配置](#5-yaml-工作流配置)
6. [常见使用场景](#6-常见使用场景)
7. [故障排除](#7-故障排除)
8. [最佳实践](#8-最佳实践)

## 1. 快速开始

### 1.1 什么是 Camel-Edge？

Camel-Edge 是一个轻量级的工作流编排工具，专门用于处理文本相关的 AI 任务。它可以帮你：

- **拆分长文本**：将大文档分成小块处理
- **批量处理**：对多段文本并行应用相同的处理逻辑
- **结果整合**：将处理结果重新组合
- **多模型支持**：支持 OpenAI、Gemini、智谱、Kimi 等主流 AI 服务

### 1.2 第一个示例

假设你有一篇长文章需要改写，只需要几个简单步骤：

**步骤 1：创建工作流配置文件**
```yaml
# rewrite.yaml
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
    sep: "\n\n"

pipeline: [split, rewrite, join]
```

**步骤 2：准备输入文件**
```txt
# article.txt
这是一篇很长的文章，包含多个段落...
（这里是你的文章内容）
```

**步骤 3：执行工作流**
```bash
# 使用默认的空后端（用于测试）
camle run rewrite.yaml -i article.txt

# 使用真实的 OpenAI 服务
export OPENAI_API_KEY="your-api-key"
camle run rewrite.yaml -i article.txt --backend openai
```

**步骤 4：查看结果**
```bash
# 结果保存在 runs/<时间戳>/artifacts/output.txt
cat runs/*/artifacts/output.txt
```

## 2. 基础概念

### 2.1 工作流 (Workflow)
工作流是一个处理流程的定义，包含多个处理步骤（节点）。

### 2.2 节点 (Node)
节点是工作流中的基本处理单元，有四种类型：

- **split**：文本分割节点
- **agent**：单段处理节点
- **map_agent**：批量处理节点
- **join**：结果拼接节点

### 2.3 上下文 (Context)
上下文是在工作流执行过程中传递的数据容器，每个节点可以从上下文读取数据，也可以将结果写入上下文。

### 2.4 后端 (Backend)
后端负责与具体的 AI 服务通信，支持多种 AI 服务提供商。

## 3. 安装指南

### 3.1 系统要求
- Python 3.8 或更高版本
- 网络连接（使用真实 AI 服务时）

### 3.2 安装步骤

**使用 pip 安装：**
```bash
pip install camel-edge
```

**从源码安装：**
```bash
git clone <repository-url>
cd camel-edge
pip install -e .
```

**安装 YAML 支持：**
```bash
pip install -e .[yaml]
```

### 3.3 验证安装
```bash
camle --help
```

如果看到帮助信息，说明安装成功。

## 4. CLI 使用指南

### 4.1 基本命令格式
```bash
camle <command> [options]
```

### 4.2 主要命令

#### 4.2.1 run - 执行工作流
```bash
camle run <workflow_file> [options]
```

**常用选项：**
- `-i, --input`：输入文件路径
- `-p, --param`：传递参数（可重复使用）
- `--backend`：选择 AI 后端（null/openai/gemini/zhipu/kimi）

**示例：**
```bash
# 基本用法
camle run workflow.yaml -i input.txt

# 传递参数
camle run workflow.yaml -i input.txt -p chunk_size=1500 -p model=gpt-4o

# 指定后端
camle run workflow.yaml -i input.txt --backend openai
```

#### 4.2.2 plan - 预览执行步骤
```bash
camle plan <workflow_file> [options]
```

**示例：**
```bash
camle plan workflow.yaml
```

输出示例：
```json
{
  "workflow": "article_rewrite",
  "steps": ["split", "rewrite", "join"]
}
```

### 4.3 后端配置

#### 4.3.1 OpenAI 兼容服务
```bash
export OPENAI_API_KEY="your-api-key"
export OPENAI_BASE_URL="https://api.openai.com"  # 可选
camle run workflow.yaml --backend openai
```

#### 4.3.2 Google Gemini
```bash
export GEMINI_API_KEY="your-api-key"
camle run workflow.yaml --backend gemini
```

#### 4.3.3 智谱 GLM
```bash
export ZHIPU_API_KEY="your-api-key"
camle run workflow.yaml --backend zhipu
```

#### 4.3.4 月之暗面 Kimi
```bash
export KIMI_API_KEY="your-api-key"
camle run workflow.yaml --backend kimi
```

#### 4.3.5 Null 后端（测试用）
```bash
camle run workflow.yaml --backend null
```

## 5. YAML 工作流配置

### 5.1 基本结构
```yaml
name: workflow_name          # 工作流名称
version: 0.1                 # 版本号
default_model: gpt-4o        # 默认模型
system: |                    # 默认系统提示词
  全局系统提示词

nodes:                       # 节点定义
  node1:
    type: node_type
    # 节点配置

pipeline: [node1, node2]     # 执行顺序（可选）
```

### 5.2 节点类型详解

#### 5.2.1 文本分割节点 (split)
将长文本分割成较小的块。

```yaml
split_text:
  type: split
  input_key: text            # 输入字段名
  chunk_size: 1200           # 每块大小（字符数）
  overlap: 100               # 重叠字符数
```

**输出：**
```python
ctx["split_text"] = {
    "chunks": ["文本块1", "文本块2", ...],
    "count": 3
}
```

#### 5.2.2 单段处理节点 (agent)
对单个文本进行处理。

```yaml
process_text:
  type: agent
  model: gpt-4o              # 模型（可选）
  system: |                  # 系统提示词（可选）
    你是专业的文本处理助手
  input_key: text            # 输入字段
  template: |                # 提示词模板（可选）
    请处理以下文本：
    {input}
```

**输出：**
```python
ctx["process_text"] = {
    "text": "处理后的文本",
    "usage": {"tokens": 100},
    "raw": {...}
}
```

#### 5.2.3 批量处理节点 (map_agent)
对列表中的每个项目应用相同的处理逻辑。

```yaml
batch_process:
  type: map_agent
  model: gpt-4o              # 模型
  system: |                  # 系统提示词
    你擅长提取要点
  list_key: chunks           # 列表输入字段
  item_template: |           # 单项处理模板
    提取以下文本的要点：
    {item}
```

**输出：**
```python
ctx["batch_process"] = {
    "items": ["要点1", "要点2", ...],
    "count": 3
}
```

#### 5.2.4 结果拼接节点 (join)
将多个文本片段拼接成一个完整的文本。

```yaml
join_results:
  type: join
  list_key: items            # 列表输入字段
  sep: "\n\n"                # 拼接分隔符
```

**输出：**
```python
ctx["join_results"] = {
    "text": "拼接后的完整文本"
}
```

### 5.3 模板语法

在 `template` 和 `item_template` 中可以使用以下变量：

- `{input}`：输入数据
- `{item}`：当前处理的项目（仅 map_agent）
- `{index}`：项目索引（仅 map_agent，从 0 开始）
- 上下文中的任何其他变量

**示例：**
```yaml
process_with_context:
  type: agent
  input_key: text
  template: |
    原文：{input}

    上下文信息：{context_info}

    请基于以上信息生成摘要：
```

## 6. 常见使用场景

### 6.1 文章改写

**场景**：将一篇长文章改写成更易读的版本。

```yaml
name: article_rewrite
default_model: gpt-4o

nodes:
  split:
    type: split
    input_key: text
    chunk_size: 1000
    overlap: 100

  rewrite:
    type: map_agent
    system: |
      你是专业的新媒体编辑，请改写输入段落：
      - 保持核心事实不变
      - 使用更口语化的表达
      - 短句为主，提高可读性
      - 不要添加解释性文字
    list_key: split
    item_template: "请改写以下段落：\n{item}"

  join:
    type: join
    list_key: rewrite

pipeline: [split, rewrite, join]
```

**使用方法：**
```bash
camle run rewrite.yaml -i article.txt --backend openai
```

### 6.2 文档摘要

**场景**：生成长文档的摘要。

```yaml
name: document_summary
default_model: gpt-4o

nodes:
  split:
    type: split
    input_key: document
    chunk_size: 1500
    overlap: 200

  extract_points:
    type: map_agent
    system: |
      提取文本的核心要点，每点不超过20字
    list_key: split
    item_template: |
      提取以下文本的核心要点：
      {item}

  summarize:
    type: agent
    system: |
      基于要点生成简洁摘要，不超过200字
    input_key: extract_points
    template: |
      基于以下要点生成摘要：
      {input}

pipeline: [split, extract_points, summarize]
```

### 6.3 批量翻译

**场景**：将多个段落翻译成英文。

```yaml
name: batch_translate
default_model: gpt-4o

nodes:
  split_paragraphs:
    type: split
    input_key: text
    chunk_size: 800
    overlap: 50

  translate:
    type: map_agent
    system: |
      你是专业的翻译，将中文翻译成英文：
      - 保持原文语气和风格
      - 确保翻译准确自然
      - 只输出翻译结果
    list_key: split_paragraphs
    item_template: "翻译成英文：\n{item}"

  join_translation:
    type: join
    list_key: translate
    sep: "\n\n"

pipeline: [split_paragraphs, translate, join_translation]
```

### 6.4 关键词提取

**场景**：从文档中提取关键词。

```yaml
name: keyword_extraction
default_model: gpt-4o

nodes:
  split:
    type: split
    input_key: text
    chunk_size: 1000
    overlap: 100

  extract_keywords:
    type: map_agent
    system: |
      从文本中提取5-8个关键词，用逗号分隔
    list_key: split
    item_template: |
      提取关键词：
      {item}

  merge_keywords:
    type: agent
    system: |
      合并和去重关键词，选择最重要的10个
    input_key: extract_keywords
    template: |
      合并以下关键词列表：
      {input}

pipeline: [split, extract_keywords, merge_keywords]
```

### 6.5 问答对生成

**场景**：基于文档内容生成问答对。

```yaml
name: qa_generation
default_model: gpt-4o

nodes:
  split:
    type: split
    input_key: content
    chunk_size: 1200
    overlap: 150

  generate_qa:
    type: map_agent
    system: |
      基于文本生成3-5个问答对：
      - 问题要有意义且可回答
      - 答案要准确简洁
      - 格式：Q: 问题\nA: 答案
    list_key: split
    item_template: |
      基于以下文本生成问答对：
      {item}

  combine_qa:
    type: join
    list_key: generate_qa
    sep: "\n\n"

pipeline: [split, generate_qa, combine_qa]
```

## 7. 故障排除

### 7.1 常见错误及解决方案

#### 错误 1：`ValueError: 缺少输入字段: text`
**原因**：工作流需要名为 `text` 的输入，但没有提供。

**解决方案**：
```bash
# 方法 1：使用 -i 参数指定文件
camle run workflow.yaml -i input.txt

# 方法 2：使用 -p 参数直接传递
camle run workflow.yaml -p text="这是输入文本"
```

#### 错误 2：`RuntimeError: Agent.backend is not set`
**原因**：使用了需要真实 AI 服务的后端，但没有配置 API 密钥。

**解决方案**：
```bash
# 检查环境变量
echo $OPENAI_API_KEY

# 设置正确的环境变量
export OPENAI_API_KEY="your-api-key"

# 或者使用 null 后端测试
camle run workflow.yaml --backend null
```

#### 错误 3：`PyYAML is required`
**原因**：没有安装 YAML 支持。

**解决方案**：
```bash
pip install -e .[yaml]
# 或者
pip install PyYAML
```

#### 错误 4：处理时间过长
**原因**：文本太长或 chunk_size 设置不当。

**解决方案**：
```yaml
# 调整分块大小
split:
  type: split
  chunk_size: 500  # 减小分块大小
  overlap: 50
```

#### 错误 5：内存不足
**原因**：处理非常大的文件时内存占用过高。

**解决方案**：
1. 减小 chunk_size
2. 分批处理文件
3. 使用更强的硬件

### 7.2 调试技巧

#### 7.2.1 使用 plan 命令检查流程
```bash
camle plan workflow.yaml
```

#### 7.2.2 使用 null 后端测试逻辑
```bash
camle run workflow.yaml -i test.txt --backend null
```

#### 7.2.3 检查中间结果
在工作流中添加检查节点：
```yaml
debug_check:
  type: agent
  system: "输出当前上下文信息用于调试"
  input_key: split
  template: "当前数据：{input}"
```

### 7.3 性能优化建议

1. **合理设置 chunk_size**：
   - 太小：增加 API 调用次数
   - 太大：单次处理时间长
   - 推荐：1000-2000 字符

2. **适当设置 overlap**：
   - 确保上下文连续性
   - 推荐：100-200 字符

3. **选择合适的模型**：
   - 简单任务：使用较小的模型
   - 复杂任务：使用更强的模型

## 8. 最佳实践

### 8.1 工作流设计原则

1. **明确输入输出**：清楚每个节点的输入来源和输出去向
2. **合理分块**：根据文本内容和处理需求调整分块策略
3. **模板优化**：精心设计提示词模板以获得最佳效果
4. **错误处理**：预期可能的错误并设计恢复策略

### 8.2 提示词工程技巧

#### 8.2.1 系统提示词设计
```yaml
system: |
  你是专业的{角色}。

  任务要求：
  - 要求1
  - 要求2
  - 要求3

  输出格式：
  - 格式要求1
  - 格式要求2
```

#### 8.2.2 用户提示词模板
```yaml
template: |
  背景信息：{context}

  处理对象：{input}

  具体要求：
  1. 要求1
  2. 要求2

  请按照要求处理以上内容。
```

### 8.3 成本控制

1. **选择合适的模型**：
   - 测试阶段：使用免费或便宜的模型
   - 生产环境：根据需求选择性价比高的模型

2. **优化文本处理**：
   - 预处理去除无关内容
   - 合理设置分块大小
   - 避免重复处理

3. **监控使用量**：
   - 定期检查 API 使用统计
   - 设置使用量限制

### 8.4 安全注意事项

1. **API 密钥管理**：
   - 不要在代码中硬编码 API 密钥
   - 使用环境变量存储密钥
   - 定期轮换密钥

2. **数据隐私**：
   - 敏感数据使用本地部署的模型
   - 了解 AI 服务商的数据处理政策
   - 必要时对数据进行脱敏处理

3. **输入验证**：
   - 检查输入文件大小
   - 过滤恶意内容
   - 限制处理频率

### 8.5 扩展使用

#### 8.5.1 批量处理多个文件
```bash
# 使用 shell 脚本批量处理
for file in input/*.txt; do
    camle run workflow.yaml -i "$file" --backend openai
done
```

#### 8.5.2 自定义输出格式
```yaml
# 在工作流中指定多个输出文件
artifacts:
  summary.txt: "{result}"
  metadata.json: |
    {
      "timestamp": "{run_id}",
      "model": "{default_model}"
    }
```

#### 8.5.3 条件处理
```yaml
# 通过模板实现简单的条件逻辑
conditional_process:
  type: agent
  input_key: text
  template: |
    {% if text|length > 1000 %}
    请详细分析以下长文本：
    {% else %}
    请简要概括以下短文本：
    {% endif %}

    {text}
```

---

本用户手册涵盖了 Camel-Edge 的主要功能和使用方法。如需更多技术细节，请参考《开发者指南》和《技术架构文档》。如有问题，请通过 GitHub Issues 反馈。