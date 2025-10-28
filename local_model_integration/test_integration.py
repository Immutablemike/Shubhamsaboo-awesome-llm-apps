"""
Test script for Universal Local LLM integration.

Run this to validate that the integration works correctly
with existing agno agents and all supported providers.
"""

import sys
import time
from typing import List
from universal_local_llm import UniversalLocalLLM, create_local_llm
from config import get_config


def test_provider_detection():
    """Test provider detection and initialization"""
    print("🔍 Testing provider detection...")
    
    try:
        llm = create_local_llm()
        status = llm.get_status()
        
        print(f"✅ Active provider: {status['active_provider']}")
        print(f"📋 Available providers: {status['available_providers']}")
        print(f"📊 Provider status: {status['provider_status']}")
        
        return True
    except Exception as e:
        print(f"❌ Provider detection failed: {e}")
        return False


def test_model_listing():
    """Test model listing for available providers"""
    print("\n📋 Testing model listing...")
    
    try:
        llm = create_local_llm()
        models = llm.list_models()
        
        if models:
            print(f"✅ Found {len(models)} models:")
            for model in models[:5]:  # Show first 5
                print(f"   - {model}")
            if len(models) > 5:
                print(f"   ... and {len(models) - 5} more")
        else:
            print("⚠️  No models found (provider may not have models loaded)")
        
        return True
    except Exception as e:
        print(f"❌ Model listing failed: {e}")
        return False


def test_text_generation():
    """Test basic text generation"""
    print("\n💬 Testing text generation...")
    
    try:
        llm = create_local_llm()
        
        test_prompts = [
            "What is the capital of France?",
            "Write a haiku about coding",
            "Explain quantum computing in one sentence"
        ]
        
        for i, prompt in enumerate(test_prompts, 1):
            print(f"\n📝 Test {i}: {prompt}")
            
            start_time = time.time()
            response = llm.generate(prompt, max_tokens=100)
            end_time = time.time()
            
            print(f"✅ Response ({end_time - start_time:.2f}s): {response[:100]}...")
        
        return True
    except Exception as e:
        print(f"❌ Text generation failed: {e}")
        return False


def test_provider_switching():
    """Test switching between providers"""
    print("\n🔄 Testing provider switching...")
    
    try:
        llm = create_local_llm()
        available = llm.get_status()["available_providers"]
        
        if len(available) < 2:
            print("⚠️  Only one provider available, skipping switch test")
            return True
        
        original_provider = llm.get_status()["active_provider"]
        
        for provider in available:
            if provider != original_provider:
                print(f"🔄 Switching to {provider}...")
                llm.switch_provider(provider)
                
                # Test generation with new provider
                response = llm.generate("Hello!", max_tokens=20)
                print(f"✅ {provider} response: {response[:50]}...")
                break
        
        # Switch back
        llm.switch_provider(original_provider)
        print(f"🔄 Switched back to {original_provider}")
        
        return True
    except Exception as e:
        print(f"❌ Provider switching failed: {e}")
        return False


def test_config_management():
    """Test configuration management"""
    print("\n⚙️  Testing configuration management...")
    
    try:
        config = get_config()
        
        providers = config.list_providers()
        presets = config.list_model_presets()
        
        print(f"✅ Found {len(providers)} provider configs: {providers}")
        print(f"✅ Found {len(presets)} model presets")
        
        # Test recommendations
        for use_case in ["general", "coding", "reasoning"]:
            recommended = config.get_recommended_models(use_case)
            print(f"📊 {use_case.capitalize()} models: {recommended[:3]}")
        
        return True
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False


def test_agno_compatibility():
    """Test compatibility with agno framework (if available)"""
    print("\n🤖 Testing agno compatibility...")
    
    try:
        # Try importing agno
        from agno.agent import Agent
        
        llm = create_local_llm()
        
        # Create a simple agent
        agent = Agent(
            name="Test Agent",
            role="Test assistant",
            model=llm,
            description="Simple test agent using universal local LLM"
        )
        
        # Test agent execution
        response = agent.run("Say hello in a creative way")
        print(f"✅ Agent response: {response.content[:100] if hasattr(response, 'content') else str(response)[:100]}...")
        
        return True
    except ImportError:
        print("⚠️  agno not available, skipping compatibility test")
        return True
    except Exception as e:
        print(f"❌ agno compatibility test failed: {e}")
        return False


def run_performance_benchmark():
    """Run a simple performance benchmark"""
    print("\n⚡ Running performance benchmark...")
    
    try:
        llm = create_local_llm()
        
        # Simple benchmark
        prompts = ["Hello!", "What is AI?", "Explain Python"] * 3
        
        start_time = time.time()
        for prompt in prompts:
            llm.generate(prompt, max_tokens=50)
        end_time = time.time()
        
        total_time = end_time - start_time
        avg_time = total_time / len(prompts)
        
        print(f"✅ Processed {len(prompts)} prompts in {total_time:.2f}s")
        print(f"📊 Average time per prompt: {avg_time:.2f}s")
        
        return True
    except Exception as e:
        print(f"❌ Performance benchmark failed: {e}")
        return False


def main():
    """Run all tests"""
    print("🚀 Universal Local LLM Integration Test Suite")
    print("=" * 50)
    
    tests = [
        ("Provider Detection", test_provider_detection),
        ("Model Listing", test_model_listing),
        ("Text Generation", test_text_generation),
        ("Provider Switching", test_provider_switching),
        ("Configuration Management", test_config_management),
        ("agno Compatibility", test_agno_compatibility),
        ("Performance Benchmark", run_performance_benchmark)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n{'=' * 20} {test_name} {'=' * 20}")
        success = test_func()
        results.append((test_name, success))
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 50)
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
    
    print(f"\n🏆 Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Integration is ready for use.")
        return 0
    else:
        print("⚠️  Some tests failed. Check provider setup.")
        return 1


if __name__ == "__main__":
    sys.exit(main())