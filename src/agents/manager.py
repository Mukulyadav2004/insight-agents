"""
Manager Agent - Orchestrator for the Insight Agents system

Components:
- OOD Detection: Checks if query is relevant to e-commerce domain
- Query Augmenter: Adds context (date, user info) to the query
- Agent Router: Routes to Data Presenter or Insight Generator
- Response Guardrails: Validates output before sending to user
"""

import json
from datetime import datetime
from typing import Literal
from src.utils.llm_client import get_llm_client


class QueryAugmenter:
    """Augments user queries with contextual information."""
    
    def augment(self, query: str, context: dict = None) -> str:
        """
        Add context to the user query.
        
        Args:
            query: Original user query
            context: Optional dict with user/session context
        
        Returns:
            Augmented query string
        """
        today = datetime.now().strftime("%Y-%m-%d")
        current_time = datetime.now().strftime("%H:%M")
        
        augmented = f"Context: Today is {today}, current time is {current_time}."
        
        if context:
            if "user_timezone" in context:
                augmented += f" User timezone: {context['user_timezone']}."
            if "store_name" in context:
                augmented += f" Store: {context['store_name']}."
        
        augmented += f"\n\nUser Query: {query}"
        return augmented


class OODDetector:
    """Detects Out-of-Domain queries."""
    
    def __init__(self):
        self.llm = get_llm_client()
        
        # Domain keywords for fast filtering
        self.domain_keywords = {
            "sales", "revenue", "profit", "margin", "inventory", "stock",
            "customer", "order", "product", "advertising", "ads", "acos",
            "roas", "conversion", "traffic", "session", "growth", "trend",
            "performance", "category", "sku", "price", "cost", "expense"
        }
    
    def is_in_domain(self, query: str) -> tuple[bool, str]:
        """
        Check if query is relevant to e-commerce analytics.
        
        Returns:
            (is_valid, reason) tuple
        """
        query_lower = query.lower()
        
        # Fast path: check for domain keywords
        if any(kw in query_lower for kw in self.domain_keywords):
            return True, "Query contains e-commerce terms."
        
        # Slow path: use LLM for ambiguous cases
        messages = [
            {
                "role": "system",
                "content": """You are an e-commerce domain classifier.
Determine if the user query is related to e-commerce business analytics such as:
- Sales, revenue, profit metrics
- Inventory and stock management
- Customer analytics
- Advertising performance (ACoS, ROAS)
- Product performance
- Business trends and insights

Respond with JSON: {"is_valid": true/false, "reason": "brief explanation"}"""
            },
            {"role": "user", "content": query}
        ]
        
        result = self.llm.chat_json(messages)
        return result.get("is_valid", False), result.get("reason", "Unknown")


class AgentRouter:
    """Routes queries to the appropriate worker agent."""
    
    def __init__(self):
        self.llm = get_llm_client()
    
    def route(self, augmented_query: str) -> Literal["data_presenter", "insight_generator"]:
        """
        Determine which worker agent should handle the query.
        
        - data_presenter: For specific data retrieval (numbers, lists, facts)
        - insight_generator: For analysis, trends, explanations, recommendations
        
        Returns:
            Agent name string
        """
        messages = [
            {
                "role": "system",
                "content": """You are a query router for an e-commerce analytics system.
Route the query to one of two agents:

1. "data_presenter" - Use for:
   - Specific data requests (e.g., "What were sales yesterday?")
   - Lists (e.g., "Show me top 5 products")
   - Exact numbers or facts
   - Simple calculations
   
2. "insight_generator" - Use for:
   - Analysis and explanations (e.g., "Why did sales drop?")
   - Trend analysis (e.g., "How is performance trending?")
   - Recommendations (e.g., "What should I do about low stock?")
   - Open-ended questions requiring reasoning

Respond with JSON: {"agent": "data_presenter" or "insight_generator", "reasoning": "brief explanation"}"""
            },
            {"role": "user", "content": augmented_query}
        ]
        
        result = self.llm.chat_json(messages)
        agent = result.get("agent", "data_presenter")
        
        # Validate response
        if agent not in ["data_presenter", "insight_generator"]:
            agent = "data_presenter"  # Default fallback
        
        return agent


class ResponseGuardrails:
    """Validates and sanitizes agent responses before sending to user."""
    
    def __init__(self):
        self.llm = get_llm_client()
    
    def validate(self, query: str, response: str) -> tuple[bool, str]:
        """
        Validate that the response is appropriate.
        
        Checks:
        - Response addresses the query
        - No hallucinated or made-up data
        - Professional tone
        
        Returns:
            (is_valid, validated_response) tuple
        """
        # Basic checks
        if not response or len(response.strip()) < 10:
            return False, "I apologize, but I couldn't generate a response. Please try rephrasing your question."
        
        if "error" in response.lower() and "sql" in response.lower():
            return False, "I encountered an issue retrieving the data. Please try again or rephrase your question."
        
        # For now, pass through most responses
        # In production, you'd add more sophisticated validation
        return True, response


class ManagerAgent:
    """
    Main orchestrator that coordinates the multi-agent system.
    
    Flow:
    1. OOD Detection -> Reject if not e-commerce related
    2. Query Augmentation -> Add context
    3. Routing -> Choose worker agent
    4. (Worker execution happens externally)
    5. Response Guardrails -> Validate output
    """
    
    def __init__(self):
        self.ood_detector = OODDetector()
        self.augmenter = QueryAugmenter()
        self.router = AgentRouter()
        self.guardrails = ResponseGuardrails()
    
    def process_query(self, query: str, context: dict = None) -> dict:
        """
        Process a user query through the manager pipeline.
        
        Returns:
            dict with 'status', 'agent', 'augmented_query', and optional 'error'
        """
        # Step 1: OOD Detection
        is_valid, reason = self.ood_detector.is_in_domain(query)
        if not is_valid:
            return {
                "status": "rejected",
                "error": f"This question doesn't appear to be about your e-commerce business. {reason}",
                "agent": None,
                "augmented_query": None
            }
        
        # Step 2: Query Augmentation
        augmented_query = self.augmenter.augment(query, context)
        
        # Step 3: Routing
        target_agent = self.router.route(augmented_query)
        
        return {
            "status": "routed",
            "agent": target_agent,
            "augmented_query": augmented_query,
            "original_query": query
        }
    
    def validate_response(self, query: str, response: str) -> tuple[bool, str]:
        """Apply guardrails to a worker response."""
        return self.guardrails.validate(query, response)
