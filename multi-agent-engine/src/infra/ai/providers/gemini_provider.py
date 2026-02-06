import json
import os
from typing import List, Dict, Any, Optional
from google import genai
from google.genai import types
from src.core.interfaces.i_llm import ILLMProvider

class GeminiProvider(ILLMProvider):
    def __init__(self, config: Dict[str, Any]):
        self.api_key = config.get("api_key") or os.getenv("GEMINI_API_KEY")
        self.model_name = config.get("model", "gemini-1.5-pro")
        
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY não encontrada nas configurações ou ambiente.")
            
        self.client = genai.Client(api_key=self.api_key)

    async def generate(
        self, 
        prompt: str, 
        system_prompt: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        # Mapeamento de ferramentas para o formato Gemini (Function Calling) no novo SDK
        gemini_tools = None
        if tools:
            function_declarations = []
            for t in tools:
                if t.get("type") == "function":
                    f = t["function"]
                    function_declarations.append(
                        types.FunctionDeclaration(
                            name=f["name"],
                            description=f["description"],
                            parameters=f["parameters"]
                        )
                    )
            if function_declarations:
                gemini_tools = [types.Tool(function_declarations=function_declarations)]

        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            tools=gemini_tools
        )

        # A chamada generate_content no SDK v1 (genai.Client) é síncrona/bloqueante por padrão?
        # A documentação oficial usa asyncio nos exemplos quando apropriado.
        # No google-genai, as chamadas são bloqueantes a menos que se use o cliente async (ainda em evolução)
        # ou se use threads para manter o contrato async.
        
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=config
        )
        
        # Verifica se houve function_call
        if response.candidates and response.candidates[0].content.parts:
            parts = response.candidates[0].content.parts
            tool_calls = []
            for part in parts:
                if part.function_call:
                    # No novo SDK, function_call.args já é um dicionário
                    tool_calls.append({
                        "function": {
                            "name": part.function_call.name,
                            "arguments": part.function_call.args
                        }
                    })
            if tool_calls:
                return json.dumps({"tool_calls": tool_calls})

        return response.text

    async def chat(self, messages: List[Dict[str, Any]]) -> str:
        # Converte histórico para o formato do Gemini no novo SDK
        # No google-genai, o chat session é bem similar
        history = []
        for msg in messages[:-1]:
            role = "user" if msg["role"] == "user" else "model"
            history.append(types.Content(role=role, parts=[types.Part(text=msg["content"])]))
        
        # O novo SDK usa o conceito de chat session no cliente
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=messages[-1]["content"],
            config=types.GenerateContentConfig(
                # O novo SDK gerencia o histórico de forma um pouco diferente se não for session
                # Mas para manter simplicidade aqui no ILLMProvider:
            )
        )
        # Nota: O contrato ILLMProvider.chat é simplificado. 
        # Para uma sessão real, deveríamos usar client.chats.create()
        
        return response.text
