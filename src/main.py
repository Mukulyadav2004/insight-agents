"""
Main Entry Point - Insight Agents System

Orchestrates the multi-agent conversation flow.
"""

import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.dirname(__file__))

from agents import ManagerAgent, DataPresenterAgent, InsightGeneratorAgent
from utils.database import init_mock_database


class InsightAgentsSystem:
    """
    Main system that coordinates the multi-agent workflow.
    
    Flow:
    1. User query -> Manager Agent (OOD check, routing)
    2. Manager routes to Data Presenter or Insight Generator
    3. Worker agent processes and returns response
    4. Manager applies guardrails
    5. Response returned to user
    """
    
    def __init__(self):
        self.manager = ManagerAgent()
        self.data_presenter = DataPresenterAgent()
        self.insight_generator = InsightGeneratorAgent()
    
    def process(self, query: str, context: dict = None) -> dict:
        """
        Process a user query through the multi-agent system.
        
        Args:
            query: User's natural language query
            context: Optional context (store info, preferences)
        
        Returns:
            dict with 'response', 'agent_used', 'thinking', and 'debug_info'
        """
        # Step 1: Manager processes the query
        manager_result = self.manager.process_query(query, context)
        
        if manager_result["status"] == "rejected":
            return {
                "response": manager_result["error"],
                "agent_used": "manager",
                "thinking": "Query rejected by OOD detector",
                "debug_info": manager_result
            }
        
        # Step 2: Route to appropriate worker
        target_agent = manager_result["agent"]
        augmented_query = manager_result["augmented_query"]
        
        if target_agent == "data_presenter":
            worker_result = self.data_presenter.run(augmented_query, query)
        else:
            worker_result = self.insight_generator.run(augmented_query, query)
        
        # Step 3: Apply guardrails
        is_valid, validated_response = self.manager.validate_response(
            query, worker_result["response"]
        )
        
        return {
            "response": validated_response,
            "agent_used": target_agent,
            "thinking": worker_result.get("thinking", worker_result.get("analysis_type", "")),
            "plan": worker_result.get("plan", []),
            "debug_info": {
                "manager": manager_result,
                "worker": worker_result
            }
        }


def main():
    """CLI interface for testing."""
    print("Initializing Insight Agents System...")
    
    # Initialize mock database
    init_mock_database()
    
    # Create system
    system = InsightAgentsSystem()
    
    print("\n" + "="*50)
    print("Insight Agents - E-commerce Analytics Assistant")
    print("="*50)
    print("\nType your questions or 'quit' to exit.\n")
    
    while True:
        try:
            query = input("You: ").strip()
            if query.lower() in ["quit", "exit", "q"]:
                break
            if not query:
                continue
            
            print("\nProcessing...\n")
            result = system.process(query)
            
            print(f"[Agent: {result['agent_used']}]")
            print(f"\n{result['response']}\n")
            print("-" * 50)
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error: {e}\n")
    
    print("Goodbye!")


if __name__ == "__main__":
    main()
