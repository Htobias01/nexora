from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from apps.backend.nexora.api import app
from apps.backend.nexora.infrastructure.database import get_session, make_engine, session_factory
from apps.backend.nexora.infrastructure.models import Base


@pytest.fixture
def client(tmp_path, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setenv("NEXORA_AUTH_SECRET", "test-secret-which-is-over-32-bytes-long")
    monkeypatch.setenv("NEXORA_ALLOW_SELF_SIGNUP", "true")
    engine = make_engine(f"sqlite:///{(tmp_path / 'api.sqlite3').as_posix()}")
    Base.metadata.create_all(engine)
    factory = session_factory(engine)

    def override_session() -> Iterator[Session]:
        with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()


def test_register_catalog_and_order_are_scoped_to_membership(client: TestClient) -> None:
    registration = client.post(
        "/auth/register",
        json={
            "business_name": "Café do Centro",
            "slug": "cafe-do-centro",
            "email": "owner@example.com",
            "password": "a-long-test-password-123",
        },
    )
    assert registration.status_code == 201
    tenant_id = registration.json()["tenant_id"]
    headers = {"Authorization": f"Bearer {registration.json()['access_token']}"}

    login = client.post(
        "/auth/login",
        json={"email": "OWNER@example.com", "password": "a-long-test-password-123"},
    )
    assert login.status_code == 200

    product_response = client.post(
        f"/tenants/{tenant_id}/products",
        headers=headers,
        json={"name": "Café", "price": "7.50", "available": True},
    )
    assert product_response.status_code == 201
    product = product_response.json()
    assert product["tenant_id"] == tenant_id

    order_response = client.post(
        f"/tenants/{tenant_id}/orders",
        headers={**headers, "Idempotency-Key": "message-1"},
        json={
            "lines": [{"product_id": product["id"], "quantity": 2}],
            "delivery_fee": "3.00",
        },
    )
    assert order_response.status_code == 201
    order = order_response.json()
    assert order["subtotal"] == "15.00"
    assert order["total"] == "18.00"
    order_list = client.get(f"/tenants/{tenant_id}/orders?limit=10", headers=headers)
    assert order_list.status_code == 200
    assert [item["id"] for item in order_list.json()] == [order["id"]]

    conversation_response = client.post(
        f"/tenants/{tenant_id}/conversations",
        headers=headers,
        json={"channel": "simulator", "consumer_ref": "sim-customer-1"},
    )
    assert conversation_response.status_code == 201
    conversation_id = conversation_response.json()["id"]
    conversations = client.get(f"/tenants/{tenant_id}/conversations", headers=headers)
    assert conversations.status_code == 200
    assert conversations.json()[0]["id"] == conversation_id
    message_response = client.post(
        f"/tenants/{tenant_id}/conversations/{conversation_id}/messages",
        headers=headers,
        json={"body": "Quero um café", "provider_message_id": "sim-event-1"},
    )
    assert message_response.status_code == 201
    cart_response = client.post(
        f"/tenants/{tenant_id}/conversations/{conversation_id}/cart",
        headers=headers,
        json={
            "operation_key": "sim-cart-1",
            "action": "add",
            "product_id": product["id"],
            "quantity": 1,
        },
    )
    assert cart_response.status_code == 200
    assert cart_response.json()["subtotal"] == "7.50"
    conversation_details = client.get(
        f"/tenants/{tenant_id}/conversations/{conversation_id}", headers=headers
    )
    assert conversation_details.status_code == 200
    assert conversation_details.json()["messages"][0]["body"] == "Quero um café"
    assert conversation_details.json()["cart"]["items"][0]["quantity"] == 1

    other_registration = client.post(
        "/auth/register",
        json={
            "business_name": "Outra Loja",
            "slug": "outra-loja",
            "email": "other@example.com",
            "password": "a-different-test-password-456",
        },
    )
    assert other_registration.status_code == 201
    other_tenant_id = other_registration.json()["tenant_id"]

    denied = client.get(f"/tenants/{other_tenant_id}/products", headers=headers)
    assert denied.status_code == 404
    missing_order = client.get(
        f"/tenants/{other_tenant_id}/orders/{order['id']}", headers=headers
    )
    assert missing_order.status_code == 404
    hidden_conversation = client.get(
        f"/tenants/{other_tenant_id}/conversations/{conversation_id}", headers=headers
    )
    assert hidden_conversation.status_code == 404


def test_commercial_routes_require_authentication(client: TestClient) -> None:
    response = client.get("/tenants/00000000-0000-0000-0000-000000000000/products")
    assert response.status_code == 401
