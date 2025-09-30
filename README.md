# LLM Universal Proxy

🔄 Universal bidirectional proxy for LLM APIs - Seamlessly translate between OpenAI, Anthropic, Google, and other LLM formats

## 🎯 Key Features

- **🔄 Bidirectional Translation**: Convert between OpenAI ↔ Anthropic ↔ Google ↔ Qwen and more
- **🚀 Drop-in Replacement**: Works with existing applications without code changes
- **⚡ Streaming Support**: Full support for streaming responses across all providers
- **🔌 Extensible**: Easy to add new LLM providers and API formats
- **🛡️ Production Ready**: Built-in rate limiting, error handling, and retry logic
- **📊 Observability**: Request/response logging, metrics, and debugging tools
- **🔑 Secure**: API key management with per-user/per-project isolation
- **🐳 Docker Ready**: Simple deployment with Docker and Docker Compose

## 🤔 Why LLM Universal Proxy?

### Problem
- Your app uses OpenAI SDK but you want to use Claude models
- Your Claude Code setup needs to work with Qwen or local models  
- Different teams use different LLM providers but need unified tooling
- Switching between providers requires rewriting integration code

### Solution
LLM Universal Proxy acts as a transparent translation layer, allowing any LLM client to work with any LLM provider, regardless of API format differences.

## 🚦 Supported Translations

| From → To | OpenAI | Anthropic | Google | Qwen/vLLM | Ollama | Other OpenAI-Compatible |
|-----------|---------|-----------|---------|-----------|---------|------------------------|
| **OpenAI SDK** | ✅ | ✅ | 🚧 | ✅ | ✅ | ✅ |
| **Anthropic SDK/Claude Code** | ✅ | ✅ | 🚧 | ✅ | ✅ | ✅ |
| **Google SDK** | 🚧 | 🚧 | ✅ | 🚧 | 🚧 | 🚧 |
| **Qwen Native** | 🚧 | 🚧 | 🚧 | ✅ | 🚧 | 🚧 |
| **Ollama Native** | 🚧 | 🚧 | 🚧 | 🚧 | ✅ | 🚧 |

✅ Supported | 🚧 In Development | 📋 Planned

**Note:** Any OpenAI-compatible API (including vLLM-served models) works with both OpenAI SDK and Anthropic SDK/Claude Code clients.

## 🎬 Quick Start

### Run any OpenAI application with Claude:
```bash
docker run -p 8000:8000 \
  -e TARGET_PROVIDER=anthropic \
  -e ANTHROPIC_API_KEY=your-key \
  llm-universal-proxy
```

### Use Claude Code with OpenAI models:
```bash
docker run -p 8000:8000 \
  -e TARGET_PROVIDER=openai \
  -e OPENAI_API_KEY=your-key \
  llm-universal-proxy
```

### Use Claude Code with Qwen models (vLLM):

**Step 1: Start the proxy server**
```bash
# Configure proxy to point to your vLLM/Qwen server
export TARGET_PROVIDER=custom
export CUSTOM_ENDPOINT=http://your-vllm-server:8000/v1
export CUSTOM_MODEL=Qwen/Qwen2.5-72B-Instruct
python -m src.main
```

**Step 2: Configure and use Claude Code**
```bash
# Point Claude Code to the proxy (IMPORTANT: Use ANTHROPIC_BASE_URL, not ANTHROPIC_API_BASE!)
export ANTHROPIC_BASE_URL=http://localhost:8000
export ANTHROPIC_API_KEY=dummy-key

# Now Claude Code uses your Qwen model!
claude "Hello, who are you?"
```

### Use Claude Code with local models (Ollama):
```bash
docker run -p 8000:8000 \
  -e TARGET_PROVIDER=custom \
  -e CUSTOM_ENDPOINT=http://host.docker.internal:11434/v1 \
  -e CUSTOM_MODEL=llama2 \
  llm-universal-proxy
```

## 📦 Installation

### Using Docker (Recommended)
```bash
# Using docker-compose (recommended)
docker-compose -f docker/docker-compose.yml up -d

# Or build and run manually
docker build -f docker/Dockerfile -t llm-universal-proxy .
docker run -p 8000:8000 llm-universal-proxy
```

### Using pip
```bash
pip install llm-universal-proxy
llm-universal-proxy --port 8000
```

### From source
```bash
git clone https://github.com/pkusnail/llm-universal-proxy
cd llm-universal-proxy
pip install -e .
python -m src.main
# Or use the start script
./start.sh
```

## 🔧 Configuration

Configure via environment variables (`.env` file):

```bash
# Proxy settings
PORT=8000
LOG_LEVEL=INFO

# Routing configuration
TARGET_PROVIDER=custom  # Options: anthropic, openai, custom, auto

# For custom models (vLLM, Qwen, Ollama, etc.)
CUSTOM_ENDPOINT=http://your-vllm-server:8000/v1
CUSTOM_MODEL=Qwen/Qwen2.5-72B-Instruct
CUSTOM_API_KEY=  # Optional, if your server requires authentication

# For cloud providers (optional)
ANTHROPIC_API_KEY=sk-ant-...  # If routing to Anthropic
OPENAI_API_KEY=sk-...         # If routing to OpenAI
```

