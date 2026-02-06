import json
import httpx
from typing import List, Dict, Any, Optional
from openai import AsyncOpenAI
from src.core.interfaces.i_llm import ILLMProvider

class OpenAIProvider(ILLMProvider):
    def __init__(self, config: Dict[str, Any]):
        self.api_key = config.get("api_key")
        self.model = config.get("model", "gpt-4o")
        self.client = AsyncOpenAI(api_key=self.api_key)

    async def generate(
        self, 
        prompt: str, 
        system_prompt: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        params = {
            "model": self.model,
            "messages": messages,
        }
        
        if tools:
            params["tools"] = tools

        response = await self.client.chat.completions.create(**params)
        message = response.choices[0].message

        # Se houver tool_calls, retornamos no formato padrão
        if message.tool_calls:
            calls = []
            for tc in message.tool_calls:
                calls.append({
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments
                    }
                })
            return json.dumps({"tool_calls": calls})

        return message.content or ""

    async def chat(self, messages: List[Dict[str, Any]]) -> str:
        # Simplificado para o contrato básico
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages
        )
        return response.choices[0].message.content or ""
