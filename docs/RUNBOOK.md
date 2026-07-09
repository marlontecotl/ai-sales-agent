# RUNBOOK de incidentes — autoventas-ia

**Audiencia:** Marlon, the product owner, Claude Code.
**Propósito:** si algo revienta, abre este documento, encuentra el síntoma en la columna de la izquierda, y sigue los pasos. Sin improvisar.

**Cómo usarlo:**
- Lee primero la sección §1 (criterios de severidad) para saber qué tan grave es.
- Ejecuta el playbook §2-§6 correspondiente.
- Al cerrar el incidente, llena el post-mortem §7 si fue sev 1 o sev 2.

---

## §1 Criterios de severidad

| Sev | Definición | SLA de respuesta inicial | Ejemplos |
|---|---|---|---|
| **SEV 1** | Sistema inutilizable para clientes reales. Pérdida o exposición de datos. | 1 hora | `/health` caído >5 min; brecha confirmada; Postgres corrompido; número WhatsApp baneado mientras hay cliente activo |
| **SEV 2** | Funcionalidad degradada pero no total. Un cliente afectado. | 4 horas hábiles | Bot responde raro; latencia >30s; UltraMsg con fallos intermitentes; webhook recibe pero no envía |
| **SEV 3** | Molestia operativa. Sin impacto directo al cliente final. | 1 día hábil | Alerta de costo OpenAI al 80%; warning en Sentry; backup no corrió un día |

**Si en duda, asumir un nivel arriba.** Bajar es más barato que subir tarde.

---

## §2 Playbook — App caída (SEV 1)

### Síntomas
- `curl https://<app>.up.railway.app/health` devuelve 502/503/timeout.
- UptimeRobot marca down >5 min.
- Cliente reporta "el bot no contesta".

### Pasos inmediatos (primeros 15 min)

1. **Verificar que realmente está down:**
   ```bash
   curl -v https://<app>.up.railway.app/health
   ```
   Si 502/503 persistente o timeout → confirmado.

2. **Ir a Railway dashboard → servicio app → Deployments**.
   - ¿Último deployment failed? → triggered por PR a main reciente.
   - ¿Deployment active pero crashing? → ver logs (siguiente paso).

3. **Revisar logs de los últimos 30 min:**
   - Railway UI → Deployments → View Logs.
   - Buscar patrones: `ERROR`, `Exception`, `Traceback`, `killed`, `OOM`.
   - Si ves stack trace de Python → bug del código.
   - Si ves `killed` sin más → probable OOM (out of memory), ver §2.2.
   - Si no hay logs en 30 min → proceso colgado, reiniciar (§2.1).

4. **Verificar servicios dependientes:**
   - Postgres: Railway dashboard → servicio Postgres → metrics → uptime.
   - OpenAI: https://status.openai.com/
   - UltraMsg: probar panel de UltraMsg manualmente.

### §2.1 — Reiniciar el servicio

```
Railway dashboard → servicio app → Settings → Restart
```

Toma ~30 segundos. Después:
```bash
curl https://<app>.up.railway.app/health
# esperado: {"status":"ok",...}
```

Si revive → monitorear 30 min. Si vuelve a caer → problema subyacente, no solo estado transitorio.

### §2.2 — OOM (Out Of Memory)

Railway Hobby plan: 512 MB RAM. Signos: `killed` en logs sin excepción.

**Fix inmediato:**
- Restart (§2.1).
- Ver métricas de memoria en Railway → si rebasa 450 MB sostenido, upgrade de plan.

**Fix de fondo:**
- Perfilar memoria local con `tracemalloc`.
- Revisar si hay leak en el ciclo del agente (conversaciones cargando historial gigante sin truncar → IT-023).

### §2.3 — Rollback a deploy previo

Si la caída coincide con un deploy reciente:

```
Railway dashboard → Deployments → deployment anterior (exitoso) → Redeploy
```

~2 minutos. Mientras, crear hotfix branch para revertir el cambio que rompió.

### Qué comunicar y a quién

