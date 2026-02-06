# 🤖 Diretrizes do Motor Multiagente (Multi-Agent Modular Engine)

Este documento define os princípios arquiteturais, regras de desenvolvimento e a estrutura do projeto. Ele serve como a "Fonte da Verdade" para qualquer evolução do sistema e deve ser seguido rigorosamente por agentes de IA e desenvolvedores humanos.

## 🏗️ 1. Arquitetura de Referência

O projeto utiliza **Clean Architecture** (Arquitetura Hexagonal) com foco em **Acoplamento Zero** entre as regras de negócio e as tecnologias externas.

### Camadas do Sistema:

- **`src/core` (Domínio/Sagrada):** Contém entidades puras, exceções de domínio e Interfaces (Contratos). **Proibido** importar qualquer biblioteca externa (LangGraph, Mem0, FastAPI) ou arquivos das outras pastas.
- **`src/app` (Aplicação):** Contém o `AgentManager`. Orquestra os casos de uso usando apenas as interfaces do Core via Injeção de Dependência.
- **`src/infra` (Infraestrutura):** Implementações concretas (Adaptadores para Ollama, OpenAI, Mem0, etc). É a única camada que conhece bibliotecas externas.
- **`src/main.py` (Composition Root):** Carrega configurações, instancia adaptadores e injeta-os nas classes de aplicação.

---

## 🛠️ 2. Regras de Ouro (Invioláveis)

1. **Nada Hardcoded:** Configurações de LLM, Memória e comportamento devem estar em arquivos JSON/YAML na pasta `config/`.
2. **Injeção de Dependência:** Nenhuma classe de `app` ou `core` pode instanciar objetos de `infra`.
3. **Protocolo de Resposta Unificado:** Independentemente do provedor (Ollama/GPT-4), o adaptador deve converter a saída para a entidade `AgentResponse` definida no `core`.
4. **Agente como Dado:** A "identidade" de um agente (Persona, Specialty) deve ser definida em JSON/Markdown, nunca escrita no código Python.
5. **Async/Await:** Todas as operações de I/O (LLM, Memória, Grafo) devem ser assíncronas.

---

## 🔄 3. Ciclo de Vida de uma Tarefa

Para garantir a consistência, toda execução segue este fluxo:

1. **Interceptação:** A interface (LSP/API) converte o input bruto em uma entidade `Task`.
2. **Enriquecimento:** O `AgentManager` busca fatos relevantes no `IMemoryProvider`.
3. **Raciocínio:** O `IGraphOrchestrator` processa a tarefa usando a configuração do Agente (Persona + Knowledge).
4. **Persistência:** O resultado é enviado ao `IMemoryProvider` para aprendizado contínuo.
5. **Entrega:** A resposta final (`AgentResponse`) é enviada de volta à interface original.

---

## ⚙️ 4. Configurações e Runner

### Gerenciamento de Configuração (`config/`)

- **`settings.json`**: Define provedores ativos e parâmetros técnicos (URLs, Modelos).
- **`agents/`**: Definições JSON de cada agente (Persona e Specialty).

### O Script de Execução (`./run`)

- `./run test`: Executa os testes automatizados.
- `./run debug [server|cli]`: Habilita logs detalhados e auto-reload.
- `./run release [server|cli]`: Modo de produção.

---

## 🧠 5. Gestão de Conhecimento e Personas

Os agentes são compostos por:

1. **Persona (JSON):** Atributos de comportamento e limites de atuação.
2. **Conhecimento (Markdown):** Fontes de dados brutos em `agents_data/knowledge_base/`.
3. **Registry:** O `AgentRegistry` carrega essas definições dinamicamente.

---

## 📂 6. Mapa de Pastas

| Pasta          | Conteúdo                                      | Regra de Importação             |
| :------------- | :-------------------------------------------- | :------------------------------ |
| `src/core`     | Interfaces e Modelos de Dados                 | Não importa ninguém (Pura).     |
| `src/app`      | `AgentManager` (Casos de Uso)                 | Importa apenas `core`.          |
| `src/infra`    | Adaptadores (AI Providers, Memory Adapters)   | Importa `core` e libs externas. |
| `config/`      | JSONs de configuração e definições de agentes | Apenas dados.                   |
| `agents_data/` | Arquivos `.md` de suporte ao conhecimento     | Apenas dados.                   |
| `logs/`        | Traces de execução e histórico de pensamentos | Apenas escrita.                 |
| `tests/`       | Testes automatizados                          | Importa tudo para validar.      |

---

## 📝 7. Como Pedir Mudanças

Sempre inicie solicitações de código com:

> _"Atue sob as diretrizes do AGENT.md. Mantenha o desacoplamento e utilize configurações dinâmicas para: [DESCREVER TAREFA]"_
