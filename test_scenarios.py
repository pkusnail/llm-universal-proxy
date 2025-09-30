#!/usr/bin/env python3
"""
Test scenarios for LLM Universal Proxy
Tests bidirectional translation between different LLM APIs
"""

import os
import asyncio
import json
from typing import Dict, Any
import httpx
from dotenv import load_dotenv

load_dotenv()

# Test configuration
PROXY_URL = "http://localhost:8000"


async def test_claude_code_to_gpt():
    """Test 1: Claude Code calling GPT-4 (Anthropic format → OpenAI backend)"""
    print("\n" + "="*60)
    print("Test 1: Claude Code → GPT-4")
    print("Testing Anthropic API format with OpenAI backend")
    print("="*60)
    
    # This mimics what Claude Code sends
    anthropic_request = {
        "model": "claude-3-opus-20240229",  # Claude Code sends this
        "messages": [
            {"role": "user", "content": "What is 2+2? Reply in one word only."}
        ],
        "max_tokens": 100,
        "temperature": 0.7,
        "stream": False
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(
                f"{PROXY_URL}/v1/messages",
                json=anthropic_request,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            
            result = response.json()
            print(f"✅ Success! Response from GPT via Anthropic format:")
            print(f"Model used: {result.get('model', 'unknown')}")
            
            # Extract content
            if isinstance(result.get("content"), list):
                content = result["content"][0].get("text", "")
            else:
                content = result.get("content", "")
            
            print(f"Response: {content}")
            return True
            
        except Exception as e:
            print(f"❌ Error: {e}")
            return False


async def test_openai_sdk_to_claude():
    """Test 2: OpenAI SDK/Codex calling Claude (OpenAI format → Anthropic backend)"""
    print("\n" + "="*60)
    print("Test 2: OpenAI SDK/Codex → Claude")
    print("Testing OpenAI API format with Anthropic backend")
    print("="*60)
    
    # This mimics what OpenAI SDK sends
    openai_request = {
        "model": "gpt-4-turbo-preview",  # OpenAI SDK sends this
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "What is the capital of France? Reply in one word."}
        ],
        "max_tokens": 100,
        "temperature": 0.7,
        "stream": False
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(
                f"{PROXY_URL}/v1/chat/completions",
                json=openai_request,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            
            result = response.json()
            print(f"✅ Success! Response from Claude via OpenAI format:")
            print(f"Model used: {result.get('model', 'unknown')}")
            
            # Extract content
            choices = result.get("choices", [])
            if choices:
                content = choices[0].get("message", {}).get("content", "")
                print(f"Response: {content}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error: {e}")
            return False


async def test_streaming_anthropic_to_openai():
    """Test 3: Streaming - Claude Code to GPT with streaming"""
    print("\n" + "="*60)
    print("Test 3: Streaming - Claude Code → GPT")
    print("Testing Anthropic streaming with OpenAI backend")
    print("="*60)
    
    anthropic_request = {
        "model": "claude-3-opus-20240229",
        "messages": [
            {"role": "user", "content": "Count from 1 to 5 slowly."}
        ],
        "max_tokens": 100,
        "temperature": 0.7,
        "stream": True  # Enable streaming
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(
                f"{PROXY_URL}/v1/messages",
                json=anthropic_request,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            
            print("✅ Streaming response:")
            content = ""
            
            async for line in response.aiter_lines():
                if line.startswith("data:"):
                    try:
                        data = json.loads(line[5:].strip())
                        if data.get("type") == "content_block_delta":
                            delta = data.get("delta", {})
                            if delta.get("type") == "text_delta":
                                text = delta.get("text", "")
                                print(text, end="", flush=True)
                                content += text
                    except:
                        pass
            
            print("\n✅ Streaming completed")
            return True
            
        except Exception as e:
            print(f"❌ Error: {e}")
            return False


async def test_streaming_openai_to_anthropic():
    """Test 4: Streaming - OpenAI SDK to Claude with streaming"""
    print("\n" + "="*60)
    print("Test 4: Streaming - OpenAI SDK → Claude")
    print("Testing OpenAI streaming with Anthropic backend")
    print("="*60)
    
    openai_request = {
        "model": "gpt-4-turbo-preview",
        "messages": [
            {"role": "user", "content": "List 3 colors, one per line."}
        ],
        "max_tokens": 100,
        "temperature": 0.7,
        "stream": True  # Enable streaming
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(
                f"{PROXY_URL}/v1/chat/completions",
                json=openai_request,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            
            print("✅ Streaming response:")
            content = ""
            
            async for line in response.aiter_lines():
                if line.startswith("data:"):
                    chunk = line[5:].strip()
                    if chunk == "[DONE]":
                        break
                    try:
                        data = json.loads(chunk)
                        choices = data.get("choices", [])
                        if choices:
                            delta = choices[0].get("delta", {})
                            if "content" in delta:
                                text = delta["content"]
                                print(text, end="", flush=True)
                                content += text
                    except:
                        pass
            
            print("\n✅ Streaming completed")
            return True
            
        except Exception as e:
            print(f"❌ Error: {e}")
            return False


async def check_proxy_health():
    """Check if proxy is running and configured"""
    print("\n" + "="*60)
    print("Checking Proxy Health")
    print("="*60)
    
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            response = await client.get(f"{PROXY_URL}/")
            response.raise_for_status()
            
            health = response.json()
            print(f"✅ Proxy is running")
            print(f"Version: {health.get('version', 'unknown')}")
            print(f"Target Provider: {health.get('target_provider', 'unknown')}")
            
            providers = health.get('providers', {})
            print("\nConfigured Providers:")
            for provider, configured in providers.items():
                status = "✅" if configured else "❌"
                print(f"  {status} {provider}")
            
            return True
            
        except Exception as e:
            print(f"❌ Proxy not reachable: {e}")
            print(f"Make sure the proxy is running on {PROXY_URL}")
            return False


async def main():
    """Run all tests"""
    print("\n🚀 LLM Universal Proxy Test Suite")
    print("Testing bidirectional API translation")
    
    # Check proxy health first
    if not await check_proxy_health():
        print("\n⚠️  Please start the proxy first:")
        print("  python universal_proxy.py")
        return
    
    # Get test selection from environment or run all
    test_mode = os.getenv("TEST_MODE", "all")
    
    results = {}
    
    if test_mode in ["all", "claude_to_gpt"]:
        results["Claude → GPT"] = await test_claude_code_to_gpt()
    
    if test_mode in ["all", "openai_to_claude"]:
        results["OpenAI → Claude"] = await test_openai_sdk_to_claude()
    
    if test_mode in ["all", "streaming"]:
        results["Streaming Anthropic → OpenAI"] = await test_streaming_anthropic_to_openai()
        results["Streaming OpenAI → Anthropic"] = await test_streaming_openai_to_anthropic()
    
    # Print summary
    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)
    
    for test_name, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{test_name}: {status}")
    
    all_passed = all(results.values())
    if all_passed:
        print("\n🎉 All tests passed!")
    else:
        print("\n⚠️  Some tests failed. Check configuration.")


if __name__ == "__main__":
    asyncio.run(main())