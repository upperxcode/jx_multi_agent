# 🗺️ Multi-Agent Engine Roadmap

Este Roadmap define a evolução do motor multiagente, alinhado com as diretrizes do `AGENT.md`.

## 🟢 Fase 1: Fundação e Estrutura (Concluído)

- [x] Arquitetura Hexagonal (Core, App, Infra).
- [x] Injeção de Dependências Dinâmica (Factories para Providers e Memória).
- [x] Orquestrador LangGraph funcional com suporte a Handoff.
- [x] Integração com múltiplos provedores (Ollama, OpenAI, Gemini).
- [x] Sistema de Memória (Mem0 e In-Memory).
- [x] Registro Dinâmico de Agentes via JSON.
- [x] **Observabilidade:** Abstração `JxLogs` com persistência no SO e filtragem Granular.
- [x] **Testes de Conformidade:** Validação automática da estrutura do projeto.

## 🟡 Fase 2: Expansão de Habilidades

- [ ] **Tooling Avançado:** Integração nativa com ferramentas de pesquisa web (ex: Tavily/DuckDuckGo).
- [ ] **Conhecimento Dinâmico:** Implementação de RAG (Retrieval-Augmented Generation) para o knowledge base dos agentes.
- [ ] **Persistência de Grafo:** Salvar o estado do LangGraph para retomar conversas interrompidas.
- [ ] **Interface Web Provedora:** Dashboard administrativo para gerenciar personas e monitorar logs em tempo real.

## 🟠 Fase 3: Auto-Otimização e Escala

- [ ] **Agent Learning:** Permitir que agentes criem novas ferramentas ou melhorem seus próprios system prompts.
- [ ] **Avaliação Automatizada:** Pipeline de testes para medir a eficácia das respostas (LLM-as-a-judge).
- [ ] **Suporte a Protocolo LSP:** Integração profunda com editores de código via servidor LSP dedicado.

## 🔴 Fase 4: Ecossistema

- [ ] SDK para integração com outros sistemas.
- [ ] Marketplace de Personas e Ferramentas.
- [ ] Suporte a execução distribuída (agentes em diferentes servidores).

---

> _Última atualização: 2026-02-04_
