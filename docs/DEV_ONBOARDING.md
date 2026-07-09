# Onboarding técnico — autoventas-ia

**Audiencia:** dev (humano o Claude Code) que acaba de abrir el repo por primera vez.
**Meta:** de `git clone` a tu primer mensaje respondido por el bot en **30 minutos**.

---

## Pre-requisitos

- Python 3.11 instalado (`python3.11 --version`).
- Docker + Docker Compose.
- Cuenta OpenAI con API key.
- Git.
- Editor de código (VSCode recomendado por el pyproject + ruff integration).

## Paso 1 — Clonar y setear ambiente (5 min)

```bash
# Desde la raíz del proyecto padre
cd /Users/marlonecotl/Develop/Projects/startup-agentes-cdmx/codigo/autoventas-ia

# Virtualenv
python3.11 -m venv venv
source venv/bin/activate

# Dependencias
pip install -r requirements.txt
```

## Paso 2 — Configurar variables de entorno (2 min)

```bash
cp .env.example .env
# Editar .env y poner al menos:
#   OPENAI_API_KEY=sk-...
# El resto puede quedarse con defaults del example.
```

## Paso 3 — Levantar Postgres local con Docker (2 min)

```bash
docker compose -f deploy/docker-compose.local.yml up -d

# Verifica que esté corriendo:
docker ps | grep autoventas-db
```

Debe aparecer container saludable en pocos segundos (healthcheck incluido).

## Paso 4 — Inicializar DB + seedear datos demo (2 min)

```bash
python scripts/init_db.py
# Crea tablas y el tenant 'demo'.

python scripts/seed_demo_data.py --tenant demo --n 25 --seed 42
# Carga 25 autos ficticios realistas (datos de ejemplo, no del cliente real).
```

Si todo va bien verás al final: `seeded 25 demo vehicles for tenant demo`.

## Paso 5 — Correr los tests (1 min)

```bash
pytest
```

Esperado: `46 passed in 0.6s` aproximadamente.

Si algo falla, **detente aquí** y arregla antes de avanzar. El repo siempre debe estar verde.

## Paso 6 — Levantar la API local (1 min)

```bash
uvicorn app.api.main:app --reload
```

Verás en consola algo como `Uvicorn running on http://127.0.0.1:8000`.

Prueba health:

```bash
curl http://localhost:8000/health
# {"status":"ok","version":"0.1.0","env":"development"}
```

FastAPI auto-genera documentación en http://localhost:8000/docs (Swagger UI interactiva).

## Paso 7 — Primera conversación con el bot (5 min)

### Opción A — CLI interactivo (recomendado primera vez)

Abre otra terminal (deja uvicorn corriendo):

```bash
cd codigo/autoventas-ia
source venv/bin/activate
python scripts/demo_cli.py --tenant demo --name "Dev Test"
```

Ahora puedes chatear con Ana. Prueba estas entradas una por una:

1. `Hola`
2. `Buscan un Jetta?`
3. `Cuánto me sale a 48 meses con $50,000 de enganche?`
4. `Dale, agendame cita mañana a las 11am`
5. `/status`
6. `/salir`

Deberías ver respuestas razonables, llamadas a tools (buscar_autos, calcular_financiamiento, agendar_cita), y persistencia en DB.

### Opción B — POST directo al endpoint

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "tenant": "demo",
    "phone": "525511112222",
    "message": "Tienen un Sentra?",
    "name": "Dev Test"
  }'
```

Esperado: `{"reply": "..."}`

## Paso 8 — Leer la documentación esencial (15 min)

En este orden:

1. **[CLAUDE.md](../CLAUDE.md)** — reglas no negociables, convenciones, atajos. Si eres Claude Code, esto lo lees automático cada sesión.
2. **[docs/ARCHITECTURE.md](ARCHITECTURE.md)** — diagrama de componentes, flujo de un mensaje, modelo de datos.
3. **[docs/adr/README.md](adr/README.md)** — las 6 decisiones arquitectónicas importantes.
4. **[CONTRIBUTING.md](../CONTRIBUTING.md)** — cómo agregar tu primer PR.
5. **[../../06-backlog/BACKLOG.md](../../06-backlog/BACKLOG.md)** — qué falta por hacer.

## Paso 9 — Tu primer ticket

Propuesta para primer ticket (starter task):

- **IT-051** (EP-06, P1): agregar tool `buscar_autos_similares(vehicle_id, max_price)` — ver backlog para criterios.
- **IT-033** (EP-04, P2): script de smoke-test post-onboarding.
- **IT-005** (EP-01, P1): rate limiting en endpoints públicos.

Cualquiera es buen starter — ~4 horas de trabajo, cubre varias capas del sistema.

## Troubleshooting

### `docker compose up` falla

- Verifica que Docker Desktop esté corriendo.
- Verifica que el puerto 5432 esté libre (otra instancia de Postgres local).

### `pytest` se cuelga

- Suele ser porque algún test real hace llamada a OpenAI. Revisa que todos los tests de `test_agent_engine.py` mockeen con `patch.object`.

### El bot responde "disculpa, estoy teniendo un problemita técnico"

- Revisa que `OPENAI_API_KEY` esté bien configurada en `.env`.
- Revisa el billing de tu cuenta OpenAI (si llegas al límite, no responde).
- Logs del servidor dicen exactamente qué pasó.

### Conflictos de puerto 8000

```bash
# Encuentra qué lo usa
lsof -i :8000
# Mata proceso o corre en otro puerto:
uvicorn app.api.main:app --reload --port 8001
```

### Reseteo completo

Si la DB local quedó en estado raro:

```bash
docker compose -f deploy/docker-compose.local.yml down -v
docker compose -f deploy/docker-compose.local.yml up -d
python scripts/init_db.py
python scripts/seed_demo_data.py --tenant demo --n 25 --seed 42
```

## Qué hacer si estás atorado

1. Revisa `CLAUDE.md` → "Cuando en duda".
2. Revisa [docs/ARCHITECTURE.md](ARCHITECTURE.md) sección relevante.
3. Revisa si hay ADR que aclare el trade-off.
4. Pregunta a Marlon o the product owner por WhatsApp del equipo.
5. Nunca hagas asunciones en silencio — es más barato preguntar 30 seg que deshacer 2 horas.

## Cheatsheet de comandos frecuentes

```bash
# Activar ambiente
source venv/bin/activate

# Correr tests
pytest
pytest tests/test_tools.py -v        # un archivo
pytest -k financiamiento              # filtro por nombre

# Lint
ruff check .
ruff check . --fix                    # autofix lo posible
ruff format --check .

# Correr API local
uvicorn app.api.main:app --reload

# CLI de demo
python scripts/demo_cli.py --tenant demo --name "Tu"

# Re-seed datos demo
python scripts/seed_demo_data.py --tenant demo --n 25 --seed 42

# Resetear DB local completo
docker compose -f deploy/docker-compose.local.yml down -v
docker compose -f deploy/docker-compose.local.yml up -d
python scripts/init_db.py
python scripts/seed_demo_data.py --tenant demo --n 25 --seed 42
```
