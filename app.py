"""
Insight Agents - Streamlit Chat Interface

A conversational UI for the multi-agent e-commerce analytics system.
"""

import streamlit as st
import sys
import os
import json

# Add project root to path (so "src." imports work)
sys.path.insert(0, os.path.dirname(__file__))

from src.agents import ManagerAgent, DataPresenterAgent, InsightGeneratorAgent
from src.utils.database import init_mock_database, execute_sql


class InsightAgentsApp:
    """Streamlit application for Insight Agents."""
    
    def __init__(self):
        if "initialized" not in st.session_state:
            # Initialize database and agents
            init_mock_database()
            st.session_state.manager = ManagerAgent()
            st.session_state.data_presenter = DataPresenterAgent()
            st.session_state.insight_generator = InsightGeneratorAgent()
            st.session_state.messages = []
            st.session_state.initialized = True
    
    def process_query(self, query: str) -> dict:
        """Process a query through the multi-agent system."""
        manager = st.session_state.manager
        
        # Step 1: Manager processes
        manager_result = manager.process_query(query)
        
        if manager_result["status"] == "rejected":
            return {
                "response": manager_result["error"],
                "agent": "manager",
                "thinking": None,
                "plan": None
            }
        
        # Step 2: Route to worker
        target = manager_result["agent"]
        augmented = manager_result["augmented_query"]
        
        if target == "data_presenter":
            result = st.session_state.data_presenter.run(augmented, query)
        else:
            result = st.session_state.insight_generator.run(augmented, query)
        
        # Step 3: Guardrails
        _, validated = manager.validate_response(query, result["response"])
        
        return {
            "response": validated,
            "agent": target,
            "thinking": result.get("thinking", result.get("analysis_type", "")),
            "plan": result.get("plan", [])
        }
    
    def run(self):
        """Main Streamlit app."""
        st.set_page_config(
            page_title="Insight Agents",
            page_icon="📊",
            layout="wide"
        )
        
        # Header
        st.title("📊 Insight Agents")
        st.caption("Your AI-powered e-commerce analytics assistant")
        
        # Sidebar with sample queries
        with st.sidebar:
            st.header("💡 Sample Queries")
            
            sample_queries = [
                "What were the total sales yesterday?",
                "Show me products that are low on stock",
                "What's my gross margin for Electronics?",
                "Why did sales drop this week?",
                "What's my advertising ROAS?",
                "Which category performs best?"
            ]
            
            for query in sample_queries:
                if st.button(query, key=query):
                    st.session_state.pending_query = query
            
            st.divider()
            st.header("🗄️ Database Schema")
            st.code("""
products: product_id, name, 
          category, price, cost,
          stock_quantity

sales: sale_id, product_id,
       quantity, revenue, sale_date

advertising: ad_id, product_id,
             spend, impressions,
             clicks, sales, date
            """, language="sql")
        
        # Chat container
        chat_container = st.container()
        
        with chat_container:
            # Display message history
            for msg in st.session_state.messages:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])
                    
                    # Show thinking/plan in expander for assistant messages
                    if msg["role"] == "assistant" and msg.get("debug"):
                        with st.expander("🔍 View Agent Reasoning"):
                            st.write(f"**Agent Used:** {msg['debug'].get('agent', 'N/A')}")
                            if msg['debug'].get('thinking'):
                                st.write(f"**Thinking:** {msg['debug']['thinking']}")
                            if msg['debug'].get('plan'):
                                st.write("**Execution Plan:**")
                                st.json(msg['debug']['plan'])
        
        # Check for pending query from sidebar
        if "pending_query" in st.session_state:
            query = st.session_state.pending_query
            del st.session_state.pending_query
            self._handle_query(query)
            st.rerun()
        
        # Chat input
        if prompt := st.chat_input("Ask about your store's data..."):
            self._handle_query(prompt)
            st.rerun()
    
    def _handle_query(self, query: str):
        """Handle a user query."""
        # Add user message
        st.session_state.messages.append({"role": "user", "content": query})
        
        # Process with agents
        with st.spinner("Analyzing..."):
            result = self.process_query(query)
        
        # Add assistant response
        st.session_state.messages.append({
            "role": "assistant",
            "content": result["response"],
            "debug": {
                "agent": result["agent"],
                "thinking": result["thinking"],
                "plan": result["plan"]
            }
        })


if __name__ == "__main__":
    app = InsightAgentsApp()
    app.run()
