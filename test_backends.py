#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试后端连接
验证各 AI 服务的 API 密钥是否有效
"""

import os
import sys
import signal
sys.path.insert(0, 'src')

from camle_edge.backends.kimi import KimiBackend
from camle_edge.backends.zhipu import ZhipuBackend
from camle_edge.backends.gemini import GeminiBackend
from load_env import setup_environment

class TimeoutError(Exception):
    pass

def timeout_handler(signum, frame):
    raise TimeoutError("操作超时")

def test_backend(backend_name, backend_class, default_model="gpt-4o", timeout=30):
    """
    测试单个后端连接

    Args:
        backend_name: 后端名称
        backend_class: 后端类
        default_model: 默认模型名称
        timeout: 超时时间（秒）
    """
    print(f"\n--- 测试 {backend_name} ---")

    def _test():
        try:
            # 创建后端实例
            backend = backend_class()

            # 发送测试消息
            messages = [
                {"role": "user", "content": "请回复 '测试成功'"}
            ]

            response = backend.chat(
                messages=messages,
                model=default_model,
                temperature=0.1,
                max_tokens=50
            )

            print(f"✅ {backend_name} 连接成功")
            print(f"   响应: {response.get('text', '')[:50]}...")

            if 'usage' in response:
                print(f"   Token 使用: {response['usage']}")

            return True

        except (ConnectionError, RuntimeError) as e:
            print(f"❌ {backend_name} 连接失败")
            print(f"   错误: {str(e)}")
            return False
        except Exception as e:
            print(f"❌ {backend_name} 连接失败")
            print(f"   意外错误: {str(e)}")
            return False

    try:
        # 设置超时
        old_handler = signal.signal(signal.SIGALRM, timeout_handler)
        signal.alarm(timeout)

        result = _test()

        # 取消超时
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old_handler)

        return result

    except TimeoutError:
        print(f"❌ {backend_name} 连接超时 ({timeout}秒)")
        return False
    except Exception as e:
        print(f"❌ {backend_name} 测试失败: {str(e)}")
        return False

def main():
    """
    主测试函数
    """
    print("=== Camel-Edge 后端连接测试 ===")

    # 首先加载环境变量
    try:
        setup_environment()
    except Exception as e:
        print(f"加载环境变量失败: {e}")

    # 测试各个后端
    results = {}

    # 测试 Kimi
    if os.getenv("KIMI_API_KEY"):
        results['Kimi'] = test_backend("Kimi", KimiBackend, "moonshot-v1-8k")

    # 测试智谱
    if os.getenv("ZHIPU_API_KEY"):
        results['智谱 GLM'] = test_backend("智谱 GLM", ZhipuBackend, "glm-4")

    # 测试 Gemini
    if os.getenv("GEMINI_API_KEY"):
        results['Gemini'] = test_backend("Gemini", GeminiBackend, "gemini-1.5-flash")

    # 总结测试结果
    print(f"\n=== 测试总结 ===")
    total = len(results)
    success = sum(results.values())

    for backend, is_success in results.items():
        status = "✅ 成功" if is_success else "❌ 失败"
        print(f"{backend}: {status}")

    print(f"\n总计: {success}/{total} 个后端可用")

    if success == total and total > 0:
        print("🎉 所有后端连接正常!")
    elif success > 0:
        print("⚠️  部分后端可用")
    else:
        print("⚠️  没有可用的后端，请检查 API 密钥配置")

if __name__ == "__main__":
    main()