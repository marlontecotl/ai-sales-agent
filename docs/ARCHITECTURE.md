# Arquitectura — autoventas-ia

**Fecha:** 16 abril 2026
**Audiencia:** dev que se une al proyecto (humano o Claude Code), inversionista técnico, auditor de seguridad.
**Tiempo estimado de lectura:** 12-15 min.

> Para un tour rápido del código, ver `../README.md`. Para por qué se tomaron decisiones concretas, ver `adr/`. Este documento responde al **cómo** está estructurado el sistema y por qué fluye como fluye.

---

## 1. Vista de 10,000 pies

`autoventas-ia` es un backend multi-tenant que convierte una conversación de WhatsApp en una cita agendada (o un lead calificado) para agencias de autos seminuevos. Recibe mensajes vía webhook de UltraMsg, los pasa por un motor de tool-calling basado en OpenAI, y responde al cliente final en el mismo chat de WhatsApp.

El sistema está diseñado para operar con **costo marginal cerca de cero** por tenant adicional: un solo despliegue maneja N agencias vía aislamiento por `tenant_id` en DB.

### Capacidades principales hoy

1. Contestar preguntas sobre inventario del tenant (buscar por marca, modelo, precio, sucursal).
2. Pre-calificar al cliente (presupuesto, enganche, plazo).
3. Calcular mensualidades estimadas con tasa configurable.
4. Agendar cita en sucursal.
5. Escalar a humano cuando hace falta.
6. Persistir toda la conversación para analítica y takeover humano posterior.

### Capacidades fuera de alcance (deuda consciente, ver backlog)

- Recordatorios automáticos (worker cron) — EP-05.
- Follow-up post-visita — EP-06.
- Dashboard para operador del cliente — EP-07.
- Multi-idioma automático — EP-03 IT-025.

---

## 2. Diagrama de componentes

```mermaid
flowchart LR
    subgraph Externos
        C[Cliente final<br/>WhatsApp]
        UM[UltraMsg<br/>API + QR]
        SIM[SIM Telcel<br/>dedicada]
        OAI[OpenAI API<br/>gpt-4o-mini]
    end

    subgraph Railway[Railway]
        subgraph App[autoventas-ia FastAPI]
            API[API endpoints<br/>/webhooks /chat /health]
            AGENT[Agent engine<br/>tool-calling loop]
            TOOLS[Tools<br/>buscar · fin · agendar · escalar]
            OBS[Observability<br/>logs JSON · Sentry]
        end
        DB[(Postgres<br/>multi-tenant)]
    end

    subgraph Humanos
        M[Marlon / the product owner<br/>Dashboard]
        VD[Vendedor agencia<br/>Escalamientos]
    end

    C -- msg --> SIM
    SIM -- QR sync --> UM
    UM -- webhook --> API
    API --> AGENT
    AGENT <--> TOOLS
    TOOLS <--> DB
    AGENT <--> OAI
    API -- respuesta --> UM
    UM -- entrega --> C
    API -.-> OBS
    M -.- API
    AGENT -- escala --> VD
```

Puntos clave:

- Una sola instancia de FastAPI maneja **todos los tenants**. No hay despliegues por cliente.
- Postgres guarda todo: tenants, inventario, conversaciones, mensajes, citas, lo_que_venga.
- UltraMsg es un reverse-proxy a WhatsApp no-oficial. Migración a Meta Cloud API está planeada (ADR-002).
- OpenAI es la única dependencia síncrona en el path crítico de un mensaje. Latencia objetivo del turn completo: <5s p95.

---

## 3. Flujo de un mensaje entrante (secuencia)

```mermaid
sequenceDiagram
    autonumber
    participant C as Cliente (WhatsApp)
    participant UM as UltraMsg
    participant API as FastAPI<br/>/webhooks/ultramsg/:tenant
    participant ENG as AgentEngine
    participant LLM as OpenAI
    participant T as Tools
    participant DB as Postgres

    C->>UM: "Tienen un Jetta 2020?"
    UM->>API: POST {from, body, pushname}
    API->>DB: SELECT o INSERT Conversation<br/>(tenant_id, customer_phone)
    DB-->>API: conversation_id
    API->>DB: INSERT Message role=user
    API->>ENG: run_turn(tenant, conv, user_msg)

    ENG->>DB: SELECT últimos 30 mensajes
    ENG->>LLM: completion(system + history + tools)
    LLM-->>ENG: {tool_calls: [buscar_autos(modelo=Jetta, anio=2020)]}

    ENG->>T: dispatch_tool(buscar_autos, args)
    T->>DB: SELECT vehicles WHERE tenant_id=X...
    DB-->>T: [3 Jettas]
    T-->>ENG: {resultados: [...]}

    ENG->>LLM: completion(history + tool_result)
    LLM-->>ENG: "Tengo 3 Jettas 2020: ..."
    ENG->>DB: INSERT Message role=assistant
    ENG-->>API: reply text

    API->>UM: POST /messages/chat {to, body}
    UM->>C: "Tengo 3 Jettas 2020: ..."
    API-->>UM: 200 OK {status: ok}
```