- **Si hay cliente activo** con número operando: Marlon manda WhatsApp al contacto operativo en <15 min diciendo "estamos investigando un incidente, ETA de resolución en X tiempo". No dar detalles técnicos.
- **Si no hay cliente activo** (pre-piloto): solo resolverlo sin comunicar externamente.

### Escalamiento

Si 60 min pasaron sin resolución → Marlon llama a Railway support (ticket vía dashboard).

### Post-incidente

Crear post-mortem (§7) si sev 1. Fijar ticket en backlog para prevenir recurrencia.

---

## §3 Playbook — OpenAI rate-limited o caído (SEV 1 o 2)

### Síntomas
- Bot responde con "Disculpa, estoy teniendo un problemita técnico. Ahorita te responde un vendedor humano."
- Logs muestran `openai.RateLimitError` o `openai.APIError`.
- Sentry tiene alertas agregadas.

### Diferenciar rate limit vs apagón

```bash
# Rate limit
openai.RateLimitError: You exceeded your current quota

# Apagón
openai.APITimeoutError / APIConnectionError
```

### §3.1 — Rate limit por exceso de volumen

**Causa A: tu propio proyecto excedió el límite del modelo.**

- Ir a https://platform.openai.com/usage
- ¿Cuota mensual al 100%? → cliente legítimo, actualizar el límite (o acelerar migración a Claude Haiku, IT-024).
- ¿Cuota mensual solo al 50% pero aún así rate-limited? → es límite RPM (requests per minute), no mensual. Típico al inicio de proyecto. Esperar 60s y reintentar.

**Causa B: abuso de un cliente final / spam de mensajes.**

- Logs: ¿un mismo `customer_phone` mandó 50+ mensajes en 1 min?
- Si sí → rate limit aún no implementado (IT-005) duele. Mitigación manual:
  - Bloquear el teléfono: agregar a tabla `blocked_phones` (crear a mano) o restart del proceso que cortará la conv activa.
  - Priorizar IT-005 en el sprint actual.

### §3.2 — OpenAI está caído globalmente

- Verificar https://status.openai.com/
- Si confirmado → notificar al cliente activo que hay incidente externo y ETA según OpenAI.
- Opcional: activar fallback a respuesta humana (takeover forzado en todas las convs activas). **No existe hoy** — si OpenAI cae, el bot responde fallback. Aceptable por 1-2 horas; más tiempo = crisis.

### Qué comunicar

Si >15 min de caída y hay cliente activo: WhatsApp al contacto operativo del cliente agencia: "Hay incidente en OpenAI (proveedor externo), el bot está dando respuesta de respaldo. Monitoreando, ETA X."

### Post-incidente

- Revisar si las respuestas fallback al usuario final fueron aceptables. Si no, mejorar texto (está en `engine.py`).
- Documentar el tiempo total de afectación en el post-mortem.

---

## §4 Playbook — Número WhatsApp (UltraMsg) baneado (SEV 1)

### Síntomas
- UltraMsg panel muestra instancia desconectada / "disconnected".
- Mensajes a un número específico rebotan.
- Cliente final reporta que "se muestra como número comprometido en WhatsApp".
- Logs: `ultramsg send failed: 401` o similar.

### Pasos

1. **Confirmar ban:** abrir https://user.ultramsg.com → tu instancia → status.
   - "Disconnected" → puede ser QR vencido (no ban). Reconectar desde el celular spare.
   - "Banned" explícito → es ban real.

2. **Comunicar al cliente activo** (si hay): "El número dedicado tuvo un problema técnico, estamos activando respaldo. ETA 30-60 min."

3. **Activar SIM de respaldo:**
   - Si la SIM de respaldo ya está comprada y lista (ver ticket R-01 del backlog): meter en celular spare, escanear QR en UltraMsg con instancia nueva.
   - Si NO hay SIM de respaldo → ir a Telcel o OXXO inmediato. Tiempo: 1-2 horas incluyendo camino.

4. **Actualizar el webhook URL** en UltraMsg a apuntar al nuevo instance_id.

5. **Actualizar Railway Variables** con nuevos `ULTRAMSG_TOKEN` y `ULTRAMSG_INSTANCE_ID`.

