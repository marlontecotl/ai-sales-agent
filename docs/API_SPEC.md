# API Spec — autoventas-ia v0.1

**Base URL (producción):** `https://api.autoventas.ai` (planeado, sujeto a registro de dominio)
**Base URL (local):** `http://localhost:8000`
**Base URL (staging):** `https://staging.autoventas.ai` (planeado)

FastAPI auto-genera documentación interactiva en `/docs` (Swagger UI) y `/redoc`. Este documento complementa con convenciones y detalle de negocio que Swagger no captura.

---

## Convenciones

- Todos los payloads son JSON con `Content-Type: application/json` (excepto webhook UltraMsg que puede venir como form-data).
- Errores 4xx/5xx devuelven `{"detail": "<mensaje>"}`.
- Respuestas 2xx siempre devuelven JSON; campo `reply` o `status` según endpoint.
- Sin versioning en URL para endpoints públicos y webhooks. Endpoints de clientes usan `/api/v1/`.
- Autenticación: HOY no hay. Previsto en IT-060 (dashboard) JWT multi-tenant, y en IT-005 rate limiting.

---

## Endpoints

### `GET /health`

Health check. Usado por Railway para probes y por UptimeRobot.

**Response 200:**
```json
{
  "status": "ok",
  "version": "0.1.0",
  "env": "production"
}
```

Sin autenticación. Siempre disponible. Latencia esperada <50 ms.

---

### `POST /api/v1/chat`

Endpoint manual para probar el bot sin pasar por WhatsApp. Útil para el CLI de demo, tests de integración y dashboard futuro.

**Request body:**
```json
{
  "tenant": "demo",
  "phone": "525511112222",
  "message": "Tienen un Jetta 2020?",
  "name": "Carlos"
}
```

| Campo | Tipo | Requerido | Notas |
|---|---|---|---|
| `tenant` | string | Sí | Slug del tenant (debe existir en tabla `tenants`). |
| `phone` | string | Sí | Identifica la conversación. Formato libre pero consistente por usuario. |
| `message` | string | Sí | Mensaje del usuario final. |
| `name` | string | No | Nombre del cliente final para personalización. |

**Response 200:**
```json
{
  "reply": "¡Hola Carlos! Sí, tenemos 3 Jettas 2020 disponibles. ¿Cuál te late?"
}
```

**Response 404:** tenant inexistente.
**Response 500:** error interno; el cliente debería reintentar.

**Comportamiento:**
- Si ya existe conversación activa (`status=active`) para el par `(tenant, phone)`, se continúa esa conversación.
- Si no, se crea una nueva con `customer_name` del request.
- Persiste mensaje de usuario y respuesta del bot en tabla `messages`.
- Puede disparar 1-5 iteraciones de tool calling (MAX_TOOL_ITERATIONS). Fallback amable si excede.

**Futuro:** este endpoint requerirá JWT auth cuando se habilite el dashboard (IT-060). Hoy sin auth porque solo lo usa el CLI de desarrollo.

---

### `POST /webhooks/ultramsg/{tenant_slug}`

Endpoint que UltraMsg llama cuando entra un mensaje de WhatsApp en el número conectado del tenant.

**Path parameter:**
- `tenant_slug` — identifica a qué tenant pertenece el número UltraMsg que disparó el webhook.

**Request body (estructura UltraMsg):**
```json
{
  "event_type": "message_received",
  "data": {
    "from": "525511112222",
    "body": "Tienen un Jetta?",
    "pushname": "Carlos"
  }
}
```

Campos relevantes:
- `event_type` — se ignora cualquier cosa que no sea `"message_received"` (por ejemplo: `"message_ack"` para confirmaciones de entrega).
- `data.from` — número del cliente final.
- `data.body` — texto del mensaje.
- `data.pushname` — nombre que muestra el cliente en su perfil WhatsApp.

**Response 200 (mensaje procesado):**
```json
{
  "status": "ok",
  "reply_preview": "¡Hola Carlos! Sí, tenemos..."
}
```

