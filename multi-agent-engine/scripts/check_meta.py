import asyncio
import os
import sys
sys.path.append(os.getcwd())
from src.infra.ai.completions.ollama_infill import OllamaInfillProvider

async def check():
    p = OllamaInfillProvider({"base_url": "http://localhost:11434"})
    meta = await p._get_model_metadata("codegemma:2b")
    print(f"METADATA: {meta}")

if __name__ == "__main__":
    asyncio.run(check())