6. **Reiniciar el servicio** para que tome los nuevos secrets.

7. **Notificar al cliente** el nuevo número. Si pegado en TikTok / IG bio / landing, **el cliente tiene que cambiarlo** inmediatamente o pierde leads al número viejo.

### Si pasa 2 veces en un mes

Acelerar IT-015 (migración a Meta Cloud API). El modelo de UltraMsg ya no es sostenible; pasar a oficial aunque tome 2 semanas.

### Post-incidente

Post-mortem obligatorio. Revisar reglas anti-ban (protocolo IT-016) y qué las violó.

---

## §5 Playbook — Postgres lleno o lento (SEV 2)

### Síntomas
- Railway dashboard → Postgres → storage >85%.
- Queries lentas (p95 latencia turn agente >10s).
- Errores `could not extend file` en logs.

### §5.1 — Storage lleno

**Diagnóstico:**
```sql
-- Conectar vía Railway CLI: railway run psql $DATABASE_URL
SELECT pg_size_pretty(pg_database_size('railway'));
SELECT schemaname, tablename, pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC LIMIT 10;
```

**Acción según qué esté ocupando:**
- `messages` gigante → política de retención no está corriendo (IT-071). Correr manualmente:
  ```sql
  -- Anonimizar conversaciones cerradas >6 meses
  UPDATE conversations SET customer_phone = 'REDACTED-' || id, customer_name = NULL
  WHERE status = 'closed' AND last_message_at < now() - interval '6 months';
  ```
- `vehicles.raw_payload` JSON masivo → no guardar `raw` en fase productiva, solo en scrapes. Patch en `seed_tenant.py` para ignorar.
- VACUUM no corre → `VACUUM FULL;` (bloquea DB ~1 min, agendar en ventana baja).

**Último recurso:** upgrade Railway Postgres a Pro ($20 USD/mes, 8 GB vs 1 GB Hobby).

### §5.2 — Queries lentas

- Revisar si hay índice en los campos filtrados:
  ```sql
  \d vehicles  -- verifica índices
  ```
- Los modelos ya declaran `Index("ix_vehicle_search", "tenant_id", "brand", "model", "year")`. Si no aparece, migración pendiente.
- Analizar query específica:
  ```sql
  EXPLAIN ANALYZE SELECT * FROM vehicles WHERE tenant_id = X AND brand ILIKE '%nissan%';
  ```

---

## §6 Playbook — Cliente reporta que el bot "dijo algo raro" (SEV 2)

### Síntomas
- Contacto operativo del cliente manda captura o reenvía conversación.
- Ejemplos típicos: bot ofreció precio inventado, bot no entendió, bot repitió sí mismo, bot reveló información de otro cliente (raro pero posible con tests de aislamiento rotos).

### Pasos

1. **Obtener el ID de conversación o teléfono del cliente final** de la captura.
2. **Revisar la conversación completa en DB:**
   ```sql
   SELECT role, content, tool_call_json, created_at
   FROM messages
   WHERE conversation_id = X
   ORDER BY created_at;
   ```
3. **Identificar el turn que salió mal.** Leer system prompt + historial. ¿Era un caso edge cubierto por evals (IT-020)? ¿Era jailbreak (IT-021)?

4. **Clasificar el tipo de error:**
   - **Alucinación de precio / inventario:** bot dijo algo que no existe en DB. Revisar si tool `buscar_autos` fue llamada. Si no, reforzar prompt. Si sí, verificar filtros.
   - **Respuesta con tono inapropiado:** agregar al prompt las frases a evitar.
   - **Cross-tenant leak:** 🚨 SEV 1 inmediato. Parar el bot para el tenant afectado. Escalar a Marlon urgente.
   - **Cliente piso se confundió por falta de contexto:** ajustar prompt para preguntar más antes de responder.

5. **Comunicar al cliente agencia:**
   - Agradecer el reporte.
   - Explicar en 1-2 líneas qué pasó (sin jerga técnica).
   - Prometer ajuste específico + plazo (<48h para ajuste de prompt; <1 semana si requiere cambio de código).

