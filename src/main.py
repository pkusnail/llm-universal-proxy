"""
LLM Universal Proxy - Bidirectional translation between LLM APIs
Supports: OpenAI ↔ Anthropic (and more coming soon)
"""

import os
import json
import asyncio
import logging
import time
from typing import AsyncIterator, Dict, Any, List, Optional, Union
from datetime import datetime
from enum import Enum

from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import httpx
from pydantic import BaseModel
from dotenv import load_dotenv
from logging.handlers import RotatingFileHandler

# Load environment variables
load_dotenv()

# Configure logging (console + rotating file handlers)
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO').upper()
LOG_DIR = os.getenv('LOG_DIR', 'logs')
APP_LOG_FILE = os.getenv('APP_LOG_FILE', 'proxy.log')
ACCESS_LOG_FILE = os.getenv('ACCESS_LOG_FILE', 'access.log')

os.makedirs(LOG_DIR, exist_ok=True)

log_level = getattr(logging, LOG_LEVEL, logging.INFO)

root_logger = logging.getLogger()
root_logger.setLevel(log_level)

# Clear existing handlers to avoid duplicates on reloads
for h in list(root_logger.handlers):
    root_logger.removeHandler(h)

formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

# Console handler
console_handler = logging.StreamHandler()
console_handler.setLevel(log_level)
console_handler.setFormatter(formatter)
root_logger.addHandler(console_handler)

# App file handler (rotating)
app_file_handler = RotatingFileHandler(
    filename=os.path.join(LOG_DIR, APP_LOG_FILE),
    maxBytes=10 * 1024 * 1024,
    backupCount=5
)
app_file_handler.setLevel(log_level)
app_file_handler.setFormatter(formatter)
root_logger.addHandler(app_file_handler)

# Access log handler (separate logger)
access_logger = logging.getLogger('proxy.access')
access_logger.setLevel(logging.INFO)
access_file_handler = RotatingFileHandler(
    filename=os.path.join(LOG_DIR, ACCESS_LOG_FILE),
    maxBytes=10 * 1024 * 1024,
    backupCount=5
)
access_file_handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
access_logger.addHandler(access_file_handler)

logger = logging.getLogger(__name__)

# Configuration
PROXY_PORT = int(os.getenv('PROXY_PORT', '8000'))
PROXY_HOST = os.getenv('PROXY_HOST', '0.0.0.0')

# Provider configurations
TARGET_PROVIDER = os.getenv('TARGET_PROVIDER', 'auto')  # auto, openai, anthropic, etc.

# OpenAI config
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
OPENAI_BASE_URL = os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1')
OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4-turbo-preview')

# Anthropic config  
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY', '')
ANTHROPIC_BASE_URL = os.getenv('ANTHROPIC_BASE_URL', 'https://api.anthropic.com')
ANTHROPIC_MODEL = os.getenv('ANTHROPIC_MODEL', 'claude-3-opus-20240229')

# Custom endpoints (Qwen, Ollama, local models, etc.)
CUSTOM_ENDPOINT = os.getenv('CUSTOM_ENDPOINT', '')
CUSTOM_MODEL = os.getenv('CUSTOM_MODEL', '')
CUSTOM_API_KEY = os.getenv('CUSTOM_API_KEY', '')

