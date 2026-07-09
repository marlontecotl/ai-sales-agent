# ADR-006: No scraping de sitios cliente + no RFC empresarial en fase 1

- Fecha: 2026-04-16
- Estado: Aceptado
- Deciders: Marlon

## Contexto

Dos decisiones estratégicas relacionadas se tomaron el 16 abril:

**A) Inventario real vía scraping vs. alternativas**

Descubrimos que acme-motors.example expone un API público sin auth (reverse engineering del frontend). Tentación: scrapearlo para cargar 800 autos reales en la demo y presumir "el bot corre sobre tu data real".

Revisión del 16 abr encontró que los TOS del sitio prohíben:
- Almacenar porción significativa del sitio en forma electrónica.
- Reproducir contenido sin autorización escrita.
- Uso comercial del contenido.
- Recopilar datos personales (el API devuelve teléfonos de vendedores).

**B) Persona moral (S.A. o similar) vs. persona física**

Para facturar al cliente, crear persona moral implica: constitución ~$5-15k MXN + contador mensual + administración fiscal compleja. Alternativa: facturar vía Heru/Klar con RFC persona física (Marlon ya hace su declaración anual).

## Decisión

**A) No hacer scraping de sitios cliente sin permiso escrito.** La demo corre con datos ficticios realistas (`scripts/seed_demo_data.py`). Cuando se firme un piloto, el cliente entrega CSV/feed autorizado.

**B) Mantener régimen fiscal personal.** No crear persona moral en fase 1. Facturar vía Heru/Klar con RFC persona física. Reevaluar cuando haya ≥5 clientes pagando o cliente corporativo que exija PM.

## Consecuencias

**A) Scraping:**

Positivas:
- Cero riesgo legal.
- Diferenciador real frente a competencia que sí scrapea ("respetamos TOS").
- Fortalece pitch frente a cliente 5-estrellas Google que valora seriedad.

Negativas:
- El pitch pierde el punto "sync en vivo con tu API automáticamente". Se sustituye por "cuando nos des CSV/feed, sync en 1 día".
- Demo inicial con datos ficticios requiere disclaimer honesto en primer mensaje.

**B) Persona física:**

Positivas:
- Cero costo de alta, cero contador.
- Arranque inmediato.
- Marlon ya tiene el régimen y proceso anual.

Negativas:
- Cliente corporativo grande podría no aceptar. Plan B: tienen que aceptar factura con RFC PF (la ley lo permite) o diferir hasta fase 3.
- Imagen: algunos ven "empresa formal" como más seria. Mitigación: nombre comercial profesional, dominio propio, materiales de venta limpios.

**A vigilar:**
- Primer cliente que pida factura con razón social específica → verificar con Heru que se puede emitir.
- Primer cliente que requiera NDA con persona moral → negociar NDA con Marlon como persona física (válido legalmente) o diferir.
- Volumen anual > $2M MXN → obliga a RESICO u otro régimen más formal (consultar contador).

## Alternativas consideradas

### Para (A) scraping

- **Scraping con permiso verbal**: riesgo legal igual, sin trazabilidad.
- **Scraping de una sola vez para demo**: aún viola TOS.
- **Capturar manualmente 5 autos**: gris, no escala.
- **Datos ficticios + pedir feed en piloto**: elegida.

### Para (B) persona moral

- **S.A. de C.V. o S.A.S.**: muy pesada para fase MVP.
- **Sociedad Civil**: más ligera pero aún requiere contador.
- **RESICO persona física**: interesante cuando supere $300k MXN/año.
- **Persona física actividad empresarial sin RESICO**: elegida.

## Kill switch / trigger de revisión

Revisar ADR-006-A cuando:
- El cliente explícitamente autorice por escrito scraping.
- Descubramos que el cliente ya expone un feed público documentado (no aplica el artículo de TOS).

Revisar ADR-006-B cuando cualquiera:
- 5+ clientes activos pagando.
- Cliente corporativo exige razón social específica.
- Facturación anual acumulada se acerca a umbrales fiscales.
