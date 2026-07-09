# CLAUDE.md — Instrucciones permanentes para Claude Code en este repo

> Este archivo lo lee Claude Code automáticamente cada sesión. Actualízalo cuando cambien convenciones.

## 1. Qué es este repo

`autoventas-ia` es un **agente de WhatsApp multi-tenant para agencias de autos seminuevos en CDMX**. Core tech: FastAPI + PostgreSQL + OpenAI gpt-4o-mini + UltraMsg. Dueño: Marlon Tecotl. PM: the product owner. Contexto completo en `../README.md` (del padre `startup-agentes-cdmx`) y `06-backlog/BACKLOG.md`.

**El usuario final NO ES un desarrollador.** Es un vendedor o cliente que escribe por WhatsApp. Toda respuesta del agente debe ser breve, mexicana, cálida.

## 2. Reglas no negociables

1. **Nunca hagas scraping de sitios web de clientes o prospectos.** Los TOS de acme-motors.example (y en general, sitios de agencias) prohíben scraping comercial. Si un ticket pide inventario, usa `scripts/seed_demo_data.py` (datos ficticios) o CSV que el cliente entregó.
2. **Nunca commitees `.env` ni secretos.** Siempre `.env.example` con placeholders.
3. **Nunca generes respuestas del agente que prometan descuentos o precios no listados** en el inventario. Esto es riesgo R-06 del backlog.
4. **Nunca uses `Base.metadata.create_all()` en código nuevo** en paths de producción. Usa Alembic (ticket IT-007 cuando se ejecute).
5. **Nunca introduzcas dependencias de pago** (SaaS con tarjeta) sin preguntar a Marlon primero.

## 3. Stack y versiones

- Python: **3.11** (pinned en `.python-version` y Dockerfile). No usar sintaxis 3.12+.
- FastAPI 0.115, Pydantic 2.9, SQLAlchemy 2.0, OpenAI SDK 1.52.
- Postgres 16 (prod en Railway, local en `deploy/docker-compose.local.yml`).
- Formatter + linter: **ruff** (config en `pyproject.toml`). `line-length = 110`.
- Tests: **pytest** con SQLite en memoria (conftest.py). Target: 0 failures, <1s suite total.

Instalar deps: `pip install -r requirements.txt`. Correr tests: `pytest`. Correr API local: `uvicorn app.api.main:app --reload`.

## 4. Estructura del código — qué va dónde

```
app/
├── agent/       Motor conversacional + tools. TOCA aquí para mejorar el bot.
├── api/         FastAPI endpoints. TOCA aquí para exponer nuevo endpoint.
├── db/          Modelos SQLAlchemy + session. TOCA aquí para modelar datos.
├── integrations/Adaptadores a externos (UltraMsg, futuro Meta Cloud).
├── prompts/     System prompts por tenant. TOCA aquí para cambiar persona del bot.
├── config.py    Pydantic settings. TOCA para agregar env var.
├── observability.py  Logging JSON + Sentry. TOCA con cuidado.
```

```
scripts/         Scripts de admin/operación, NO lógica de negocio.
tests/           Espejo de app/: tests/test_{modulo}.py. Conftest.py con fixtures.
deploy/          Dockerfile, compose, guías de deploy.
docs/            Arquitectura, ADRs, API spec, wireframes.
```

## 5. Convenciones de código (enforced by ruff + convention)

### Imports

- `from __future__ import annotations` en todos los módulos de `app/` y `scripts/`. Habilita PEP 604 syntax (`str | None`) en annotations.
- Imports agrupados: stdlib, third-party, local. Ruff lo ordena automático con `ruff check --fix`.

### Type hints

- **Siempre tipar** parámetros y retornos de funciones públicas.
- Preferir `str | None` sobre `Optional[str]`.
- Usar `Generator`, `Iterator` de `collections.abc` (no de `typing`).

### Funciones y clases

- Funciones puras cuando sea posible. Si una función toca DB, el primer parámetro es `db: Session`.
- Docstrings estilo Google en funciones públicas con más de 3 líneas de lógica. Breves, no verbosos.
- Evitar clases innecesarias. Si algo se puede hacer con función, usa función.

### Naming

- `snake_case` para funciones, variables, módulos.
- `PascalCase` para clases.
- `UPPER_CASE` para constantes module-level.
- Sufijo `_` en args como `id_`, `type_` para no chocar con builtins.

### Errores

- `HTTPException` en endpoints FastAPI; `ValueError` / `TypeError` en lógica interna.
- Nunca `except:` solo — siempre `except Exception` con logging estructurado.
- Fallback para el usuario final siempre amable y breve (ver ejemplo en `app/agent/engine.py`).

### Patrones a evitar

