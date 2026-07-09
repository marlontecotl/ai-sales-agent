# Contributing

Este repo lo mantienen: **Marlon Tecotl** (dueño), **the product owner** (PM), **Claude Code** (ejecutor principal de tickets). Este documento define las reglas del juego.

## 1. Cómo contribuir

1. Agarra un ticket del backlog (`06-backlog/BACKLOG.xlsx` hoja `Tickets`). Preferir P0 > P1 > P2 > P3.
2. Actualiza estado del ticket a `En progreso`.
3. Crea rama: `feat/IT-XXX-descripcion-corta-en-kebab`.
4. Haz el trabajo siguiendo `CLAUDE.md` (estilo, patrones, reglas no negociables).
5. Tests pasando (`pytest`) y ruff limpio (`ruff check .`).
6. Abre PR a `dev` con el template de abajo.
7. Marlon o the product owner revisan. Al mergear, marca ticket como `Hecho`.

## 2. Estructura de branch

- `main` — **producción**. Protegida. Solo merge vía PR aprobado por Marlon.
- `dev` — **integración**. CI debe estar verde. Todos los feature branches mergean aquí primero.
- `feat/IT-XXX-*` — features / nuevos tickets.
- `fix/descripcion-corta` — hotfixes en producción.
- `chore/descripcion-corta` — mantenimiento (deps, formatting, renombres).
- `docs/descripcion-corta` — solo documentación.

Evitar branches largas (>5 días sin mergear). Si un ticket es grande, partirlo en sub-tickets.

## 3. Conventional Commits

Formato de mensaje:

```
<tipo>: <descripción corta en minúscula, voz activa>

<cuerpo opcional explicando por qué>

<footer opcional con ticket ID>
```

Tipos válidos:
- `feat:` nueva funcionalidad
- `fix:` bug fix
- `docs:` solo documentación
- `refactor:` cambio de código sin cambiar funcionalidad
- `test:` agregar/ajustar tests
- `chore:` mantenimiento, deps, formatting
- `perf:` mejora de performance

Ejemplos buenos:

```
feat: agrega tool calcular_financiamiento con rango low/high
fix: webhook ignora eventos sin body
docs: actualiza ARCHITECTURE con diagrama de secuencia del agente
refactor: extrae lógica de prompts a módulo dedicado
test: cubre edge case de enganche > precio en financiamiento
```

Ejemplos malos:

```
arreglando cosas                    ← qué arreglaste
WIP                                 ← no hagas WIP en main/dev
Updates                             ← vacío de contenido
Fixed bug in agent (#123)          ← conventional commits, en español
```

## 4. PR template

Copia esto al abrir PR:

```markdown
## Qué hace
(2-3 líneas describiendo el cambio en lenguaje humano)

## Ticket
IT-XXX (link a fila del backlog)

## Cómo probarlo
1. ...
2. ...
3. ...

## Checklist antes de mergear
- [ ] Tests pasan (`pytest`)
- [ ] Ruff limpio (`ruff check .`)
- [ ] Criterios de aceptación del ticket cumplidos
- [ ] Documentación actualizada si aplica (ARCHITECTURE, API_SPEC, README, SIGUIENTES_PASOS)
- [ ] Backlog: ticket marcado como `En revisión`

## Screenshots o evidencia
(Si aplica — UI, logs, output, video de demo)

## Notas para el reviewer
(Opcional — decisiones intermedias, trade-offs tomados)
```

## 5. Definition of Ready (antes de empezar)

Un ticket se puede empezar cuando:
- [ ] Tiene criterios de aceptación verificables.
- [ ] Sus dependencias están `Hecho` o en paralelo sin bloquear.
- [ ] Estimación razonable (<16 horas; si es más, partirlo).
- [ ] Marlon o the product owner lo han revisado.

## 6. Definition of Done (para mergear)

Un ticket está `Hecho` cuando:
- [ ] Código funcionando verificable con instrucciones del PR.
- [ ] Tests escritos y pasando (pytest verde).
- [ ] Lint limpio (ruff sin warnings).
- [ ] Documentación actualizada si cambió arquitectura, API, convenciones o comportamiento visible al usuario.
- [ ] Mergeado a `dev` y corrió en staging sin regresión 24h (cuando staging exista).
- [ ] Backlog actualizado: estado `Hecho`, horas reales registradas.

## 7. Estilo de código

Todo en `CLAUDE.md` aplica a humanos también. Resumen:

- Python 3.11, `from __future__ import annotations` en cada módulo.
- Ruff config en `pyproject.toml`, línea 110 chars.
- Type hints obligatorios en funciones públicas.
- `snake_case` funciones, `PascalCase` clases, `UPPER_CASE` constantes.
- Docstrings Google style en funciones con >3 líneas de lógica.
- Nunca `print()` para debug — usar `log.info()` / `log.debug()`.
- Nunca `except:` pelado — siempre `except Exception` con logging.
- Imports agrupados stdlib → third-party → local. Ruff los ordena.

## 8. Testing

- Todo código nuevo en `app/` tiene al menos 1 test.
- Tests rápidos: suite completa debe correr en <2 segundos.
- Fixtures en `tests/conftest.py`. Reusar `db`, `tenant_demo`, `sample_vehicles`, `client`.
- Mockear OpenAI con `patch.object` — no hacer llamadas reales.
- Un test por cada tabla de negocio que valide aislamiento multi-tenant.

## 9. Seguridad

- **Nunca** commitear `.env`, tokens, API keys, credenciales.
- **Nunca** loggear PII (teléfonos completos, nombres, emails de clientes finales). Si hace falta trace, truncar: `phone_last4 = phone[-4:]`.
- **Nunca** exponer stack traces al usuario final — fallback amable.
- Cualquier dependencia nueva de pago (SaaS con tarjeta) → preguntar a Marlon primero.
- Cualquier cambio que toque LFPDPPP / datos personales → revisar con Marlon.

## 10. Comunicación

- **Reporte semanal viernes**: the product owner consolida qué se hizo, qué quedó pendiente, blockers. Formato en `04-operacion/TEMPLATE_REPORTE_SEMANAL.md` (pendiente de crear).
- **Stand-up async diario** (opcional): the product owner y Marlon 3 bullets en WhatsApp del equipo: qué hice ayer, qué haré hoy, qué bloquea.
- **Decisiones arquitectónicas**: si afectan >1 módulo → nuevo ADR en `docs/adr/`.
- **Dudas de scope o producto**: ping a Marlon antes de construir.

## 11. Código de conducta

Respeto, feedback directo y específico, sin ataques personales. Si algo se rompe en producción, la prioridad es arreglarlo — **luego** entendemos por qué pasó y documentamos el aprendizaje (sin culpar).
