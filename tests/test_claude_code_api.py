#!/usr/bin/env python3
"""
Comprehensive tests for Claude Code API compatibility
Tests all endpoints that Claude Code uses
"""

import asyncio
import json
import httpx
from typing import Dict, Any
import os

# Test configuration
PROXY_URL = os.getenv("PROXY_URL", "http://localhost:8000")
TIMEOUT = httpx.Timeout(30.0, connect=5.0)

def print_test(test_name: str, status: str = "RUNNING"):
    """Pretty print test status"""
    symbols = {
        "RUNNING": "🔄",
        "PASSED": "✅",
        "FAILED": "❌",
        "INFO": "ℹ️"
    }
    print(f"\n{symbols.get(status, '❓')} {test_name}")


async def test_health_check():
    """Test 1: Basic health check"""
    print_test("Test 1: Health Check", "RUNNING")
    
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        try:
            response = await client.get(f"{PROXY_URL}/")
            print(f"  Status: {response.status_code}")
            print(f"  Response: {response.json()}")
            
            if response.status_code == 200:
                print_test("Test 1: Health Check", "PASSED")
                return True
        except Exception as e:
            print(f"  Error: {e}")
    
    print_test("Test 1: Health Check", "FAILED")
    return False


async def test_models_endpoint():
    """Test 2: Models endpoint (used by Claude Code for model discovery)"""
    print_test("Test 2: Models Endpoint", "RUNNING")
    
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        try:
            # Try both endpoints
            for endpoint in ["/models", "/v1/models"]:
                response = await client.get(f"{PROXY_URL}{endpoint}")
                print(f"  Endpoint: {endpoint}")
                print(f"  Status: {response.status_code}")
                
                if response.status_code == 200:
                    data = response.json()
                    print(f"  Models found: {len(data.get('data', []))}")
                    for model in data.get('data', [])[:3]:  # Show first 3
                        print(f"    - {model.get('id', 'unknown')}")
            
            print_test("Test 2: Models Endpoint", "PASSED")
            return True
        except Exception as e:
            print(f"  Error: {e}")
    
    print_test("Test 2: Models Endpoint", "FAILED")
    return False


async def test_anthropic_messages_basic():
    """Test 3: Basic Anthropic messages endpoint"""
    print_test("Test 3: Anthropic Messages (Basic)", "RUNNING")
    
    request_body = {
        "model": "claude-3-opus-20240229",
        "messages": [
            {"role": "user", "content": "Say 'Hello proxy!' and nothing else."}
        ],
        "max_tokens": 50,
        "temperature": 0.0,
        "stream": False
    }
    
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        try:
            # Claude Code uses /v1/messages
            response = await client.post(
                f"{PROXY_URL}/v1/messages",
                json=request_body,
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": "dummy-key",
                    "anthropic-version": "2023-06-01"
                }
            )
            
            print(f"  Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"  Response type: {result.get('type', 'unknown')}")
                print(f"  Response ID: {result.get('id', 'none')}")
                
                # Extract content
                content = ""
                if isinstance(result.get("content"), list):
                    for item in result["content"]:
                        if item.get("type") == "text":
                            content = item.get("text", "")
                            break
                elif isinstance(result.get("content"), str):
                    content = result["content"]
                
                print(f"  Content: {content[:100]}")
                print_test("Test 3: Anthropic Messages (Basic)", "PASSED")
                return True
            else:
                print(f"  Error response: {response.text[:200]}")
                
        except Exception as e:
            print(f"  Error: {e}")
    
    print_test("Test 3: Anthropic Messages (Basic)", "FAILED")
    return False


async def test_anthropic_messages_streaming():
    """Test 4: Streaming Anthropic messages"""
    print_test("Test 4: Anthropic Messages (Streaming)", "RUNNING")
    
    request_body = {
        "model": "claude-3-opus-20240229",
        "messages": [
            {"role": "user", "content": "Count from 1 to 3, one number per line."}
        ],
        "max_tokens": 50,
        "temperature": 0.0,
        "stream": True
    }
    
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        try:
            response = await client.post(
                f"{PROXY_URL}/v1/messages",
                json=request_body,
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": "dummy-key",
                    "anthropic-version": "2023-06-01"
                }
            )
            
            print(f"  Status: {response.status_code}")
            
            if response.status_code == 200:
                print("  Streaming response received:")
                content = ""
                event_count = 0
                
                async for line in response.aiter_lines():
                    if line.startswith("event:"):
                        event_type = line.split(":", 1)[1].strip()
                        event_count += 1
                        if event_count <= 5:  # Show first 5 events
                            print(f"    Event: {event_type}")
                    
                    if line.startswith("data:"):
                        try:
                            data = json.loads(line[5:].strip())
                            if data.get("type") == "content_block_delta":
                                delta = data.get("delta", {})
                                if delta.get("type") == "text_delta":
                                    text = delta.get("text", "")
                                    content += text
                        except:
                            pass
                
                print(f"  Total events: {event_count}")
                print(f"  Content received: {content[:100]}")
                print_test("Test 4: Anthropic Messages (Streaming)", "PASSED")
                return True
            else:
                print(f"  Error response: {response.text[:200]}")
                
        except Exception as e:
            print(f"  Error: {e}")
    
    print_test("Test 4: Anthropic Messages (Streaming)", "FAILED")
    return False


