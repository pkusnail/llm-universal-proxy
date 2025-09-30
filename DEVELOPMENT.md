# Development Guide

Welcome to the LLM Universal Proxy development guide! This document will help you set up your development environment and contribute to the project.

## 📋 Prerequisites

- Python 3.8 or higher
- Git
- Access to at least one LLM API (OpenAI, Anthropic, or local model)

## 🛠️ Development Setup

### 1. Clone the Repository

```bash
git clone https://github.com/pkusnail/llm-universal-proxy.git
cd llm-universal-proxy
```

### 2. Create Virtual Environment

**Always use a virtual environment to avoid dependency conflicts:**

```bash
# Create virtual environment named 'env'
python3 -m venv env

# Activate the virtual environment
# On Linux/Mac:
source env/bin/activate
# On Windows:
env\Scripts\activate
```

### 3. Install Dependencies

```bash
# Upgrade pip
pip install --upgrade pip

# Install all dependencies
pip install -r requirements.txt

# For development dependencies (includes testing tools)
pip install -e ".[dev]"
```

### 4. Configure Environment

```bash
# Copy the example configuration
cp .env.example .env

# Edit .env with your API keys and endpoints
nano .env  # or use your favorite editor
```

Example `.env` configuration:
```env
# For testing with local models (e.g., Ollama)
TARGET_PROVIDER=custom
CUSTOM_ENDPOINT=http://localhost:11434/v1
CUSTOM_MODEL=llama2
CUSTOM_API_KEY=

# Or for testing with cloud providers
TARGET_PROVIDER=openai
OPENAI_API_KEY=your-key-here
```

## 🧪 Running Tests

### Before Submitting Any PR

**All contributors MUST ensure tests pass before submitting a pull request.**

### 1. Start the Proxy Server

```bash
# Make sure you're in the virtual environment
source env/bin/activate

# Start the proxy
python -m src.main
```

The proxy should start on `http://localhost:8000`

### 2. Run Basic Health Check

```bash
# In a new terminal, test the health endpoint
curl http://localhost:8000/
```

Expected response:
```json
{
  "status": "healthy",
  "proxy": "LLM Universal Proxy",
  "version": "2.0.0",
  ...
}
```

### 3. Run Comprehensive Test Suite

```bash
# Activate virtual environment
source env/bin/activate

# Run all Claude Code compatibility tests
python tests/test_claude_code_api.py
```

**✅ All tests MUST pass:**
```
============================================================
📊 Test Summary
============================================================
Health Check                   ✅ PASS
Models Endpoint                ✅ PASS
Basic Messages                 ✅ PASS
Streaming Messages             ✅ PASS
System Prompt                  ✅ PASS
Multi-turn Conversation        ✅ PASS
Error Handling                 ✅ PASS
Header Compatibility           ✅ PASS
------------------------------------------------------------
Results: 8/8 tests passed
```

### 4. Run Integration Tests

```bash
# Test specific scenarios
python tests/test_scenarios.py
```

### 5. Test with Different Providers

Test your changes with multiple providers:

```bash
# Test with OpenAI backend
TARGET_PROVIDER=openai python -m src.main

# Test with Anthropic backend
TARGET_PROVIDER=anthropic python -m src.main

# Test with local models
TARGET_PROVIDER=custom python -m src.main
```

## 🏗️ Project Structure

```
llm-universal-proxy/
├── src/                    # Source code
│   ├── __init__.py
│   └── main.py            # Main proxy server
├── tests/                  # Test suite
│   ├── test_claude_code_api.py  # Claude Code compatibility tests
│   └── test_scenarios.py        # Integration tests
├── env/                   # Virtual environment (git ignored)
├── .env                   # Local configuration (git ignored)
├── requirements.txt       # Python dependencies
└── DEVELOPMENT.md         # This file
```

## 📝 Code Style Guidelines

1. **Use Type Hints**: Add type hints to all function signatures
2. **Document Functions**: Add docstrings to all functions
3. **Handle Errors**: Proper error handling with informative messages
4. **Log Important Events**: Use the logging module for debugging
5. **Test Your Code**: Add tests for new features

Example:
```python
async def translate_message(
    message: Dict[str, Any], 
    source_format: str,
    target_format: str
) -> Dict[str, Any]:
    """
    Translate a message between different LLM API formats.
    
    Args:
        message: The message to translate
        source_format: Source API format ('openai' or 'anthropic')
        target_format: Target API format ('openai' or 'anthropic')
    
    Returns:
        Translated message in target format
    """
    try:
        # Implementation here
        pass
    except Exception as e:
        logger.error(f"Translation failed: {e}")
        raise
```

## 🔧 Common Development Tasks

### Adding a New Provider

1. Add provider configuration to `.env.example`
2. Update `src/main.py` with new provider logic
3. Add translation functions for the new format
4. Add tests in `tests/test_claude_code_api.py`
5. Update documentation

### Debugging

```bash
# Run with debug logging
LOG_LEVEL=DEBUG python -m src.main

# Test specific endpoint
curl -X POST http://localhost:8000/v1/messages \
  -H "Content-Type: application/json" \
  -d '{"model": "test", "messages": [{"role": "user", "content": "test"}]}'
```

### Testing Streaming

```python
# Add to tests/test_streaming.py
import httpx
import asyncio

async def test_streaming():
    async with httpx.AsyncClient() as client:
        async with client.stream(
            "POST", 
            "http://localhost:8000/v1/messages",
            json={
                "model": "claude-3-opus-20240229",
                "messages": [{"role": "user", "content": "Count to 5"}],
                "stream": True
            }
        ) as response:
            async for line in response.aiter_lines():
                print(line)

asyncio.run(test_streaming())
```

## 🐛 Troubleshooting

### Virtual Environment Issues

```bash
# If you see "No module named 'fastapi'"
# Make sure you activated the virtual environment:
source env/bin/activate

# Verify you're in the venv
which python
# Should show: /path/to/project/env/bin/python
```

### Port Already in Use

```bash
# Find process using port 8000
lsof -i:8000

# Kill the process
kill -9 <PID>
```

### API Key Issues

```bash
# Test without authentication for local models
CUSTOM_API_KEY= python -m src.main
```

## 🚀 Submitting a Pull Request

1. **Fork** the repository
2. **Create** a feature branch: `git checkout -b feature/your-feature`
3. **Make** your changes
4. **Test** thoroughly - all tests must pass!
5. **Commit** with clear messages
6. **Push** to your fork
7. **Create** a pull request

### PR Checklist

Before submitting your PR, ensure:

- [ ] All tests pass (`python tests/test_claude_code_api.py`)
- [ ] Code follows project style guidelines
- [ ] New features have tests
- [ ] Documentation is updated
- [ ] Virtual environment is used for testing
- [ ] No hardcoded API keys or sensitive data
- [ ] Commit messages are clear and descriptive

## 💡 Development Tips

1. **Use Virtual Environment**: Always work in a virtual environment
2. **Test Incrementally**: Test after each significant change
3. **Check Logs**: Enable debug logging when troubleshooting
4. **Mock External APIs**: Use mock servers for testing when possible
5. **Document Changes**: Update README.md for user-facing changes

## 📞 Getting Help

- **Issues**: [GitHub Issues](https://github.com/pkusnail/llm-universal-proxy/issues)
- **Discussions**: Use GitHub Discussions for questions
- **Email**: seahkweehwatony@gmail.com (for security issues only)

## 🙏 Thank You!

Thank you for contributing to LLM Universal Proxy! Your contributions help make LLM integration easier for everyone.

Remember: **Always test in a virtual environment and ensure all tests pass before submitting PRs!**