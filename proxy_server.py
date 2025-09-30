"""
Claude-Qwen Proxy Server
转换 Anthropic API 请求到 OpenAI 兼容的 API (Qwen3)
"""

import os
import json
import asyncio
import logging
from typing import AsyncIterator, Dict, Any, List, Optional
from datetime import datetime

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import httpx
from pydantic import BaseModel
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 配置
QWEN_ENDPOINT = os.getenv('QWEN_ENDPOINT', 'http://192.168.14.244:8013/v1')
QWEN_MODEL = os.getenv('QWEN_MODEL', 'Qwen3-Omni-30B-A3B-Thinking')
PROXY_PORT = int(os.getenv('PROXY_PORT', '8080'))
PROXY_HOST = os.getenv('PROXY_HOST', '0.0.0.0')

# 创建 FastAPI 应用
app = FastAPI(
    title="Claude-Qwen Proxy",
    description="Proxy server to connect Claude Code with Qwen3 models",
    version="1.0.0"
)

# 添加 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# HTTP 客户端
client = httpx.AsyncClient(timeout=120.0)


class AnthropicMessage(BaseModel):
    role: str
    content: str | List[Dict[str, Any]]


class AnthropicRequest(BaseModel):
    model: str
    messages: List[AnthropicMessage]
    max_tokens: Optional[int] = 4096
    temperature: Optional[float] = 0.7
    stream: Optional[bool] = False
    system: Optional[str] = None
    stop_sequences: Optional[List[str]] = None
    top_p: Optional[float] = None
    top_k: Optional[int] = None


def convert_anthropic_to_openai(request: AnthropicRequest) -> Dict[str, Any]:
    """将 Anthropic API 格式转换为 OpenAI API 格式"""
    
    # 转换消息格式
    openai_messages = []
    
    # 如果有 system prompt，添加到消息列表开头
    if request.system:
        openai_messages.append({
            "role": "system",
            "content": request.system
        })
    
    # 转换消息
    for msg in request.messages:
        # 处理 content 可能是字符串或复杂格式
        content = msg.content
        if isinstance(content, list):
            # 如果是多模态内容，暂时只提取文本
            text_parts = [
                item.get('text', '') 
                for item in content 
                if item.get('type') == 'text'
            ]
            content = ' '.join(text_parts)
        
        openai_messages.append({
            "role": msg.role if msg.role != "assistant" else "assistant",
            "content": content
        })
    
    # 构建 OpenAI 请求
    openai_request = {
        "model": QWEN_MODEL,  # 使用配置的 Qwen 模型
        "messages": openai_messages,
        "max_tokens": request.max_tokens,
        "temperature": request.temperature,
        "stream": request.stream,
    }
    
    # 可选参数
    if request.top_p is not None:
        openai_request["top_p"] = request.top_p
    
    if request.stop_sequences:
        openai_request["stop"] = request.stop_sequences
    
    return openai_request


def convert_openai_to_anthropic_sse(chunk: str) -> Optional[str]:
    """将 OpenAI 流式响应转换为 Anthropic SSE 格式"""
    
    if chunk.startswith("data: "):
        chunk = chunk[6:]
    
    if chunk.strip() == "[DONE]":
        # Anthropic 使用 message_stop 事件
        return "event: message_stop\ndata: {\"type\": \"message_stop\"}\n\n"
    
    try:
        data = json.loads(chunk)
        choice = data.get("choices", [{}])[0]
        delta = choice.get("delta", {})
        
        if "content" in delta:
            # 转换为 Anthropic 的 content_block_delta 格式
            anthropic_chunk = {
                "type": "content_block_delta",
                "index": 0,
                "delta": {
                    "type": "text_delta",
                    "text": delta["content"]
                }
            }
            return f"event: content_block_delta\ndata: {json.dumps(anthropic_chunk)}\n\n"
        
        elif choice.get("finish_reason"):
            # 结束消息
            return None
            
    except json.JSONDecodeError:
        logger.error(f"Failed to parse OpenAI chunk: {chunk}")
    
    return None


