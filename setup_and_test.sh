#!/bin/bash
# -*- coding: utf-8 -*-
# Camel-Edge 环境设置和测试脚本

set -e

echo "=== Camel-Edge 环境设置和测试 ==="

# 1. 检查 Python 版本
echo "1. 检查 Python 环境..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 未安装，请先安装 Python 3.8+"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo "✅ Python 版本: $PYTHON_VERSION"

# 2. 安装依赖
echo "2. 安装项目依赖..."
if [ -f "pyproject.toml" ]; then
    echo "使用 pip 安装..."
    pip3 install -e .
    pip3 install -e .[yaml] || echo "⚠️  YAML 依赖安装失败，请手动安装 PyYAML"
else
    echo "❌ 未找到 pyproject.toml 文件"
    exit 1
fi

# 3. 加载环境变量
echo "3. 加载环境变量..."
python3 load_env.py

# 4. 创建必要目录
echo "4. 创建运行目录..."
mkdir -p runs logs config

# 5. 测试后端连接（可选）
echo "5. 测试后端连接..."
read -p "是否测试后端连接？这会消耗少量 API 配额 (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    python3 test_backends.py
else
    echo "跳过后端连接测试"
fi

# 6. 运行演示工作流
echo "6. 运行演示工作流..."
echo "选择后端服务:"
echo "1) Kimi (月之暗面)"
echo "2) 智谱 GLM"
echo "3) Gemini"
echo "4) Null (测试模式，不消耗 API)"
read -p "请选择 (1-4): " -n 1 -r
echo

case $REPLY in
    1)
        BACKEND="kimi"
        echo "使用 Kimi 后端"
        ;;
    2)
        BACKEND="zhipu"
        echo "使用智谱 GLM 后端"
        ;;
    3)
        BACKEND="gemini"
        echo "使用 Gemini 后端"
        ;;
    4)
        BACKEND="null"
        echo "使用 Null 后端（测试模式）"
        ;;
    *)
        echo "无效选择，使用 Null 后端"
        BACKEND="null"
        ;;
esac

# 执行工作流
echo "执行工作流..."
python3 -m camle_edge.cli run demo_workflow.yaml -i demo_input.txt --backend $BACKEND

# 7. 显示结果
echo "7. 查看结果..."
if [ -d "runs" ]; then
    LATEST_RUN=$(ls -t runs | head -n 1)
    if [ -n "$LATEST_RUN" ]; then
        echo "最新运行目录: runs/$LATEST_RUN"
        echo "生成的文件:"
        ls -la "runs/$LATEST_RUN/artifacts/"

        if [ -f "runs/$LATEST_RUN/artifacts/summary.txt" ]; then
            echo -e "\n摘要结果:"
            echo "------------------------"
            cat "runs/$LATEST_RUN/artifacts/summary.txt"
            echo "------------------------"
        fi
    else
        echo "❌ 未找到运行结果"
    fi
else
    echo "❌ runs 目录不存在"
fi

echo -e "\n=== 设置完成 ==="
echo "项目已准备就绪！"
echo ""
echo "常用命令:"
echo "  加载环境变量: python3 load_env.py"
echo "  测试后端连接: python3 test_backends.py"
echo "  预览工作流: python3 -m camle_edge.cli plan workflow.yaml"
echo "  运行工作流: python3 -m camle_edge.cli run workflow.yaml -i input.txt --backend kimi"
echo ""
echo "查看完整文档:"
echo "  用户手册: docs/user-manual.md"
echo "  开发者指南: docs/developer-guide.md"
echo "  技术架构: docs/complete-technical-documentation.md"
echo "  部署指南: docs/deployment-guide.md"