class APIFormat(Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    UNKNOWN = "unknown"

# Create FastAPI app
app = FastAPI(
    title="LLM Universal Proxy",
    description="Universal bidirectional proxy for LLM APIs",
    version="2.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# HTTP client
client = httpx.AsyncClient(timeout=120.0)


# ============== Data Models ==============

class AnthropicMessage(BaseModel):
    role: str
    content: Union[str, List[Dict[str, Any]]]

class AnthropicRequest(BaseModel):
    model: str
    messages: List[AnthropicMessage]
    max_tokens: Optional[int] = 4096
    temperature: Optional[float] = 0.7
    stream: Optional[bool] = False
    system: Optional[Union[str, List[Dict[str, Any]]]] = None  # Claude Code sends complex system
    stop_sequences: Optional[List[str]] = None
    top_p: Optional[float] = None
    top_k: Optional[int] = None

class OpenAIMessage(BaseModel):
    role: str
    content: Union[str, List[Dict[str, Any]]]

class OpenAIRequest(BaseModel):
    model: str
    messages: List[OpenAIMessage]
    max_tokens: Optional[int] = None
    temperature: Optional[float] = 0.7
    stream: Optional[bool] = False
    stop: Optional[Union[str, List[str]]] = None
    top_p: Optional[float] = None
    frequency_penalty: Optional[float] = None
    presence_penalty: Optional[float] = None


# ============== Middleware ==============

@app.middleware("http")
async def access_log_middleware(request: Request, call_next):
    start = time.perf_counter()
    client_ip = request.client.host if request.client else "-"
    ua = request.headers.get("user-agent", "-")
    method = request.method
    path = request.url.path
    try:
        response = await call_next(request)
        status = response.status_code
        length = response.headers.get('content-length', '-')
        return response
    except Exception:
        status = 500
        length = '-'
        raise
    finally:
        duration_ms = (time.perf_counter() - start) * 1000.0
        access_logger.info(f'{client_ip} "{method} {path}" {status} {length} {duration_ms:.1f}ms ua="{ua}"')


# ============== API Format Detection ==============

def detect_api_format(request_path: str, request_body: Dict[str, Any]) -> APIFormat:
    """Detect whether the incoming request is OpenAI or Anthropic format"""
    
    # Check path patterns
    if "/v1/chat/completions" in request_path or "/chat/completions" in request_path:
        return APIFormat.OPENAI
    
    if "/messages" in request_path or "/v1/messages" in request_path:
        # Could be Anthropic, but need to check further
        if "messages" in request_body:
            # Check for Anthropic-specific fields
            if "system" in request_body or "stop_sequences" in request_body:
                return APIFormat.ANTHROPIC
            
            # Check message structure
            messages = request_body.get("messages", [])
            if messages:
                # OpenAI often has "system" role, Anthropic doesn't in messages
                first_msg = messages[0]
                if isinstance(first_msg, dict) and first_msg.get("role") == "system":
                    return APIFormat.OPENAI
                    
    # Check for model patterns
    model = request_body.get("model", "")
    if "gpt" in model.lower() or "davinci" in model.lower() or "turbo" in model.lower():
        return APIFormat.OPENAI
    elif "claude" in model.lower():
        return APIFormat.ANTHROPIC
    
    # Default detection based on request structure
    if "messages" in request_body and not "system" in request_body:
        # Simple heuristic: if messages but no separate system, likely OpenAI
        return APIFormat.OPENAI
    
    return APIFormat.UNKNOWN


# ============== Anthropic ↔ OpenAI Translation ==============

def anthropic_to_openai(request: AnthropicRequest) -> Dict[str, Any]:
    """Convert Anthropic API format to OpenAI API format"""
    
    openai_messages = []
    
    # Add system message if present
    if request.system:
        system_content = request.system
        
        # Handle complex system messages from Claude Code
        if isinstance(system_content, list):
            # Extract text from system message objects with type='text'
            text_parts = [
                item.get('text', '') 
                for item in system_content 
                if isinstance(item, dict) and item.get('type') == 'text'
            ]
            system_content = ' '.join(text_parts)
        
        openai_messages.append({
            "role": "system",
            "content": system_content
        })
    
    # Convert messages
    for msg in request.messages:
        content = msg.content
        if isinstance(content, list):
            # Extract text from multimodal content
            text_parts = [
                item.get('text', '') 
                for item in content 
                if item.get('type') == 'text'
            ]
            content = ' '.join(text_parts)
        
        openai_messages.append({
            "role": msg.role,
            "content": content
        })
    
    # Build OpenAI request
    openai_request = {
        "model": OPENAI_MODEL if TARGET_PROVIDER == "openai" else CUSTOM_MODEL,
        "messages": openai_messages,
        "temperature": request.temperature,
        "stream": request.stream,
    }
    
    # Optional parameters
    if request.max_tokens:
        openai_request["max_tokens"] = request.max_tokens
    if request.top_p is not None:
        openai_request["top_p"] = request.top_p
    if request.stop_sequences:
        openai_request["stop"] = request.stop_sequences
    
    return openai_request


def openai_to_anthropic(request: OpenAIRequest) -> Dict[str, Any]:
    """Convert OpenAI API format to Anthropic API format"""
    
    anthropic_messages = []
    system_content = None
    
    # Extract system message and convert other messages
    for msg in request.messages:
        if msg.role == "system":
            # Anthropic uses separate system parameter
            system_content = msg.content if isinstance(msg.content, str) else json.dumps(msg.content)
        else:
            # Convert user/assistant messages
            content = msg.content
            if not isinstance(content, str):
                # Handle multimodal or complex content
                content = json.dumps(content)
            
            anthropic_messages.append({
                "role": msg.role,
                "content": content
            })
    
    # Build Anthropic request
    anthropic_request = {
        "model": ANTHROPIC_MODEL,
        "messages": anthropic_messages,
        "max_tokens": request.max_tokens or 4096,
        "temperature": request.temperature,
        "stream": request.stream,
    }
    
    # Optional parameters
    if system_content:
        anthropic_request["system"] = system_content
    if request.top_p is not None:
        anthropic_request["top_p"] = request.top_p
    if request.stop:
        if isinstance(request.stop, str):
            anthropic_request["stop_sequences"] = [request.stop]
        else:
            anthropic_request["stop_sequences"] = request.stop
    
    return anthropic_request


# ============== Response Conversion ==============

def openai_response_to_anthropic(response: Dict[str, Any]) -> Dict[str, Any]:
    """Convert OpenAI response to Anthropic format"""
    
    content = ""
    if "choices" in response and len(response["choices"]) > 0:
        content = response["choices"][0]["message"]["content"]
    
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
        "model": response.get("model", ""),
        "stop_reason": response["choices"][0].get("finish_reason", "stop"),
        "stop_sequence": None,
        "usage": {
            "input_tokens": response.get("usage", {}).get("prompt_tokens", 0),
            "output_tokens": response.get("usage", {}).get("completion_tokens", 0)
        }
    }
    
    return anthropic_response


def anthropic_response_to_openai(response: Dict[str, Any]) -> Dict[str, Any]:
    """Convert Anthropic response to OpenAI format"""
    
    # Extract text content
    content = ""
    if isinstance(response.get("content"), list):
        for item in response["content"]:
            if item.get("type") == "text":
                content = item.get("text", "")
                break
    elif isinstance(response.get("content"), str):
        content = response["content"]
    
    openai_response = {
        "id": response.get("id", f"chatcmpl-{datetime.now().timestamp()}"),
        "object": "chat.completion",
        "created": int(datetime.now().timestamp()),
        "model": response.get("model", ""),
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": content
                },
                "finish_reason": response.get("stop_reason", "stop")
            }
        ],
        "usage": {
            "prompt_tokens": response.get("usage", {}).get("input_tokens", 0),
            "completion_tokens": response.get("usage", {}).get("output_tokens", 0),
            "total_tokens": (response.get("usage", {}).get("input_tokens", 0) + 
                           response.get("usage", {}).get("output_tokens", 0))
        }
    }
    
    return openai_response


