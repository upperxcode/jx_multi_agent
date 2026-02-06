import asyncio
import os
import sys

# Adicionar o diretório raiz ao PYTHONPATH
sys.path.append(os.getcwd())

try:
    from src.infra.ai.completions.ollama_infill import OllamaInfillProvider
    from src.core.models.completion_models import CompletionConfig
    from src.core.utils.jx_logs import jx_log
    print("DEBUG: Imports successful", flush=True)
except Exception as e:
    print(f"DEBUG: Import error: {e}", flush=True)
    sys.exit(1)

MODELS = [
    "codellama:latest",
    "qwen2.5-coder:1.5b",
    "stable-code:latest",
    "mistral-nemo:latest",
    "phi4-mini:latest",
    "llama3.2:1b",
    "codestral:latest",
    "deepseek-coder:1.3b",
    "codegemma:2b",
    "qwen2.5-coder:7b",
    "granite3.3:2b",
    "functiongemma:latest",
    "jgmolinawork/gpt5.2-lite:latest",
    "glm-4.7-flash:latest",
    "slekrem/gpt-oss-claude-code-32k:latest",
    "granite4:latest"
]

async def test_model_direct(model_name):
    provider = OllamaInfillProvider({"base_url": "http://localhost:11434", "model": model_name})
    config = CompletionConfig(model=model_name, max_tokens=64, temperature=0.0)
    
    prefix = "def calculate_average(numbers):\n    "
    suffix = "\n    return avg"
    
    from datetime import datetime
    now = datetime.now().strftime("%H:%M:%S")
    print(f"\n[{now}] [TEST] Model: {model_name} ...", flush=True)
    
    try:
        full_content = ""
        async for chunk in provider.infill(prefix, suffix, config):
            full_content += chunk
            
        if full_content.strip():
            # Verificar se há "chatter" (conversas)
            chatter_detected = any(x in full_content.lower() for x in ["não explique", "o código", "substitua", "claro", "entendido"])
            
            if chatter_detected:
                print(f"      ⚠️  CHATTER DETECTED: {repr(full_content.strip())}")
                return "CHATTER"
            
            print(f"      ✅ SUCCESS: {repr(full_content.strip())}")
            return "SUCCESS"
        else:
            print(f"      ⚠️  EMPTY")
            return "EMPTY"
                
    except Exception as e:
        print(f"      ❌ ERROR ({type(e).__name__}): {str(e)}")
        return "ERROR"

async def main():
    print("🚀 Starting Direct Mass Provider Validation...")
    print("-" * 50)
    
    # Garantir que logs de debug apareçam
    import logging
    logging.basicConfig(level=logging.DEBUG)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    
    # Se o multisrc/jx_logs usar outra coisa, ajustamos aqui
    from src.core.utils.jx_logs import jx_log
    jx_log.set_config("DEBUG")
    
    results = {}
    for model in MODELS:
        res = await test_model_direct(model)
        results[model] = res
        
    print("\n" + "=" * 50)
    print("SUMMARY")
    print("-" * 50)
    for model, status in results.items():
        icon = "✅" if status == "SUCCESS" else "⚠️" if status != "ERROR" else "❌"
        print(f"{model:40} : {icon} {status}")

if __name__ == "__main__":
    asyncio.run(main())
