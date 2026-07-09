"""Genera inventario ficticio pero realista para la demo de Acme Motors.

Por qué este script existe:
    La revisión de TOS de acme-motors.example (16 abril 2026) encontró que el sitio
    prohíbe scraping masivo para uso comercial. El scraper real
    (seed data / client-provided CSV) existe para cuando se obtenga permiso escrito
    del cliente o entregue feed directo.

    Mientras tanto, la demo inicial corre con datos ficticios pero realistas:
    marcas/modelos populares en el sector de seminuevos mexicanos, rangos de
    precio y kilometraje observados en MercadoLibre Motors y Seminuevos.com
    para ejemplares de 2017-2023.

Uso:
    python scripts/seed_demo_data.py --tenant demo --n 30
"""

from __future__ import annotations

import argparse
import hashlib
import logging
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.models import Tenant, Vehicle
from app.db.session import SessionLocal

log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


# Modelos típicos del mercado mexicano de seminuevos 2017-2023.
# Precios base en MXN observados en fuentes públicas; el script aplica variación
# por año, km y configuración para que ningún valor sea idéntico al de un auto
# real específico.
CATALOG_BASE = [
    ("Nissan", "Sentra", "sedan", 195_000, 230_000),
    ("Nissan", "Versa", "sedan", 170_000, 210_000),
    ("Nissan", "March", "hatchback", 135_000, 175_000),
    ("Nissan", "Kicks", "suv", 260_000, 340_000),
    ("Volkswagen", "Jetta", "sedan", 220_000, 285_000),
    ("Volkswagen", "Vento", "sedan", 180_000, 225_000),
    ("Volkswagen", "Polo", "hatchback", 155_000, 195_000),
    ("Volkswagen", "Tiguan", "suv", 340_000, 430_000),
    ("Chevrolet", "Aveo", "sedan", 145_000, 185_000),
    ("Chevrolet", "Onix", "sedan", 175_000, 215_000),
    ("Chevrolet", "Cavalier", "sedan", 200_000, 255_000),
    ("Chevrolet", "Tracker", "suv", 260_000, 335_000),
    ("Toyota", "Corolla", "sedan", 245_000, 320_000),
    ("Toyota", "Yaris", "sedan", 200_000, 245_000),
    ("Toyota", "Hilux", "pickup", 380_000, 475_000),
    ("KIA", "Rio", "sedan", 165_000, 210_000),
    ("KIA", "Forte", "sedan", 230_000, 290_000),
    ("Hyundai", "Grand i10", "hatchback", 155_000, 195_000),
    ("Hyundai", "Accent", "sedan", 180_000, 235_000),
    ("Mazda", "3", "sedan", 235_000, 310_000),
    ("Mazda", "CX-3", "suv", 275_000, 345_000),
    ("Honda", "City", "sedan", 230_000, 295_000),
    ("Honda", "HR-V", "suv", 320_000, 410_000),
    ("Ford", "Figo", "hatchback", 150_000, 195_000),
    ("Ford", "Ranger", "pickup", 395_000, 495_000),
    ("Renault", "Kwid", "hatchback", 140_000, 175_000),
    ("Renault", "Logan", "sedan", 160_000, 200_000),
    ("Seat", "Ibiza", "hatchback", 175_000, 220_000),
]

COLORES = ["blanco", "gris", "negro", "plata", "azul", "rojo", "beige"]
SUCURSALES = ["Santa Monica", "Niños Héroes", "Cuautitlán"]
TRANSMISIONES = ["automatica", "manual"]


def _deterministic_id(marca: str, modelo: str, anio: int, color: str, km: int) -> str:
    """id sintético reproducible por combinación. No colisiona con ids reales
    del API de Acme porque esos son numéricos; este prefijo es DEMO-<hash>."""
    h = hashlib.sha1(f"{marca}{modelo}{anio}{color}{km}".encode()).hexdigest()[:10]
    return f"DEMO-{h}"


def build_vehicle(base: tuple) -> dict:
    marca, modelo, body, precio_min, precio_max = base
    anio = random.choice([2017, 2018, 2019, 2019, 2020, 2020, 2021, 2021, 2022, 2023])
    # Depreciación: más viejo = menos precio
    precio_base = random.randint(precio_min, precio_max)
    depr_factor = 1.0 - (2023 - anio) * 0.06
    precio = int(precio_base * depr_factor)
    precio = round(precio / 100) * 100  # redondeo bonito

    km_base = (2024 - anio) * 14_000
    km = km_base + random.randint(-6_000, 12_000)
    km = max(5_000, km)

    color = random.choice(COLORES)
    transmision = "manual" if random.random() < 0.15 else "automatica"
    sucursal = random.choice(SUCURSALES)

    # mensualidad referencial: precio/60 aprox con factor de tasa
    mensualidad = int(precio / 60 * 1.35)

    return {
        "external_id": _deterministic_id(marca, modelo, anio, color, km),
        "title": f"{marca} {modelo} {anio}",
        "brand": marca,
        "model": modelo,
        "year": anio,
        "price": float(precio),
        "currency": "MXN",
        "mileage_km": km,
        "transmission": transmision,
        "body_type": body,
        "color": color,
        "branch": sucursal,
        "state": "Estado de México",
        "description": f"{marca} {modelo} {anio} en excelente estado, {km:,} km, transmisión {transmision}, color {color}. Inventario de ejemplo para demo.",
        "image_url": None,
        "lowest_monthly": float(mensualidad),
        "financed_price": None,
        "contact_phone": None,
        "contact_name": None,
    }


def seed(tenant_slug: str, n: int, seed_value: int | None = None) -> None:
    if seed_value is not None:
        random.seed(seed_value)

    db = SessionLocal()
    try:
        tenant = db.query(Tenant).filter(Tenant.slug == tenant_slug).one_or_none()
        if tenant is None:
            raise SystemExit(f"tenant '{tenant_slug}' no existe. Corre init_db primero.")

        # purga autos demo previos del mismo tenant (los que empiezan con DEMO-)
        removed = (
            db.query(Vehicle)
            .filter(Vehicle.tenant_id == tenant.id, Vehicle.external_id.like("DEMO-%"))
            .delete(synchronize_session=False)
        )
        log.info("removed %d existing demo vehicles", removed)

        generated: set[str] = set()
        inserted = 0
        while inserted < n:
            base = random.choice(CATALOG_BASE)
            v_dict = build_vehicle(base)
            if v_dict["external_id"] in generated:
                continue
            generated.add(v_dict["external_id"])
            db.add(Vehicle(tenant_id=tenant.id, available=True, **v_dict))
            inserted += 1

        db.commit()
        log.info("seeded %d demo vehicles for tenant %s", inserted, tenant_slug)
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tenant", default="demo")
    parser.add_argument("--n", type=int, default=25, help="Número de autos a generar.")
    parser.add_argument("--seed", type=int, default=None, help="Seed para reproducibilidad.")
    args = parser.parse_args()

    seed(args.tenant, args.n, args.seed)


if __name__ == "__main__":
    main()
