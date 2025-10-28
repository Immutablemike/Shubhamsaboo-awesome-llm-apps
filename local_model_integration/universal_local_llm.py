"""
Universal Local Model Integration for awesome-llm-apps

This module provides a unified interface for multiple local LLM providers:
- Ollama (enhanced)
- vLLM (new)
- LM Studio (new)
- Auto-detection and fallback

Compatible with the agno framework used throughout the repository.
"""

import os
import json
import time
import logging
from typing import Optional, Dict, Any, List, Union
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

import requests
import httpx
from pydantic import BaseModel


class ProviderType(Enum):
    """Supported local LLM providers"""
    OLLAMA = "ollama"
    VLLM = "vllm"
    LMSTUDIO = "lmstudio"
    HUGGINGFACE = "huggingface"
    TEXTGEN_WEBUI = "textgen_webui"
    LOCALAI = "localai"
    LLAMACPP = "llamacpp"
    AUTO = "auto"


@dataclass
class ModelConfig:
    """Configuration for a specific model"""
    name: str
    provider: ProviderType
    endpoint: str
    context_length: int = 4096
    temperature: float = 0.7
    max_tokens: int = 1000
    additional_params: Dict[str, Any] = None


class BaseLocalProvider(ABC):
    """Base class for local LLM providers"""
    
    def __init__(self, endpoint: str, timeout: float = 30.0):
        self.endpoint = endpoint
        self.timeout = timeout
        self.logger = logging.getLogger(f"{self.__class__.__name__}")
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the provider is available and running"""
        pass
    
    @abstractmethod
    def list_models(self) -> List[str]:
        """List available models"""
        pass
    
    @abstractmethod
    def generate(self, prompt: str, model: str, **kwargs) -> str:
        """Generate text using the provider"""
        pass
    
    @abstractmethod
    def generate_stream(self, prompt: str, model: str, **kwargs):
        """Generate text with streaming"""
        pass


class OllamaProvider(BaseLocalProvider):
    """Enhanced Ollama provider with better error handling and performance"""
    
    def __init__(self, endpoint: str = "http://localhost:11434"):
        super().__init__(endpoint)
    
    def is_available(self) -> bool:
        try:
            response = requests.get(f"{self.endpoint}/api/tags", timeout=5)
            return response.status_code == 200
        except Exception as e:
            self.logger.debug(f"Ollama not available: {e}")
            return False
    
    def list_models(self) -> List[str]:
        try:
            response = requests.get(f"{self.endpoint}/api/tags", timeout=self.timeout)
            response.raise_for_status()
            models = response.json().get("models", [])
            return [model["name"] for model in models]
        except Exception as e:
            self.logger.error(f"Failed to list Ollama models: {e}")
            return []
    
    def generate(self, prompt: str, model: str, **kwargs) -> str:
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            **kwargs
        }
        
        try:
            response = requests.post(
                f"{self.endpoint}/api/generate",
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()["response"]
        except Exception as e:
            self.logger.error(f"Ollama generation failed: {e}")
            raise
    
    def generate_stream(self, prompt: str, model: str, **kwargs):
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": True,
            **kwargs
        }
        
        try:
            response = requests.post(
                f"{self.endpoint}/api/generate",
                json=payload,
                stream=True,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line:
                    data = json.loads(line)
                    if "response" in data:
                        yield data["response"]
                    if data.get("done", False):
                        break
        except Exception as e:
            self.logger.error(f"Ollama streaming failed: {e}")
            raise


class VLLMProvider(BaseLocalProvider):
    """vLLM provider for high-performance inference"""
    
    def __init__(self, endpoint: str = "http://localhost:8000"):
        super().__init__(endpoint)
    
    def is_available(self) -> bool:
        try:
            response = requests.get(f"{self.endpoint}/v1/models", timeout=5)
            return response.status_code == 200
        except Exception as e:
            self.logger.debug(f"vLLM not available: {e}")
            return False
    
    def list_models(self) -> List[str]:
        try:
            response = requests.get(f"{self.endpoint}/v1/models", timeout=self.timeout)
            response.raise_for_status()
            models = response.json().get("data", [])
            return [model["id"] for model in models]
        except Exception as e:
            self.logger.error(f"Failed to list vLLM models: {e}")
            return []
    
    def generate(self, prompt: str, model: str, **kwargs) -> str:
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            **kwargs
        }
        
        try:
            response = requests.post(
                f"{self.endpoint}/v1/chat/completions",
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            self.logger.error(f"vLLM generation failed: {e}")
            raise
    
    def generate_stream(self, prompt: str, model: str, **kwargs):
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": True,
            **kwargs
        }
        
        try:
            response = requests.post(
                f"{self.endpoint}/v1/chat/completions",
                json=payload,
                stream=True,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line and line.startswith(b"data: "):
                    data_str = line[6:].decode("utf-8")
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        if "choices" in data and data["choices"]:
                            content = data["choices"][0]["delta"].get("content")
                            if content:
                                yield content
                    except json.JSONDecodeError:
                        continue
        except Exception as e:
            self.logger.error(f"vLLM streaming failed: {e}")
            raise


class LMStudioProvider(BaseLocalProvider):
    """LM Studio provider for user-friendly local hosting"""
    
    def __init__(self, endpoint: str = "http://localhost:1234"):
        super().__init__(endpoint)
    
    def is_available(self) -> bool:
        try:
            response = requests.get(f"{self.endpoint}/v1/models", timeout=5)
            return response.status_code == 200
        except Exception as e:
            self.logger.debug(f"LM Studio not available: {e}")
            return False
    
    def list_models(self) -> List[str]:
        try:
            response = requests.get(f"{self.endpoint}/v1/models", timeout=self.timeout)
            response.raise_for_status()
            models = response.json().get("data", [])
            return [model["id"] for model in models]
        except Exception as e:
            self.logger.error(f"Failed to list LM Studio models: {e}")
            return []
    
    def generate(self, prompt: str, model: str, **kwargs) -> str:
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            **kwargs
        }
        
        try:
            response = requests.post(
                f"{self.endpoint}/v1/chat/completions",
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            self.logger.error(f"LM Studio generation failed: {e}")
            raise
    
    def generate_stream(self, prompt: str, model: str, **kwargs):
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": True,
            **kwargs
        }
        
        try:
            response = requests.post(
                f"{self.endpoint}/v1/chat/completions",
                json=payload,
                stream=True,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line and line.startswith(b"data: "):
                    data_str = line[6:].decode("utf-8")
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        if "choices" in data and data["choices"]:
                            content = data["choices"][0]["delta"].get("content")
                            if content:
                                yield content
                    except json.JSONDecodeError:
                        continue
        except Exception as e:
            self.logger.error(f"LM Studio streaming failed: {e}")
            raise


class HuggingFaceProvider(BaseLocalProvider):
    """HuggingFace Transformers provider for direct model loading"""
    
    def __init__(self, device: str = "auto"):
        super().__init__("local", timeout=60.0)
        self.device = device
        self._pipeline = None
        self._current_model = None
    
    def is_available(self) -> bool:
        try:
            import transformers
            import torch
            return True
        except ImportError:
            self.logger.debug("HuggingFace transformers not available")
            return False
    
    def list_models(self) -> List[str]:
        # Return some popular models that work well locally
        return [
            "microsoft/DialoGPT-medium",
            "microsoft/DialoGPT-large", 
            "facebook/blenderbot-400M-distill",
            "facebook/blenderbot_small-90M",
            "gpt2",
            "gpt2-medium",
            "gpt2-large"
        ]
    
    def _load_model(self, model: str):
        """Load model if not already loaded"""
        if self._current_model == model and self._pipeline is not None:
            return
        
        try:
            from transformers import pipeline
            
            self.logger.info(f"Loading HuggingFace model: {model}")
            self._pipeline = pipeline(
                "text-generation",
                model=model,
                device=self.device if self.device != "auto" else None,
                torch_dtype="auto" if self.device != "cpu" else None
            )
            self._current_model = model
            
        except Exception as e:
            self.logger.error(f"Failed to load HF model {model}: {e}")
            raise
    
    def generate(self, prompt: str, model: str, **kwargs) -> str:
        self._load_model(model)
        
        try:
            # Extract HF-specific parameters
            max_length = kwargs.get('max_tokens', 100) + len(prompt.split())
            temperature = kwargs.get('temperature', 0.7)
            
            result = self._pipeline(
                prompt,
                max_length=max_length,
                temperature=temperature,
                do_sample=temperature > 0,
                num_return_sequences=1,
                pad_token_id=self._pipeline.tokenizer.eos_token_id
            )
            
            generated_text = result[0]['generated_text']
            # Remove the original prompt from the response
            response = generated_text[len(prompt):].strip()
            return response if response else generated_text
            
        except Exception as e:
            self.logger.error(f"HuggingFace generation failed: {e}")
            raise
    
    def generate_stream(self, prompt: str, model: str, **kwargs):
        # HF transformers doesn't have native streaming, simulate it
        response = self.generate(prompt, model, **kwargs)
        
        # Yield response in chunks to simulate streaming
        words = response.split()
        for i in range(0, len(words), 3):  # 3 words at a time
            chunk = " ".join(words[i:i+3])
            if i + 3 < len(words):
                chunk += " "
            yield chunk
            import time
            time.sleep(0.1)  # Small delay to simulate streaming


class TextGenWebUIProvider(BaseLocalProvider):
    """Text Generation WebUI (oobabooga) provider"""
    
    def __init__(self, endpoint: str = "http://localhost:5000"):
        super().__init__(endpoint)
    
    def is_available(self) -> bool:
        try:
            response = requests.get(f"{self.endpoint}/api/v1/model", timeout=5)
            return response.status_code == 200
        except Exception as e:
            self.logger.debug(f"Text Generation WebUI not available: {e}")
            return False
    
    def list_models(self) -> List[str]:
        try:
            response = requests.get(f"{self.endpoint}/api/v1/model", timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            # Text-gen-webui returns current model info
            current_model = data.get("result", "unknown")
            return [current_model] if current_model != "unknown" else []
        except Exception as e:
            self.logger.error(f"Failed to list Text-gen-webui models: {e}")
            return []
    
    def generate(self, prompt: str, model: str, **kwargs) -> str:
        payload = {
            "prompt": prompt,
            "max_tokens": kwargs.get('max_tokens', 200),
            "temperature": kwargs.get('temperature', 0.7),
            "top_p": kwargs.get('top_p', 0.9),
            "stop": kwargs.get('stop', [])
        }
        
        try:
            response = requests.post(
                f"{self.endpoint}/api/v1/generate",
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            result = response.json()
            return result.get("results", [{}])[0].get("text", "")
        except Exception as e:
            self.logger.error(f"Text Generation WebUI failed: {e}")
            raise
    
    def generate_stream(self, prompt: str, model: str, **kwargs):
        # Text-gen-webui supports streaming through SSE
        payload = {
            "prompt": prompt,
            "max_tokens": kwargs.get('max_tokens', 200),
            "temperature": kwargs.get('temperature', 0.7),
            "stream": True
        }
        
        try:
            response = requests.post(
                f"{self.endpoint}/api/v1/generate",
                json=payload,
                stream=True,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        try:
                            data = json.loads(line_str[6:])
                            if 'token' in data:
                                yield data['token']
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            self.logger.error(f"Text-gen-webui streaming failed: {e}")
            raise


class LocalAIProvider(BaseLocalProvider):
    """LocalAI provider for OpenAI-compatible local inference"""
    
    def __init__(self, endpoint: str = "http://localhost:8080"):
        super().__init__(endpoint)
    
    def is_available(self) -> bool:
        try:
            response = requests.get(f"{self.endpoint}/v1/models", timeout=5)
            return response.status_code == 200
        except Exception as e:
            self.logger.debug(f"LocalAI not available: {e}")
            return False
    
    def list_models(self) -> List[str]:
        try:
            response = requests.get(f"{self.endpoint}/v1/models", timeout=self.timeout)
            response.raise_for_status()
            models = response.json().get("data", [])
            return [model["id"] for model in models]
        except Exception as e:
            self.logger.error(f"Failed to list LocalAI models: {e}")
            return []
    
    def generate(self, prompt: str, model: str, **kwargs) -> str:
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "temperature": kwargs.get('temperature', 0.7),
            "max_tokens": kwargs.get('max_tokens', 200)
        }
        
        try:
            response = requests.post(
                f"{self.endpoint}/v1/chat/completions",
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            self.logger.error(f"LocalAI generation failed: {e}")
            raise
    
    def generate_stream(self, prompt: str, model: str, **kwargs):
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": True,
            "temperature": kwargs.get('temperature', 0.7),
            "max_tokens": kwargs.get('max_tokens', 200)
        }
        
        try:
            response = requests.post(
                f"{self.endpoint}/v1/chat/completions",
                json=payload,
                stream=True,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line and line.startswith(b"data: "):
                    data_str = line[6:].decode("utf-8")
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        if "choices" in data and data["choices"]:
                            content = data["choices"][0]["delta"].get("content")
                            if content:
                                yield content
                    except json.JSONDecodeError:
                        continue
        except Exception as e:
            self.logger.error(f"LocalAI streaming failed: {e}")
            raise


class LlamaCppProvider(BaseLocalProvider):
    """Llama.cpp provider using llama-cpp-python bindings"""
    
    def __init__(self, model_path: str = None, **llama_kwargs):
        super().__init__("local", timeout=60.0)
        self.model_path = model_path
        self.llama_kwargs = llama_kwargs
        self._llama = None
    
    def is_available(self) -> bool:
        try:
            import llama_cpp
            return True
        except ImportError:
            self.logger.debug("llama-cpp-python not available")
            return False
    
    def list_models(self) -> List[str]:
        # Return the currently loaded model or suggest common model paths
        if self.model_path:
            return [self.model_path]
        return [
            "models/llama-2-7b-chat.gguf",
            "models/llama-2-13b-chat.gguf", 
            "models/codellama-7b-instruct.gguf",
            "models/mistral-7b-instruct.gguf"
        ]
    
    def _load_model(self, model: str):
        """Load llama.cpp model if not already loaded"""
        model_path = model if model else self.model_path
        if not model_path:
            raise ValueError("No model path specified for llama.cpp")
        
        if self._llama is not None and hasattr(self._llama, 'model_path') and self._llama.model_path == model_path:
            return
        
        try:
            from llama_cpp import Llama
            
            self.logger.info(f"Loading llama.cpp model: {model_path}")
            self._llama = Llama(
                model_path=model_path,
                verbose=False,
                **self.llama_kwargs
            )
            
        except Exception as e:
            self.logger.error(f"Failed to load llama.cpp model {model_path}: {e}")
            raise
    
    def generate(self, prompt: str, model: str, **kwargs) -> str:
        self._load_model(model)
        
        try:
            result = self._llama(
                prompt,
                max_tokens=kwargs.get('max_tokens', 200),
                temperature=kwargs.get('temperature', 0.7),
                top_p=kwargs.get('top_p', 0.9),
                stop=kwargs.get('stop', []),
                echo=False
            )
            
            return result['choices'][0]['text']
            
        except Exception as e:
            self.logger.error(f"Llama.cpp generation failed: {e}")
            raise
    
    def generate_stream(self, prompt: str, model: str, **kwargs):
        self._load_model(model)
        
        try:
            stream = self._llama(
                prompt,
                max_tokens=kwargs.get('max_tokens', 200),
                temperature=kwargs.get('temperature', 0.7),
                top_p=kwargs.get('top_p', 0.9),
                stop=kwargs.get('stop', []),
                stream=True,
                echo=False
            )
            
            for output in stream:
                yield output['choices'][0]['text']
                
        except Exception as e:
            self.logger.error(f"Llama.cpp streaming failed: {e}")
            raise


class UniversalLocalLLM:
    """
    Universal interface for local LLM providers.
    
    Compatible with agno framework - can be used as a drop-in replacement
    for agno.models.ollama.Ollama or other model classes.
    """
    
    def __init__(
        self,
        model_name: str = "llama3.2",
        preferred_provider: str = "auto",
        fallback_enabled: bool = True,
        **kwargs
    ):
        self.model_name = model_name
        self.preferred_provider = preferred_provider
        self.fallback_enabled = fallback_enabled
        self.kwargs = kwargs
        
        # Initialize providers
        self.providers = {
            ProviderType.OLLAMA: OllamaProvider(),
            ProviderType.VLLM: VLLMProvider(),
            ProviderType.LMSTUDIO: LMStudioProvider(),
            ProviderType.HUGGINGFACE: HuggingFaceProvider(),
            ProviderType.TEXTGEN_WEBUI: TextGenWebUIProvider(),
            ProviderType.LOCALAI: LocalAIProvider(),
            ProviderType.LLAMACPP: LlamaCppProvider()
        }
        
        self.active_provider = None
        self.available_providers = []
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger("UniversalLocalLLM")
        
        # Initialize provider
        self._initialize_provider()
    
    def _initialize_provider(self):
        """Initialize and select the best available provider"""
        # Check which providers are available
        for provider_type, provider in self.providers.items():
            if provider.is_available():
                self.available_providers.append(provider_type)
                self.logger.info(f"{provider_type.value} is available")
        
        if not self.available_providers:
            raise RuntimeError("No local LLM providers are available")
        
        # Select provider based on preference
        if self.preferred_provider == "auto":
            # Priority order: vLLM > Ollama > HuggingFace > LocalAI > TextGen > LlamaCpp > LM Studio
            priority_order = [
                ProviderType.VLLM,
                ProviderType.OLLAMA, 
                ProviderType.HUGGINGFACE,
                ProviderType.LOCALAI,
                ProviderType.TEXTGEN_WEBUI,
                ProviderType.LLAMACPP,
                ProviderType.LMSTUDIO
            ]
            for provider_type in priority_order:
                if provider_type in self.available_providers:
                    self.active_provider = provider_type
                    break
        else:
            preferred = ProviderType(self.preferred_provider)
            if preferred in self.available_providers:
                self.active_provider = preferred
            elif self.fallback_enabled and self.available_providers:
                self.active_provider = self.available_providers[0]
                self.logger.warning(f"Preferred provider {preferred.value} not available, using {self.active_provider.value}")
            else:
                raise RuntimeError(f"Preferred provider {preferred.value} not available")
        
        self.logger.info(f"Using {self.active_provider.value} as active provider")
    
    def get_provider(self) -> BaseLocalProvider:
        """Get the currently active provider"""
        return self.providers[self.active_provider]
    
    def list_models(self) -> List[str]:
        """List available models from active provider"""
        return self.get_provider().list_models()
    
    def generate(self, prompt: str, **kwargs) -> str:
        """
        Generate text using the active provider.
        
        Compatible with agno framework expectations.
        """
        merged_kwargs = {**self.kwargs, **kwargs}
        return self.get_provider().generate(prompt, self.model_name, **merged_kwargs)
    
    def generate_stream(self, prompt: str, **kwargs):
        """Generate text with streaming"""
        merged_kwargs = {**self.kwargs, **kwargs}
        return self.get_provider().generate_stream(prompt, self.model_name, **merged_kwargs)
    
    def switch_provider(self, provider_name: str):
        """Switch to a different provider"""
        provider_type = ProviderType(provider_name)
        if provider_type in self.available_providers:
            self.active_provider = provider_type
            self.logger.info(f"Switched to {provider_name}")
        else:
            raise ValueError(f"Provider {provider_name} not available")
    
    def get_status(self) -> Dict[str, Any]:
        """Get status of all providers and current configuration"""
        return {
            "active_provider": self.active_provider.value if self.active_provider else None,
            "available_providers": [p.value for p in self.available_providers],
            "model_name": self.model_name,
            "provider_status": {
                provider_type.value: provider.is_available()
                for provider_type, provider in self.providers.items()
            }
        }
    
    # agno compatibility methods
    @property
    def id(self) -> str:
        """Model ID for agno compatibility"""
        return self.model_name
    
    def invoke(self, prompt: str, **kwargs) -> str:
        """Alternative method name for compatibility"""
        return self.generate(prompt, **kwargs)


# Convenience function for quick setup
def create_local_llm(
    model_name: str = "llama3.2",
    provider: str = "auto",
    **kwargs
) -> UniversalLocalLLM:
    """
    Create a UniversalLocalLLM instance with sensible defaults.
    
    Args:
        model_name: Name of the model to use
        provider: Preferred provider ("auto", "ollama", "vllm", "lmstudio")
        **kwargs: Additional configuration options
    
    Returns:
        UniversalLocalLLM instance ready to use
    """
    return UniversalLocalLLM(
        model_name=model_name,
        preferred_provider=provider,
        **kwargs
    )