# ============== Streaming Conversion ==============

async def stream_openai_to_anthropic(openai_stream: AsyncIterator[str]) -> AsyncIterator[str]:
    """Convert OpenAI streaming response to Anthropic SSE format"""
    
    # Send initial events
    yield "event: message_start\n"
    yield f'data: {{"type": "message_start", "message": {{"id": "msg_{datetime.now().timestamp()}", "type": "message", "role": "assistant", "content": [], "model": "{OPENAI_MODEL}"}}}}\n\n'
    
    yield "event: content_block_start\n"
    yield 'data: {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}}\n\n'
    
    async for chunk in openai_stream:
        if chunk.startswith("data: "):
            chunk = chunk[6:]
        
        if chunk.strip() == "[DONE]":
            yield "event: message_stop\n"
            yield 'data: {"type": "message_stop"}\n\n'
            break
        
        try:
            data = json.loads(chunk)
            choice = data.get("choices", [{}])[0]
            delta = choice.get("delta", {})
            
            if "content" in delta:
                anthropic_chunk = {
                    "type": "content_block_delta",
                    "index": 0,
                    "delta": {
                        "type": "text_delta",
                        "text": delta["content"]
                    }
                }
                yield f"event: content_block_delta\ndata: {json.dumps(anthropic_chunk)}\n\n"
                
        except json.JSONDecodeError:
            pass


