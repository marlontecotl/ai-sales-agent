"""Motor del agente: recibe mensaje del usuario, corre loop de tool calling con
OpenAI, persiste la conversación, y devuelve respuesta final.

Diseño intencional:
- Stateless respecto a la conversación dentro del turno: la historia se
  reconstruye desde la DB al inicio de cada turno.
- Tool calling con loop máximo de 5 iteraciones para evitar bucles infinitos.
- El system prompt se selecciona por tenant; default es Acme Motors.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from openai import OpenAI
from sqlalchemy.orm import Session

from app.agent.tools import TOOLS_SCHEMA, dispatch_tool
from app.config import get_settings
from app.db.models import Conversation, Message, Tenant
from app.prompts.acme_motors import SYSTEM_PROMPT

log = logging.getLogger(__name__)

MAX_TOOL_ITERATIONS = 5


def _get_system_prompt(tenant: Tenant) -> str:
    if tenant.system_prompt_override:
        return tenant.system_prompt_override
    # Default por slug; futuro: dict de prompts por slug
    if tenant.slug == "demo":
        return SYSTEM_PROMPT
    return SYSTEM_PROMPT  # fallback


def _load_history(db: Session, conversation_id: int, limit: int = 30) -> list[dict]:
    """Trae últimos N mensajes y los normaliza al formato de OpenAI."""
    msgs = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
        .all()
    )
    if len(msgs) > limit:
        msgs = msgs[-limit:]
    history: list[dict] = []
    for m in msgs:
        if m.role == "tool":
            # tool calls no se recargan; solo user/assistant para contexto
            continue
        history.append({"role": m.role, "content": m.content})
    return history


def _persist(
    db: Session, conversation_id: int, role: str, content: str, tool_call: dict | None = None
) -> None:
    db.add(Message(conversation_id=conversation_id, role=role, content=content, tool_call_json=tool_call))
    db.commit()


class AgentEngine:
    def __init__(self, db: Session) -> None:
        self.db = db
        settings = get_settings()
        self.client = OpenAI(api_key=settings.openai_api_key or "sk-local-placeholder")
        self.model = settings.openai_model

    def run_turn(self, *, tenant: Tenant, conversation: Conversation, user_message: str) -> str:
        """Procesa un turno del usuario y devuelve la respuesta textual del agente."""
        _persist(self.db, conversation.id, "user", user_message)

        system_prompt = _get_system_prompt(tenant)
        history = _load_history(self.db, conversation.id)

        messages: list[dict[str, Any]] = [
            {"role": "system", "content": system_prompt},
            *history,
        ]

        for iteration in range(MAX_TOOL_ITERATIONS):
            log.debug("agent iteration %d, %d messages", iteration, len(messages))
            try:
                completion = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    tools=TOOLS_SCHEMA,
                    tool_choice="auto",
                    temperature=0.4,
                )
            except Exception as e:
                log.exception("OpenAI error: %s", e)
                return (
                    "Disculpa, estoy teniendo un problemita técnico. Ahorita te responde un vendedor humano."
                )

            choice = completion.choices[0]
            msg = choice.message

            if msg.tool_calls:
                # Guardar el mensaje del assistant con tool_calls
                assistant_entry = {
                    "role": "assistant",
                    "content": msg.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in msg.tool_calls
                    ],
                }
                messages.append(assistant_entry)

                for tc in msg.tool_calls:
                    name = tc.function.name
                    try:
                        args = json.loads(tc.function.arguments or "{}")
                    except json.JSONDecodeError:
                        args = {}
                    log.info("tool_call name=%s args=%s", name, args)
                    result = dispatch_tool(
                        name,
                        args,
                        db=self.db,
                        tenant_id=tenant.id,
                        conversation_id=conversation.id,
                        customer_phone=conversation.customer_phone,
                    )
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "name": name,
                            "content": json.dumps(result, ensure_ascii=False, default=str),
                        }
                    )
                    _persist(
                        self.db,
                        conversation.id,
                        "tool",
                        json.dumps(result, default=str),
                        tool_call={"name": name, "args": args},
                    )
                continue  # próxima iteración con los tool results

            # Sin tool calls = respuesta final
            final_text = msg.content or ""
            _persist(self.db, conversation.id, "assistant", final_text)
            conversation.last_message_at = datetime.utcnow()
            self.db.commit()
            return final_text

        fallback = "Dame un momento, estoy consultando. Te respondo en breve con un vendedor."
        _persist(self.db, conversation.id, "assistant", fallback)
        return fallback


def run_turn(
    db: Session, tenant_slug: str, customer_phone: str, user_message: str, customer_name: str | None = None
) -> str:
    """Helper para un turno completo. Crea conversation on-the-fly si no existe."""
    tenant = db.query(Tenant).filter(Tenant.slug == tenant_slug).one_or_none()
    if tenant is None:
        raise ValueError(f"tenant {tenant_slug} no existe")

    conv = (
        db.query(Conversation)
        .filter(
            Conversation.tenant_id == tenant.id,
            Conversation.customer_phone == customer_phone,
            Conversation.status == "active",
        )
        .order_by(Conversation.created_at.desc())
        .first()
    )
    if conv is None:
        conv = Conversation(
            tenant_id=tenant.id,
            customer_phone=customer_phone,
            customer_name=customer_name,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

    engine = AgentEngine(db)
    return engine.run_turn(tenant=tenant, conversation=conv, user_message=user_message)
