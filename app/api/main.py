"""FastAPI app — webhook UltraMsg + health + endpoint de prueba."""

from __future__ import annotations

import logging

from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agent.engine import run_turn
from app.config import get_settings
from app.db.session import get_db
from app.integrations.ultramsg import UltraMsgClient
from app.observability import configure_logging, init_sentry

settings = get_settings()

configure_logging(level=settings.log_level)
init_sentry()  # no-op si SENTRY_DSN vacío
log = logging.getLogger(__name__)

app = FastAPI(
    title="autoventas-ia",
    version="0.1.0",
    description="Agente de WhatsApp para agencias de autos seminuevos.",
)


# ----------------- schemas -----------------


class ChatRequest(BaseModel):
    tenant: str
    phone: str
    message: str
    name: str | None = None


class ChatResponse(BaseModel):
    reply: str


# ----------------- endpoints -----------------


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": app.version, "env": settings.environment}


@app.post("/api/v1/chat", response_model=ChatResponse)
def chat(req: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    """Endpoint manual para probar el bot sin WhatsApp. Útil para el CLI de demo."""
    try:
        reply = run_turn(db, req.tenant, req.phone, req.message, customer_name=req.name)
        return ChatResponse(reply=reply)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except Exception as e:
        log.exception("chat error")
        raise HTTPException(status_code=500, detail="internal error") from e


@app.post("/webhooks/ultramsg/{tenant_slug}")
async def ultramsg_webhook(tenant_slug: str, request: Request, db: Session = Depends(get_db)) -> dict:
    """Recibe mensajes de WhatsApp vía UltraMsg, los pasa al agente, responde al cliente."""
    payload = await request.json()
    log.info("ultramsg webhook payload: %s", payload)

    # UltraMsg envía la estructura: {"event_type":"message_received","data":{"from":"...","body":"...", ...}}
    data = payload.get("data") or payload
    event_type = payload.get("event_type") or data.get("event_type")

    if event_type and event_type != "message_received":
        return {"status": "ignored", "event_type": event_type}

    from_phone = data.get("from") or data.get("phone")
    body = data.get("body") or ""
    sender_name = data.get("pushname") or data.get("senderName")

    if not from_phone or not body:
        log.warning("missing from/body: %s", data)
        return {"status": "ignored", "reason": "missing fields"}

    reply = run_turn(db, tenant_slug, from_phone, body, customer_name=sender_name)

    if settings.ultramsg_token and settings.ultramsg_instance_id:
        try:
            client = UltraMsgClient(
                settings.ultramsg_api_url, settings.ultramsg_instance_id, settings.ultramsg_token
            )
            client.send_message(from_phone, reply)
        except Exception as e:
            log.exception("ultramsg send failed: %s", e)
    else:
        log.info("ultramsg not configured — would send to %s: %s", from_phone, reply[:120])

    return {"status": "ok", "reply_preview": reply[:200]}
