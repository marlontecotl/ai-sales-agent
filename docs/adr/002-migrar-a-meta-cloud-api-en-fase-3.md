# ADR-002: Migrar a Meta Cloud API en fase 3, no antes

- Fecha: 2026-04-14
- Estado: Aceptado (activación diferida)
- Deciders: Marlon

## Contexto

Una vez que UltraMsg (ADR-001) sirva para los primeros clientes, eventualmente necesitamos un gateway oficial por: (a) cliente que exija número verificado, (b) features avanzadas (templates, botones, listas, flows), (c) evitar bans.

Meta ofrece dos caminos al API oficial:
1. **Vía BSP (Business Solution Provider)**: Twilio, 360dialog, Gupshup como intermediarios.
2. **Meta Cloud API directo**: sin intermediario, hospedado por Meta, free hasta cierto volumen.

El camino directo es más barato (0 fee hasta 1000 convos/mes) y sin lock-in, pero requiere Meta Business Suite + verificación de número + aviso legal + aprobación de templates si los usamos.

## Decisión

**Migración a Meta Cloud API directo** planeada para fase 3 (aproximadamente 3er cliente o mes 4). Hoy Marlon ya tiene cuenta de Meta Business Suite personal por Instagram/Facebook; extenderla a WhatsApp Business no requiere persona moral (solo número comercial verificable).

La integración vive en el mismo `app/integrations/` — se crea `meta_cloud.py` hermano a `ultramsg.py` con interfaz equivalente. Un env var `WHATSAPP_PROVIDER=ultramsg|meta_cloud` determina cuál se usa en runtime.

## Consecuencias

**Positivas:**
- Eliminamos el riesgo de ban (R-01) casi por completo.
- Acceso a botones, listas, media templates — features que suben la conversión.
- Mejor reputación con clientes enterprise.

**Negativas:**
- Proceso de alta y verificación: ~1 semana.
- Templates de marketing requieren pre-aprobación Meta (24-48 hrs cada uno).
- Rate limits distintos, ventanas de 24 horas para mensajes proactivos.

**A vigilar:**
- Cambios en pricing de Meta Cloud (2024 cambió modelo de cobro).
- Cambios en políticas de aprobación de templates.

## Alternativas consideradas

- **Quedarse en UltraMsg indefinidamente**: rechazado por riesgo de ban y limitaciones de features.
- **Usar Twilio como BSP**: encarece sin agregar valor vs. directo.
- **360dialog BSP**: buena opción alternativa si la alta directa se atasca; tiempo de alta similar.

## Trigger de activación

Un ticket IT-015 existe en backlog como preparación (documentación de pasos). La migración real se dispara por cualquiera de:

1. **3er cliente firmado** — el volumen justifica el trabajo.
2. **Incidente de ban** — UltraMsg deja de ser viable.
3. **Cliente exige templates o flows** — solo Meta Cloud los soporta.

## Dependencias

- DE-05 (Meta Business Suite activo en Meta) — Marlon ya tiene por FB/IG.
- Template de aviso de privacidad aprobado por Meta (proceso parte de IT-072).
