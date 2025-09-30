#!/usr/bin/env python3
"""
Setup script for LLM Universal Proxy
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read the README file
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding="utf-8")

# Read requirements
requirements = []
with open("requirements.txt", "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith("#"):
            # Remove version specifiers for more flexibility
            if "==" in line:
                requirements.append(line.split("==")[0] + ">=0")
            else:
                requirements.append(line)

setup(
    name="llm-universal-proxy",
    version="1.0.0",
    author="pkusnail",
    author_email="seahkweehwatony@gmail.com",
    description="Universal bidirectional proxy for LLM APIs - seamlessly translate between OpenAI, Anthropic, and other formats",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/pkusnail/llm-universal-proxy",
    project_urls={
        "Bug Tracker": "https://github.com/pkusnail/llm-universal-proxy/issues",
        "Documentation": "https://github.com/pkusnail/llm-universal-proxy#readme",
        "Source Code": "https://github.com/pkusnail/llm-universal-proxy",
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Application Frameworks",
        "Topic :: Internet :: WWW/HTTP :: HTTP Servers",
        "License :: Other/Proprietary License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: OS Independent",
        "Framework :: FastAPI",
    ],
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-asyncio>=0.21.0",
            "pytest-cov>=4.0.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "claude-qwen-proxy=proxy_server:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["*.md", "*.txt", "*.yml", "*.yaml", "LICENSE"],
    },
    zip_safe=False,
    keywords=[
        "claude",
        "qwen",
        "proxy",
        "api",
        "llm",
        "ai",
        "anthropic",
        "openai",
        "fastapi",
    ],
)