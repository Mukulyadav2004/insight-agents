"""
Insight Generator Agent - Handles analytical and recommendation queries

Architecture (from paper diagram):
- Planner: Task decomposition, domain-aware routing
- Executor: Analytical tools (pandas, statistics)
- Generator: Customized prompting for narrative insights
"""

import json
import os
import pandas as pd
from typing import Any
from src.utils.llm_client import get_llm_client
from src.utils.database import execute_sql
from src.business_logic import metrics


class InsightPlanner:
    """
    Plans how to analyze data and generate insights.
    Domain-aware routing to different analysis strategies.
    """
    
    def __init__(self):
        self.llm = get_llm_client()
    
    def plan(self, augmented_query: str) -> dict:
        """
        Generate an analysis plan for the query.
        
        Returns:
            dict with 'analysis_type', 'data_queries', 'metrics_to_analyze'
        """
        messages = [
            {
                "role": "system",
                "content": """You are an insight planning system for e-commerce analytics.
Given a query, determine what analysis is needed.

Analysis types:
- trend_analysis: Comparing metrics over time
- comparative_analysis: Comparing different products/categories
- root_cause_analysis: Understanding why something happened
- recommendation: Suggesting actions based on data

Respond with JSON:
{
    "analysis_type": "one of the types above",
    "reasoning": "why this analysis type",
    "data_queries": [
        {"purpose": "what this query retrieves", "sql": "SELECT ..."}
    ],
    "metrics_to_analyze": ["list of relevant metrics like sales_growth, margin, etc."],
    "time_period": "relevant time period for analysis"
}"""
            },
            {"role": "user", "content": augmented_query}
        ]
        
        return self.llm.chat_json(messages)


class InsightExecutor:
    """
    Executes analytical operations using pandas and statistical tools.
    """
    
    def __init__(self):
        pass
    
    def execute(self, plan: dict) -> dict:
        """
        Execute the analysis plan.
        
        Returns:
            dict with raw data, computed metrics, and statistics
        """
        results = {
            "data": {},
            "metrics": {},
            "statistics": {}
        }
        
        # Execute data queries
        for query_spec in plan.get("data_queries", []):
            purpose = query_spec.get("purpose", "data")
            sql = query_spec.get("sql", "")
            
            if sql:
                data = execute_sql(sql)
                results["data"][purpose] = data
                
                # Convert to DataFrame for analysis
                if data and not isinstance(data[0], dict) or (data and "error" not in data[0]):
                    df = pd.DataFrame(data)
                    
                    # Compute basic statistics
                    if len(df) > 0:
                        for col in df.select_dtypes(include=['float64', 'int64']).columns:
                            results["statistics"][f"{purpose}_{col}"] = {
                                "mean": float(df[col].mean()),
                                "std": float(df[col].std()) if len(df) > 1 else 0,
                                "min": float(df[col].min()),
                                "max": float(df[col].max()),
                                "total": float(df[col].sum())
                            }
        
        # Compute requested metrics
        for metric_name in plan.get("metrics_to_analyze", []):
            if metric_name == "sales_growth" and "current_sales" in results["data"] and "previous_sales" in results["data"]:
                current = sum(r.get("revenue", 0) for r in results["data"]["current_sales"])
                previous = sum(r.get("revenue", 0) for r in results["data"]["previous_sales"])
                results["metrics"]["sales_growth"] = metrics.calculate_sales_growth(current, previous)
        
        return results


class InsightGenerator:
    """
    Generates narrative insights using customized prompting.
    Domain knowledge is injected into the prompt.
    """
    
    def __init__(self):
        self.llm = get_llm_client()
        
        # Domain knowledge for different analysis types
        self.domain_knowledge = {
            "trend_analysis": """
When analyzing trends:
- Consider seasonality (weekends vs weekdays, holidays)
- Compare to same period last year if available
- Look for consistent patterns vs anomalies
- A 5-10% fluctuation is often normal
""",
            "root_cause_analysis": """
When investigating causes:
- Check for external factors (competitor actions, market changes)
- Look at related metrics (did traffic drop? conversion? both?)
- Consider inventory issues (stockouts can cause sales drops)
- Review advertising spend changes
""",
            "recommendation": """
When making recommendations:
- Base suggestions on data, not assumptions
- Consider the seller's capacity to implement
- Prioritize high-impact, low-effort actions
- Be specific with numbers when possible
"""
        }
    
    def generate(self, query: str, plan: dict, results: dict) -> str:
        """
        Generate a detailed insight narrative.
        """
        analysis_type = plan.get("analysis_type", "general")
        domain_context = self.domain_knowledge.get(analysis_type, "")
        
        # Format data for prompt
        data_summary = json.dumps(results.get("data", {}), indent=2, default=str)
        stats_summary = json.dumps(results.get("statistics", {}), indent=2, default=str)
        metrics_summary = json.dumps(results.get("metrics", {}), indent=2, default=str)
        
        messages = [
            {
                "role": "system",
                "content": f"""You are a senior e-commerce analyst providing insights to a seller.
Your analysis should be:
- Data-driven but easy to understand
- Actionable with specific recommendations
- Structured with clear sections
- Honest about limitations in the data

{domain_context}

Format your response with:
1. **Summary**: One sentence key finding
2. **Analysis**: Detailed breakdown of what the data shows
3. **Insights**: What this means for the business
4. **Recommendations**: Specific actions to take (if applicable)"""
            },
            {
                "role": "user",
                "content": f"""Query: {query}

Analysis Type: {analysis_type}
Reasoning: {plan.get('reasoning', '')}

Data Retrieved:
{data_summary}

Computed Statistics:
{stats_summary}

Metrics:
{metrics_summary}

Please provide a comprehensive analysis and insights."""
            }
        ]
        
        return self.llm.chat(messages, temperature=0.7)


class InsightGeneratorAgent:
    """
    Main Insight Generator agent that coordinates Planner -> Executor -> Generator.
    """
    
    def __init__(self):
        self.planner = InsightPlanner()
        self.executor = InsightExecutor()
        self.generator = InsightGenerator()
    
    def run(self, augmented_query: str, original_query: str) -> dict:
        """
        Process an insight request through the full pipeline.
        
        Returns:
            dict with 'response', 'plan', 'results', and 'status'
        """
        # Step 1: Plan the analysis
        plan = self.planner.plan(augmented_query)
        
        # Step 2: Execute data retrieval and analysis
        results = self.executor.execute(plan)
        
        # Step 3: Generate insight narrative
        response = self.generator.generate(original_query, plan, results)
        
        return {
            "status": "success",
            "response": response,
            "analysis_type": plan.get("analysis_type", "general"),
            "plan": plan,
            "results": results
        }