6. **Ajustar y desplegar el fix:**
   - Cambio de prompt: editar `app/prompts/{slug}.py`, PR, merge, deploy.
   - Cambio de lógica: ticket nuevo en backlog + PR.

7. **Agregar el caso a evals (IT-020):** la conversación problemática se convierte en test de regresión. Nunca debe volver a fallar.

### Post-incidente

Si el cliente escaló a queja formal o amenaza con cancelar → post-mortem + conversación personal Marlon.

---

## §7 Plantilla de post-mortem

Crear archivo `docs/post-mortems/YYYY-MM-DD-nombre-corto.md` con el siguiente contenido:

```markdown
# Post-mortem: {Nombre corto del incidente}

- **Fecha:** YYYY-MM-DD
- **Duración:** HH:MM → HH:MM (total X minutos)
- **Severidad:** SEV 1 / 2 / 3
- **Autor:** {nombre}
- **Incident lead:** {quién dirigió la respuesta}

## Resumen ejecutivo
(2-3 líneas: qué pasó, a quién afectó, cómo se resolvió.)

## Impacto
- Clientes afectados: {cuántos, cuáles}
- Mensajes perdidos / no respondidos: {#}
- Duración total de degradación: {min}
- Costo estimado (oportunidad): {MXN}

## Línea de tiempo (UTC o local, pero consistente)
- HH:MM — {primer síntoma detectado}
- HH:MM — {alerta disparada}
- HH:MM — {acción 1}
- HH:MM — {acción 2}
- HH:MM — {resolución}

## Causa raíz
(Análisis 5-porqués. Evitar culpar a personas, enfocarse en proceso/sistema.)

## Qué funcionó bien
- {detección rápida, runbook efectivo, comunicación clara con el cliente, etc.}

## Qué NO funcionó
- {demora en detectar, runbook faltante, credencial rotada no documentada, etc.}

## Acciones para prevenir recurrencia
| # | Acción | Owner | Ticket backlog | Fecha límite |
|---|---|---|---|---|
| 1 | {acción concreta} | {persona} | IT-XXX | YYYY-MM-DD |

## Lecciones generales (opcional)
(Qué aprendimos que aplica más allá de este incidente.)
```

---

## §8 Datos de contacto de emergencia

| Recurso | Contacto | Horas |
|---|---|---|
| Marlon (dueño) | WhatsApp + email marlontecotl@gmail.com | 24/7 para sev 1, hábiles para sev 2/3 |
| the product owner (PM) | WhatsApp del equipo | Hábiles 9-6 L-V |
| Railway support | Dashboard → Help → Contact | Response time depende del plan |
| OpenAI status | https://status.openai.com/ | Solo informativo |
| UltraMsg support | user.ultramsg.com → support chat | Hábiles hora Israel |
| INAI (LFPDPPP reclamos) | 800 835 4324 | Hábiles |

---

## §9 Comandos de emergencia frecuentes

```bash
# Conectar a Postgres de producción (desde local con Railway CLI)
railway run psql $DATABASE_URL

# Ver logs últimos 100
railway logs -n 100

# Restart remoto
railway service restart

# Ver variables de entorno configuradas (sin valores, solo nombres)
railway variables

# Deploy manual (si CI no disparó)
railway up

# Hacer backup manual inmediato de Postgres
railway run pg_dump $DATABASE_URL > backup-$(date +%Y%m%d-%H%M).sql
```

---

## §10 Cuando el runbook no tiene tu situación

1. **No improvises en producción.** Si el playbook no cubre el caso:
   - Verificar que realmente es un incidente (no falso positivo).
   - Avisar a Marlon + the product owner.
   - Abrir sesión de triage en video.
   - Seguir el principio "primero estabilizar, luego entender".
2. **Documentar la resolución.** Al cerrar, agregar una sección nueva a este runbook para la próxima vez.

---

## Changelog del runbook

- **2026-04-16** — Versión inicial. Cubre 5 incidentes típicos del MVP + template post-mortem.
