# autoventas-ia

Agente de WhatsApp 24/7 para agencias de autos seminuevos en CDMX. MVP limpio listo para demo a Acme Motors y cierre de primeros pilotos.

**Creado:** 16 abril 2026
**Dueño:** Marlon Tecotl
**Stack:** FastAPI + PostgreSQL multitenant + OpenAI gpt-4o-mini + UltraMsg (WhatsApp)

## Por qué este repo nuevo

El repo `enterprise-chatbot-api` hermano tiene ~130 archivos, mucha deuda técnica (varios .md vacíos, múltiples .env, caches de pytest, DigitalOcean yaml de 2 MB). En vez de arrastrar esa deuda, este repo empieza limpio con **solo lo mínimo vendible**. Cuando se necesite funcionalidad específica del repo hermano (ej. calculadora de financiamiento avanzada, sistema de citas), se porta aquí con revisión.

## Estructura

```
autoventas-ia/
├── app/                          ← código de la API
│   ├── agent/                    ← lógica del agente conversacional
│   ├── api/                      ← endpoints FastAPI
│   ├── db/                       ← modelos y conexión a Postgres
│   ├── integrations/             ← UltraMsg, Meta Cloud API (futuro)
│   ├── prompts/                  ← system prompts por tenant
│   └── scrapers/                 ← stub vacío (ver nota abajo)
├── scripts/                      ← setup, seed demo, tareas de mantenimiento
├── data/                         ← snapshots/CSV de clientes (gitignored)
├── deploy/                       ← Dockerfile, railway.json, compose
├── tests/                        ← pytest
├── _archive/                     ← código preservado pero fuera de uso
├── .env.example                  ← copia a .env y completa
├── requirements.txt
└── README.md
```

> **Nota sobre `scrapers/`:** el scraper de Acme Motors existió brevemente aquí pero se archivó en `_archive/` el 16 abr 2026 al encontrar que los TOS del sitio origen prohíben scraping masivo para uso comercial. El MVP corre con datos ficticios realistas (`scripts/seed_demo_data.py`). El inventario real del cliente se alimenta durante onboarding del piloto vía CSV/feed que el cliente entrega.

## Arrancar local en 5 minutos

```bash
# 1. Clona o cd a este directorio
cd codigo/autoventas-ia

# 2. Configura env
cp .env.example .env
# edita .env y pega tus keys (OpenAI, Postgres local, UltraMsg cuando lo tengas)

# 3. Virtualenv + dependencias
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 4. Levanta Postgres local (Docker)
docker compose -f deploy/docker-compose.local.yml up -d db

# 5. Init DB + seed con datos de demo (inventario ficticio realista)
python scripts/init_db.py
python scripts/seed_demo_data.py --tenant demo --n 25 --seed 42

# 6. Corre la API
uvicorn app.api.main:app --reload

# 7. Prueba la demo CLI (conversación en terminal)
python scripts/demo_cli.py --tenant demo
```

## Deploy a Railway (cuando esté listo)

Ver `deploy/DEPLOY_RAILWAY.md`. Resumen:
- `railway login && railway init`
- Conecta este repo
- Railway provee Postgres automático, solo setea variables de entorno del `.env.example`
- `railway up` → URL pública con HTTPS

## Estado actual

- [x] Scaffolding base del repo
- [x] Modelos de DB mínimos (tenants, vehicles, conversations, messages, appointments)
- [x] Generador de datos ficticios realistas (`scripts/seed_demo_data.py`)
- [x] Agente con tool calling (4 tools: buscar_autos, calcular_financiamiento, agendar_cita, escalar_a_humano)
- [x] CLI de demo local con `rich`
- [x] FastAPI app con /health, /api/v1/chat, /webhooks/ultramsg/:tenant
- [x] Deploy config (Dockerfile, railway.json, compose local, guía DEPLOY_RAILWAY.md)
- [x] **Tests: 46/46 pasando en 0.6s** (tools, agent engine con mocks, API, seed, observability)
- [x] **CI: GitHub Actions con ruff + pytest**
- [x] **Observabilidad: logging JSON estructurado + Sentry opcional**
- [ ] Webhook UltraMsg validado end-to-end (requiere cuenta UltraMsg real)
- [ ] Deploy a Railway vivo
- [ ] Demo pre-grabada (video 90s)

## Correr los tests

```bash
source venv/bin/activate
pytest                            # corre todo (46 tests, ~0.6s)
pytest tests/test_tools.py -v     # solo un archivo
pytest -k financiamiento          # filtro por nombre
```

Ver `../03-ventas/materiales/acme-motors/` para los materiales de venta asociados.
