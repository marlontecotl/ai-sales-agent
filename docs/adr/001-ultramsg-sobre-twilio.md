# ADR-001: Usar UltraMsg en vez de Twilio para el MVP

- Fecha: 2026-04-14
- Estado: Aceptado
- Deciders: Marlon

## Contexto

Para que el agente hable con clientes en WhatsApp necesitamos un gateway. Las opciones serias en México son:

1. **Twilio WhatsApp Business API** — oficial Meta, confiable, caro y con fricción de alta.
2. **Meta Cloud API directo** — oficial sin intermediario, también con fricción de alta.
3. **UltraMsg / Whaticket / similares** — no oficial, se conectan a WhatsApp personal vía QR.

Twilio y Meta Cloud exigen: (a) WhatsApp Business verificado, (b) acta constitutiva o documentos empresariales, (c) verificación de número comercial (plazos 1-4 semanas). Marlon no tiene persona moral ni quiere constituir en fase 1 (ADR-006). El intento con Twilio se atascó en esta puerta.

UltraMsg usa WhatsApp no oficial: escanea un QR con un celular spare y actúa como puente HTTP. Alta en 20 minutos, cuesta $10-20 USD/mes, sin docs empresariales.

## Decisión

Usamos **UltraMsg** para la fase de MVP/piloto (primeros 1-3 clientes). La integración vive en `app/integrations/ultramsg.py` detrás de una interfaz mínima que permite swap de proveedor sin tocar el core.

## Consecuencias

**Positivas:**
- Tiempo a demo real en WhatsApp: 1 semana (vs 4+ con Twilio/Meta).
- Costo operativo mucho menor.
- Sin trámites mientras no haya cliente pagando que justifique la inversión.

**Negativas:**
- **Riesgo de ban** del número WhatsApp si se detecta uso de bot (R-01 en backlog). Mitigación: SIM de respaldo, no envíos bulk, no proactivo masivo, migración planificada a oficial.
- Al cliente enterprise le incomoda saber que su número corre en un proveedor no oficial. Frente a este cliente vendemos "Meta Cloud desde día 1" o migramos antes del onboarding.
- La integración no soporta todas las features (botones interactivos, templates, listas). UltraMsg plan básico solo texto.

**A vigilar:**
- Cualquier cambio en políticas de Meta hacia WhatsApp no oficial.
- Primer síntoma de advertencia de ban: cuenta readonly, mensajes que no llegan.

## Alternativas consideradas

- **Twilio**: bloqueado por docs empresariales.
- **Meta Cloud API directo**: mismo bloqueo + curva de aprendizaje mayor.
- **Gupshup / 360dialog**: similares a Twilio en fricción de alta.
- **Auto-hosted Baileys (Node.js)**: técnicamente viable pero implica mantener infra WhatsApp propia, no es el negocio.

## Superseding plan

Cuando se cumpla cualquiera de estas condiciones, supersede por ADR-002 (migración a Meta Cloud API):
1. 3er cliente firmado que exija número verificado.
2. Primer incidente serio de ban.
3. Volumen >5,000 mensajes/día (UltraMsg empieza a ser caro por volumen).
