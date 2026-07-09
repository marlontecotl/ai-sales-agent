"""Tests de las tools del agente — lógica pura, sin LLM."""

from __future__ import annotations

from datetime import datetime, timedelta

from app.agent.tools import (
    dispatch_tool,
    tool_agendar_cita,
    tool_buscar_autos,
    tool_calcular_financiamiento,
    tool_escalar_a_humano,
)
from app.db.models import Appointment, Conversation

# ---------------- buscar_autos ----------------


def test_buscar_autos_sin_filtros_devuelve_todos(db, tenant_demo, sample_vehicles):
    result = tool_buscar_autos(db, tenant_demo.id)
    assert len(result) == 5
    # orden por precio asc
    precios = [v["precio"] for v in result]
    assert precios == sorted(precios)


def test_buscar_autos_filtro_marca(db, tenant_demo, sample_vehicles):
    result = tool_buscar_autos(db, tenant_demo.id, marca="Nissan")
    assert len(result) == 2
    assert all(v["marca"] == "Nissan" for v in result)


def test_buscar_autos_filtro_precio_max(db, tenant_demo, sample_vehicles):
    result = tool_buscar_autos(db, tenant_demo.id, precio_max=220_000)
    assert len(result) == 2
    assert all(v["precio"] <= 220_000 for v in result)


def test_buscar_autos_filtro_año(db, tenant_demo, sample_vehicles):
    result = tool_buscar_autos(db, tenant_demo.id, anio_min=2020)
    assert len(result) == 3
    assert all(v["anio"] >= 2020 for v in result)


def test_buscar_autos_transmision_manual(db, tenant_demo, sample_vehicles):
    result = tool_buscar_autos(db, tenant_demo.id, transmision="manual")
    assert len(result) == 1
    assert result[0]["titulo"] == "Chevrolet Aveo 2018"


def test_buscar_autos_combina_filtros(db, tenant_demo, sample_vehicles):
    result = tool_buscar_autos(db, tenant_demo.id, marca="Nissan", anio_min=2021)
    assert len(result) == 1
    assert result[0]["modelo"] == "Kicks"


def test_buscar_autos_respeta_available_false(db, tenant_demo, sample_vehicles):
    sample_vehicles[0].available = False
    db.commit()
    result = tool_buscar_autos(db, tenant_demo.id, marca="Volkswagen")
    assert len(result) == 0


def test_buscar_autos_aislamiento_tenant(db, tenant_demo, sample_vehicles):
    """Otro tenant no debe ver los autos de demo."""
    from app.db.models import Tenant

    other = Tenant(slug="other", name="Other Lot")
    db.add(other)
    db.commit()
    db.refresh(other)

    result_other = tool_buscar_autos(db, other.id)
    assert result_other == []
    result_demo = tool_buscar_autos(db, tenant_demo.id)
    assert len(result_demo) == 5


def test_buscar_autos_limit(db, tenant_demo, sample_vehicles):
    result = tool_buscar_autos(db, tenant_demo.id, limit=2)
    assert len(result) == 2


# ---------------- calcular_financiamiento ----------------


def test_financiamiento_valores_tipicos():
    r = tool_calcular_financiamiento(precio=245_900, enganche=50_000, plazo_meses=48)
    assert "error" not in r
    assert r["financiar"] == 245_900 - 50_000
    # Validado externamente: rango $5,225 - $6,503 con tasa 18.5% anual
    assert 4_500 <= r["mensualidad_estimada_baja_mxn"] <= 6_000
    assert 5_800 <= r["mensualidad_estimada_alta_mxn"] <= 7_500
    assert r["mensualidad_estimada_alta_mxn"] > r["mensualidad_estimada_baja_mxn"]


def test_financiamiento_enganche_alto():
    """Enganche grande → mensualidad mucho menor."""
    r_bajo = tool_calcular_financiamiento(precio=200_000, enganche=20_000, plazo_meses=48)
    r_alto = tool_calcular_financiamiento(precio=200_000, enganche=100_000, plazo_meses=48)
    assert r_alto["mensualidad_estimada_baja_mxn"] < r_bajo["mensualidad_estimada_baja_mxn"]


