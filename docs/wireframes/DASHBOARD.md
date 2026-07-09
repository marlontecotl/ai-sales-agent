# Wireframes — Dashboard del cliente

**Propósito:** mockups textuales (ASCII-art) que especifican la UI del dashboard cliente (EP-07). Claude Code o dev frontend los usa como spec de referencia.

**Principios de diseño:**
- **Desktop-first** pero responsive — el dueño agencia la abre desde laptop, no desde celular.
- **Información densa** — el cliente es operativo, valora KPIs visibles sin clics.
- **Un solo click para takeover** — el vendedor debe tomar una conversación en <3 segundos.
- **No lindo, útil** — Tailwind + componentes básicos (no diseñador dedicado en fase 1).

---

## 1. Login (IT-060)

```
┌────────────────────────────────────────────────────────────────────┐
│                                                                    │
│                          autoventas-ia                             │
│                                                                    │
│                    ┌──────────────────────┐                        │
│                    │  Email                │                        │
│                    │  [                  ] │                        │
│                    ├──────────────────────┤                        │
│                    │  Contraseña          │                        │
│                    │  [                  ] │                        │
│                    ├──────────────────────┤                        │
│                    │   [ Entrar ]         │                        │
│                    │                      │                        │
│                    │  ¿Olvidaste tu pass? │                        │
│                    └──────────────────────┘                        │
│                                                                    │
│                                                                    │
└────────────────────────────────────────────────────────────────────┘
```

- Soporta múltiples roles: `admin` (Marlon), `owner_tenant` (dueño agencia), `vendedor`.
- Post-login, redirige a `/dashboard`.

---

## 2. Dashboard home — vista del dueño de agencia (IT-063)

```
┌────────────────────────────────────────────────────────────────────────────────┐
│  [autoventas-ia]   Acme Motors ▼      [Inicio] [Conversaciones] [Leads]    [M] │
├────────────────────────────────────────────────────────────────────────────────┤
│                                                                                │
│  Buen día 👋 esta semana en Acme Motors                                        │
│                                                                                │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐             │
│  │ Conversac.  │ │ Contestadas │ │ Citas       │ │ Ventas      │             │
│  │ 247         │ │ 98% <5 min  │ │ agendadas   │ │ reportadas  │             │
│  │ ↑ 12% sem.  │ │ ↑ 18 pts    │ │ 31          │ │ 4           │             │
│  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘             │
│                                                                                │
│  Flujo últimas 4 semanas                                                       │
│  ┌────────────────────────────────────────────────────────────────────┐       │
│  │     ▂▃▅▆▇▇▆                                                        │       │
│  │     ▂▃▅▆▇▇▆▅▆▇                                                     │       │
│  │     ▂▃▅▆▇▇▆▅▆▇▇▆▅                                                  │       │
│  │ ────▂▃▅▆▇▇▆▅▆▇▇▆▅▆▇──                                              │       │
│  │     S1    S2    S3    S4                                           │       │
│  └────────────────────────────────────────────────────────────────────┘       │
│                                                                                │
│  Conversaciones que necesitan atención                                         │
│  ┌────────────────────────────────────────────────────────────────────┐       │
│  │ ● Juan (55 1234...)  Jetta 2020     escalado hace 12 min   [Ver]   │       │
│  │ ● Ana (55 9876...)   Sentra         pregunta no respondida [Ver]   │       │
│  │ ● Luis (55 4567...)  cita mañana    no confirmó           [Ver]    │       │
│  └────────────────────────────────────────────────────────────────────┘       │
│                                                                                │
│  [Ver todas las conversaciones →]                                              │
│                                                                                │
└────────────────────────────────────────────────────────────────────────────────┘
```

KPIs (arriba) con delta vs semana anterior. Gráfica simple (barritas block unicode OK para MVP, o Recharts si hay presupuesto). Lista de "necesita atención" destacada con punto rojo.

**Componentes:**
- Topbar: logo + selector de tenant (si admin ve varios) + nav + avatar.
- 4 KPI cards con número grande + delta.
- Línea temporal 4 semanas.
- Lista atención — máx 5 items, clic entra a conversación.

---

## 3. Lista de conversaciones (IT-061)

```
┌────────────────────────────────────────────────────────────────────────────────┐
│  Conversaciones                                                 [+ Nueva]      │
├────────────────────────────────────────────────────────────────────────────────┤
│                                                                                │
│  Filtros: [Todas▼] [Últimas 24h▼] [Cualquier estado▼] [Buscar teléfono...]    │
│                                                                                │
│  ┌─────────────────────────────────────────────────────────────────────────┐  │
│  │ Cliente          Último mensaje        Estado         Hace    Acciones │  │
│  ├─────────────────────────────────────────────────────────────────────────┤  │
│  │ 🟢 Carlos        "Confirmo mi cita"    activa cali.   2 min   [Ver] [→]│  │
│  │ 🟡 María         "Quiero el Aveo"      escalada       14 min  [Ver]    │  │
│  │ ⚫ Juan          "Gracias, luego"      cerrada        1 h     [Ver]    │  │
│  │ 🟢 Ana           "Sigue disponible?"   activa         23 min  [Ver]    │  │
│  │ ...                                                                    │  │
│  └─────────────────────────────────────────────────────────────────────────┘  │
│                                                                                │
│  Mostrando 1-20 de 247         [< Previa]  1 2 3 ... 13  [Siguiente >]        │
│                                                                                │
└────────────────────────────────────────────────────────────────────────────────┘
```

