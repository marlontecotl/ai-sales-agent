"""Herramientas (tool calling) disponibles para el agente.

Cada tool es una función Python pura con firma bien tipada. El esquema JSON para
OpenAI se genera abajo (TOOLS_SCHEMA) y se debe mantener sincronizado.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.db.models import Appointment, Vehicle

# ---------------- tool implementations ----------------


def tool_buscar_autos(
    db: Session,
    tenant_id: int,
    *,
    marca: str | None = None,
    modelo: str | None = None,
    anio_min: int | None = None,
    anio_max: int | None = None,
    precio_max: float | None = None,
    transmision: str | None = None,
    limit: int = 5,
) -> list[dict]:
    """Busca autos disponibles del tenant. Devuelve hasta `limit` resultados."""
    q = db.query(Vehicle).filter(Vehicle.tenant_id == tenant_id, Vehicle.available.is_(True))
    if marca:
        q = q.filter(Vehicle.brand.ilike(f"%{marca}%"))
    if modelo:
        q = q.filter(Vehicle.model.ilike(f"%{modelo}%"))
    if anio_min:
        q = q.filter(Vehicle.year >= anio_min)
    if anio_max:
        q = q.filter(Vehicle.year <= anio_max)
    if precio_max:
        q = q.filter(or_(Vehicle.price.is_(None), Vehicle.price <= precio_max))
    if transmision:
        q = q.filter(Vehicle.transmission.ilike(f"%{transmision}%"))
    q = q.order_by(Vehicle.price.asc().nullslast()).limit(limit)

    return [
        {
            "id": v.id,
            "titulo": v.title,
            "marca": v.brand,
            "modelo": v.model,
            "anio": v.year,
            "precio": v.price,
            "kilometraje": v.mileage_km,
            "transmision": v.transmission,
            "color": v.color,
            "sucursal": v.branch,
            "mensualidad_desde": v.lowest_monthly,
        }
        for v in q.all()
    ]


def tool_calcular_financiamiento(
    precio: float,
    enganche: float,
    plazo_meses: int,
    tasa_anual: float = 0.185,
) -> dict:
    """Calcula mensualidad con fórmula estándar de amortización.

    Tasa default 18.5% anual (benchmark aproximado del sector de seminuevos con
    financieras y SOFOMs en México 2025-2026). La tasa real la negocia el cliente
    en sucursal con una de las instituciones que Acme maneja; esto es solo
    estimación para que el cliente sepa si le acomoda el rango.
    """
    if precio <= 0 or enganche < 0 or plazo_meses <= 0:
        return {"error": "parametros invalidos"}
    if enganche >= precio:
        return {"error": "enganche mayor o igual al precio"}

    principal = precio - enganche
    i = tasa_anual / 12
    if i == 0:
        cuota = principal / plazo_meses
    else:
        cuota = principal * (i * (1 + i) ** plazo_meses) / ((1 + i) ** plazo_meses - 1)

    # Rango: institución barata vs cara (±12%)
    cuota_baja = round(cuota * 0.9, 0)
    cuota_alta = round(cuota * 1.12, 0)

    return {
        "precio": precio,
        "enganche": enganche,
        "financiar": principal,
        "plazo_meses": plazo_meses,
        "mensualidad_estimada_baja_mxn": cuota_baja,
        "mensualidad_estimada_alta_mxn": cuota_alta,
        "tasa_anual_supuesta": tasa_anual,
    }


def tool_agendar_cita(
    db: Session,
    tenant_id: int,
    *,
    customer_phone: str,
    customer_name: str | None,
    vehicle_id: int | None,
    fecha_iso: str,
    sucursal: str | None = None,
) -> dict:
    """Agenda cita. fecha_iso en formato '2026-04-20T13:00:00-06:00'."""
    try:
        scheduled_for = datetime.fromisoformat(fecha_iso)
        # normaliza a UTC naive (como guarda la DB por simplicidad en MVP)
        if scheduled_for.tzinfo is not None:
            scheduled_for = scheduled_for.astimezone(UTC).replace(tzinfo=None)
    except ValueError as e:
        return {"error": f"fecha invalida: {e}"}

    vehicle = None
    if vehicle_id:
        vehicle = (
            db.query(Vehicle).filter(Vehicle.id == vehicle_id, Vehicle.tenant_id == tenant_id).one_or_none()
        )
        if vehicle and not sucursal:
            sucursal = vehicle.branch

    appt = Appointment(
        tenant_id=tenant_id,
        vehicle_id=vehicle.id if vehicle else None,
        customer_phone=customer_phone,
        customer_name=customer_name,
        scheduled_for=scheduled_for,
        branch=sucursal,
        status="scheduled",
    )
    db.add(appt)
    db.commit()
    db.refresh(appt)

    return {
        "id": appt.id,
        "scheduled_for": appt.scheduled_for.isoformat(),
        "sucursal": appt.branch,
        "vehiculo": vehicle.title if vehicle else None,
        "status": appt.status,
    }


def tool_escalar_a_humano(
    db: Session,
    conversation_id: int,
    motivo: str,
) -> dict:
    """Marca conversación como escalada."""
    from app.db.models import Conversation

    conv = db.query(Conversation).filter(Conversation.id == conversation_id).one_or_none()
    if not conv:
        return {"error": "conversacion no encontrada"}
    conv.status = "escalated"
    db.commit()
    return {"ok": True, "motivo": motivo, "aviso": "Vendedor humano notificado."}


# ---------------- OpenAI tool schema ----------------

TOOLS_SCHEMA: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "buscar_autos",
            "description": "Busca autos disponibles en el inventario del tenant actual. Usa SIEMPRE esta herramienta cuando el cliente pregunte por autos específicos; no inventes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "marca": {"type": "string", "description": "Marca. Ej: 'Nissan', 'Volkswagen'."},
                    "modelo": {"type": "string", "description": "Modelo. Ej: 'Sentra', 'Jetta'."},
                    "anio_min": {"type": "integer"},
                    "anio_max": {"type": "integer"},
                    "precio_max": {"type": "number", "description": "Precio máximo en MXN."},
                    "transmision": {"type": "string", "enum": ["automatica", "manual"]},
                    "limit": {
                        "type": "integer",
                        "description": "Resultados a devolver. Default 5.",
                        "default": 5,
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calcular_financiamiento",
            "description": "Calcula mensualidad estimada con enganche y plazo dados. Tasa anual default 18.5%. Úsala cuando el cliente muestra interés en financiar y da enganche/plazo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "precio": {"type": "number"},
                    "enganche": {"type": "number"},
                    "plazo_meses": {"type": "integer", "enum": [12, 24, 36, 48, 60, 72]},
                },
                "required": ["precio", "enganche", "plazo_meses"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "agendar_cita",
            "description": "Agenda una cita en sucursal para ver un auto específico. Antes de usar, confirma con el cliente el día, hora y sucursal.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_name": {"type": "string"},
                    "vehicle_id": {
                        "type": "integer",
                        "description": "ID interno del auto (de buscar_autos).",
                    },
                    "fecha_iso": {
                        "type": "string",
                        "description": "ISO 8601, ej '2026-04-20T13:00:00-06:00'.",
                    },
                    "sucursal": {"type": "string", "enum": ["Santa Monica", "Niños Héroes", "Cuautitlán"]},
                },
                "required": ["fecha_iso"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "escalar_a_humano",
            "description": "Escala la conversación a un vendedor humano. Úsala cuando el cliente insiste hablar con persona, hay queja, o el caso excede tus capacidades.",
            "parameters": {
                "type": "object",
                "properties": {
                    "motivo": {"type": "string"},
                },
                "required": ["motivo"],
            },
        },
    },
]


# ---------------- dispatcher ----------------


def dispatch_tool(
    name: str,
    arguments: dict,
    *,
    db: Session,
    tenant_id: int,
    conversation_id: int | None,
    customer_phone: str,
) -> dict:
    """Router que ejecuta la tool por nombre y devuelve payload JSON-serializable."""
    if name == "buscar_autos":
        return {"resultados": tool_buscar_autos(db, tenant_id, **arguments)}
    if name == "calcular_financiamiento":
        return tool_calcular_financiamiento(**arguments)
    if name == "agendar_cita":
        return tool_agendar_cita(
            db,
            tenant_id,
            customer_phone=customer_phone,
            customer_name=arguments.get("customer_name"),
            vehicle_id=arguments.get("vehicle_id"),
            fecha_iso=arguments["fecha_iso"],
            sucursal=arguments.get("sucursal"),
        )
    if name == "escalar_a_humano":
        if conversation_id is None:
            return {"error": "no hay conversacion activa"}
        return tool_escalar_a_humano(db, conversation_id, arguments.get("motivo", ""))
    return {"error": f"tool desconocida: {name}"}
