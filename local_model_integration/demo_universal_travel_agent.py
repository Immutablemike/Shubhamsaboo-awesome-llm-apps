"""
Universal Travel Agent - Demonstration of Universal Local LLM Integration

This is a modified version of the existing travel agent that showcases
the Universal Local LLM integration with support for Ollama, vLLM, and LM Studio.

Key improvements:
- Auto-detection of available local providers
- Seamless fallback between providers  
- Enhanced performance monitoring
- Better error handling
- Provider switching capabilities
"""

from textwrap import dedent
import streamlit as st
import re
import sys
import os
from datetime import datetime, timedelta
from icalendar import Calendar, Event

# Add the local integration module to path
sys.path.append(os.path.join(os.path.dirname(__file__)))

from universal_local_llm import UniversalLocalLLM, create_local_llm
from config import get_config

# Try importing agno (graceful fallback if not available)
try:
    from agno.agent import Agent
    from agno.tools.serpapi import SerpApiTools
    AGNO_AVAILABLE = True
except ImportError:
    AGNO_AVAILABLE = False
    st.error("agno framework not available. Please install: pip install agno")


def generate_ics_content(plan_text: str, start_date: datetime = None) -> bytes:
    """Generate an ICS calendar file from a travel itinerary text."""
    cal = Calendar()
    cal.add('prodid', '-//Universal AI Travel Planner//github.com//')
    cal.add('version', '2.0')

    if start_date is None:
        start_date = datetime.today()

    # Split the plan into days
    day_pattern = re.compile(r'Day (\d+)[:\s]+(.*?)(?=Day \d+|$)', re.DOTALL)
    days = day_pattern.findall(plan_text)

    if not days:
        # Single event with entire content
        event = Event()
        event.add('summary', "Travel Itinerary")
        event.add('description', plan_text)
        event.add('dtstart', start_date.date())
        event.add('dtend', start_date.date())
        event.add("dtstamp", datetime.now())
        cal.add_component(event)
    else:
        # Process each day
        for day_num, day_content in days:
            day_num = int(day_num)
            current_date = start_date + timedelta(days=day_num - 1)
            
            event = Event()
            event.add('summary', f"Day {day_num} Itinerary")
            event.add('description', day_content.strip())
            event.add('dtstart', current_date.date())
            event.add('dtend', current_date.date())
            event.add("dtstamp", datetime.now())
            cal.add_component(event)

    return cal.to_ical()