async def stream_anthropic_to_openai(anthropic_stream: AsyncIterator[str]) -> AsyncIterator[str]:
    """Convert Anthropic streaming response to OpenAI format"""
    
    async for line in anthropic_stream:
        if line.startswith("event:"):
            event_type = line.split(":", 1)[1].strip()
            continue
        
        if line.startswith("data:"):
            data_str = line[5:].strip()
            
            try:
                data = json.loads(data_str)
                
                if data.get("type") == "content_block_delta":
                    delta = data.get("delta", {})
                    if delta.get("type") == "text_delta":
                        openai_chunk = {
                            "id": f"chatcmpl-{datetime.now().timestamp()}",
                            "object": "chat.completion.chunk",
                            "created": int(datetime.now().timestamp()),
                            "model": ANTHROPIC_MODEL,
                            "choices": [{
                                "index": 0,
                                "delta": {
                                    "content": delta.get("text", "")
                                },
                                "finish_reason": None
                            }]
                        }
                        yield f"data: {json.dumps(openai_chunk)}\n\n"
                
                elif data.get("type") == "message_stop":
                    yield "data: [DONE]\n\n"
                    
            except json.JSONDecodeError:
                pass


# ============== Main Request Handlers ==============

@app.post("/v1/chat/completions")
@app.post("/chat/completions")
async def handle_openai_format(request: Request):
    """Handle OpenAI format requests - can route to any provider"""
    
    try:
        body = await request.json()
        openai_request = OpenAIRequest(**body)
        
        logger.info(f"Received OpenAI format request for model: {openai_request.model}")
        
        # Determine target provider
        target = TARGET_PROVIDER
        if target == "auto":
            # Auto-detect based on model name
            if "claude" in openai_request.model.lower():
                target = "anthropic"
            else:
                target = "openai"
        
        logger.info(f"Resolved target provider: {target}")

        if target == "anthropic":
            # Convert to Anthropic and forward
            anthropic_request = openai_to_anthropic(openai_request)
            
            headers = {
                "Content-Type": "application/json",
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01"
            }
            
            if openai_request.stream:
                # Streaming response
                async def stream():
                    async with client.stream(
                        "POST",
                        f"{ANTHROPIC_BASE_URL}/v1/messages",
                        json=anthropic_request,
                        headers=headers
                    ) as response:
                        async for line in response.aiter_lines():
                            async for converted in stream_anthropic_to_openai(stream_helper(line)):
                                yield converted
                
                return StreamingResponse(stream(), media_type="text/event-stream")
            else:
                # Regular response
                response = await client.post(
                    f"{ANTHROPIC_BASE_URL}/v1/messages",
                    json=anthropic_request,
                    headers=headers
                )
                response.raise_for_status()
                
                anthropic_response = response.json()
                openai_response = anthropic_response_to_openai(anthropic_response)
                
                return JSONResponse(content=openai_response)
                
        else:
            # Forward to OpenAI or OpenAI-compatible endpoint
            endpoint = OPENAI_BASE_URL if target == "openai" else CUSTOM_ENDPOINT
            api_key = OPENAI_API_KEY if target == 'openai' else CUSTOM_API_KEY
            
            headers = {
                "Content-Type": "application/json"
            }
            
            # Only add Authorization header if we have an API key
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            
            if openai_request.stream:
                # Stream directly
                async def stream():
                    async with client.stream(
                        "POST",
                        f"{endpoint}/chat/completions",
                        json=body,
                        headers=headers
                    ) as response:
                        async for line in response.aiter_lines():
                            yield f"{line}\n"
                
                return StreamingResponse(stream(), media_type="text/event-stream")
            else:
                response = await client.post(
                    f"{endpoint}/chat/completions",
                    json=body,
                    headers=headers
                )
                response.raise_for_status()
                return JSONResponse(content=response.json())
                
    except Exception as e:
        logger.error(f"Error processing OpenAI format request: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/messages")
