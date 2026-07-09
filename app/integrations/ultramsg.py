"""Cliente mínimo de UltraMsg para enviar mensajes WhatsApp.

UltraMsg usa WhatsApp NO oficial (conecta tu número vía QR como WhatsApp Web).
Ventaja: no requiere docs empresariales ni approval de Meta.
Desventaja: riesgo de ban del número (bajo si mantienes volumen razonable).

Docs oficiales: https://docs.ultramsg.com/
"""

from __future__ import annotations

import logging
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

log = logging.getLogger(__name__)


class UltraMsgClient:
    def __init__(self, api_url: str, instance_id: str, token: str) -> None:
        self.base = f"{api_url.rstrip('/')}/{instance_id}"
        self.token = token
        self.http = httpx.Client(timeout=15.0)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=6))
    def send_message(self, to: str, body: str) -> dict[str, Any]:
        """Envía texto. `to` en formato 5215512345678 (sin +, sin guiones)."""
        to_clean = _normalize_phone(to)
        url = f"{self.base}/messages/chat"
        data = {"token": self.token, "to": to_clean, "body": body}
        log.info("ultramsg send to=%s body=%s", to_clean, body[:60])
        r = self.http.post(url, data=data)
        r.raise_for_status()
        return r.json()

    def close(self) -> None:
        self.http.close()


def _normalize_phone(p: str) -> str:
    p = p.strip().replace("+", "").replace("-", "").replace(" ", "")
    # UltraMsg permite con o sin @c.us; aceptamos el más simple
    if p.endswith("@c.us"):
        p = p.replace("@c.us", "")
    return p
