import time
from typing import List
from . import schemas

class MockLLMService:
    @staticmethod
    def generate_prompt(agent_name: str, agent_role: str, tools: List[schemas.Tool], user_input: str) -> str:
        """
        Combines agent configuration and user input into a final system prompt.
        """
        tool_names = ", ".join([t.name for t in tools]) if tools else "No tools"
        
        prompt = (
            f"SYSTEM: You are {agent_name}, a {agent_role}.\n"
            f"You have access to these tools: [{tool_names}].\n"
            f"USER: {user_input}\n"
        )
        return prompt

    @staticmethod
    def call_llm(prompt: str, model: str) -> str:
        """
        Simulates a network call to an LLM provider.
        """
        # Simulate network latency
        time.sleep(0.5) 
        
        # Return a deterministic mock response
        return (
            f"[MOCK RESPONSE from {model}]\n"
            f"Processed: {len(prompt)} chars.\n"
            f"Output: I have analyzed the task using my tools. Here is the result."
        )