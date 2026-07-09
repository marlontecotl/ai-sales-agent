"""Crea tablas y el tenant default de Acme Motors.

Usar en dev local:
    python scripts/init_db.py

En Railway corre automático vía startup hook (ver app/api/main.py si se agrega).
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

# permitir ejecutar como script sin instalar el paquete
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.models import Tenant
from app.db.session import Base, SessionLocal, engine

log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


DEMO_CONFIG = {
    "sucursales": {
        "Santa Monica": "C. Viveros de Atizapán 123, Tepetlacalco, 54080 Tlalnepantla",
        "Niños Héroes": "C. Agustín Melgar 23, Niños Héroes, 54017 Tlalnepantla",
        "Cuautitlán": "Gral. José Ma. Morelos, Edif E2-3 APT 604, 54740 Cuautitlán Izcalli",
    },
    "horario_humano": "L-D 10:00-17:00",
    "whatsapp_principal": "525534440897",
    "tasa_financiamiento_default_anual": 0.185,
    "enganche_minimo_pct": 0.20,
}


def main() -> None:
    log.info("creando tablas...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        existing = db.query(Tenant).filter(Tenant.slug == "demo").one_or_none()
        if existing is None:
            log.info("creando tenant 'demo'")
            t = Tenant(
                slug="demo",
                name="Acme Motors",
                whatsapp_number="525534440897",
                persona="Ana - cálida, directa, mexicana",
                config_json=DEMO_CONFIG,
            )
            db.add(t)
            db.commit()
        else:
            log.info("tenant 'demo' ya existe (id=%d)", existing.id)
    finally:
        db.close()

    log.info("init_db completado")


if __name__ == "__main__":
    main()