**Important for Claude Code users:**
- Must use `ANTHROPIC_BASE_URL` (not `ANTHROPIC_API_BASE`)
- Set to `http://localhost:8000` to point to proxy
- `ANTHROPIC_API_KEY` can be any non-empty value when using proxy

## 📚 Usage Examples

### OpenAI client → Anthropic backend
```python
from openai import OpenAI

# Point to the proxy instead of OpenAI
client = OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="your-anthropic-key"
)

# Use OpenAI SDK as normal, but it calls Claude
response = client.chat.completions.create(
    model="claude-3-opus-20240229",
    messages=[{"role": "user", "content": "Hello!"}]
)
```

### Anthropic client → OpenAI backend
```python
from anthropic import Anthropic

# Point to the proxy
client = Anthropic(
    base_url="http://localhost:8000/",
    api_key="your-openai-key"
)

# Use Anthropic SDK but it calls GPT-4
message = client.messages.create(
    model="gpt-4-turbo-preview",
    messages=[{"content": "Hello!", "role": "user"}]
)
```

## 📁 Project Structure

```
llm-universal-proxy/
├── src/                    # Source code
│   ├── __init__.py
│   └── main.py            # Main proxy server
├── tests/                  # Test suite
│   ├── __init__.py
│   ├── test_proxy.py      # Basic tests
│   ├── test_claude_code_api.py  # Claude Code integration tests
│   └── test_scenarios.py  # Integration tests
├── docker/                # Docker configuration
│   ├── docker-compose.yml # Docker Compose configuration
│   └── Dockerfile        # Docker image definition
├── docs/                  # Documentation
│   ├── QUICKSTART.md     # Quick start guide
│   ├── CLAUDE_CODE_SETUP.md  # Claude Code setup guide
│   └── MEDIUM.md         # Technical deep dive
├── examples/             # Usage examples
│   ├── chat_client.py   # Example chat client
│   └── test-claude-proxy.sh  # Test script
├── scripts/              # Utility scripts
│   ├── start.sh         # Development start script
│   └── quickstart.sh    # Quick setup script
├── logs/                 # Application logs
├── requirements.txt      # Python dependencies
├── .env.example         # Environment variables template
├── LICENSE              # Elastic License 2.0
├── CONTRIBUTING.md      # Contribution guidelines
├── DEVELOPMENT.md       # Development guide
└── README.md           # This file
```

## 🗺️ Roadmap

- [x] Core proxy architecture
- [x] OpenAI ↔ Anthropic translation
- [x] Claude Code → Custom model support (vLLM/Qwen)
- [x] Environment-based configuration
- [x] Request/response logging
- [x] System prompt capture and analysis
- [ ] Streaming support for all providers
- [ ] Google Gemini support
- [ ] Request caching layer
- [ ] Load balancing across providers
- [ ] Web UI for monitoring
- [ ] Fine-grained rate limiting
- [ ] Token usage tracking
- [ ] Cost optimization routing

## 🤝 Contributing

We welcome contributions! Please read our [Contributing Guide](CONTRIBUTING.md) and [Development Guide](DEVELOPMENT.md) for details.

### Quick Start for Contributors

```bash
# 1. Clone and enter the project
git clone https://github.com/pkusnail/llm-universal-proxy
cd llm-universal-proxy

# 2. Create and activate virtual environment (REQUIRED!)
python3 -m venv env
source env/bin/activate  # On Windows: env\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run tests (MUST PASS before PR!)
python -m src.main  # In terminal 1
python tests/test_claude_code_api.py  # In terminal 2
```

**⚠️ Important**: All tests MUST pass before submitting a PR. See [DEVELOPMENT.md](DEVELOPMENT.md) for detailed setup instructions.

## 📄 License

This project is licensed under the **Elastic License 2.0** - see [LICENSE](LICENSE) file for details.

### ✅ Allowed
- Use internally within your organization
- Modify and customize for your needs
- Distribute and share the code
- Use in production environments

### ❌ Not Allowed
- Offering as a managed service (SaaS) to others
- Providing multi-tenant proxy service without permission
- Circumventing any license key functionality

### 💼 Commercial Licensing
For SaaS or multi-tenant usage, please contact for commercial licensing:
- Email: seahkweehwatony@gmail.com
- Subject: LLM Universal Proxy Commercial License

## 🙏 Acknowledgments

- Inspired by [LiteLLM](https://github.com/BerriAI/litellm) and similar projects
- Built with [FastAPI](https://fastapi.tiangolo.com/)
- Thanks to all contributors!

## 💖 Support This Project

If you find this project useful, please consider:

- ⭐ **Give it a star** on GitHub - it helps others discover the project!

Your support helps keep this project maintained and improved! 🙏

## 📬 Contact

- GitHub Issues: [github.com/pkusnail/llm-universal-proxy/issues](https://github.com/pkusnail/llm-universal-proxy/issues)

---

**Tags**: `llm` `proxy` `openai` `anthropic` `claude` `gpt` `api-gateway` `llm-gateway` `api-proxy` `ai` `machine-learning` `python` `fastapi` `docker`
