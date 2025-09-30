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

| From → To | OpenAI | Anthropic | Google | Qwen | Ollama |
|-----------|---------|-----------|---------|------|---------|
| **OpenAI** | ✅ | ✅ | 🚧 | 🚧 | 🚧 |
| **Anthropic** | ✅ | ✅ | 🚧 | 🚧 | 🚧 |
| **Google** | 🚧 | 🚧 | ✅ | 🚧 | 🚧 |
| **Qwen** | 🚧 | 🚧 | 🚧 | ✅ | 🚧 |
| **Ollama** | 🚧 | 🚧 | 🚧 | 🚧 | ✅ |

✅ Supported | 🚧 In Development | 📋 Planned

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
docker pull ghcr.io/pkusnail/llm-universal-proxy:latest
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

Configure via environment variables or `config.yaml`:

```yaml
# config.yaml
server:
  port: 8000
  host: 0.0.0.0

providers:
  openai:
    api_key: ${OPENAI_API_KEY}
    base_url: https://api.openai.com/v1
  
  anthropic:
    api_key: ${ANTHROPIC_API_KEY}
    base_url: https://api.anthropic.com
  
  google:
    api_key: ${GOOGLE_API_KEY}
    base_url: https://generativelanguage.googleapis.com

routing:
  default_provider: openai
  auto_detect: true
```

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
│   └── test_scenarios.py  # Integration tests
├── docker-compose.yml      # Docker Compose configuration
├── Dockerfile             # Docker image definition
├── requirements.txt       # Python dependencies
├── setup.py              # Package configuration
├── start.sh              # Development start script
├── quickstart.sh         # Quick setup script
├── .env.example          # Environment variables template
├── LICENSE               # MIT License
└── README.md            # This file
```

## 🗺️ Roadmap

- [x] Core proxy architecture
- [x] OpenAI ↔ Anthropic translation
- [ ] Streaming support for all providers
- [ ] Google Gemini support
- [ ] Qwen support
- [ ] Ollama/local model support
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
