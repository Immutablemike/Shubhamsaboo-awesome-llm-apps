# 🚀 Universal Local Model Integration Module

## Overview
A unified module that provides seamless integration with multiple local LLM providers for the awesome-llm-apps ecosystem.

## Supported Providers
- **Ollama** - Already supported, enhanced interface
- **vLLM** - High-performance inference server
- **LM Studio** - User-friendly local hosting
- **🆕 HuggingFace Transformers** - Direct model loading (no server needed!)
- **🆕 Text Generation WebUI** - Popular oobabooga web interface  
- **🆕 LocalAI** - OpenAI-compatible local server
- **🆕 Llama.cpp** - High-performance C++ inference via Python bindings
- **Auto-detection** - Automatically detect and use available providers

## Features
- 🔄 **Unified API** - Single interface across all providers
- ⚡ **Auto-fallback** - Graceful fallback between providers
- 📊 **Performance monitoring** - Track inference speed and quality
- 🛠️ **Easy configuration** - Simple setup and model management
- 🔌 **Drop-in replacement** - Works with existing agno agents
- 🚀 **Zero-server options** - HuggingFace & Llama.cpp work without servers

## Installation
```bash
pip install -r requirements.txt
```

## Quick Start
```python
from local_model_integration import UniversalLocalLLM

# Auto-detect and use best available provider
llm = UniversalLocalLLM(
    model_name="llama3.2",
    preferred_provider="auto"  # or "ollama", "vllm", "lmstudio"
)

# Use with existing agno agents
from agno.agent import Agent

agent = Agent(
    name="Test Agent",
    model=llm,
    description="Agent with universal local model support"
)
```

## Configuration
See `config/` directory for provider-specific configurations and model presets.