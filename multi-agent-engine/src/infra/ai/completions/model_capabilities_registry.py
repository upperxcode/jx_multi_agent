import json
import os
from datetime import datetime
from threading import Lock
from typing import Dict, Any, Optional

class ModelCapabilitiesRegistry:
    def __init__(self, storage_path: str | None = None):
        if storage_path is None:
            # Default to current directory if not specified
            current_dir = os.path.dirname(os.path.abspath(__file__))
            
            # Prioriza ollama_intelligence.txt se existir, senão usa .json
            intel_path = os.path.join(current_dir, "ollama_intelligence.txt")
            if os.path.exists(intel_path):
                storage_path = intel_path
            else:
                storage_path = os.path.join(current_dir, "model_capabilities.json")
        
        self.storage_path = storage_path
        self._lock = Lock()
        self._data = self._load()

    def _load(self) -> dict:
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, "r") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return {"ollama_models": {}}
        return {"ollama_models": {}}

    def _save(self):
        try:
            with open(self.storage_path, "w") as f:
                json.dump(self._data, f, indent=2)
        except IOError:
            pass

    def get_model_report(self, model_name: str) -> Optional[Dict[str, Any]]:
        """
        Retorna o relatório completo de inteligência do modelo.
        """
        with self._lock:
            return self._data.get("ollama_models", {}).get(model_name)

    def register_model(self, model_name: str, report_data: Dict[str, Any]):
        """
        Registra ou atualiza um modelo no catálogo persistente.
        """
        with self._lock:
            if "ollama_models" not in self._data:
                self._data["ollama_models"] = {}
            
            # Adiciona data de atualização se não existir
            if "last_updated" not in report_data:
                report_data["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            self._data["ollama_models"][model_name] = report_data
            self._save()

    def get_supports_insert(self, model_name: str) -> Optional[bool]:
        """
        Compatibilidade com a interface antiga para não quebrar chamadas legadas.
        """
        report = self.get_model_report(model_name)
        if report:
            return report.get("capacity") == "NATIVE_INSERT"
        return None
