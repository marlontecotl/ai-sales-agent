# ADR-004: OpenAI gpt-4o-mini para MVP, migración a Claude Haiku en fase 3

- Fecha: 2026-04-14
- Estado: Aceptado
- Deciders: Marlon

## Contexto

El agente usa un LLM para conversación y tool-calling. Opciones en 2026:

- **OpenAI gpt-4o-mini**: barato (~$0.15/1M input, $0.60/1M output), tool-calling maduro, español aceptable.
- **OpenAI gpt-4o**: más capacidad, ~10x más caro.
- **Anthropic Claude Haiku 4.5**: nuevo, pricing agresivo (~$1/1M input, $5/1M output pero 3x más rápido), tool-calling estable, excelente español.
- **Claude Sonnet 4.6**: top de línea, más caro.
- **Gemini Flash**: alternativa barata, menos maduro en tool-calling.

El repo viejo `enterprise-chatbot-api` ya usa gpt-4o-mini. Swap a Haiku es 4-6 hrs (cambiar SDK + adaptar prompts si hace falta). Claude Haiku espera ser ~30-50% más barato en español por ratio tokens/input.

## Decisión

**Fase MVP/piloto usa OpenAI gpt-4o-mini.** La razón principal es que el código ya está escrito y probado contra esa API, y cambiar ahora mete riesgo sin entregar valor inmediato.

**Migración a Claude Haiku 4.5 se ejecuta en fase 3** (IT-024 en backlog) vía un adaptador LLM-agnóstico. Objetivo de la migración: bajar costo por conversación ~40-50%.

## Consecuencias

**Positivas:**
- Arranque inmediato, código existente funciona.
- OpenAI tool-calling es la implementación más madura y documentada.
- Costo operativo en volumen demo acotado (<$10 USD/mes esperado).

**Negativas:**
- Costo por conversación en español es ~30% mayor vs. Claude Haiku (el tokenizer de OpenAI es menos eficiente en español).
- Respuestas en español con gpt-4o-mini son decentes pero a veces se sienten traducidas. Haiku tiene mejor voz nativa.
- Lock-in a OpenAI SDK. Mitigable con adaptador.

**A vigilar:**
- Costo mensual OpenAI por tenant (IT-083). Si algún tenant pasa $50 USD/mes, acelerar migración.
- Reportes de calidad por cliente: si surgen quejas de "el bot suena raro", considerar acelerar migración.

## Alternativas consideradas

- **Claude Haiku desde día 1**: descartado porque el código existente funciona y prueba de concepto ya validada con OpenAI. Migrar ahora es riesgo sin beneficio inmediato.
- **gpt-4o full**: descartado por costo en fase sin clientes.
- **Modelo local (Llama, Mistral)**: descartado por complejidad de hosting y calidad inferior en español + tool-calling.

## Plan de migración (referencia IT-024)

1. Crear interfaz `LLMProvider` en `app/agent/providers/__init__.py` con contrato de `complete_with_tools(messages, tools) -> {content, tool_calls}`.
2. Implementar `OpenAIProvider` y `AnthropicProvider`.
3. Env var `LLM_PROVIDER=openai|anthropic` decide.
4. Correr evals (IT-020) contra ambos, verificar score ≥85%.
5. Reporte comparativo costo/latencia.
6. Switch en staging, observar 1 semana, luego prod.
