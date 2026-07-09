"""Tests del generador de datos ficticios (asegura que nunca meta datos de un cliente real)."""

from __future__ import annotations

import random

from scripts.seed_demo_data import CATALOG_BASE, build_vehicle


def test_build_vehicle_estructura_valida():
    random.seed(0)
    v = build_vehicle(CATALOG_BASE[0])
    assert v["title"].startswith(CATALOG_BASE[0][0])  # marca
    assert v["external_id"].startswith("DEMO-")  # nunca colisiona con ids reales numéricos
    assert 2017 <= v["year"] <= 2023
    assert v["price"] > 0
    assert v["mileage_km"] >= 5_000
    assert v["transmission"] in ("manual", "automatica")
    assert v["branch"] in ("Santa Monica", "Niños Héroes", "Cuautitlán")


def test_external_id_siempre_demo_prefix():
    """Garantía fuerte: nunca generamos IDs que puedan confundirse con datos reales."""
    random.seed(1)
    for base in CATALOG_BASE:
        v = build_vehicle(base)
        assert v["external_id"].startswith("DEMO-"), f"ID sin prefijo DEMO: {v['external_id']}"


def test_precio_disminuye_con_edad():
    """Sanidad: autos más viejos tienden a precios más bajos en promedio."""
    random.seed(42)
    precios_por_año = {}
    for _ in range(200):
        base = random.choice(CATALOG_BASE)
        v = build_vehicle(base)
        precios_por_año.setdefault(v["year"], []).append(v["price"])

    promedios = {año: sum(ps) / len(ps) for año, ps in precios_por_año.items() if len(ps) >= 5}

    if 2023 in promedios and 2017 in promedios:
        assert (
            promedios[2023] > promedios[2017]
        ), f"2023 avg={promedios[2023]:.0f} debería > 2017 avg={promedios[2017]:.0f}"


def test_mensualidad_razonable():
    """Mensualidad debe ser ~precio/36-60, rango sano."""
    random.seed(7)
    v = build_vehicle(CATALOG_BASE[0])
    ratio = v["price"] / v["lowest_monthly"]
    # mensualidad / precio debe estar aproximadamente en rango 40-60 meses equivalente
    assert 30 <= ratio <= 90