def convert_openai_to_anthropic_response(response: Dict[str, Any]) -> Dict[str, Any]:
    """将 OpenAI 响应转换为 Anthropic 格式"""
    
    # 提取内容
    content = ""
    if "choices" in response and len(response["choices"]) > 0:
        content = response["choices"][0]["message"]["content"]
    
    # 构建 Anthropic 响应
    anthropic_response = {
        "id": response.get("id", f"msg_{datetime.now().timestamp()}"),
        "type": "message",
        "role": "assistant",
        "content": [
            {
                "type": "text",
                "text": content
            }
        ],
        "model": response.get("model", QWEN_MODEL),
        "stop_reason": response["choices"][0].get("finish_reason", "stop"),
        "stop_sequence": None,
        "usage": {
            "input_tokens": response.get("usage", {}).get("prompt_tokens", 0),
            "output_tokens": response.get("usage", {}).get("completion_tokens", 0)
        }
    }
    
    return anthropic_response


async def stream_qwen_response(openai_request: Dict[str, Any]) -> AsyncIterator[str]:
    """流式调用 Qwen API 并转换响应"""
    
    url = f"{QWEN_ENDPOINT}/chat/completions"
    
    # 发送初始 SSE 事件
    yield "event: message_start\n"
    yield f"data: {{\"type\": \"message_start\", \"message\": {{\"id\": \"msg_{datetime.now().timestamp()}\", \"type\": \"message\", \"role\": \"assistant\", \"content\": [], \"model\": \"{QWEN_MODEL}\"}}}}\n\n"
    
    # 发送 content_block_start 事件
    yield "event: content_block_start\n"
    yield "data: {\"type\": \"content_block_start\", \"index\": 0, \"content_block\": {\"type\": \"text\", \"text\": \"\"}}\n\n"
    
    try:
        async with client.stream(
            "POST",
            url,
            json=openai_request,
            headers={"Content-Type": "application/json"}
        ) as response:
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    converted = convert_openai_to_anthropic_sse(line)
                    if converted:
                        yield converted
    except Exception as e:
        logger.error(f"Error streaming from Qwen: {e}")
        yield f"event: error\ndata: {{\"error\": \"{str(e)}\"}}\n\n"


@app.post("/messages")
@app.post("/v1/messages")
async def handle_messages(request: Request):
    """处理 Anthropic API 消息请求"""
    
    try:
        # 解析请求
        body = await request.json()
        anthropic_request = AnthropicRequest(**body)
        
        logger.info(f"Received request for model: {anthropic_request.model}")
        
        # 转换为 OpenAI 格式
        openai_request = convert_anthropic_to_openai(anthropic_request)
        
        logger.info(f"Converted to OpenAI format, using model: {QWEN_MODEL}")
        
        if anthropic_request.stream:
            # 流式响应
            return StreamingResponse(
                stream_qwen_response(openai_request),
                media_type="text/event-stream"
            )
        else:
            # 非流式响应
            url = f"{QWEN_ENDPOINT}/chat/completions"
            response = await client.post(url, json=openai_request)
            response.raise_for_status()
            
            openai_response = response.json()
            anthropic_response = convert_openai_to_anthropic_response(openai_response)
            
            return JSONResponse(content=anthropic_response)
            
    except Exception as e:
        logger.error(f"Error processing request: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def health_check():
    """健康检查端点"""
    return {
        "status": "healthy",
        "proxy": "Claude-Qwen Proxy",
        "qwen_endpoint": QWEN_ENDPOINT,
        "qwen_model": QWEN_MODEL
    }


@app.get("/models")
async def list_models():
    """列出可用模型（Anthropic 格式）"""
    return {
        "object": "list",
        "data": [
            {
                "id": "claude-3-opus-20240229",
                "object": "model",
                "created": 1709251200,
                "owned_by": "anthropic",
                "description": f"Proxied to {QWEN_MODEL}"
            },
            {
                "id": "claude-3-sonnet-20240229", 
                "object": "model",
                "created": 1709251200,
                "owned_by": "anthropic",
                "description": f"Proxied to {QWEN_MODEL}"
            },
            {
                "id": "claude-3-haiku-20240307",
                "object": "model",
                "created": 1709856000,
                "owned_by": "anthropic",
                "description": f"Proxied to {QWEN_MODEL}"
            }
        ]
    }


@app.on_event("startup")
async def startup_event():
    """启动时的初始化"""
    logger.info(f"Claude-Qwen Proxy starting...")
    logger.info(f"Qwen endpoint: {QWEN_ENDPOINT}")
    logger.info(f"Qwen model: {QWEN_MODEL}")
    logger.info(f"Proxy listening on {PROXY_HOST}:{PROXY_PORT}")


@app.on_event("shutdown")
async def shutdown_event():
    """关闭时的清理"""
    await client.aclose()
    logger.info("Claude-Qwen Proxy shutting down...")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=PROXY_HOST,
        port=PROXY_PORT,
        log_level="info"
    )