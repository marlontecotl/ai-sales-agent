"""Fixtures compartidos para la suite de tests.

Diseño:
- DB en SQLite en memoria por test (rápido, aislado, determinista).
- Monkeypatch de engine global para que el código de prod use nuestra DB test.
- Tenant "demo" y algunos Vehicle pre-insertados para tests que los necesiten.
"""

from __future__ import annotations

import os
from collections.abc import Generator

import pytest

# Setear env ANTES de importar cualquier cosa de app (config lee .env al init)
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("OPENAI_API_KEY", "sk-test-not-real")
os.environ.setdefault("OPENAI_MODEL", "gpt-4o-mini")
os.environ.setdefault("ENVIRONMENT", "test")

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db import session as db_session_module
from app.db.models import Tenant, Vehicle
from app.db.session import Base


@pytest.fixture
def engine():
    """Engine nuevo por test (SQLite memoria, aislado)."""
    eng = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    yield eng
    Base.metadata.drop_all(bind=eng)


@pytest.fixture
def db(engine) -> Generator[Session, None, None]:
    """Session sobre el engine de test, con patch al SessionLocal global.

    Esto permite que el código de la app (que hace `from app.db.session import SessionLocal`)
    use nuestra DB in-memory durante el test.
    """
    TestSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    # Patch del SessionLocal y engine globales
    original_session = db_session_module.SessionLocal
    original_engine = db_session_module.engine
    db_session_module.SessionLocal = TestSessionLocal
    db_session_module.engine = engine

    session = TestSessionLocal()
    try:
        yield session
    finally:
        session.close()
        db_session_module.SessionLocal = original_session
        db_session_module.engine = original_engine


@pytest.fixture
def tenant_demo(db) -> Tenant:
    """Tenant Acme Motors de prueba."""
    t = Tenant(
        slug="demo",
        name="Acme Motors Test",
        whatsapp_number="525534440897",
        persona="Ana",
        config_json={"sucursales": ["Santa Monica", "Niños Héroes", "Cuautitlán"]},
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


@pytest.fixture
def sample_vehicles(db, tenant_demo) -> list[Vehicle]:
    """5 vehículos de prueba cubriendo marcas, precios y sucursales variados."""
    vehicles_data = [
        {
            "external_id": "T-001",
            "title": "Volkswagen Jetta 2019",
            "brand": "Volkswagen",
            "model": "Jetta",
            "year": 2019,
            "price": 245_000.0,
            "mileage_km": 68_000,
            "transmission": "automatica",
            "color": "blanco",
            "branch": "Santa Monica",
            "lowest_monthly": 5_500.0,
        },
        {
            "external_id": "T-002",
            "title": "Nissan Sentra 2020",
            "brand": "Nissan",
            "model": "Sentra",
            "year": 2020,
            "price": 215_000.0,
            "mileage_km": 54_000,
            "transmission": "automatica",
            "color": "gris",
            "branch": "Niños Héroes",
            "lowest_monthly": 4_900.0,
        },
        {
            "external_id": "T-003",
            "title": "Toyota Corolla 2022",
            "brand": "Toyota",
            "model": "Corolla",
            "year": 2022,
            "price": 305_000.0,
            "mileage_km": 28_000,
            "transmission": "automatica",
            "color": "negro",
            "branch": "Cuautitlán",
            "lowest_monthly": 7_000.0,
        },
        {
            "external_id": "T-004",
            "title": "Chevrolet Aveo 2018",
            "brand": "Chevrolet",
            "model": "Aveo",
            "year": 2018,
            "price": 155_000.0,
            "mileage_km": 82_000,
            "transmission": "manual",
            "color": "rojo",
            "branch": "Santa Monica",
            "lowest_monthly": 3_500.0,
        },
        {
            "external_id": "T-005",
            "title": "Nissan Kicks 2021",
            "brand": "Nissan",
            "model": "Kicks",
            "year": 2021,
            "price": 295_000.0,
            "mileage_km": 38_000,
            "transmission": "automatica",
            "color": "azul",
            "branch": "Santa Monica",
            "lowest_monthly": 6_700.0,
        },
    ]
    objs = [Vehicle(tenant_id=tenant_demo.id, available=True, **d) for d in vehicles_data]
    db.add_all(objs)
    db.commit()
    for o in objs:
        db.refresh(o)
    return objs
