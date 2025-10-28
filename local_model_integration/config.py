"""
Configuration management for Universal Local LLM integration.

Provides predefined configurations for common models and providers.
"""

from typing import Dict, Any
from dataclasses import dataclass, asdict
import json
import os


@dataclass
class ProviderConfig:
    """Configuration for a specific provider"""
    name: str
    endpoint: str
    timeout: float = 30.0
    auth: Dict[str, str] = None
    headers: Dict[str, str] = None


@dataclass
class ModelPreset:
    """Preset configuration for common models"""
    name: str
    provider: str
    context_length: int
    temperature: float = 0.7
    max_tokens: int = 1000
    description: str = ""


# Default provider configurations
DEFAULT_PROVIDERS = {
    "ollama": ProviderConfig(
        name="ollama",
        endpoint="http://localhost:11434",
        timeout=60.0
    ),
    "vllm": ProviderConfig(
        name="vllm",
        endpoint="http://localhost:8000",
        timeout=120.0
    ),
    "lmstudio": ProviderConfig(
        name="lmstudio",
        endpoint="http://localhost:1234",
        timeout=90.0
    ),
    "huggingface": ProviderConfig(
        name="huggingface",
        endpoint="local",
        timeout=120.0
    ),
    "textgen_webui": ProviderConfig(
        name="textgen_webui",
        endpoint="http://localhost:5000",
        timeout=90.0
    ),
    "localai": ProviderConfig(
        name="localai",
        endpoint="http://localhost:8080",
        timeout=90.0
    ),
    "llamacpp": ProviderConfig(
        name="llamacpp",
        endpoint="local",
        timeout=90.0
    )
}

# Popular model presets
MODEL_PRESETS = {
    # Llama models
    "llama3.2": ModelPreset(
        name="llama3.2",
        provider="auto",
        context_length=8192,
        temperature=0.7,
        max_tokens=1000,
        description="Llama 3.2 - Great general purpose model"
    ),
    "llama3.2:3b": ModelPreset(
        name="llama3.2:3b", 
        provider="auto",
        context_length=8192,
        temperature=0.7,
        max_tokens=800,
        description="Llama 3.2 3B - Faster, smaller model"
    ),
    
    # Code models
    "deepseek-coder": ModelPreset(
        name="deepseek-coder",
        provider="auto", 
        context_length=4096,
        temperature=0.3,
        max_tokens=1500,
        description="DeepSeek Coder - Excellent for programming tasks"
    ),
    "codellama": ModelPreset(
        name="codellama",
        provider="auto",
        context_length=4096, 
        temperature=0.2,
        max_tokens=1500,
        description="Code Llama - Specialized for coding"
    ),
    
    # Reasoning models  
    "deepseek-r1": ModelPreset(
        name="deepseek-r1",
        provider="auto",
        context_length=8192,
        temperature=0.8,
        max_tokens=2000,
        description="DeepSeek R1 - Advanced reasoning capabilities"
    ),
    
    # Specialized models
    "qwen2.5": ModelPreset(
        name="qwen2.5",
        provider="auto",
        context_length=8192,
        temperature=0.7,
        max_tokens=1000,
        description="Qwen 2.5 - Strong multilingual model"
    ),
    "mixtral": ModelPreset(
        name="mixtral",
        provider="auto",
        context_length=4096,
        temperature=0.7,
        max_tokens=1200,
        description="Mixtral 8x7B - High quality mixture of experts"
    ),
    
    # HuggingFace optimized models
    "gpt2": ModelPreset(
        name="gpt2",
        provider="huggingface",
        context_length=1024,
        temperature=0.8,
        max_tokens=200,
        description="GPT-2 - Classic generative model, fast inference"
    ),
    "microsoft/DialoGPT-medium": ModelPreset(
        name="microsoft/DialoGPT-medium",
        provider="huggingface",
        context_length=1024,
        temperature=0.7,
        max_tokens=150,
        description="DialoGPT - Optimized for conversational AI"
    ),
    
    # Llama.cpp optimized models (GGUF format)
    "llama-2-7b-chat.gguf": ModelPreset(
        name="llama-2-7b-chat.gguf",
        provider="llamacpp",
        context_length=4096,
        temperature=0.7,
        max_tokens=500,
        description="Llama 2 7B Chat - GGUF format for llama.cpp"
    )
}


class ConfigManager:
    """Manages configuration for universal local LLM"""
    
    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = os.path.join(os.path.dirname(__file__), "config.json")
        self.config_path = config_path
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file or use defaults"""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r') as f:
                    return json.load(f)
            except Exception:
                pass
        
        # Return default config
        return {
            "providers": {k: asdict(v) for k, v in DEFAULT_PROVIDERS.items()},
            "model_presets": {k: asdict(v) for k, v in MODEL_PRESETS.items()},
            "default_provider": "auto",
            "fallback_enabled": True
        }
    
    def save_config(self):
        """Save current configuration to file"""
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        with open(self.config_path, 'w') as f:
            json.dump(self.config, f, indent=2)
    
    def get_provider_config(self, provider_name: str) -> ProviderConfig:
        """Get configuration for a specific provider"""
        provider_data = self.config["providers"].get(provider_name)
        if not provider_data:
            raise ValueError(f"Provider {provider_name} not found in config")
        return ProviderConfig(**provider_data)
    
    def get_model_preset(self, model_name: str) -> ModelPreset:
        """Get preset configuration for a model"""
        preset_data = self.config["model_presets"].get(model_name)
        if not preset_data:
            # Return a default preset
            return ModelPreset(
                name=model_name,
                provider="auto",
                context_length=4096,
                description=f"Custom model: {model_name}"
            )
        return ModelPreset(**preset_data)
    
    def add_provider(self, provider: ProviderConfig):
        """Add a new provider configuration"""
        self.config["providers"][provider.name] = asdict(provider)
        self.save_config()
    
    def add_model_preset(self, preset: ModelPreset):
        """Add a new model preset"""
        self.config["model_presets"][preset.name] = asdict(preset)
        self.save_config()
    
    def list_providers(self) -> list[str]:
        """List all configured providers"""
        return list(self.config["providers"].keys())
    
    def list_model_presets(self) -> list[str]:
        """List all model presets"""
        return list(self.config["model_presets"].keys())
    
    def get_recommended_models(self, use_case: str = "general") -> list[str]:
        """Get recommended models for specific use cases"""
        recommendations = {
            "general": ["llama3.2", "qwen2.5", "mixtral"],
            "coding": ["deepseek-coder", "codellama", "llama3.2"],
            "reasoning": ["deepseek-r1", "llama3.2", "mixtral"],
            "fast": ["llama3.2:3b", "qwen2.5", "llama3.2"],
            "multilingual": ["qwen2.5", "llama3.2", "mixtral"]
        }
        return recommendations.get(use_case, recommendations["general"])


# Global config manager instance
config_manager = ConfigManager()


def get_config() -> ConfigManager:
    """Get the global configuration manager"""
    return config_manager