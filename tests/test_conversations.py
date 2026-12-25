from decimal import Decimal

import pytest

from apps.backend.nexora.application.conversations import (
    CartIdempotencyConflict,
    CartInputError,
    ConcurrentCartUpdate,
    ConversationInputError,
    change_cart,
    record_message,
    set_session_state,
    start_or_resume_session,
)
from apps.backend.nexora.infrastructure.database import make_engine, session_factory
from apps.backend.nexora.infrastructure.models import (
    Base,
    Cart,
    Product,
    Tenant,
)


@pytest.fixture
def database(tmp_path):
    engine = make_engine(f"sqlite:///{(tmp_path / 'conversations.sqlite3').as_posix()}")
    Base.metadata.create_all(engine)
    factory = session_factory(engine)
    with factory() as session:
        tenant = Tenant(name="Loja Conversas", slug="loja-conversas")
        session.add(tenant)
        session.flush()
        product = Product(tenant_id=tenant.id, name="Suco", price=Decimal("6.50"))
        session.add(product)
        session.commit()
        tenant_id, product_id = tenant.id, product.id
    yield factory, tenant_id, product_id
    engine.dispose()


def test_sessions_resume_and_messages_deduplicate(database) -> None:
    factory, tenant_id, _ = database
    with factory() as session:
        first = start_or_resume_session(
            session, tenant_id=tenant_id, channel="simulator", consumer_ref="visitor-1"
        )
        first_id = first.id
        message, created = record_message(
            session,
            tenant_id=tenant_id,
            session_id=first_id,
            direction="inbound",
            body="Oi",
            provider_message_id="provider-001",
        )
        assert created
        message_id = message.id

    with factory() as session:
        resumed = start_or_resume_session(
            session,
            tenant_id=tenant_id,
            channel=" SIMULATOR ",
            consumer_ref="visitor-1",
        )
        replay, created = record_message(
            session,
            tenant_id=tenant_id,
            session_id=first_id,
            direction="inbound",
            body="Oi",
            provider_message_id="provider-001",
        )
        assert resumed.id == first_id
        assert replay.id == message_id
        assert not created
        with pytest.raises(ConversationInputError):
            record_message(
                session,
                tenant_id=tenant_id,
                session_id=first_id,
                direction="inbound",
                body="Mensagem adulterada",
                provider_message_id="provider-001",
            )


def test_cart_mutations_are_persistent_and_idempotent(database) -> None:
    factory, tenant_id, product_id = database
    with factory() as session:
        conversation = start_or_resume_session(
            session, tenant_id=tenant_id, channel="simulator", consumer_ref="visitor-2"
        )
        session_id = conversation.id
        cart = change_cart(
            session,
            tenant_id=tenant_id,
            session_id=session_id,
            operation_key="evt-add-1",
            action="add",
            product_id=product_id,
            quantity=2,
            customizations={"sem_açúcar": True},
        )
        assert cart.subtotal == Decimal("13.00")
        assert cart.items[0].quantity == 2
        first_cart_id = cart.id

    with factory() as session:
        replay = change_cart(
            session,
            tenant_id=tenant_id,
            session_id=session_id,
            operation_key="evt-add-1",
            action="add",
            product_id=product_id,
            quantity=2,
            customizations={"sem_açúcar": True},
        )
        assert replay.id == first_cart_id
        assert replay.items[0].quantity == 2
        with pytest.raises(CartIdempotencyConflict):
            change_cart(
                session,
                tenant_id=tenant_id,
                session_id=session_id,
                operation_key="evt-add-1",
                action="add",
                product_id=product_id,
                quantity=1,
                customizations={"sem_açúcar": True},
            )

        updated = change_cart(
            session,
            tenant_id=tenant_id,
            session_id=session_id,
            operation_key="evt-set-1",
            action="set",
            product_id=product_id,
            quantity=1,
            customizations={"sem_açúcar": True},
        )
        assert updated.subtotal == Decimal("6.50")
        removed = change_cart(
            session,
            tenant_id=tenant_id,
            session_id=session_id,
            operation_key="evt-remove-1",
            action="remove",
            product_id=product_id,
            customizations={"sem_açúcar": True},
        )
        assert removed.items == ()
        assert removed.subtotal == Decimal("0.00")


def test_cart_rejects_cross_tenant_and_invalid_product(database) -> None:
    factory, tenant_id, product_id = database
    with factory() as session:
        other_tenant = Tenant(name="Outra Loja", slug="outra-conversa")
        session.add(other_tenant)
        session.flush()
        conversation = start_or_resume_session(
            session, tenant_id=other_tenant.id, channel="simulator", consumer_ref="visitor-3"
        )
        with pytest.raises(CartInputError):
            change_cart(
                session,
                tenant_id=other_tenant.id,
                session_id=conversation.id,
                operation_key="evt-cross-1",
                action="add",
                product_id=product_id,
                quantity=1,
            )
        with pytest.raises(ConversationInputError):
            start_or_resume_session(
                session, tenant_id=tenant_id, channel="unknown", consumer_ref="visitor-4"
            )


def test_session_state_uses_optimistic_version(database) -> None:
    factory, tenant_id, _ = database
    with factory() as session:
        conversation = start_or_resume_session(
            session, tenant_id=tenant_id, channel="simulator", consumer_ref="visitor-5"
        )
        session_id = conversation.id
        version = conversation.version
        updated = set_session_state(
            session,
            tenant_id=tenant_id,
            session_id=session_id,
            state="collecting_order",
            human_mode=True,
            expected_version=version,
        )
        assert updated.state == "collecting_order"
        assert updated.human_mode
        assert updated.version == version + 1
        with pytest.raises(ConcurrentCartUpdate):
            set_session_state(
                session,
                tenant_id=tenant_id,
                session_id=session_id,
                state="old_write",
                human_mode=False,
                expected_version=version,
            )


def test_cart_concurrent_write_is_rejected(database) -> None:
    factory, tenant_id, product_id = database
    with factory() as session:
        conversation = start_or_resume_session(
            session, tenant_id=tenant_id, channel="simulator", consumer_ref="visitor-6"
        )
        session_id = conversation.id
        change_cart(
            session,
            tenant_id=tenant_id,
            session_id=session_id,
            operation_key="seed-cart",
            action="add",
            product_id=product_id,
            quantity=1,
        )

    first = factory()
    second = factory()
    first_cart = first.query(Cart).filter_by(session_id=session_id).one()
    second_cart = second.query(Cart).filter_by(session_id=session_id).one()
    assert first_cart.version == second_cart.version

    change_cart(
        first,
        tenant_id=tenant_id,
        session_id=session_id,
        operation_key="first-update",
        action="add",
        product_id=product_id,
        quantity=1,
    )
    with pytest.raises(ConcurrentCartUpdate):
        change_cart(
            second,
            tenant_id=tenant_id,
            session_id=session_id,
            operation_key="second-update",
            action="add",
            product_id=product_id,
            quantity=1,
        )
    first.close()
    second.close()
