#!/usr/bin/env python3
"""
测试 Claude-Qwen 代理服务器
"""

import asyncio
import json
import httpx
from typing import Any, Dict

# 代理服务器地址
PROXY_URL = "http://localhost:8080"


async def test_health_check():
    """测试健康检查端点"""
    print("\n=== 测试健康检查 ===")
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{PROXY_URL}/")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
        return response.status_code == 200


async def test_list_models():
    """测试模型列表"""
    print("\n=== 测试模型列表 ===")
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{PROXY_URL}/models")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
        return response.status_code == 200


async def test_chat_completion():
    """测试非流式对话"""
    print("\n=== 测试非流式对话 ===")
    
    request_data = {
        "model": "claude-3-opus-20240229",
        "messages": [
            {"role": "user", "content": "你好，请用一句话介绍自己。"}
        ],
        "max_tokens": 100,
        "temperature": 0.7,
        "stream": False
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            print(f"Request: {json.dumps(request_data, indent=2, ensure_ascii=False)}")
            response = await client.post(
                f"{PROXY_URL}/messages",
                json=request_data,
                headers={"Content-Type": "application/json"}
            )
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"Response: {json.dumps(result, indent=2, ensure_ascii=False)}")
                
                # 提取并显示助手的回复
                if "content" in result and len(result["content"]) > 0:
                    assistant_text = result["content"][0].get("text", "")
                    print(f"\n助手回复: {assistant_text}")
                
                return True
            else:
                print(f"Error: {response.text}")
                return False
                
        except Exception as e:
            print(f"Error: {e}")
            return False


async def test_stream_chat():
    """测试流式对话"""
    print("\n=== 测试流式对话 ===")
    
    request_data = {
        "model": "claude-3-sonnet-20240229",
        "messages": [
            {"role": "user", "content": "写一首关于编程的短诗，四行即可。"}
        ],
        "max_tokens": 200,
        "temperature": 0.8,
        "stream": True
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            print(f"Request: {json.dumps(request_data, indent=2, ensure_ascii=False)}")
            print("\n流式响应:")
            
            full_text = ""
            async with client.stream(
                "POST",
                f"{PROXY_URL}/messages",
                json=request_data,
                headers={"Content-Type": "application/json"}
            ) as response:
                print(f"Status: {response.status_code}")
                
                if response.status_code == 200:
                    async for line in response.aiter_lines():
                        if line.startswith("data: "):
                            try:
                                data = json.loads(line[6:])
                                if data.get("type") == "content_block_delta":
                                    text = data.get("delta", {}).get("text", "")
                                    full_text += text
                                    print(text, end="", flush=True)
                            except json.JSONDecodeError:
                                pass
                    
                    print(f"\n\n完整响应: {full_text}")
                    return True
                else:
                    print(f"Error: {response.text}")
                    return False
                    
        except Exception as e:
            print(f"Error: {e}")
            return False


async def test_complex_conversation():
    """测试复杂对话（多轮对话）"""
    print("\n=== 测试多轮对话 ===")
    
    request_data = {
        "model": "claude-3-haiku-20240307",
        "messages": [
            {"role": "user", "content": "记住数字：42"},
            {"role": "assistant", "content": "好的，我已经记住数字 42 了。"},
            {"role": "user", "content": "刚才我告诉你的数字是什么？"}
        ],
        "max_tokens": 100,
        "temperature": 0.5,
        "stream": False
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            print(f"Request: {json.dumps(request_data, indent=2, ensure_ascii=False)}")
            response = await client.post(
                f"{PROXY_URL}/messages",
                json=request_data,
                headers={"Content-Type": "application/json"}
            )
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                if "content" in result and len(result["content"]) > 0:
                    assistant_text = result["content"][0].get("text", "")
                    print(f"\n助手回复: {assistant_text}")
                    # 检查是否正确记住了数字
                    return "42" in assistant_text
            else:
                print(f"Error: {response.text}")
                return False
                
        except Exception as e:
            print(f"Error: {e}")
            return False


async def test_with_system_prompt():
    """测试带系统提示的对话"""
    print("\n=== 测试系统提示 ===")
    
    request_data = {
        "model": "claude-3-opus-20240229",
        "system": "你是一个专业的Python程序员，总是用Python代码示例来回答问题。",
        "messages": [
            {"role": "user", "content": "如何反转一个列表？"}
        ],
        "max_tokens": 200,
        "temperature": 0.5,
        "stream": False
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            print(f"Request: {json.dumps(request_data, indent=2, ensure_ascii=False)}")
            response = await client.post(
                f"{PROXY_URL}/messages",
                json=request_data,
                headers={"Content-Type": "application/json"}
            )
            print(f"Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                if "content" in result and len(result["content"]) > 0:
                    assistant_text = result["content"][0].get("text", "")
                    print(f"\n助手回复: {assistant_text}")
                    # 检查是否包含Python代码
                    return "python" in assistant_text.lower() or "```" in assistant_text
            else:
                print(f"Error: {response.text}")
                return False
                
        except Exception as e:
            print(f"Error: {e}")
            return False


async def run_all_tests():
    """运行所有测试"""
    print("=" * 50)
    print("Claude-Qwen 代理服务器测试")
    print("=" * 50)
    
    results = {}
    
    # 基础测试
    results["健康检查"] = await test_health_check()
    results["模型列表"] = await test_list_models()
    
    # 核心功能测试
    results["非流式对话"] = await test_chat_completion()
    results["流式对话"] = await test_stream_chat()
    results["多轮对话"] = await test_complex_conversation()
    results["系统提示"] = await test_with_system_prompt()
    
    # 显示测试结果
    print("\n" + "=" * 50)
    print("测试结果总结")
    print("=" * 50)
    
    for test_name, passed in results.items():
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{test_name}: {status}")
    
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    print(f"\n总计: {passed}/{total} 测试通过")
    
    return all(results.values())


async def quick_test():
    """快速测试（只测试基本功能）"""
    print("=" * 50)
    print("快速测试")
    print("=" * 50)
    
    # 健康检查
    health_ok = await test_health_check()
    if not health_ok:
        print("\n❌ 代理服务器未运行，请先启动服务器")
        print("运行命令: python proxy_server.py")
        return False
    
    # 简单对话测试
    chat_ok = await test_chat_completion()
    
    if chat_ok:
        print("\n✅ 基础功能测试通过！")
        print("代理服务器正常工作")
    else:
        print("\n❌ 对话测试失败")
        print("请检查:")
        print("1. Qwen3 服务是否运行")
        print("2. 网络连接是否正常")
        print("3. 配置是否正确")
    
    return chat_ok


if __name__ == "__main__":
    import sys
    
    # 选择测试模式
    if len(sys.argv) > 1:
        if sys.argv[1] == "full":
            # 完整测试
            asyncio.run(run_all_tests())
        elif sys.argv[1] == "stream":
            # 只测试流式
            asyncio.run(test_stream_chat())
        elif sys.argv[1] == "chat":
            # 只测试对话
            asyncio.run(test_chat_completion())
        else:
            print("用法: python test_proxy.py [quick|full|stream|chat]")
    else:
        # 默认快速测试
        asyncio.run(quick_test())