**Invariantes:**
- El loop de tool-calling tiene **máximo 5 iteraciones** (ver `MAX_TOOL_ITERATIONS` en `engine.py`). Si se alcanza, responde con fallback amable.
- Si OpenAI falla o devuelve error, **responde con fallback, no con 500**. El cliente final nunca ve un stack trace.
- Todo se persiste en DB **antes** de llamar a externos. Si OpenAI cae después de guardar `user`, al siguiente turn el bot ve la conversación completa.

---

## 4. Modelo de datos (ERD)

```mermaid
erDiagram
    Tenant ||--o{ Vehicle : "tiene"
    Tenant ||--o{ Conversation : "recibe"
    Tenant ||--o{ Appointment : "agenda"
    Conversation ||--o{ Message : "contiene"
    Conversation }o--o| Vehicle : "interesado en"
    Appointment }o--o| Vehicle : "para ver"
    Appointment }o--o| Conversation : "originada por"

    Tenant {
        int id PK
        string slug UK "demo, otros"
        string name
        string whatsapp_number
        string persona
        text system_prompt_override
        json config_json
        bool active
    }
    Vehicle {
        int id PK
        int tenant_id FK
        string external_id "unique por tenant"
        string title brand model
        int year mileage_km
        float price lowest_monthly
        string transmission color fuel
        string branch
        json images_json raw_payload
        bool available
    }
    Conversation {
        int id PK
        int tenant_id FK
        string customer_phone
        string status "active/escalated/closed"
        bool qualified
        float budget_mxn down_payment_mxn
        int interested_vehicle_id FK
    }
    Message {
        int id PK
        int conversation_id FK
        string role "user/assistant/tool/system"
        text content
        json tool_call_json
        datetime created_at
    }
    Appointment {
        int id PK
        int tenant_id FK
        int conversation_id FK
        int vehicle_id FK
        string customer_phone
        datetime scheduled_for
        string branch status
    }
```

Ver `app/db/models.py` para definición exacta.

### Reglas de aislamiento multi-tenant

1. **Toda query** que lee datos del negocio debe filtrar por `tenant_id`. No hay excepciones.
2. El helper `run_turn(db, tenant_slug, ...)` resuelve el tenant y pasa `tenant_id` a todas las tools downstream.
3. Un test explícito valida esto: `test_tools.py::test_buscar_autos_aislamiento_tenant`. **No borrar.**

### Retención de datos (planeado EP-08 IT-071)

- Conversaciones cerradas >6 meses → anonimización (nulls en phone/name, audit log preservado).
- Audit log → retención 2 años.
- Vehículos marcados `available=false` → se mantienen para reportes históricos.

---

## 5. Módulos y responsabilidades

| Módulo | Responsabilidad | Dependencias |
|---|---|---|
| `app/config.py` | Settings centralizados, lee .env | pydantic-settings |
| `app/db/session.py` | Engine + SessionLocal + get_db dep | SQLAlchemy |
| `app/db/models.py` | ORM models | SQLAlchemy |
| `app/agent/engine.py` | Loop tool-calling, persistencia | OpenAI, DB |
| `app/agent/tools.py` | Implementación + schema de 4 tools | DB |
| `app/prompts/acme_motors.py` | System prompt de Ana (persona Acme) | — |
| `app/api/main.py` | FastAPI endpoints | agent, integrations |
| `app/integrations/ultramsg.py` | HTTP client a UltraMsg | httpx, tenacity |
| `app/observability.py` | Logging JSON + Sentry opcional | opcional sentry-sdk |

Para agregar un nuevo cliente (tenant):
1. `scripts/onboard_tenant.py` (IT-030, por implementar) pide slug, nombre, whatsapp, CSV.
2. Crea tenant + importa inventario (IT-031).
3. Persona y tono en `app/prompts/<slug>.py` (copiar de `acme_motors.py` como template).

Para agregar una nueva tool: ver sección 7 de `CLAUDE.md`.

---

## 6. Capa de integraciones externas

Cada proveedor externo tiene su módulo en `app/integrations/` con las siguientes responsabilidades:

- **Retries** con backoff exponencial (tenacity).
- **Timeout** explícito (nunca sin timeout).
- **Fallback** — si el externo falla, el sistema no cae; devuelve error controlado.
- **Nunca** importa de `app/agent/` (dirección única: agent → integrations).

### UltraMsg (`ultramsg.py`)