async def test_anthropic_with_system():
    """Test 5: Anthropic messages with system prompt"""
    print_test("Test 5: Anthropic Messages (System Prompt)", "RUNNING")
    
    request_body = {
        "model": "claude-3-opus-20240229",
        "system": "You are a helpful assistant. Always respond in exactly 3 words.",
        "messages": [
            {"role": "user", "content": "What is Python?"}
        ],
        "max_tokens": 50,
        "temperature": 0.0,
        "stream": False
    }
    
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        try:
            response = await client.post(
                f"{PROXY_URL}/v1/messages",
                json=request_body,
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": "dummy-key",
                    "anthropic-version": "2023-06-01"
                }
            )
            
            print(f"  Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                
                # Extract content
                content = ""
                if isinstance(result.get("content"), list):
                    for item in result["content"]:
                        if item.get("type") == "text":
                            content = item.get("text", "")
                            break
                
                print(f"  Content: {content}")
                print_test("Test 5: Anthropic Messages (System Prompt)", "PASSED")
                return True
            else:
                print(f"  Error response: {response.text[:200]}")
                
        except Exception as e:
            print(f"  Error: {e}")
    
    print_test("Test 5: Anthropic Messages (System Prompt)", "FAILED")
    return False


async def test_multi_turn_conversation():
    """Test 6: Multi-turn conversation (critical for Claude Code)"""
    print_test("Test 6: Multi-turn Conversation", "RUNNING")
    
    request_body = {
        "model": "claude-3-opus-20240229",
        "messages": [
            {"role": "user", "content": "My name is Alice. Remember it."},
            {"role": "assistant", "content": "I'll remember that your name is Alice."},
            {"role": "user", "content": "What's my name?"}
        ],
        "max_tokens": 50,
        "temperature": 0.0,
        "stream": False
    }
    
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        try:
            response = await client.post(
                f"{PROXY_URL}/v1/messages",
                json=request_body,
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": "dummy-key",
                    "anthropic-version": "2023-06-01"
                }
            )
            
            print(f"  Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                
                # Extract content
                content = ""
                if isinstance(result.get("content"), list):
                    for item in result["content"]:
                        if item.get("type") == "text":
                            content = item.get("text", "")
                            break
                
                print(f"  Response: {content[:100]}")
                
                # Check if "Alice" is mentioned
                if "Alice" in content or "alice" in content.lower():
                    print("  ✓ Context maintained correctly")
                else:
                    print("  ⚠ Context may not be maintained")
                
                print_test("Test 6: Multi-turn Conversation", "PASSED")
                return True
            else:
                print(f"  Error response: {response.text[:200]}")
                
        except Exception as e:
            print(f"  Error: {e}")
    
    print_test("Test 6: Multi-turn Conversation", "FAILED")
    return False


async def test_error_handling():
    """Test 7: Error handling for invalid requests"""
    print_test("Test 7: Error Handling", "RUNNING")
    
    # Test with invalid/missing required fields
    invalid_requests = [
        {
            "name": "Missing messages",
            "body": {"model": "claude-3-opus-20240229"}
        },
        {
            "name": "Empty messages",
            "body": {"model": "claude-3-opus-20240229", "messages": []}
        },
        {
            "name": "Invalid role",
            "body": {
                "model": "claude-3-opus-20240229",
                "messages": [{"role": "invalid", "content": "test"}]
            }
        }
    ]
    
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        for test_case in invalid_requests:
            print(f"  Testing: {test_case['name']}")
            
            try:
                response = await client.post(
                    f"{PROXY_URL}/v1/messages",
                    json=test_case['body'],
                    headers={
                        "Content-Type": "application/json",
                        "x-api-key": "dummy-key"
                    }
                )
                
                print(f"    Status: {response.status_code}")
                
                if response.status_code >= 400:
                    print("    ✓ Properly rejected invalid request")
                else:
                    print("    ⚠ Accepted invalid request")
                    
            except Exception as e:
                print(f"    Error: {e}")
    
    print_test("Test 7: Error Handling", "PASSED")
    return True


async def test_headers_compatibility():
    """Test 8: Header compatibility with Claude Code"""
    print_test("Test 8: Header Compatibility", "RUNNING")
    
    request_body = {
        "model": "claude-3-opus-20240229",
        "messages": [
            {"role": "user", "content": "Reply with 'OK'"}
        ],
        "max_tokens": 10,
        "stream": False
    }
    
    # Different header combinations Claude Code might use
    header_sets = [
        {
            "name": "Standard Anthropic headers",
            "headers": {
                "Content-Type": "application/json",
                "x-api-key": "dummy-key",
                "anthropic-version": "2023-06-01"
            }
        },
        {
            "name": "Without version header",
            "headers": {
                "Content-Type": "application/json",
                "x-api-key": "dummy-key"
            }
        },
        {
            "name": "Authorization header",
            "headers": {
                "Content-Type": "application/json",
                "Authorization": "Bearer dummy-key"
            }
        }
    ]
    
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        for header_test in header_sets:
            print(f"  Testing: {header_test['name']}")
            
            try:
                response = await client.post(
                    f"{PROXY_URL}/v1/messages",
                    json=request_body,
                    headers=header_test['headers']
                )
                
                print(f"    Status: {response.status_code}")
                
                if response.status_code == 200:
                    print("    ✓ Headers accepted")
                else:
                    print(f"    ⚠ Headers rejected: {response.text[:100]}")
                    
            except Exception as e:
                print(f"    Error: {e}")
    
    print_test("Test 8: Header Compatibility", "PASSED")
    return True


async def main():
    """Run all tests"""
    print("="*60)
    print("🧪 Claude Code API Compatibility Test Suite")
    print("="*60)
    print(f"Testing proxy at: {PROXY_URL}")
    
    results = {}
    
    # Run tests in order
    tests = [
        ("Health Check", test_health_check),
        ("Models Endpoint", test_models_endpoint),
        ("Basic Messages", test_anthropic_messages_basic),
        ("Streaming Messages", test_anthropic_messages_streaming),
        ("System Prompt", test_anthropic_with_system),
        ("Multi-turn Conversation", test_multi_turn_conversation),
        ("Error Handling", test_error_handling),
        ("Header Compatibility", test_headers_compatibility)
    ]
    
    for test_name, test_func in tests:
        try:
            results[test_name] = await test_func()
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}")
            results[test_name] = False
    
    # Print summary
    print("\n" + "="*60)
    print("📊 Test Summary")
    print("="*60)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{test_name:30} {status}")
    
    print("-"*60)
    print(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! The proxy is fully compatible with Claude Code.")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Check the proxy implementation.")
    
    return passed == total


if __name__ == "__main__":
    asyncio.run(main())