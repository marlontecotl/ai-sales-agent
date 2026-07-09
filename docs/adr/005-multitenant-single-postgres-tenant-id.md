# ADR-005: Multi-tenant por columna `tenant_id` en un solo Postgres

- Fecha: 2026-04-15
- Estado: Aceptado
- Deciders: Marlon

## Contexto

El producto sirve a N agencias. Opciones de aislamiento:

1. **Columna `tenant_id`** en tablas compartidas (shared schema).
2. **Schema por tenant** (separate schema, mismo DB).
3. **Database por tenant** (separate DB, mismo servidor).
4. **Deploy por tenant** (un contenedor por cliente).

Trade-offs: aislamiento ↑↑↑ de 1 a 4, pero costo operativo y complejidad ↑↑↑ también.

## Decisión

**Shared schema con columna `tenant_id`** en todas las tablas de negocio (vehicles, conversations, messages, appointments). La tabla `tenants` es la única sin `tenant_id` (es el padre).

Todas las queries de la aplicación filtran por `tenant_id`. Un test explícito valida el aislamiento (`test_buscar_autos_aislamiento_tenant`).

## Consecuencias

**Positivas:**
- **Un solo deploy, una sola DB**: costo marginal por tenant adicional ~$0.
- Schema evolution con una sola migración aplica a todos.
- Backups, monitoreo, logs centralizados.
- Onboarding de cliente = INSERT en tabla `tenants` + carga de inventario.

**Negativas:**
- **Riesgo de cross-tenant data leak** si un dev olvida filtrar por `tenant_id` en una query. Mitigación: tests explícitos + revisión en PR.
- Tenants grandes y pequeños comparten recursos DB — un tenant agresivo podría impactar a otros. Mitigación: rate limiting per-tenant (IT-005).
- Separación cumplimiento legal menos clara. Un cliente que exija "mi data en mi DB" no se puede cumplir sin refactor.

**A vigilar:**
- Cualquier query nueva sin filtro `tenant_id` en review.
- Performance: índice compuesto `(tenant_id, ...)` en tablas de lectura frecuente.
- Si llega cliente enterprise que exija aislamiento físico → migrar a schema-per-tenant (no DB-per-tenant, muy caro).

## Alternativas consideradas

- **Schema por tenant**: más aislamiento pero multiplica complejidad de migraciones. No justificado en fase MVP.
- **DB por tenant**: sobre-ingeniería para < 20 clientes.
- **Row-Level Security (RLS) de Postgres**: atractivo pero complica debugging y añade 1 capa de indirection. Reconsiderar si hay regulación que lo exija.

## Patrones a respetar en el código

1. Toda función de DB acepta `tenant_id` como parámetro explícito (no inferido).
2. Los modelos tienen índice compuesto `(tenant_id, campo_búsqueda)` cuando corresponde.
3. Un test por cada tabla de negocio que valida "tenant A no ve data de tenant B".
4. Documentado explícitamente en `CLAUDE.md` como regla no negociable.
