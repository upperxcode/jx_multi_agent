import httpx
from src.core.interfaces.i_llm import ILLMProvider

class OllamaProvider(ILLMProvider):
    def __init__(self, config: dict):
        self.base_url = config.get("base_url", "http://localhost:11434")
        self.model = config.get("model", "llama3")

    async def generate(self, prompt: str, system_prompt: str = None, tools: list = None) -> str:
        url = f"{self.base_url}/api/chat"  # Usamos /api/chat para suporte melhor a ferramentas
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False
        }
        if tools:
            # Ollama espera ferramentas no formato do OpenAI
            payload["tools"] = tools

        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, timeout=180.0)
            response.raise_for_status()
            message = response.json().get("message", {})
            content = message.get("content", "")
            
            # 1. Detecção nativa do Ollama
            if message.get("tool_calls"):
                normalized_calls = []
                for call in message["tool_calls"]:
                    # Garante formato OpenAI: {"function": {"name": ..., "arguments": ...}}
                    if "function" not in call and "name" in call:
                        normalized_calls.append({
                            "type": "function",
                            "function": {"name": call["name"], "arguments": call.get("arguments", {})}
                        })
                    else:
                        normalized_calls.append(call)
                import json
                return json.dumps({"tool_calls": normalized_calls})
            
            # 2. Heurística: se for um JSON que parece tool call (formato direto)
            if content.strip().startswith("{") and "name" in content and "arguments" in content:
                try:
                    import json
                    potential_call = json.loads(content)
                    if "name" in potential_call and "function" not in potential_call:
                        # Normaliza para o formato esperado
                        normalized = {
                            "type": "function",
                            "function": {"name": potential_call["name"], "arguments": potential_call.get("arguments", {})}
                        }
                        return json.dumps({"tool_calls": [normalized]})
                except:
                    pass

            return content

    async def chat(self, messages: list) -> str:
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False
        }
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, timeout=30.0)
            response.raise_for_status()
            return response.json().get("message", {}).get("content", "")