- Actualización cada 30s (polling, no websockets en fase 1).
- Color del indicador: verde = activa, amarillo = escalada, gris = cerrada.
- Vendedor solo ve sus propias conversaciones; owner ve todas del tenant.
- Ordenado por última actividad desc.

---

## 4. Detalle de conversación + takeover (IT-062)

```
┌────────────────────────────────────────────────────────────────────────────────┐
│  ← Volver        Carlos (52 55 1234 5678)             Estado: ACTIVA 🟢       │
├────────────────────────────────────────────────────────────────────────────────┤
│                                                                                │
│  Calificación: ✓ presupuesto $250k  ✓ enganche $50k  ✓ 48 meses               │
│  Interesado en: Volkswagen Jetta 2019 Trendline ($245,900 — Santa Monica)     │
│  Cita agendada: viernes 20 abril 13:00 en Santa Monica                         │
│                                                                                │
│  ┌────────────────────────────────────────────────────────────────────────┐   │
│  │                                                                        │   │
│  │  🧑 Carlos (11:30pm)                                                   │   │
│  │     Hola, vi un Jetta 2019 blanco. ¿Sigue disponible?                 │   │
│  │                                                                        │   │
│  │  🤖 Ana (11:30pm)                                                      │   │
│  │     ¡Hola! Sí, tenemos dos Jettas 2019 blancos...                     │   │
│  │     [tool: buscar_autos — 2 resultados]                                │   │
│  │                                                                        │   │
│  │  🧑 Carlos (11:32pm)                                                   │   │
│  │     Me gusta el Trendline. Cuánto me sale a 48 meses?                 │   │
│  │                                                                        │   │
│  │  🤖 Ana (11:32pm)                                                      │   │
│  │     Con $50k enganche, tu pago estaría entre $5,250 y $5,650...       │   │
│  │     [tool: calcular_financiamiento]                                    │   │
│  │                                                                        │   │
│  │  🧑 Carlos (11:33pm)                                                   │   │
│  │     Sí, va. Cuándo puedo?                                             │   │
│  │                                                                        │   │
│  │  🤖 Ana (11:33pm) — ✓ Cita agendada                                    │   │
│  │     Te agendé viernes 20 abril 13:00 en Santa Monica...               │   │
│  │                                                                        │   │
│  └────────────────────────────────────────────────────────────────────────┘   │
│                                                                                │
│  [ ✋ Tomar control ]   [ 📞 Llamar ]   [ ✓ Marcar como cliente ]  [⋯]         │
│                                                                                │
└────────────────────────────────────────────────────────────────────────────────┘
```

**Header:** nombre, teléfono, estado con color.
**Panel calificación:** chips con datos ya capturados (presupuesto, enganche, plazo).
**Chat:** iconos distintos 🧑 user / 🤖 bot / 👨‍💼 humano tomó control. Tool calls visibles como chip pequeño (muestran qué pasó bajo el cover).
**Botones:**
- `Tomar control` pausa al bot. UI cambia a modo composición manual abajo.
- `Llamar` abre `tel:` link con el número del cliente.
- `Marcar como cliente` = reportar venta (alimenta KPI "ventas reportadas").
- `⋯` acciones secundarias (archivar, escalar a manager, reportar problema).

### 4.1 Modo takeover activo

```
┌────────────────────────────────────────────────────────────────────────────────┐
│  ← Volver        Carlos (52 55 1234 5678)    🟠 CONTROL HUMANO ACTIVO          │
├────────────────────────────────────────────────────────────────────────────────┤
│  ... (chat arriba igual) ...                                                   │
│                                                                                │
│  ┌────────────────────────────────────────────────────────────────────────┐   │
│  │ [Tu mensaje al cliente]                                                │   │
│  │                                                                        │   │
│  │ [                                                                    ] │   │
│  │ [                                                                    ] │   │
│  │                                                                        │   │
│  │  [Enviar]        [ ↩️  Devolver al bot ]                               │   │
│  └────────────────────────────────────────────────────────────────────────┘   │
│                                                                                │
│  Sugerencias (el bot preparó por ti):                                          │
│   • "Gracias por tu paciencia, ya revisé con mi gerente..."                    │
│   • "Te confirmo el descuento: $15,000 si firmamos hoy"                        │
│                                                                                │
└────────────────────────────────────────────────────────────────────────────────┘
```

