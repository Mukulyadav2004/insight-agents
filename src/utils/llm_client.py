"""
LLM Client - Wrapper for Google Gemini API calls

Provides a unified interface for LLM interactions using Gemini 2.5 Pro.
"""

import os
import json
import re
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# Configure the Gemini API
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))


class LLMClient:
    """Wrapper for Google Gemini API calls."""
    
    def __init__(self, model: str = "gemini-2.5-pro"):
        self.model = genai.GenerativeModel(model)
    
    def _convert_messages(self, messages: list[dict]) -> tuple[str, list]:
        """
        Convert OpenAI-style messages to Gemini format.
        
        Returns:
            (system_instruction, chat_history)
        """
        system_instruction = ""
        history = []
        
        for msg in messages:
            role = msg["role"]
            content = msg["content"]
            
            if role == "system":
                system_instruction = content
            elif role == "user":
                history.append({"role": "user", "parts": [content]})
            elif role == "assistant":
                history.append({"role": "model", "parts": [content]})
        
        return system_instruction, history
    
    def chat(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        response_format: str = None
    ) -> str:
        """
        Send a chat completion request.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature (0-1)
            response_format: Optional "json" for JSON output
        
        Returns:
            The model's response content
        """
        system_instruction, history = self._convert_messages(messages)
        
        # If JSON format requested, add instruction
        if response_format == "json":
            system_instruction += "\n\nIMPORTANT: You must respond with valid JSON only. No markdown, no code blocks, just raw JSON."
        
        # Create model with system instruction
        model = genai.GenerativeModel(
            model_name=self.model.model_name,
            system_instruction=system_instruction if system_instruction else None,
            generation_config=genai.GenerationConfig(
                temperature=temperature,
            )
        )
        
        # Start chat and get response
        if len(history) > 1:
            # Multi-turn conversation
            chat = model.start_chat(history=history[:-1])
            response = chat.send_message(history[-1]["parts"][0])
        else:
            # Single turn
            response = model.generate_content(history[0]["parts"][0] if history else "")
        
        return response.text
    
    def chat_json(self, messages: list[dict], temperature: float = 0.3) -> dict:
        """
        Send a chat request and parse JSON response.
        
        Args:
            messages: List of message dicts
            temperature: Lower default for structured output
        
        Returns:
            Parsed JSON as dict
        """
        content = self.chat(messages, temperature=temperature, response_format="json")
        
        # Clean up response - remove markdown code blocks if present
        content = content.strip()
        if content.startswith("```"):
            # Remove ```json and ``` wrapper
            content = re.sub(r'^```(?:json)?\s*', '', content)
            content = re.sub(r'\s*```$', '', content)
        
        return json.loads(content)


# Singleton instance
_client = None

def get_llm_client(model: str = "gemini-2.5-pro") -> LLMClient:
    """Get or create the LLM client singleton."""
    global _client
    if _client is None:
        _client = LLMClient(model=model)
    return _client
