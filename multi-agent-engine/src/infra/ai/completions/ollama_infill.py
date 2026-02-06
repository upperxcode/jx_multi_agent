import httpx
import json
import asyncio
import re
import time
from datetime import datetime
from typing import AsyncIterator, List, Dict, Any, Optional

# Core & Interfaces
from src.core.interfaces.i_infill import IInfillProvider
from src.core.interfaces.base import CodeInfillProvider, InfillResult
from src.core.models.completion_models import CompletionConfig
from src.core.models.ollama_model import ModelProfile
from src.core.models.fim_strategy_factory import FimStrategyFactory
from src.infra.ai.completions.model_capabilities_registry import ModelCapabilitiesRegistry

# Utils
from src.core.utils.jx_logs import jx_log
from src.core.utils.language_utils import remove_code_comments

class OllamaInfillProvider(CodeInfillProvider, IInfillProvider):
    """
    Implementação Ollama consolidada. 
    Suporta tanto a interface legada (infill) quanto a nova interface agnóstica (get_completions).
    """

    def __init__(self, config: dict):
        self.registry = ModelCapabilitiesRegistry()
        self.base_url = config.get("base_url", "http://localhost:11434")
        self.default_model = config.get("model", "codegemma:2b")

    # --- NOVA INTERFACE (Agnóstica) ---
    async def get_completions(
        self, 
        prefix: str, 
        suffix: str, 
        options: dict
    ) -> AsyncIterator[InfillResult]:
        """Gera sugestões usando streaming e o novo sistema de perfis."""
        model_name = options.get("model") or self.default_model
        
        # 1. Obter ou Descobrir Perfil
        profile = await self._get_or_discover_profile(model_name)
        
        # 2. Configurar Payload
        payload = self._build_smart_payload(prefix, suffix, options, profile)
        
        # 3. Execução
        async for chunk in self._execute_ollama_request(payload):
            yield InfillResult(text=chunk)

    # --- INTERFACE LEGADA (Compatibilidade) ---
    async def infill(self, prefix: str, suffix: str, config: CompletionConfig) -> AsyncIterator[str]:
        """Implementação da interface antiga usando a nova lógica interna."""
        options = {
            "model": config.model,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
            "stop": config.stop,
            "stream": True 
        }
        async for result in self.get_completions(prefix, suffix, options):
            yield result.text

    # --- MÉTODOS PRIVADOS ---

    async def _get_or_discover_profile(self, model_name: str) -> ModelProfile:
        """Busca no registro ou faz consulta ao Ollama para catalogar o modelo."""
        report = self.registry.get_model_report(model_name)
        if report:
            if isinstance(report, dict):
                if "model_name" not in report: report["model_name"] = model_name
                if "fim_tokens" in report and isinstance(report["fim_tokens"], dict):
                    ft = report["fim_tokens"]
                    if "pre" in ft: ft["prefix"] = ft.pop("pre")
                    if "suf" in ft: ft["suffix"] = ft.pop("suf")
                    if "mid" in ft: ft["middle"] = ft.pop("mid")
            return ModelProfile(**report)

        jx_log.info(f"🔍 Catalogando novo modelo: {model_name}")
        show_data = await self._fetch_ollama_show(model_name)
        profile = FimStrategyFactory.discover(show_data)
        self.registry.register_model(model_name, profile.dict())
        return profile

    async def _fetch_ollama_show(self, model_name: str) -> Dict[str, Any]:
        """Consulta o endpoint /api/show do Ollama."""
        url = f"{self.base_url}/api/show"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(url, json={"name": model_name})
                if resp.status_code == 200:
                    data = resp.json()
                    if "name" not in data: data["name"] = model_name
                    return data
        except Exception as e:
            jx_log.error(f"Falha ao consultar /api/show para {model_name}: {e}")
        return {"name": model_name, "capabilities": ["completion"]}

    def _build_smart_payload(self, prefix: str, suffix: str, options: dict, profile: ModelProfile) -> dict:
        """Constrói o payload do Ollama baseando-se na capacidade detectada."""
        perfect_stop = self._extract_perfect_stop(suffix)
        stops = profile.stop_tokens + ["\n\n", "class ", "def ", "void ", "```"]
        if perfect_stop: stops.append(perfect_stop)
        if options.get("stop"): stops.extend(options["stop"])

        payload = {
            "model": profile.model_name,
            "stream": options.get("stream", True),
            "raw": True,
            "options": {
                "temperature": options.get("temperature", 0.0),
                "stop": list(set(stops)),
                "num_predict": options.get("max_tokens", 128),
                "num_ctx": 4096
            }
        }

        if profile.capacity == "NATIVE_INSERT":
            payload["prompt"] = prefix
            payload["suffix"] = suffix
            payload["raw"] = False
        elif profile.capacity == "RAW_FIM" and profile.fim_tokens:
            pre, suf, mid = profile.fim_tokens.prefix, profile.fim_tokens.suffix, profile.fim_tokens.middle
            payload["prompt"] = f"{pre}{prefix}"
            payload["suffix"] = f"{suffix}{mid}"
        else:
            payload["prompt"] = (
                f"Contexto:\n{prefix}_____{suffix}\n\n"
                "Instrução: Atue como um motor de preenchimento de código. "
                "Substitua _____ pelo código que falta e retorne APENAS o código puro."
            )
        return payload

    async def _execute_ollama_request(self, payload: dict) -> AsyncIterator[str]:
        """Executa a chamada HTTP e processa o stream com suporte a cancelamento explícito."""
        url = f"{self.base_url}/api/generate"
        timeout = httpx.Timeout(60.0, connect=10.0)
        
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                if not payload.get("stream", True):
                    resp = await client.post(url, json=payload)
                    if resp.status_code == 200:
                        yield resp.json().get("response", "")
                    return

                async with client.stream("POST", url, json=payload) as response:
                    async for line in response.aiter_lines():
                        if line:
                            try:
                                data = json.loads(line)
                                chunk = data.get("response", "")
                                if chunk: yield chunk
                                if data.get("done"): break
                            except json.JSONDecodeError:
                                continue
        except (GeneratorExit, asyncio.CancelledError):
            jx_log.info(f"🛑 [Ollama] Sinal de cancelamento recebido. Fechando conexão para {payload.get('model')}.")
            raise
        except Exception as e:
            jx_log.error(f"Erro na execução Ollama: {e}")
            yield f"Erro: {e}"

    def _extract_perfect_stop(self, suffix: str) -> Optional[str]:
        if not suffix: return None
        clean_suf = suffix.lstrip()
        match = re.search(r'\S+', clean_suf)
        if match:
            token = match.group(0)
            if len(token) > 2: return token
        return None