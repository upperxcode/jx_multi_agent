import asyncio
import sys
import os
import time

# Adiciona o diretório raiz ao path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.infra.ai.completions.ollama_infill import OllamaInfillProvider
from src.app.completions_manager import CompletionsManager
from src.core.models.completion_models import CompletionConfig

async def verify_cancellation():
    # Setup
    manager = CompletionsManager()
    provider = OllamaInfillProvider({"base_url": "http://localhost:11434"})
    manager.register_provider("Ollama", provider)
    
    prefix = "def slow_task():\n    # Isso vai demorar muito\n"
    suffix = "\n    return True"
    
    # Reduzimos o timeout temporariamente no manager para o teste ser rápido
    # Mas o código atual está fixo em 20s. Vamos testar se o LOG aparece se cancelarmos manualmente o loop?
    # Melhor: vamos forçar um timeout pequeno injetando no manager um valor menor se pudéssemos.
    # Mas como não podemos sem editar o arquivo, vamos apenas rodar e interromper após 2s via código.
    
    print("🚀 Iniciando consulta (Simulando cancelamento após 2s)...")
    
    try:
        iterator = manager.execute_completion(prefix, suffix, provider_name="Ollama")
        
        async with asyncio.timeout(2.0):
            async for chunk in iterator:
                print(chunk, end="", flush=True)
    except asyncio.TimeoutError:
        print("\n\n🛑 [Teste] Timeout manual de 2s atingido. O manager deve ter recebido o sinal.")
        # O iterador será fechado aqui. 
        # Precisamos checar se o log "[Ollama] Sinal de cancelamento recebido" aparece.
    
    await asyncio.sleep(1) # Aguarda o log assíncrono

if __name__ == "__main__":
    asyncio.run(verify_cancellation())
