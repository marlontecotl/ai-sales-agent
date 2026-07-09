"""Tests del API FastAPI (health + chat + webhook UltraMsg)."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from app.db.session import get_db


@pytest.fixture
def client(db):
    """TestClient con la DB session inyectada vía dependency override."""

    def _override():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = _override
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert "version" in data


def test_chat_endpoint(client, tenant_demo, sample_vehicles):
    with patch("app.api.main.run_turn", return_value="Hola, soy Ana.") as mock:
        r = client.post(
            "/api/v1/chat",
            json={
                "tenant": "demo",
                "phone": "525511112222",
                "message": "Hola",
                "name": "Test",
            },
        )
    assert r.status_code == 200
    assert r.json() == {"reply": "Hola, soy Ana."}
    mock.assert_called_once()


def test_chat_tenant_inexistente(client):
    def raise_value_error(*args, **kwargs):
        raise ValueError("tenant zzz no existe")

    with patch("app.api.main.run_turn", side_effect=raise_value_error):
        r = client.post(
            "/api/v1/chat",
            json={
                "tenant": "zzz",
                "phone": "5555",
                "message": "hola",
            },
        )
    assert r.status_code == 404


def test_webhook_ultramsg_mensaje_recibido(client, tenant_demo):
    with patch("app.api.main.run_turn", return_value="respuesta de prueba"):
        payload = {
            "event_type": "message_received",
            "data": {
                "from": "525511112222",
                "body": "Tienen un Sentra?",
                "pushname": "Carlos",
            },
        }
        r = client.post("/webhooks/ultramsg/demo", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert "respuesta" in data["reply_preview"]


def test_webhook_ignora_eventos_no_mensaje(client, tenant_demo):
    payload = {"event_type": "message_ack", "data": {}}
    r = client.post("/webhooks/ultramsg/demo", json=payload)
    assert r.status_code == 200
    assert r.json()["status"] == "ignored"


def test_webhook_ignora_body_vacio(client, tenant_demo):
    payload = {"event_type": "message_received", "data": {"from": "5555", "body": ""}}
    r = client.post("/webhooks/ultramsg/demo", json=payload)
    assert r.status_code == 200
    assert r.json()["status"] == "ignored"