- ❌ Lógica de negocio en endpoints de FastAPI — ponla en `app/agent/` o helpers.
- ❌ `print()` para debug — usa `log.info(...)` / `log.debug(...)`.
- ❌ Hardcoded tenant o client — siempre multi-tenant aware.
- ❌ Tool nueva del agente sin actualizar `TOOLS_SCHEMA` **y** `dispatch_tool` **y** un test en `test_tools.py`.
- ❌ `datetime.now()` en lógica — usar `datetime.utcnow()` + guardar naive-UTC; formatear con TZ solo en salida.

## 6. Base de datos

- Un solo Postgres, multi-tenant por columna `tenant_id`.
- Todas las tablas (excepto `tenants`) tienen `tenant_id` con FK + índice.
- Toda query de lectura debe filtrar por `tenant_id` (test de aislamiento en `test_tools.py::test_buscar_autos_aislamiento_tenant`).
- Modelos en `app/db/models.py`. Cambios = migración Alembic (cuando IT-007 esté listo) o hasta entonces actualizar init_db + documentar.

## 7. Agente — cómo agregar una nueva tool

Pasos estrictos:

1. Implementar función `tool_xxx(db, tenant_id, **args)` en `app/agent/tools.py` — pura, tipada, devuelve dict JSON-serializable.
2. Agregar entrada en `TOOLS_SCHEMA` con descripción clara y `parameters` JSON Schema.
3. Agregar rama en `dispatch_tool(...)`.
4. Agregar test en `tests/test_tools.py`: mínimo happy path + edge case.
5. Ajustar system prompt del tenant (en `app/prompts/`) para mencionar cuándo usarla.
6. Correr `pytest` → debe pasar 46+ tests antes y después.

## 8. Testing

### Nivel mínimo para merge

- Todo código nuevo en `app/` tiene al menos 1 test.
- `pytest` corre en <2 segundos total.
- Coverage no es meta, pero los 4 pilares sí: tools, engine, api, integrations.

### Cómo mockear OpenAI en tests

Ver `tests/test_agent_engine.py` — usar `patch.object(engine.client.chat.completions, "create", ...)`. NO hacer llamadas reales a la API en tests.

### Fixtures disponibles en conftest.py

- `engine`, `db`: DB SQLite memoria.
- `tenant_demo`: tenant pre-creado.
- `sample_vehicles`: 5 vehículos variados.
- `client`: TestClient de FastAPI con DB override.

## 9. Git y PRs

### Commits

Usar **Conventional Commits**:
- `feat: agrega tool agendar_cita`
- `fix: bot responde vacío cuando inventario vacío`
- `test: cubre edge case de financiamiento`
- `docs: actualiza ARCHITECTURE con nuevo flujo`
- `refactor: extrae lógica de prompts a módulo dedicado`
- `chore: upgrade httpx a 0.28`

### Ramas

- `main` — producción. Protegida. Solo merge vía PR aprobado.
- `dev` — integración. CI corre acá.
- `feat/IT-XXX-descripcion-corta` — feature branches. Nombrarlas con el ID del ticket del backlog.
- `fix/descripcion` — hotfixes.

### PR description template

```markdown
## Qué hace
(2-3 líneas)

## Ticket
IT-XXX

## Cómo probarlo
1. ...
2. ...

## Checklist
- [ ] Tests pasan (`pytest`)
- [ ] Ruff limpio (`ruff check .`)
- [ ] Documentación actualizada si aplica
- [ ] Backlog actualizado (estado del ticket)
```

## 10. Comunicación con el resto del equipo

- **Marlon (dueño)**: Aprueba merges a `main`, decisiones de producto, pagos.
- **the product owner (PM)**: Responsable de mantener el backlog vivo, ceremonias (retro viernes), reportes semanales al dueño.
- **Claude Code**: ejecuta tickets del backlog siguiendo este CLAUDE.md.

### Reportar avance

Al terminar un ticket:
1. Actualizar estado en `06-backlog/BACKLOG.xlsx` → `Hecho`.
2. Comentar en el PR con: qué se hizo, qué pruebas se corrieron, screenshots si hay UI.
3. Si destapó nuevo trabajo, crear nuevo ticket ID con formato `IT-XXX`.

## 11. Cosas que me han pedido antes (atajos)

- "Corre los tests" → `pytest`
- "Corre el bot local" → `uvicorn app.api.main:app --reload`
- "Reseteo completo de DB local" → `docker compose -f deploy/docker-compose.local.yml down -v && docker compose -f deploy/docker-compose.local.yml up -d && python scripts/init_db.py && python scripts/seed_demo_data.py --tenant demo --n 25`
- "Lint full" → `ruff check . && ruff format --check .`

## 12. Cuando en duda

1. Revisa primero `06-backlog/BACKLOG.md` por si el trabajo ya está planeado.
2. Revisa `docs/ARCHITECTURE.md` para flujos del sistema.
3. Revisa `docs/adr/` para entender por qué decidimos X sobre Y.
4. Si después de eso sigue sin estar claro, **pregunta antes de asumir**.