**Response 200 (evento ignorado):**
```json
{
  "status": "ignored",
  "event_type": "message_ack"
}
```

**Response 200 (body vacío):**
```json
{
  "status": "ignored",
  "reason": "missing fields"
}
```

**Response 404:** `tenant_slug` no existe.

**Comportamiento:**
- Si `ULTRAMSG_TOKEN` y `ULTRAMSG_INSTANCE_ID` están configurados, el endpoint envía la respuesta de vuelta al cliente vía UltraMsg.
- Si no están configurados (dev local), solo loguea la respuesta que "se hubiera enviado".
- Mismo engine de agente que `/api/v1/chat`.

**Seguridad:**
- HOY no hay validación de origen del webhook. Previsto en IT-005 (rate limit por IP) + firma HMAC si UltraMsg la ofrece.
- Previsto en IT-071 retención: convos cerradas >6m → anonimización.

---

### `GET /docs`

Swagger UI interactiva generada automáticamente por FastAPI. Lista endpoints, modelos, permite hacer requests de prueba.

**En producción:** se recomienda deshabilitar o proteger con auth (ticket pendiente de crear).

### `GET /redoc`

Alternativa de documentación. Mismo contenido más legible. También debería protegerse en producción.

---

## Códigos de error comunes

| Código | Significado | Acción recomendada |
|---|---|---|
| 200 | OK | — |
| 400 | Bad Request — payload inválido | Revisar estructura contra este doc |
| 404 | Not Found — tenant inexistente | Verificar slug o init_db corrido |
| 422 | Unprocessable Entity — validación de Pydantic falló | Campo faltante o tipo incorrecto |
| 429 | Too Many Requests (cuando IT-005 esté listo) | Backoff exponencial |
| 500 | Internal Server Error | Revisar logs en Railway / Sentry |
| 502/503 | Problema del gateway Railway | Reintentar en 30s |

---

## Formato de logs estructurados

Cuando `ENVIRONMENT=production`, cada línea de log es JSON single-line indexable:

```json
{
  "ts": "2026-04-16T22:11:03.122Z",
  "level": "INFO",
  "logger": "app.api.main",
  "msg": "ultramsg webhook payload: {...}",
  "tenant": "demo",
  "phone": "52551...2222"
}
```

Campos custom (`tenant`, `phone`, etc.) se agregan con `log.info("msg", extra={...})`. Ver `app/observability.py`.

---

## Rate limits (previsto IT-005)

Cuando esté implementado:

- `/api/v1/chat` — 60 req/min por IP.
- `/webhooks/ultramsg/:tenant` — 300 req/min por IP (UltraMsg puede enviar bursts).
- Configurable por env var.

Respuesta 429:
```json
{"detail": "Too many requests. Try again in X seconds."}
```

Con header `Retry-After: <segundos>`.

---

## Cambios de API

Este documento versiona junto con el código. Cuando cambie un endpoint o payload:
1. Actualizar este archivo en el mismo PR que cambia el código.
2. Si es breaking change, bump de versión menor (v0.1 → v0.2).
3. Si rompe clientes existentes (UltraMsg, dashboard), coordinar con Marlon antes.

## Endpoints futuros (por ticket)

| Endpoint | Ticket | Propósito |
|---|---|---|
| `POST /api/v1/auth/login` | IT-060 | JWT auth para dashboard |
| `GET /api/v1/conversations?tenant=X` | IT-061 | Lista de conversaciones |
| `GET /api/v1/conversations/:id` | IT-061 | Detalle de conversación |
| `POST /api/v1/conversations/:id/takeover` | IT-062 | Pausa bot, humano toma control |
| `POST /api/v1/conversations/:id/release` | IT-062 | Devuelve conversación al bot |
| `GET /api/v1/leads/export` | IT-064 | Export CSV de leads |
| `GET /api/v1/kpis?tenant=X` | IT-063 | KPIs de negocio |
| `GET /metrics` | IT-082 | Prometheus scrape |
