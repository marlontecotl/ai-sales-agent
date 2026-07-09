"""Observabilidad: logging estructurado JSON + Sentry opcional.

- En development: logging humano legible (default de logging).
- En production: logs en formato JSON single-line para que Railway los indexe bien.
- Sentry se activa solo si SENTRY_DSN está definido (totalmente opcional).
"""

from __future__ import annotations

import json
import logging
import os
import sys
from datetime import UTC, datetime


class JsonFormatter(logging.Formatter):
    """Formatter que emite cada log line como JSON (para agregadores / Railway)."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict = {
            "ts": datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        # Añadir atributos custom que se metieron vía extra={}
        for key, val in record.__dict__.items():
            if key in {
                "args",
                "asctime",
                "created",
                "exc_info",
                "exc_text",
                "filename",
                "funcName",
                "levelname",
                "levelno",
                "lineno",
                "module",
                "msecs",
                "message",
                "msg",
                "name",
                "pathname",
                "process",
                "processName",
                "relativeCreated",
                "stack_info",
                "thread",
                "threadName",
                "taskName",
            }:
                continue
            try:
                json.dumps(val)
                payload[key] = val
            except (TypeError, ValueError):
                payload[key] = repr(val)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str = "INFO", fmt: str | None = None) -> None:
    """Configura el root logger. Llamar una sola vez al arranque.

    fmt:
      - "json": JSON single-line (producción, Railway).
      - "human": legible, colores opcionales si hay tty (development).
      - None: detección automática (json si env production, human en otro caso).
    """
    env = os.getenv("ENVIRONMENT", "development")
    if fmt is None:
        fmt = "json" if env == "production" else "human"

    root = logging.getLogger()
    # Limpiar handlers previos (evitar doble log en reloader de uvicorn)
    for h in list(root.handlers):
        root.removeHandler(h)

    handler = logging.StreamHandler(sys.stdout)
    if fmt == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)-5s %(name)s %(message)s", "%H:%M:%S")
        )
    root.addHandler(handler)
    root.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Reducir ruido de librerías HTTP
    for noisy in ("httpx", "httpcore", "urllib3", "openai._base_client"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def init_sentry() -> bool:
    """Inicializa Sentry si SENTRY_DSN está en env. Devuelve True si quedó activo.

    No es requirement duro (no está en requirements.txt); si `sentry_sdk` no
    está instalado, loggeamos y seguimos sin romper.
    """
    dsn = os.getenv("SENTRY_DSN", "").strip()
    if not dsn:
        return False
    try:
        import sentry_sdk  # type: ignore[import-not-found]
        from sentry_sdk.integrations.fastapi import FastApiIntegration  # type: ignore[import-not-found]
        from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration  # type: ignore[import-not-found]
    except ImportError:
        logging.getLogger(__name__).warning("SENTRY_DSN configurado pero sentry-sdk no instalado; skip")
        return False

    sentry_sdk.init(
        dsn=dsn,
        environment=os.getenv("ENVIRONMENT", "development"),
        release=os.getenv("GIT_SHA") or "dev",
        traces_sample_rate=float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.1")),
        send_default_pii=False,  # nunca mandar datos del cliente por accidente
        integrations=[FastApiIntegration(), SqlalchemyIntegration()],
    )
    logging.getLogger(__name__).info("Sentry activo (env=%s)", os.getenv("ENVIRONMENT"))
    return True
