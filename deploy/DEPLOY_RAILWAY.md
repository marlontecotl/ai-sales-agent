# Deploy a Railway

Guía corta para dejar `autoventas-ia` viva en producción con HTTPS público, Postgres administrado y webhook listo para UltraMsg.

**Costo estimado:** $5-10 USD/mes (plan Hobby). Free tier de Railway da $5 de crédito.

## Paso 1 — Crear cuenta y proyecto

1. Ve a https://railway.app y crea cuenta con GitHub (gratis).
2. Instala el CLI:
   ```bash
   npm i -g @railway/cli
   railway login
   ```
3. Desde el repo:
   ```bash
   cd codigo/autoventas-ia
   railway init
   ```
   Elige *Empty project*. Nombra algo como `autoventas-ia-prod`.

## Paso 2 — Agregar servicios

Dentro del proyecto Railway (web UI):

1. **+ New → Database → PostgreSQL**. Railway lo crea y expone `DATABASE_URL`.
2. **+ New → Empty Service → Deploy from GitHub** (o local con `railway up`). Conecta este repo.
3. En el servicio de app, tab **Variables**:
   - `DATABASE_URL` = `${{ Postgres.DATABASE_URL }}` (referencia al Postgres, no hardcode)
   - `OPENAI_API_KEY` = tu key real
   - `OPENAI_MODEL` = `gpt-4o-mini`
   - `ULTRAMSG_TOKEN` = (vacío hasta contratar UltraMsg)
   - `ULTRAMSG_INSTANCE_ID` = (vacío)
   - `WEBHOOK_SECRET` = genera uno: `python -c "import secrets; print(secrets.token_urlsafe(32))"`
   - `ENVIRONMENT` = `production`
   - `DEFAULT_TENANT` = `demo`

4. Tab **Settings → Networking → Generate Domain** para obtener URL pública `https://autoventas-ia-prod.up.railway.app`.

## Paso 3 — Deploy

Desde local:
```bash
railway up
```

Railway leerá `railway.json`, construirá el Docker, correrá `init_db.py` + levantará FastAPI. Primer build ~3-4 min.

Verifica:
```bash
curl https://autoventas-ia-prod.up.railway.app/health
# {"status":"ok","version":"0.1.0","env":"production"}
```

## Paso 4 — Sembrar inventario de Acme Motors

Una vez vivo, sembrar es remoto:

Opción A: desde la UI de Railway, en el servicio de app, abre una shell (botón "Open Console") y corre:
```bash
python scripts/seed_demo_data.py --tenant demo --n 25
python scripts/seed_tenant.py --tenant demo --input data/demo.json
```

Opción B: `railway run` desde local apuntando al entorno remoto:
```bash
railway run python scripts/seed_demo_data.py --tenant demo --n 25
railway run python scripts/seed_tenant.py --tenant demo --input data/demo.json
```

## Paso 5 — Configurar webhook UltraMsg (cuando compres instance)

En el panel de UltraMsg (https://user.ultramsg.com/):

1. Instances → tu instance → **Webhooks** → Receive Message URL:
   ```
   https://autoventas-ia-prod.up.railway.app/webhooks/ultramsg/demo
   ```
2. Habilita `Received Messages`.
3. Copia el token a Railway → `ULTRAMSG_TOKEN`.
4. Redeploy o reinicia el servicio para que cargue la variable.

## Troubleshooting

| Síntoma | Causa probable | Fix |
|---|---|---|
| `psycopg2.OperationalError` al start | `DATABASE_URL` mal referenciado | Usar `${{ Postgres.DATABASE_URL }}`, no hardcode |
| `/health` 404 | Build falló | Ver tab Deployments → Logs |
| Webhook no recibe nada | URL mal configurada en UltraMsg | Verifica protocol (https), tenant slug en el path |
| Respuesta del bot vacía | `OPENAI_API_KEY` no seteada | Variables → verificar |

## Apagado de emergencia

Si algo se dispara (bot respondiendo mal, costos de OpenAI subiendo):

1. Railway UI → servicio app → **Pause**. En 10 seg deja de recibir requests.
2. O bien: `railway down`.

## Costos reales observados (a ajustar con datos reales al correr 1 semana)

| Componente | Costo mensual estimado |
|---|---|
| Railway app service | $5 USD |
| Railway Postgres | $5 USD (incluye 1 GB storage) |
| OpenAI gpt-4o-mini (1 tenant, 200 convos/mes) | $3-8 USD |
| UltraMsg (1 instancia) | $10-20 USD |
| **Total operativo** | **~$25-40 USD/mes** (~$500-800 MXN) |

Holgado para el budget inicial de $10,000 MXN (20+ meses antes de quemarlo, y con 1 cliente ya eres positivo).
