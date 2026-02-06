import httpx
import json
import asyncio
from typing import AsyncIterator
from src.core.interfaces.i_infill import IInfillProvider
from src.core.models.completion_models import CompletionConfig
from src.core.utils.stream_filters import fim_stream_filter

class MistralInfillProvider(IInfillProvider):
    def __init__(self, config: dict):
        self.url = config.get("url", "https://api.mistral.ai/v1/fim/completions")
        self.api_key = config.get("api_key")
        self.model = config.get("model", "codestral-latest")

    async def infill(self, prefix: str, suffix: str, config: CompletionConfig) -> AsyncIterator[str]:
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        
        if config.template:
            prompt = config.template.replace("{{ prefix }}", prefix).replace("{{ suffix }}", suffix)
        else:
            prompt = prefix

        payload = {
            "model": config.model or self.model,
            "prompt": prompt,
            "suffix": suffix if not config.template else "",
            "temperature": config.temperature if config.temperature is not None else 0.2,
            "max_tokens": config.max_tokens if config.max_tokens is not None else 128,
            "stop": config.stop if config.stop is not None else [],
            "top_p": config.top_p if config.top_p is not None else 1.0,
            "stream": True
        }
        
        async def raw_stream():
            try:
                async with httpx.AsyncClient() as client:
                    async with client.stream("POST", self.url, json=payload, headers=headers, timeout=60.0) as response:
                        if response.status_code != 200:
                            yield f"Erro Mistral ({response.status_code}): {await response.aread()}"
                            return
                        async for line in response.aiter_lines():
                            if line.startswith("data: "):
                                content = line[6:].strip()
                                if content == "[DONE]":
                                    break
                                try:
                                    data = json.loads(content)
                                    chunk = data["choices"][0].get("delta", {}).get("content", "")
                                    if chunk:
                                        yield chunk
                                except (json.JSONDecodeError, KeyError):
                                    continue
            except (GeneratorExit, asyncio.CancelledError):
                return
            except Exception as e:
                yield f"Erro no Mistral Infill: {str(e)}"

        try:
            async for clean_chunk in fim_stream_filter(raw_stream(), suffix=suffix, prefix=prefix, active=True):
                yield clean_chunk
        except (GeneratorExit, asyncio.CancelledError):
            return