@app.post("/v1/messages")
async def handle_anthropic_format(request: Request):
    """Handle Anthropic format requests - can route to any provider"""
    
    try:
        body = await request.json()
        anthropic_request = AnthropicRequest(**body)
        
        # Log request details including sender information
        client_host = request.client.host if request.client else "unknown"
        user_agent = request.headers.get("user-agent", "unknown")
        logger.info(f"========== CLAUDE CODE REQUEST ==========")
        logger.info(f"Sender IP: {client_host}")
        logger.info(f"User-Agent: {user_agent}")
        logger.info(f"Model: {anthropic_request.model}")
        
        # Log system prompt in detail
        if anthropic_request.system:
            logger.info(f"System prompt type: {type(anthropic_request.system).__name__}")
            
            # Save full system prompt to file for analysis
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            system_log_file = f"system_prompts/claude_code_{timestamp}.json"
            
            # Create directory if it doesn't exist
            os.makedirs("system_prompts", exist_ok=True)
            
            # Save the full system prompt
            with open(system_log_file, "w") as f:
                if isinstance(anthropic_request.system, list):
                    json.dump({"type": "list", "content": anthropic_request.system}, f, indent=2)
                else:
                    json.dump({"type": "string", "content": anthropic_request.system}, f, indent=2)
            
            logger.info(f"Full system prompt saved to: {system_log_file}")
            
            if isinstance(anthropic_request.system, list):
                logger.info(f"System prompt has {len(anthropic_request.system)} parts:")
                for i, part in enumerate(anthropic_request.system):
                    if isinstance(part, dict):
                        part_type = part.get('type', 'unknown')
                        logger.info(f"  Part {i+1}: type='{part_type}'")
                        if part_type == 'text':
                            text_content = part.get('text', '')
                            # Log first 500 chars of each text part
                            preview = text_content[:500] + "..." if len(text_content) > 500 else text_content
                            logger.info(f"    Text preview: {preview}")
                    else:
                        logger.info(f"  Part {i+1}: {part}")
            else:
                # Simple string system prompt
                preview = anthropic_request.system[:500] + "..." if len(anthropic_request.system) > 500 else anthropic_request.system
                logger.info(f"System prompt (string): {preview}")
        else:
            logger.info("No system prompt provided")
        
        logger.info(f"Messages: {len(anthropic_request.messages)} message(s)")
        logger.info(f"===========================================")
        
        # Determine target provider
        target = TARGET_PROVIDER
        if target == "auto":
            # Auto-detect based on model name
            if "gpt" in anthropic_request.model.lower():
                target = "openai"
            else:
                target = "anthropic"
        
        logger.info(f"Resolved target provider: {target}")

        if target in ["openai", "custom"]:
            # Convert to OpenAI and forward
            openai_request = anthropic_to_openai(anthropic_request)
            
            endpoint = OPENAI_BASE_URL if target == "openai" else CUSTOM_ENDPOINT
            api_key = OPENAI_API_KEY if target == 'openai' else CUSTOM_API_KEY
            
            headers = {
                "Content-Type": "application/json"
            }
            
            # Only add Authorization header if we have an API key
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            
            if anthropic_request.stream:
                # Streaming response
                async def stream():
                    async with client.stream(
                        "POST",
                        f"{endpoint}/chat/completions",
                        json=openai_request,
                        headers=headers
                    ) as response:
                        async for line in response.aiter_lines():
                            async for converted in stream_openai_to_anthropic(stream_helper(line)):
                                yield converted
                
                return StreamingResponse(stream(), media_type="text/event-stream")
            else:
                # Regular response
                response = await client.post(
                    f"{endpoint}/chat/completions",
                    json=openai_request,
                    headers=headers
                )
                response.raise_for_status()
                
                openai_response = response.json()
                anthropic_response = openai_response_to_anthropic(openai_response)
                
                return JSONResponse(content=anthropic_response)
                
        else:
            # Forward to Anthropic
            headers = {
                "Content-Type": "application/json",
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01"
            }
            
            if anthropic_request.stream:
                # Stream directly
                async def stream():
                    async with client.stream(
                        "POST",
                        f"{ANTHROPIC_BASE_URL}/v1/messages",
                        json=body,
                        headers=headers
                    ) as response:
                        async for line in response.aiter_lines():
                            yield f"{line}\n"
                
                return StreamingResponse(stream(), media_type="text/event-stream")
            else:
                response = await client.post(
                    f"{ANTHROPIC_BASE_URL}/v1/messages",
                    json=body,
                    headers=headers
                )
                response.raise_for_status()
                return JSONResponse(content=response.json())
                
    except Exception as e:
        logger.error(f"Error processing Anthropic format request: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def stream_helper(line: str) -> AsyncIterator[str]:
    """Helper to convert single line to async iterator"""
    yield line


@app.get("/")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "proxy": "LLM Universal Proxy",
        "version": "2.0.0",
        "target_provider": TARGET_PROVIDER,
        "providers": {
            "openai": bool(OPENAI_API_KEY),
            "anthropic": bool(ANTHROPIC_API_KEY),
            "custom": bool(CUSTOM_ENDPOINT)
        }
    }