- Cliente HTTP que envía texto vía `POST /{instance}/messages/chat`.
- Autenticación: token query-param (patrón de UltraMsg).
- **Riesgo activo R-01**: número baneado. Mitigación: SIM de respaldo, no envíos bulk.
- Migración prevista a Meta Cloud API (ADR-002) cuando haya cliente pagando.

### OpenAI (cliente directo desde `engine.py`)

- Llamada síncrona `client.chat.completions.create` con `tools=TOOLS_SCHEMA`, `tool_choice="auto"`.
- Modelo configurable vía `OPENAI_MODEL` env. Default: `gpt-4o-mini`.
- Temperature 0.4 (balance entre determinismo y naturalidad).
- Excepciones capturadas y devuelven fallback amable al usuario.
- Futuro: adaptador LLM-agnóstico para migrar a Claude Haiku sin cambiar el engine (IT-024).

---

## 7. Observabilidad

Tres pilares:

**Logs** — estructurados JSON en producción (single-line, Railway los indexa). Humano-legibles en dev. Ver `app/observability.py`. Convención: `log.info("evento clave", extra={"tenant": slug, "phone": phone_redacted})`.

**Métricas** — planeadas en IT-082: Prometheus histograma de latencia turn completo, tiempo LLM, tiempo tools. Endpoint `/metrics`, scrape desde Grafana Cloud free.

**Errores** — Sentry (opcional, activa con `SENTRY_DSN`). `send_default_pii=False` siempre. `environment` y `release` tagueados.

**Runbook** — en `docs/RUNBOOK.md` (IT-084). Playbooks para: app caída, OpenAI rate-limited, UltraMsg ban, Postgres lleno, cliente reportando bot raro.

---

## 8. Deploy

### Entornos

| Entorno | Uso | URL (planeada) | DB |
|---|---|---|---|
| Local | Desarrollo individual | http://localhost:8000 | Postgres Docker |
| Staging | Smoke tests antes de prod (IT-092) | staging.autoventas.ai | Postgres Railway staging |
| Producción | Clientes reales | api.autoventas.ai | Postgres Railway prod |

### Pipeline

1. Push a rama `feat/IT-XXX-...` → CI corre ruff + pytest (`.github/workflows/ci.yml`).
2. PR a `dev` → revisión + CI verde → merge.
3. `dev` despliega a staging automático (IT-092).
4. Post validación en staging → PR de `dev` a `main`.
5. `main` despliega a producción + smoke test (IT-094).

### Rollback

Hoy: Railway UI "redeploy previous". Tiempo ~2 min.
Futuro: tag semántico + `railway redeploy --tag v0.1.2`.

---

## 9. Seguridad (resumen)

Tema dedicado en `../../08-seguridad/THREAT_MODEL.md`. Puntos cortos:

- **TLS** end-to-end (Railway automático).
- **Secrets** en Railway Variables, nunca en código. Rotación documentada (IT-075).
- **Rate limit** en endpoints públicos (IT-005).
- **CORS** estricto (IT-006).
- **LFPDPPP**: aviso de privacidad al primer contacto (IT-072), derechos ARCO habilitados (IT-073), audit log de accesos (IT-074).
- **PII**: nunca en logs (solo phone truncado), nunca en URLs, nunca en Sentry (`send_default_pii=False`).

---

## 10. Límites conocidos del diseño actual

Esto es deuda consciente, no bugs:

1. **Sin caché** entre turns del mismo usuario — cada turn releva historial de DB. OK para volumen bajo; reevaluar >100 convos/min.
2. **Tool-calling síncrono** — no hay background jobs aún. Recordatorios (EP-05) requieren worker separado.
3. **Un solo LLM provider** — adaptador LLM-agnóstico aún no (IT-024).
4. **Migraciones manuales** con `create_all()` — Alembic viene en IT-007.
5. **Sin búsqueda full-text** en inventario — `ILIKE` con índices básicos, basta para 1000 autos por tenant.
6. **Sin multi-región** — Railway us-east. Latencia CDMX ~80ms. OK; reevaluar si crece.

---

## 11. Cómo modificar este documento

Cambios a la arquitectura = cambiar este doc. **No cambias código que contradiga este doc sin actualizar el doc en el mismo PR.**

Si una decisión tiene trade-off importante (elegir A sobre B), crea un ADR en `adr/00X-nombre.md` siguiendo el template de los existentes.

---

## Ver también

- [`../CLAUDE.md`](../CLAUDE.md) — instrucciones para Claude Code operando el repo.
- [`../README.md`](../README.md) — tour corto del repo.
- [`adr/`](adr/) — registro de decisiones arquitectónicas.
- [`API_SPEC.md`](API_SPEC.md) — spec de los endpoints HTTP.
- [`../../06-backlog/BACKLOG.md`](../../06-backlog/BACKLOG.md) — qué falta por hacer.
