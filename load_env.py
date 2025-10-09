#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
环境变量加载工具
用于从 .env 文件加载 API 密钥等配置
"""

import os
from pathlib import Path
from typing import Dict

def load_env(env_file: str = ".env") -> Dict[str, str]:
    """
    从 .env 文件加载环境变量

    Args:
        env_file: .env 文件路径

    Returns:
        环境变量字典
    """
    env_vars = {}
    env_path = Path(env_file)

    if not env_path.exists():
        print(f"警告: {env_file} 文件不存在")
        return env_vars

    try:
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()

                # 跳过注释和空行
                if not line or line.startswith('#'):
                    continue

                # 解析环境变量
                if '=' in line:
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip()

                    # 移除引号
                    if (value.startswith('"') and value.endswith('"')) or \
                       (value.startswith("'") and value.endswith("'")):
                        value = value[1:-1]

                    env_vars[key] = value
                    os.environ[key] = value

        print(f"已加载 {len(env_vars)} 个环境变量从 {env_file}")
        return env_vars

    except Exception as e:
        print(f"加载 {env_file} 失败: {e}")
        return {}

def check_api_keys() -> Dict[str, bool]:
    """
    检查 API 密钥是否配置

    Returns:
        各服务的 API 密钥状态
    """
    api_status = {
        "Kimi": bool(os.getenv("KIMI_API_KEY")),
        "智谱 GLM": bool(os.getenv("ZHIPU_API_KEY")),
        "Gemini": bool(os.getenv("GEMINI_API_KEY")),
        "OpenAI": bool(os.getenv("OPENAI_API_KEY"))
    }

    return api_status

def setup_environment():
    """
    设置环境变量并验证配置
    """
    print("=== Camel-Edge 环境配置 ===")

    # 加载环境变量
    env_vars = load_env()

    if not env_vars:
        print("未找到有效的环境配置")
        return

    # 检查 API 密钥
    print("\n检查 API 密钥配置:")
    api_status = check_api_keys()

    for service, is_configured in api_status.items():
        status = "✅ 已配置" if is_configured else "❌ 未配置"
        print(f"  {service}: {status}")

    # 显示其他配置
    print(f"\n其他配置:")
    print(f"  运行目录: {os.getenv('CAMEL_EDGE_RUNS_DIR', './runs')}")
    print(f"  日志级别: {os.getenv('CAMEL_EDGE_LOG_LEVEL', 'INFO')}")
    print(f"  最大并发: {os.getenv('MAX_CONCURRENT_REQUESTS', '10')}")

    print("\n环境配置完成!")

if __name__ == "__main__":
    setup_environment()