def test_financiamiento_plazo_largo_baja_cuota():
    r_36 = tool_calcular_financiamiento(precio=250_000, enganche=50_000, plazo_meses=36)
    r_60 = tool_calcular_financiamiento(precio=250_000, enganche=50_000, plazo_meses=60)
    assert r_60["mensualidad_estimada_baja_mxn"] < r_36["mensualidad_estimada_baja_mxn"]


def test_financiamiento_enganche_mayor_a_precio_es_error():
    r = tool_calcular_financiamiento(precio=100_000, enganche=150_000, plazo_meses=48)
    assert "error" in r


def test_financiamiento_precio_cero_es_error():
    r = tool_calcular_financiamiento(precio=0, enganche=0, plazo_meses=48)
    assert "error" in r


def test_financiamiento_tasa_cero_funciona():
    """Tasa 0% debe dividir lineal, sin explotar."""
    r = tool_calcular_financiamiento(precio=120_000, enganche=0, plazo_meses=12, tasa_anual=0)
    # sin intereses, cuota ~= 120000/12 = 10000 (con factor baja/alta)
    assert 8_000 <= r["mensualidad_estimada_baja_mxn"] <= 12_000


# ---------------- agendar_cita ----------------


def test_agendar_cita_ok(db, tenant_demo, sample_vehicles):
    fecha = (datetime.utcnow() + timedelta(days=1)).replace(microsecond=0).isoformat()
    r = tool_agendar_cita(
        db,
        tenant_demo.id,
        customer_phone="525511112222",
        customer_name="Marlon Test",
        vehicle_id=sample_vehicles[0].id,
        fecha_iso=fecha,
    )
    assert "error" not in r
    assert r["status"] == "scheduled"
    assert r["vehiculo"] == "Volkswagen Jetta 2019"
    # La sucursal se hereda del vehiculo
    assert r["sucursal"] == "Santa Monica"


def test_agendar_cita_persiste_en_db(db, tenant_demo, sample_vehicles):
    fecha = (datetime.utcnow() + timedelta(days=2)).replace(microsecond=0).isoformat()
    tool_agendar_cita(
        db,
        tenant_demo.id,
        customer_phone="525511112222",
        customer_name=None,
        vehicle_id=sample_vehicles[1].id,
        fecha_iso=fecha,
    )
    appointments = db.query(Appointment).all()
    assert len(appointments) == 1
    assert appointments[0].customer_phone == "525511112222"


def test_agendar_cita_fecha_invalida(db, tenant_demo):
    r = tool_agendar_cita(
        db,
        tenant_demo.id,
        customer_phone="525511112222",
        customer_name=None,
        vehicle_id=None,
        fecha_iso="no-es-fecha",
    )
    assert "error" in r


# ---------------- escalar_a_humano ----------------


def test_escalar_marca_conversacion_como_escalada(db, tenant_demo):
    conv = Conversation(tenant_id=tenant_demo.id, customer_phone="5555")
    db.add(conv)
    db.commit()
    db.refresh(conv)

    r = tool_escalar_a_humano(db, conv.id, motivo="cliente insiste")
    assert r.get("ok") is True
    db.refresh(conv)
    assert conv.status == "escalated"


def test_escalar_con_conv_id_invalido(db, tenant_demo):
    r = tool_escalar_a_humano(db, conversation_id=999_999, motivo="test")
    assert "error" in r


# ---------------- dispatcher ----------------


def test_dispatch_buscar(db, tenant_demo, sample_vehicles):
    r = dispatch_tool(
        "buscar_autos",
        {"marca": "Toyota"},
        db=db,
        tenant_id=tenant_demo.id,
        conversation_id=None,
        customer_phone="5555",
    )
    assert "resultados" in r
    assert len(r["resultados"]) == 1


def test_dispatch_calcular(db, tenant_demo):
    r = dispatch_tool(
        "calcular_financiamiento",
        {"precio": 200_000, "enganche": 40_000, "plazo_meses": 48},
        db=db,
        tenant_id=tenant_demo.id,
        conversation_id=None,
        customer_phone="5555",
    )
    assert "mensualidad_estimada_baja_mxn" in r


def test_dispatch_tool_desconocida(db, tenant_demo):
    r = dispatch_tool(
        "no_existe",
        {},
        db=db,
        tenant_id=tenant_demo.id,
        conversation_id=None,
        customer_phone="5555",
    )
    assert "error" in r
    assert "desconocida" in r["error"]
