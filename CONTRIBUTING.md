# Contributing to Claude-Qwen Proxy

First off, thank you for considering contributing to Claude-Qwen Proxy! It's people like you that make this tool better for everyone.

## Code of Conduct

By participating in this project, you are expected to uphold our Code of Conduct:
- Be respectful and inclusive
- Welcome newcomers and help them get started
- Focus on constructive criticism
- Show empathy towards other community members

## How Can I Contribute?

### Reporting Bugs

Before creating bug reports, please check existing issues to avoid duplicates. When you create a bug report, include:

- **Clear title and description**
- **Steps to reproduce**
- **Expected behavior**
- **Actual behavior**
- **Environment details** (OS, Python version, etc.)
- **Logs if applicable**

### Suggesting Enhancements

Enhancement suggestions are tracked as GitHub issues. When creating an enhancement suggestion, include:

- **Use case** - Why is this enhancement needed?
- **Proposed solution** - How should it work?
- **Alternative solutions** - What other approaches did you consider?

### Pull Requests

1. **Fork the repository** and create your branch from `main`
2. **Write clear, commented code** following the existing style
3. **Add tests** if applicable
4. **Update documentation** as needed
5. **Ensure all tests pass**
6. **Write a clear PR description**

## Development Setup

```bash
# Clone your fork
git clone https://github.com/your-username/claude-qwen-proxy.git
cd claude-qwen-proxy

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt  # If available

# Run tests
python test_proxy.py full
```

## Style Guidelines

### Python Style

- Follow [PEP 8](https://www.python.org/dev/peps/pep-0008/)
- Use meaningful variable names
- Add type hints where possible
- Document functions with docstrings

Example:
```python
def convert_message(message: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert an Anthropic message to OpenAI format.
    
    Args:
        message: Anthropic format message dict
        
    Returns:
        OpenAI format message dict
    """
    # Implementation here
    pass
```

### Commit Messages

- Use present tense ("Add feature" not "Added feature")
- Use imperative mood ("Move cursor to..." not "Moves cursor to...")
- First line should be 50 characters or less
- Reference issues and pull requests

Example:
```
Add streaming support for chat completions

- Implement SSE streaming handler
- Add conversion for stream chunks
- Update tests for streaming responses

Fixes #123
```

## Testing

- Write tests for new features
- Ensure all existing tests pass
- Aim for good test coverage
- Test edge cases

Run tests:
```bash
# Quick test
python test_proxy.py

# Full test suite
python test_proxy.py full

# Specific test
python test_proxy.py stream
```

## Documentation

- Update README.md if adding new features
- Add docstrings to new functions/classes
- Include examples for new functionality
- Keep documentation concise and clear

## Project Structure

```
claude-qwen-proxy/
├── proxy_server.py      # Main server code - API conversion logic
├── test_proxy.py        # Test suite - add tests here
├── requirements.txt     # Dependencies - update when adding packages
├── README.md           # User documentation
├── CONTRIBUTING.md     # This file
└── LICENSE            # MIT License
```

## Release Process

1. Update version in relevant files
2. Update CHANGELOG.md (if exists)
3. Create a pull request
4. After merge, tag the release
5. Create GitHub release with notes

## Questions?

Feel free to open an issue for:
- Questions about the codebase
- Help with your contribution
- Clarification on requirements

## Recognition

Contributors will be recognized in:
- README.md acknowledgments
- GitHub contributors page
- Release notes for significant contributions

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

Thank you for contributing! 🎉