def main():
    # Page config
    st.set_page_config(
        page_title="🚀 Universal AI Travel Planner",
        page_icon="🛫",
        layout="wide"
    )
    
    st.title("🚀 Universal AI Travel Planner")
    st.caption("Plan your adventure using ANY local LLM provider! (Ollama, vLLM, LM Studio)")
    
    if not AGNO_AVAILABLE:
        st.stop()
    
    # Sidebar: Provider Status & Configuration
    with st.sidebar:
        st.header("🔧 Provider Configuration")
        
        # Initialize universal LLM if not exists
        if 'universal_llm' not in st.session_state:
            with st.spinner("Detecting local LLM providers..."):
                try:
                    st.session_state.universal_llm = create_local_llm()
                    st.success("✅ Universal LLM initialized!")
                except Exception as e:
                    st.error(f"❌ Failed to initialize: {e}")
                    st.info("Make sure you have at least one provider running:")
                    st.info("- Ollama: `ollama serve`")
                    st.info("- vLLM: See vLLM documentation")
                    st.info("- LM Studio: Start LM Studio server")
                    st.stop()
        
        # Display provider status
        if 'universal_llm' in st.session_state:
            status = st.session_state.universal_llm.get_status()
            
            st.subheader("📊 Provider Status")
            
            # Active provider
            st.success(f"🎯 Active: **{status['active_provider']}**")
            
            # Provider availability
            for provider, available in status['provider_status'].items():
                icon = "✅" if available else "❌"
                st.write(f"{icon} {provider.upper()}")
            
            # Provider switching
            if len(status['available_providers']) > 1:
                st.subheader("🔄 Switch Provider")
                new_provider = st.selectbox(
                    "Choose Provider:",
                    status['available_providers'],
                    index=status['available_providers'].index(status['active_provider'])
                )
                
                if st.button("Switch") and new_provider != status['active_provider']:
                    try:
                        st.session_state.universal_llm.switch_provider(new_provider)
                        st.success(f"Switched to {new_provider}!")
                        st.experimental_rerun()
                    except Exception as e:
                        st.error(f"Switch failed: {e}")
            
            # Model configuration
            st.subheader("⚙️ Model Configuration")
            config = get_config()
            
            model_options = config.list_model_presets()
            current_model = st.session_state.universal_llm.model_name
            
            if current_model not in model_options:
                model_options.append(current_model)
            
            selected_model = st.selectbox(
                "Model:",
                model_options,
                index=model_options.index(current_model) if current_model in model_options else 0
            )
            
            if selected_model != current_model:
                st.session_state.universal_llm.model_name = selected_model
                st.success(f"Model changed to {selected_model}")
    
    # Main interface
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.header("✈️ Plan Your Trip")
        
        destination = st.text_input(
            "🌍 Where do you want to travel?",
            placeholder="e.g., Paris, France"
        )
        
        days = st.slider(
            "📅 How many days?",
            min_value=1,
            max_value=21,
            value=7,
            help="Duration of your trip"
        )
        
        # Advanced options
        with st.expander("🎛️ Advanced Options"):
            budget = st.selectbox(
                "💰 Budget Level:",
                ["Budget", "Mid-range", "Luxury"],
                index=1
            )
            
            interests = st.multiselect(
                "🎯 Interests:",
                ["Culture", "Food", "Adventure", "Relaxation", "History", "Nature", "Shopping"],
                default=["Culture", "Food"]
            )
            
            temperature = st.slider(
                "🌡️ Creativity Level:",
                min_value=0.1,
                max_value=1.0,
                value=0.7,
                step=0.1,
                help="Higher values = more creative suggestions"
            )
        
        # SerpAPI key for web search
        serp_api_key = st.text_input(
            "🔑 SerpAPI Key (optional)",
            type="password",
            help="For real-time travel information"
        )
    
    with col2:
        st.header("📊 Provider Info")
        
        if 'universal_llm' in st.session_state:
            status = st.session_state.universal_llm.get_status()
            
            # Display current setup
            st.info(f"**Provider:** {status['active_provider']}")
            st.info(f"**Model:** {st.session_state.universal_llm.model_name}")
            
            # Quick stats
            if hasattr(st.session_state, 'generation_count'):
                st.metric("Generations", st.session_state.generation_count)
            
            if hasattr(st.session_state, 'avg_response_time'):
                st.metric("Avg Response Time", f"{st.session_state.avg_response_time:.2f}s")
    
    # Generate itinerary
    if st.button("🚀 Generate Itinerary", type="primary") and destination:
        if 'universal_llm' not in st.session_state:
            st.error("Please initialize the Universal LLM first")
            return
        
        with st.spinner(f"Creating your {days}-day {destination} adventure..."):
            try:
                # Update LLM parameters
                st.session_state.universal_llm.kwargs.update({
                    'temperature': temperature,
                    'max_tokens': 2000
                })
                
                # Setup tools
                tools = []
                if serp_api_key:
                    tools.append(SerpApiTools(api_key=serp_api_key))
                
                # Create researcher agent
                researcher = Agent(
                    name="Travel Researcher",
                    role="Expert travel researcher and itinerary planner",
                    model=st.session_state.universal_llm,  # Our universal LLM!
                    tools=tools,
                    description=dedent(f"""
                        You are a world-class travel researcher specializing in {destination}.
                        Create detailed, personalized travel itineraries that match user preferences.
                        
                        User preferences:
                        - Duration: {days} days
                        - Budget: {budget}
                        - Interests: {', '.join(interests)}
                        
                        Provide day-by-day recommendations including:
                        - Must-see attractions and activities
                        - Restaurant recommendations for each meal
                        - Transportation tips
                        - Cultural insights and local tips
                        - Estimated costs and timing
                    """)
                )
                
                # Create planner agent  
                planner = Agent(
                    name="Travel Planner",
                    role="Professional travel itinerary organizer",
                    model=st.session_state.universal_llm,
                    description=dedent("""
                        You organize research into detailed, practical day-by-day itineraries.
                        Format responses clearly with:
                        
                        Day 1: [Location/Theme]
                        - Morning: [Activity with time and details]
                        - Lunch: [Restaurant with cuisine type]
                        - Afternoon: [Activity with time and details]
                        - Dinner: [Restaurant with cuisine type]
                        - Evening: [Optional activity]
                        
                        Include practical information like transportation, costs, and booking tips.
                    """)
                )
                
                # Track performance
                start_time = datetime.now()
                
                # Step 1: Research
                research_prompt = f"""
                Research {destination} for a {days}-day {budget.lower()} trip.
                Focus on: {', '.join(interests)}.
                Find top attractions, restaurants, and insider tips.
                """
                
                research_result = researcher.run(research_prompt)
                
                # Step 2: Plan
                planning_prompt = f"""
                Create a detailed {days}-day itinerary for {destination} based on this research:
                
                {research_result.content if hasattr(research_result, 'content') else research_result}
                
                Make it practical and engaging for someone interested in: {', '.join(interests)}
                Budget level: {budget}
                """
                
                itinerary_result = planner.run(planning_prompt)
                
                # Calculate performance metrics
                end_time = datetime.now()
                response_time = (end_time - start_time).total_seconds()
                
                # Update session state metrics
                if 'generation_count' not in st.session_state:
                    st.session_state.generation_count = 0
                if 'total_response_time' not in st.session_state:
                    st.session_state.total_response_time = 0
                
                st.session_state.generation_count += 1
                st.session_state.total_response_time += response_time
                st.session_state.avg_response_time = st.session_state.total_response_time / st.session_state.generation_count
                
                # Display results
                st.success(f"✅ Itinerary created in {response_time:.2f} seconds!")
                
                # Store itinerary
                itinerary_content = itinerary_result.content if hasattr(itinerary_result, 'content') else str(itinerary_result)
                st.session_state.itinerary = itinerary_content
                
                # Display itinerary
                st.subheader(f"🗺️ Your {days}-Day {destination} Adventure")
                st.write(itinerary_content)
                
                # Calendar download
                st.subheader("📅 Download Calendar")
                
                col1, col2 = st.columns(2)
                with col1:
                    start_date = st.date_input("Trip start date:", datetime.now().date())
                
                with col2:
                    if st.button("📥 Download .ics Calendar"):
                        try:
                            ics_content = generate_ics_content(itinerary_content, datetime.combine(start_date, datetime.min.time()))
                            st.download_button(
                                label="📅 Download Calendar File",
                                data=ics_content,
                                file_name=f"{destination.replace(' ', '_')}_itinerary.ics",
                                mime="text/calendar"
                            )
                        except Exception as e:
                            st.error(f"Calendar generation failed: {e}")
                
            except Exception as e:
                st.error(f"❌ Itinerary generation failed: {e}")
                st.error("Please check your provider setup and try again")
    
    # Show previous itinerary if exists
    elif hasattr(st.session_state, 'itinerary') and st.session_state.itinerary:
        st.subheader("📋 Previous Itinerary")
        st.write(st.session_state.itinerary)
    
    # Footer
    st.markdown("---")
    st.markdown("""
    **🚀 Universal Local LLM Integration Demo**
    
    This travel agent demonstrates seamless integration with multiple local LLM providers:
    - **Ollama** - Easy local model hosting
    - **vLLM** - High-performance inference server  
    - **LM Studio** - User-friendly GUI interface
    
    The system automatically detects available providers and allows switching between them
    without changing your code!
    """)


if __name__ == "__main__":
    main()