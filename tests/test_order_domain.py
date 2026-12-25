from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from apps.backend.nexora.api import app
from apps.backend.nexora.domain.orders import Order, OrderLine, money


def test_order_totals_use_decimal_and_rounding() -> None:
    order = Order(
        tenant_id=uuid4(),
        lines=(
            OrderLine(uuid4(), "Café", 2, Decimal("10.005")),
            OrderLine(uuid4(), "Pão", 1, Decimal("4.50")),
        ),
        delivery_fee=Decimal("3.00"),
        discount=Decimal("2.00"),
    )
    assert order.subtotal == Decimal("24.52")
    assert order.total == Decimal("25.52")


def test_rejects_empty_order_and_non_positive_quantity() -> None:
    with pytest.raises(ValueError):
        Order(tenant_id=uuid4(), lines=())
    with pytest.raises(ValueError):
        OrderLine(uuid4(), "Café", 0, Decimal("2.00"))


def test_money_rejects_nan() -> None:
    with pytest.raises(ValueError):
        money(Decimal("NaN"))


def test_health_endpoint_reports_version() -> None:
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "0.1.0"}


def test_readiness_endpoint_checks_database() -> None:
    response = TestClient(app).get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "version": "0.1.0"}


def test_public_signup_is_disabled_by_default(monkeypatch) -> None:
    monkeypatch.delenv("NEXORA_ALLOW_SELF_SIGNUP", raising=False)
    response = TestClient(app).post(
        "/auth/register",
        json={
            "business_name": "Loja Teste",
            "slug": "loja-teste",
            "email": "shop@example.com",
            "password": "a-long-test-password-123",
        },
    )
    assert response.status_code == 403