@app.get("/v1/models")
@app.get("/models")
async def list_models():
    """List available models"""
    models = []
    
    if OPENAI_API_KEY:
        models.extend([
            {"id": "gpt-4-turbo-preview", "object": "model", "owned_by": "openai"},
            {"id": "gpt-4", "object": "model", "owned_by": "openai"},
            {"id": "gpt-3.5-turbo", "object": "model", "owned_by": "openai"}
        ])
    
    if ANTHROPIC_API_KEY:
        models.extend([
            {"id": "claude-3-opus-20240229", "object": "model", "owned_by": "anthropic"},
            {"id": "claude-3-sonnet-20240229", "object": "model", "owned_by": "anthropic"},
            {"id": "claude-3-haiku-20240307", "object": "model", "owned_by": "anthropic"}
        ])
    
    if CUSTOM_MODEL:
        models.append({
            "id": CUSTOM_MODEL,
            "object": "model",
            "owned_by": "custom"
        })
    
    return {
        "object": "list",
        "data": models
    }


@app.on_event("startup")
async def startup_event():
    """Startup initialization"""
    logger.info("LLM Universal Proxy starting...")
    logger.info(f"Target provider: {TARGET_PROVIDER}")
    logger.info(f"Proxy listening on {PROXY_HOST}:{PROXY_PORT}")
    
    if OPENAI_API_KEY:
        logger.info("OpenAI provider configured")
    if ANTHROPIC_API_KEY:
        logger.info("Anthropic provider configured")
    if CUSTOM_ENDPOINT:
        logger.info(f"Custom endpoint configured: {CUSTOM_ENDPOINT}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    await client.aclose()
    logger.info("LLM Universal Proxy shutting down...")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=PROXY_HOST,
        port=PROXY_PORT,
        log_level=LOG_LEVEL.lower()
    )
