import re
from typing import Any, Dict
from src.core.models.ollama_model import FimTokens, ModelProfile

class FimStrategyFactory:
    @staticmethod
    def discover(show_data: Dict[str, Any]) -> ModelProfile:
        name = show_data.get("name", "unknown")
        template = show_data.get("template", "")
        params = show_data.get("parameters", "")
        caps = show_data.get("capabilities", [])
        
        # Extração de stops via regex para garantir captura limpa
        stops = re.findall(r'stop\s+"([^"]+)"', params)
        
        # Mapeamento dinâmico de tokens FIM
        tokens = {}
        patterns = {
            "prefix": [r"<\|fim_prefix\|>", r"<PRE>", r"<｜fim begin｜>", r"\[PREFIX\]"],
            "suffix": [r"<\|fim_suffix\|>", r"<SUF>", r"<｜fim end｜>", r"\[SUFFIX\]"],
            "middle": [r"<\|fim_middle\|>", r"<MID>", r"<｜fim hole｜>", r"\[MIDDLE\]"]
        }

        # Texto para varredura combinada
        text_to_scan = template + " ".join(stops)

        for key, p_list in patterns.items():
            for p in p_list:
                match = re.search(p, text_to_scan, re.I)
                if match:
                    # Captura o token exato do texto para evitar erros de case ou escape
                    tokens[key] = match.group(0)
                    break

        capacity = "FALLBACK_COMPLETION"
        if "insert" in caps:
            capacity = "NATIVE_INSERT"
        elif len(tokens) >= 3:
            capacity = "RAW_FIM"

        return ModelProfile(
            model_name=name,
            capacity=capacity,
            dialect="FIM" if len(tokens) >= 3 else "CHAT",
            stop_tokens=stops,
            fim_tokens=FimTokens(**tokens) if len(tokens) >= 3 else None
        )