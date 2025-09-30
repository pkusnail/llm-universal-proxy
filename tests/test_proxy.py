import httpx
import json

# Configure to use your proxy
client = httpx.Client(base_url="http://localhost:8000")

# Test the Anthropic-style API through your proxy
response = client.post("/v1/messages", json={
    "model": "Qwen/Qwen3-Omni-30B-A3B-Thinking",
    "messages": [{"role": "user", "content": "Hello, who are you?"}],
    "max_tokens": 100
})

print("Status:", response.status_code)
print("Response:", json.dumps(response.json(), indent=2))
