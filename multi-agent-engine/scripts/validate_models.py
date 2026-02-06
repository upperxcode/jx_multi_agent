import asyncio
import httpx
import json
import sys

# Lista de modelos extraída do seu prompt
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

BASE_URL = "http://localhost:8000/completions"

async def test_model(model_name):
    payload = {
        "prefix": "def calculate_average(numbers):\n    ",
        "suffix": "\n    return avg",
        "provider": "Ollama",
        "config": {
            "model": model_name,
            "temperature": 0.0,
            "max_tokens": 64
        }
    }
    
    print(f"\n[TEST] Model: {model_name} ...", end=" ", flush=True)
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(BASE_URL, json=payload)
            
            if response.status_code != 200:
                print(f"FAILED (Status {response.status_code})")
                print(f"      Body: {response.text}")
                return False
                
            # Coleta o stream
            full_content = ""
            async for chunk in response.aiter_text():
                full_content += chunk
            
            if full_content.strip():
                print("SUCCESS ✅")
                print(f"      Output: {repr(full_content.strip())}")
                return True
            else:
                print("EMPTY ⚠️")
                print(f"      Raw Output: {repr(full_content)}")
                return False
                
    except Exception as e:
        print(f"ERROR ❌ ({type(e).__name__})")
        return False

async def main():
    print("🚀 Starting Mass Model Validation...")
    print(f"Target: {BASE_URL}")
    print("-" * 50)
    
    results = []
    for model in MODELS:
        success = await test_model(model)
        results.append((model, success))
        
    print("\n" + "=" * 50)
    print("SUMMARY")
    print("-" * 50)
    for model, success in results:
        status = "✅ PASS" if success else "❌ FAIL/EMPTY"
        print(f"{model:30} : {status}")

if __name__ == "__main__":
    asyncio.run(main())
