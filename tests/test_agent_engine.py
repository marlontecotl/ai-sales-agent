"""Tests del motor del agente con OpenAI mockeado.

Objetivo: verificar el loop de tool calling sin llamadas reales a la API de OpenAI.
Usamos unittest.mock para reemplazar el cliente.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.agent.engine import AgentEngine, run_turn
from app.db.models import Conversation, Message


def _fake_completion(content: str | None = None, tool_calls: list[dict] | None = None):
    """Construye objeto tipo respuesta de OpenAI con atributos encadenados."""
    tc_objs = None
    if tool_calls:
        tc_objs = [
            SimpleNamespace(
                id=tc["id"],
                function=SimpleNamespace(name=tc["name"], arguments=json.dumps(tc["args"])),
            )
            for tc in tool_calls
        ]
    msg = SimpleNamespace(content=content, tool_calls=tc_objs)
    choice = SimpleNamespace(message=msg)
    return SimpleNamespace(choices=[choice])


def test_agent_respuesta_simple_sin_tool(db, tenant_demo):
    """El agente responde sin llamar herramientas — caso saludo."""
    conv = Conversation(tenant_id=tenant_demo.id, customer_phone="5555")
    db.add(conv)
    db.commit()
    db.refresh(conv)

    engine = AgentEngine(db)
    fake_reply = "¡Hola! Soy Ana de Acme Motors. ¿En qué te ayudo?"

    with patch.object(engine.client.chat.completions, "create") as mock_create:
        mock_create.return_value = _fake_completion(content=fake_reply)
        reply = engine.run_turn(tenant=tenant_demo, conversation=conv, user_message="Hola")

    assert reply == fake_reply
    # debería haber 2 mensajes persistidos: user y assistant
    msgs = db.query(Message).filter(Message.conversation_id == conv.id).all()
    roles = [m.role for m in msgs]
    assert "user" in roles
    assert "assistant" in roles


def test_agent_ejecuta_tool_y_vuelve_a_llamar_llm(db, tenant_demo, sample_vehicles):
    """El agente: recibe pregunta → pide tool buscar_autos → con resultado contesta."""
    conv = Conversation(tenant_id=tenant_demo.id, customer_phone="5555")
    db.add(conv)
    db.commit()
    db.refresh(conv)

    engine = AgentEngine(db)

    # Side_effect: primera llamada devuelve tool_call, segunda devuelve texto final
    responses = [
        _fake_completion(
            tool_calls=[
                {
                    "id": "call_001",
                    "name": "buscar_autos",
                    "args": {"marca": "Volkswagen"},
                }
            ]
        ),
        _fake_completion(
            content="Encontré un Jetta 2019 blanco en $245,000 en Santa Monica. ¿Te late verlo?"
        ),
    ]

    with patch.object(engine.client.chat.completions, "create", side_effect=responses) as mock:
        reply = engine.run_turn(
            tenant=tenant_demo,
            conversation=conv,
            user_message="Buscan un VW Jetta",
        )

    assert "Jetta" in reply
    assert mock.call_count == 2  # una para el tool, una para la respuesta final

    # Debe haberse persistido un message tipo 'tool' con el resultado
    tool_msgs = db.query(Message).filter(Message.conversation_id == conv.id, Message.role == "tool").all()
    assert len(tool_msgs) == 1


def test_agent_fallback_si_openai_explota(db, tenant_demo):
    conv = Conversation(tenant_id=tenant_demo.id, customer_phone="5555")
    db.add(conv)
    db.commit()
    db.refresh(conv)

    engine = AgentEngine(db)
    with patch.object(engine.client.chat.completions, "create", side_effect=RuntimeError("api down")):
        reply = engine.run_turn(tenant=tenant_demo, conversation=conv, user_message="¿Tienen Sentra?")

    assert "técnico" in reply.lower() or "vendedor" in reply.lower()


def test_agent_limite_iteraciones_toolcalls(db, tenant_demo, sample_vehicles):
    """Si el LLM sigue pidiendo tools infinitamente, cortar con fallback."""
    conv = Conversation(tenant_id=tenant_demo.id, customer_phone="5555")
    db.add(conv)
    db.commit()
    db.refresh(conv)

    # Siempre devuelve tool_call (loop infinito simulado)
    infinite_tool = _fake_completion(tool_calls=[{"id": "loop", "name": "buscar_autos", "args": {}}])

    engine = AgentEngine(db)
    with patch.object(engine.client.chat.completions, "create", return_value=infinite_tool):
        reply = engine.run_turn(tenant=tenant_demo, conversation=conv, user_message="Hola")

    # fallback
    assert "momento" in reply.lower() or "vendedor" in reply.lower()


def test_run_turn_crea_conversacion_si_no_existe(db, tenant_demo):
    """Helper run_turn sin conversación previa debe crearla."""
    engine_module = "app.agent.engine.AgentEngine.run_turn"
    with patch(engine_module, return_value="mock reply"):
        reply = run_turn(db, "demo", "525512345678", "Hola", customer_name="Carlos")
    assert reply == "mock reply"
    convs = db.query(Conversation).filter(Conversation.customer_phone == "525512345678").all()
    assert len(convs) == 1
    assert convs[0].customer_name == "Carlos"


def test_run_turn_tenant_inexistente_error(db):
    with pytest.raises(ValueError, match="no existe"):
        run_turn(db, "tenant-inexistente", "5555", "hola")
