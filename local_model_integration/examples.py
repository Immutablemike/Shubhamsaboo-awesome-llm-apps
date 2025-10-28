"""
Example usage of the Universal Local LLM integration module.

This demonstrates how to use the module with existing agno agents
and provides examples for all supported providers.
"""

import streamlit as st
from agno.agent import Agent
from agno.tools.serpapi import SerpApiTools
from universal_local_llm import UniversalLocalLLM, create_local_llm


def demo_basic_usage():
    """Basic usage example"""
    # Create a universal local LLM instance
    llm = create_local_llm(
        model_name="llama3.2",
        provider="auto"  # Will auto-detect best available provider
    )
    
    # Check status
    status = llm.get_status()
    print("Provider Status:", status)
    
    # Generate text
    response = llm.generate("What is the capital of France?")
    print("Response:", response)


def demo_with_agno_agent():
    """Example using with agno Agent"""
    # Create universal LLM
    llm = UniversalLocalLLM(
        model_name="llama3.2",
        preferred_provider="auto",
        temperature=0.7,
        max_tokens=500
    )
    
    # Create agno agent with universal LLM
    agent = Agent(
        name="Research Assistant",
        role="Helpful research assistant",
        model=llm,  # Drop-in replacement!
        tools=[SerpApiTools()] if 'serp_api_key' in st.secrets else [],
        description="I help research topics and provide detailed answers."
    )
    
    return agent


def demo_provider_switching():
    """Example of switching between providers"""
    llm = create_local_llm()
    
    print("Initial provider:", llm.get_status()["active_provider"])
    
    # Try switching providers
    available = llm.get_status()["available_providers"]
    
    for provider in available:
        try:
            llm.switch_provider(provider)
            print(f"Switched to: {provider}")
            
            # Test generation
            response = llm.generate("Hello!")
            print(f"Response from {provider}: {response[:50]}...")
            
        except Exception as e:
            print(f"Failed to switch to {provider}: {e}")


def demo_streamlit_app():
    """Streamlit app demonstrating the integration"""
    st.title("🚀 Universal Local LLM Demo")
    st.caption("Test the universal local model integration")
    
    # Provider selection
    provider_choice = st.selectbox(
        "Choose Provider",
        ["auto", "ollama", "vllm", "lmstudio"],
        help="Select your preferred local LLM provider"
    )
    
    # Model selection
    model_name = st.text_input(
        "Model Name",
        value="llama3.2",
        help="Enter the model name to use"
    )
    
    # Initialize LLM
    if st.button("Initialize LLM"):
        try:
            llm = UniversalLocalLLM(
                model_name=model_name,
                preferred_provider=provider_choice
            )
            
            st.session_state.llm = llm
            status = llm.get_status()
            
            st.success(f"✅ Initialized with {status['active_provider']}")
            st.json(status)
            
        except Exception as e:
            st.error(f"Failed to initialize: {e}")
    
    # Chat interface
    if hasattr(st.session_state, 'llm'):
        st.subheader("Chat with Local LLM")
        
        user_input = st.text_area("Your message:")
        
        if st.button("Send") and user_input:
            try:
                with st.spinner("Generating response..."):
                    response = st.session_state.llm.generate(user_input)
                    st.write("**Response:**")
                    st.write(response)
            except Exception as e:
                st.error(f"Generation failed: {e}")


def demo_travel_agent_conversion():
    """Example of converting existing travel agent to use universal LLM"""
    st.title("🛫 Universal Local Travel Agent")
    st.caption("Travel agent using any available local LLM provider")
    
    # Initialize universal LLM
    if 'universal_llm' not in st.session_state:
        try:
            st.session_state.universal_llm = create_local_llm()
            status = st.session_state.universal_llm.get_status()
            st.info(f"Using {status['active_provider']} provider")
        except Exception as e:
            st.error(f"No local LLM providers available: {e}")
            return
    
    # Get user input
    destination = st.text_input("Where do you want to travel?")
    days = st.number_input("How many days?", min_value=1, max_value=30, value=7)
    
    if st.button("Plan My Trip") and destination:
        # Create travel research agent
        researcher = Agent(
            name="Travel Researcher",
            role="Research travel destinations and activities",
            model=st.session_state.universal_llm,  # Universal LLM!
            description=f"""
            Research {destination} for a {days}-day trip.
            Find popular attractions, restaurants, and accommodations.
            Create a day-by-day itinerary.
            """
        )
        
        try:
            with st.spinner("Planning your trip..."):
                prompt = f"Plan a {days}-day trip to {destination}"
                itinerary = researcher.run(prompt)
                
                st.subheader("Your Travel Itinerary")
                st.write(itinerary.content)
                
        except Exception as e:
            st.error(f"Trip planning failed: {e}")


if __name__ == "__main__":
    # Run basic demo
    print("🚀 Universal Local LLM Demo")
    print("=" * 40)
    
    try:
        demo_basic_usage()
        print("\n" + "=" * 40)
        demo_provider_switching()
    except Exception as e:
        print(f"Demo failed: {e}")