import httpx
import json
import asyncio
from typing import AsyncIterator
from src.core.interfaces.i_infill import IInfillProvider
from src.core.models.completion_models import CompletionConfig
from src.core.utils.stream_filters import fim_stream_filter

class LlamaCppInfillProvider(IInfillProvider):
    def __init__(self, config: dict):
        self.base_url = config.get("base_url", "http://localhost:8080")
        self.model = config.get("model", "default")

    async def infill(self, prefix: str, suffix: str, config: CompletionConfig) -> AsyncIterator[str]:
        url = f"{self.base_url}/completion"
        payload = {
            "prompt": prefix,
            "input_suffix": suffix,
            "stream": True,
            "temperature": config.temperature if config.temperature is not None else 0.0,
            "n_predict": config.max_tokens if config.max_tokens is not None else 128,
            "stop": config.stop if config.stop is not None else [],
            "top_p": config.top_p if config.top_p is not None else 1.0
        }
        
        async def raw_stream():
            try:
                async with httpx.AsyncClient() as client:
                    async with client.stream("POST", url, json=payload, timeout=60.0) as response:
                        if response.status_code != 200:
                            yield f"Erro Llama.cpp ({response.status_code}): {await response.aread()}"
                            return
                            
                        async for line in response.aiter_lines():
                            if line.startswith("data: "):
                                try:
                                    content = line[6:].strip()
                                    data = json.loads(content)
                                    chunk = data.get("content", "")
                                    if chunk:
                                        yield chunk
                                    if data.get("stop", False):
                                        break
                                except (json.JSONDecodeError, KeyError):
                                    continue
            except (GeneratorExit, asyncio.CancelledError):
                return
            except Exception as e:
                yield f"Erro no Llama.cpp Infill: {str(e)}"

        try:
            async for clean_chunk in fim_stream_filter(raw_stream(), suffix=suffix, prefix=prefix, active=True):
                yield clean_chunk
        except (GeneratorExit, asyncio.CancelledError):
            return
