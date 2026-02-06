import json
import os
import shutil
from typing import Any, Dict

class ConfigLoader:
    def __init__(self, override_paths: list = None, run_bootstrap: bool = True):
        self.local_path = os.path.join(os.getcwd(), "jx-mae")
        self.global_path = os.path.expanduser("~/.config/jx-mae")
        self.internal_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "config")
        
        self.priority_paths = override_paths or [self.local_path, self.global_path, self.internal_path]
        
        if run_bootstrap:
            self._bootstrap_global_config()
            
        self._config = self._load_merged_config()

    def _bootstrap_global_config(self):
        """Se não houver config local nem global, cria a pasta global com os padrões."""
        local_settings = os.path.join(self.local_path, "settings.json")
        global_settings = os.path.join(self.global_path, "settings.json")
        global_agents = os.path.join(self.global_path, "agents")

        # Só cria se não existir NADA (nem local, nem global)
        if not os.path.exists(local_settings) and not os.path.exists(global_settings):
            print(f"[*] Primeira execução detectada. Criando configurações em {self.global_path}...")
            os.makedirs(global_agents, exist_ok=True)
            
            # Copia settings.json
            shutil.copy2(os.path.join(self.internal_path, "settings.json"), global_settings)
            
            # Copia agentes
            internal_agents_dir = os.path.join(self.internal_path, "agents")
            if os.path.exists(internal_agents_dir):
                for item in os.listdir(internal_agents_dir):
                    s = os.path.join(internal_agents_dir, item)
                    d = os.path.join(global_agents, item)
                    if os.path.isfile(s):
                        shutil.copy2(s, d)
            print("\033[92m[BOOTSTRAP CONCLUÍDO]\033[0m")

    def _load_merged_config(self) -> Dict[str, Any]:
        """Carrega e mescla as configurações encontradas nos caminhos de prioridade."""
        merged_config = {}
        # Carrega do menos prioritário para o mais prioritário para permitir sobrescrita
        for base_path in reversed(self.priority_paths):
            target = os.path.join(base_path, "settings.json")
            if os.path.exists(target):
                try:
                    with open(target, 'r') as f:
                        data = json.load(f)
                        merged_config.update(data)
                except Exception as e:
                    print(f"\033[93m[AVISO]\033[0m Falha ao ler config em {target}: {e}")
        
        if not merged_config:
            raise RuntimeError("Nenhuma configuração 'settings.json' encontrada nos caminhos de busca.")
            
        return merged_config

    def get_provider_config(self, provider_type: str, provider_name: str) -> Dict[str, Any]:
        return self._config.get(provider_type, {}).get(provider_name, {})

    @property
    def active_llm(self) -> str:
        return self._config.get("active_llm", "ollama")

    @property
    def active_memory(self) -> str:
        return self._config.get("active_memory", "mem0")

    @property
    def server_config(self) -> Dict[str, Any]:
        return self._config.get("server", {"host": "0.0.0.0", "port": 8000})