**Flujo:** bot deja de responder. Vendedor escribe libre. Mensaje se envía vía UltraMsg. Opcionalmente el bot sugiere 2-3 responses en background para agilizar.

---

## 5. Lista y export de leads calificados (IT-064)

```
┌────────────────────────────────────────────────────────────────────────────────┐
│  Leads calificados                         [Exportar CSV ▼]  [Este mes▼]      │
├────────────────────────────────────────────────────────────────────────────────┤
│                                                                                │
│  ┌────────────────────────────────────────────────────────────────────────┐   │
│  │Cliente    Tel          Auto       Precio  Enganche Plazo Cita   Estado │   │
│  ├────────────────────────────────────────────────────────────────────────┤   │
│  │Carlos M.  55 1234 5678 Jetta 2019 245,900 50,000   48m   20 abr ✓ agen │   │
│  │María L.   55 9876 5432 Aveo 2018  155,000 30,000   36m   —      califi.│   │
│  │Luis P.    55 5555 1111 Kicks 2021 295,000 60,000   48m   19 abr no-show│   │
│  │...                                                                     │   │
│  └────────────────────────────────────────────────────────────────────────┘   │
│                                                                                │
│  Mostrando 1-20 de 47 leads calificados este mes                               │
│                                                                                │
└────────────────────────────────────────────────────────────────────────────────┘
```

**Export CSV:**
- 12 columnas: cliente_nombre, telefono, marca, modelo, año, precio, enganche, plazo_meses, sucursal, fecha_cita, estado_cita, ultima_interaccion.
- Respeta permisos (vendedor exporta solo sus leads).
- Audit log de exportaciones (IT-074).

---

## 6. Admin dashboard — solo Marlon (IT-081)

Accesible en `/admin` solo para rol `admin`:

```
┌────────────────────────────────────────────────────────────────────────────────┐
│  ADMIN — Salud operativa                                    Acme Motors ▼      │
├────────────────────────────────────────────────────────────────────────────────┤
│                                                                                │
│  Sistema                                                                       │
│  ┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐              │
│  │ Uptime 7d        │ │ p95 latencia agt │ │ Errores / hora   │              │
│  │ 99.87% ✓         │ │ 3.2s ✓           │ │ 0.3 ✓            │              │
│  └──────────────────┘ └──────────────────┘ └──────────────────┘              │
│                                                                                │
│  Costos OpenAI este mes                                                        │
│  ┌────────────────────────────────────────────────────────────────────────┐   │
│  │ Tenant          Convos  Tokens in  Tokens out  Costo USD  vs Límite  │   │
│  │ demo            342     284,200    89,100      $6.42      12%        │   │
│  │ (total)         342                             $6.42                 │   │
│  └────────────────────────────────────────────────────────────────────────┘   │
│                                                                                │
│  Logs recientes de error (últimas 24h)                                         │
│  ┌────────────────────────────────────────────────────────────────────────┐   │
│  │ 14:23  WARN  ultramsg retry (3/3) — recipient sent invalid format     │   │
│  │ 09:11  ERROR  OpenAI timeout 30s — tenant demo, conv 1284              │   │
│  └────────────────────────────────────────────────────────────────────────┘   │
│                                                                                │
└────────────────────────────────────────────────────────────────────────────────┘
```

---

## 7. Componentes visuales comunes

### Botones

```
Primario:   [  Acción  ]    fondo azul oscuro, texto blanco
Secundario: [  Acción  ]    borde gris, fondo blanco
Peligro:    [ Eliminar ]    fondo rojo, solo para acciones destructivas
Link:       _Acción_          texto azul subrayado
```

### Chips de estado

```
🟢 ACTIVA          verde suave
🟡 ESCALADA        amarillo
⚫ CERRADA         gris
🟠 TAKEOVER        naranja (humano controla)
🔴 NO-SHOW         rojo
```

### Iconos de actor

```
🧑  Cliente (usuario final WhatsApp)
🤖  Agente Ana (bot)
👨‍💼  Vendedor humano (takeover)
⚙️  Sistema (eventos automáticos)
```

---

## 8. Stack sugerido para implementación

- **Frontend**: Next.js 14+ (app router) con Tailwind CSS. Alternativa: plain HTML + Alpine.js si el dev es muy junior.
- **Gráficas**: Recharts (React) o sparklines ASCII si MVP muy mínimo.
- **Auth**: JWT en localStorage (o cookie HttpOnly si hay frontend SSR). Endpoints `/api/v1/auth/login`, `/api/v1/auth/me`.
- **API client**: fetch + SWR (revalidation automática cada 30s).
- **Deploy**: Vercel (free tier) o Railway static build.

**No usar** (en fase 1):
- Redux / Zustand — SWR + Context es suficiente.
- Custom design system — Tailwind prefab.
- Websockets — polling cada 30s basta.
- Test frontend completo — smoke test visual manual en fase 1.
