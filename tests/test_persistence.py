from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from apps.backend.nexora.application.order_states import transition
from apps.backend.nexora.application.orders import (
    IdempotencyConflict,
    OrderInputError,
    RequestedLine,
    create_order,
)
from apps.backend.nexora.infrastructure.database import make_engine, session_factory
from apps.backend.nexora.infrastructure.models import (
    Base,
    OrderLineRecord,
    OrderRecord,
    OrderState,
    Product,
    Tenant,
)


@pytest.fixture
def session():
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = session_factory(engine)
    with factory() as db:
        yield db
    engine.dispose()


def test_order_and_catalog_persist_with_tenant_scope(session) -> None:
    tenant = Tenant(name="Loja Um", slug="loja-um")
    session.add(tenant)
    session.flush()
    product = Product(tenant_id=tenant.id, name="Café", price=Decimal("8.50"))
    session.add(product)
    session.flush()
    order = create_order(
        session,
        tenant_id=tenant.id,
        idempotency_key="msg-123",
        lines=(RequestedLine(product.id, 2),),
        delivery_fee=Decimal("3.00"),
        discount=Decimal("1.00"),
    )
    session.expire_all()
    saved = session.get(OrderRecord, order.id)
    assert saved is not None
    assert saved.lines[0].quantity == 2
    assert saved.lines[0].unit_price == Decimal("8.50")
    assert saved.subtotal == Decimal("17.00")
    assert saved.total == Decimal("19.00")


def test_composite_foreign_key_blocks_cross_tenant_product(session) -> None:
    first = Tenant(name="Primeira", slug="primeira")
    second = Tenant(name="Segunda", slug="segunda")
    session.add_all([first, second])
    session.flush()
    product = Product(tenant_id=first.id, name="Item privado", price=Decimal("3.00"))
    session.add(product)
    session.flush()
    order = OrderRecord(
        tenant_id=second.id,
        idempotency_key="order-x",
        request_hash="f" * 64,
        subtotal=Decimal("3.00"),
        total=Decimal("3.00"),
    )
    session.add(order)
    session.flush()
    session.add(
        OrderLineRecord(
            tenant_id=second.id,
            order_id=order.id,
            product_id=product.id,
            product_name=product.name,
            quantity=1,
            unit_price=product.price,
        )
    )
    with pytest.raises(IntegrityError):
        session.flush()


def test_idempotency_replays_same_request_and_rejects_different_request(session) -> None:
    tenant = Tenant(name="Loja", slug="loja")
    session.add(tenant)
    session.flush()
    product = Product(tenant_id=tenant.id, name="Água", price=Decimal("4.00"))
    session.add(product)
    session.flush()
    requested = (RequestedLine(product.id, 1),)
    first = create_order(
        session, tenant_id=tenant.id, idempotency_key="same", lines=requested
    )
    replay = create_order(
        session, tenant_id=tenant.id, idempotency_key="same", lines=requested
    )
    assert replay.id == first.id
    with pytest.raises(IdempotencyConflict):
        create_order(
            session,
            tenant_id=tenant.id,
            idempotency_key="same",
            lines=(RequestedLine(product.id, 2),),
        )


def test_order_creation_rejects_foreign_and_unavailable_products(session) -> None:
    first = Tenant(name="Uma", slug="uma")
    second = Tenant(name="Outra", slug="outra")
    session.add_all([first, second])
    session.flush()
    product = Product(
        tenant_id=first.id, name="Indisponível", price=Decimal("5.00"), available=False
    )
    session.add(product)
    session.flush()
    with pytest.raises(OrderInputError):
        create_order(
            session,
            tenant_id=second.id,
            idempotency_key="foreign",
            lines=(RequestedLine(product.id, 1),),
        )
    with pytest.raises(OrderInputError):
        create_order(
            session,
            tenant_id=first.id,
            idempotency_key="unavailable",
            lines=(RequestedLine(product.id, 1),),
        )


def test_order_state_transition_is_explicit() -> None:
    assert transition(OrderState.CONFIRMED, OrderState.PREPARING) == OrderState.PREPARING
    with pytest.raises(ValueError):
        transition(OrderState.COMPLETED, OrderState.PREPARING)
