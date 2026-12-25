"""Sessões, histórico de mensagens e carrinho persistente."""

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.orm.exc import StaleDataError

from apps.backend.nexora.domain.orders import money
from apps.backend.nexora.infrastructure.models import (
    Cart,
    CartItem,
    CartMutation,
    ConversationMessage,
    ConversationSession,
    Product,
)


class ConversationInputError(ValueError):
    """Mensagem ou sessão inválida."""


class CartInputError(ValueError):
    """Mutação do carrinho inválida."""


class CartIdempotencyConflict(ValueError):
    """Chave do carrinho reutilizada com outra operação."""


class ConcurrentCartUpdate(RuntimeError):
    """Outra operação atualizou o carrinho simultaneamente."""


@dataclass(frozen=True, slots=True)
class CartSnapshot:
    id: UUID
    tenant_id: UUID
    session_id: UUID
    version: int
    items: tuple[CartItem, ...]
    subtotal: Decimal


def start_or_resume_session(
    session: Session,
    *,
    tenant_id: UUID,
    channel: str,
    consumer_ref: str,
) -> ConversationSession:
    normalized_channel = channel.strip().lower()
    normalized_consumer = consumer_ref.strip()
    if normalized_channel not in {"simulator", "whatsapp", "web"}:
        raise ConversationInputError("Canal não suportado")
    if not normalized_consumer or len(normalized_consumer) > 160:
        raise ConversationInputError("Identificador do consumidor inválido")

    existing = session.scalar(
        select(ConversationSession).where(
            ConversationSession.tenant_id == tenant_id,
            ConversationSession.channel == normalized_channel,
            ConversationSession.consumer_ref == normalized_consumer,
        )
    )
    if existing is not None:
        if existing.status == "closed":
            existing.status = "active"
            existing.state = "greeting"
            existing.last_activity_at = datetime.now(UTC)
            session.commit()
            session.refresh(existing)
        return existing

    conversation = ConversationSession(
        tenant_id=tenant_id,
        channel=normalized_channel,
        consumer_ref=normalized_consumer,
    )
    session.add(conversation)
    try:
        session.commit()
        session.refresh(conversation)
        return conversation
    except IntegrityError:
        session.rollback()
        existing = session.scalar(
            select(ConversationSession).where(
                ConversationSession.tenant_id == tenant_id,
                ConversationSession.channel == normalized_channel,
                ConversationSession.consumer_ref == normalized_consumer,
            )
        )
        if existing is None:
            raise
        return existing


def record_message(
    session: Session,
    *,
    tenant_id: UUID,
    session_id: UUID,
    direction: str,
    body: str,
    provider_message_id: str | None = None,
) -> tuple[ConversationMessage, bool]:
    if direction not in {"inbound", "outbound", "system"}:
        raise ConversationInputError("Direção de mensagem inválida")
    if not body.strip() or len(body) > 4096:
        raise ConversationInputError("Mensagem deve ter de 1 a 4096 caracteres")
    if provider_message_id is not None and not 1 <= len(provider_message_id) <= 160:
        raise ConversationInputError("Identificador externo inválido")

    conversation = session.get(ConversationSession, session_id)
    if conversation is None or conversation.tenant_id != tenant_id:
        raise ConversationInputError("Sessão não encontrada")
    if provider_message_id is not None:
        existing = session.scalar(
            select(ConversationMessage).where(
                ConversationMessage.tenant_id == tenant_id,
                ConversationMessage.provider_message_id == provider_message_id,
            )
        )
        if existing is not None:
            if (
                existing.session_id != session_id
                or existing.direction != direction
                or existing.body != body
            ):
                raise ConversationInputError("Identificador externo reutilizado com outro conteúdo")
            return existing, False

    message = ConversationMessage(
        tenant_id=tenant_id,
        session_id=session_id,
        direction=direction,
        body=body,
        provider_message_id=provider_message_id,
    )
    conversation.last_activity_at = datetime.now(UTC)
    session.add(message)
    try:
        session.commit()
        session.refresh(message)
        return message, True
    except IntegrityError:
        session.rollback()
        if provider_message_id is None:
            raise
        existing = session.scalar(
            select(ConversationMessage).where(
                ConversationMessage.tenant_id == tenant_id,
                ConversationMessage.provider_message_id == provider_message_id,
            )
        )
        if existing is not None and existing.session_id == session_id and existing.body == body:
            return existing, False
        raise ConversationInputError("Identificador externo reutilizado") from None


def set_session_state(
    session: Session,
    *,
    tenant_id: UUID,
    session_id: UUID,
    state: str,
    human_mode: bool,
    expected_version: int | None = None,
) -> ConversationSession:
    if not state.strip() or len(state) > 64:
        raise ConversationInputError("Estado inválido")
    conversation = session.scalar(
        select(ConversationSession).where(
            ConversationSession.id == session_id,
            ConversationSession.tenant_id == tenant_id,
        )
    )
    if conversation is None:
        raise ConversationInputError("Sessão não encontrada")
    if expected_version is not None and conversation.version != expected_version:
        raise ConcurrentCartUpdate("A sessão mudou; recarregue antes de tentar novamente")
    conversation.state = state
    conversation.human_mode = human_mode
    conversation.last_activity_at = datetime.now(UTC)
    try:
        session.commit()
        session.refresh(conversation)
        return conversation
    except StaleDataError as exc:
        session.rollback()
        raise ConcurrentCartUpdate("A sessão mudou simultaneamente") from exc


def _customizations_key(customizations: dict[str, object]) -> str:
    try:
        value = json.dumps(customizations, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    except (TypeError, ValueError) as exc:
        raise CartInputError("Personalizações precisam ser dados JSON") from exc
    if len(value) > 2000:
        raise CartInputError("Personalizações excedem o limite")
    return value


def _payload_hash(
    *, action: str, product_id: UUID, quantity: int | None, customizations: dict[str, object]
) -> str:
    body = json.dumps(
        {
            "action": action,
            "product_id": str(product_id),
            "quantity": quantity,
            "customizations": json.loads(_customizations_key(customizations)),
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return sha256(body.encode("utf-8")).hexdigest()


def _snapshot(cart: Cart) -> CartSnapshot:
    items = tuple(sorted(cart.items, key=lambda item: (item.product_name, str(item.id))))
    subtotal = money(
        sum((item.unit_price * item.quantity for item in items), Decimal("0.00"))
    )
    return CartSnapshot(
        id=cart.id,
        tenant_id=cart.tenant_id,
        session_id=cart.session_id,
        version=cart.version,
        items=items,
        subtotal=subtotal,
    )


def change_cart(
    session: Session,
    *,
    tenant_id: UUID,
    session_id: UUID,
    operation_key: str,
    action: str,
    product_id: UUID,
    quantity: int | None = None,
    customizations: dict[str, object] | None = None,
) -> CartSnapshot:
    operation_key = operation_key.strip()
    if not 1 <= len(operation_key) <= 128:
        raise CartInputError("Chave de operação inválida")
    if action not in {"add", "set", "remove"}:
        raise CartInputError("Operação de carrinho inválida")
    if action in {"add", "set"} and (quantity is None or not 0 <= quantity <= 1000):
        raise CartInputError("Quantidade inválida")
    options = customizations or {}
    options_key = _customizations_key(options)
    fingerprint = _payload_hash(
        action=action, product_id=product_id, quantity=quantity, customizations=options
    )

    prior = session.scalar(
        select(CartMutation).where(
            CartMutation.tenant_id == tenant_id,
            CartMutation.operation_key == operation_key,
        )
    )
    if prior is not None:
        if prior.payload_hash != fingerprint:
            raise CartIdempotencyConflict("Chave já usada para outra operação")
        cart = session.scalar(
            select(Cart).options(selectinload(Cart.items)).where(Cart.id == prior.cart_id)
        )
        if cart is None:
            raise CartInputError("Carrinho não encontrado")
        return _snapshot(cart)

    conversation = session.scalar(
        select(ConversationSession).where(
            ConversationSession.id == session_id,
            ConversationSession.tenant_id == tenant_id,
            ConversationSession.status == "active",
        )
    )
    if conversation is None:
        raise CartInputError("Sessão ativa não encontrada")
    cart = session.scalar(
        select(Cart).options(selectinload(Cart.items)).where(Cart.session_id == session_id)
    )
    if cart is None:
        cart = Cart(tenant_id=tenant_id, session_id=session_id)
        session.add(cart)
        session.flush()

    candidates = [
        item
        for item in cart.items
        if item.product_id == product_id and _customizations_key(item.customizations) == options_key
    ]
    if action == "remove" or (action == "set" and quantity == 0):
        for item in candidates:
            cart.items.remove(item)
            session.delete(item)
    else:
        product = session.scalar(
            select(Product).where(
                Product.tenant_id == tenant_id,
                Product.id == product_id,
                Product.available.is_(True),
            )
        )
        if product is None:
            raise CartInputError("Produto inexistente ou indisponível")
        if action == "add":
            if quantity is None or quantity < 1:
                raise CartInputError("Quantidade para adicionar deve ser positiva")
            if candidates:
                item = candidates[0]
                if item.quantity + quantity > 1000:
                    raise CartInputError("Quantidade no carrinho excede o limite")
                item.quantity += quantity
                item.unit_price = money(product.price)
                item.product_name = product.name
            else:
                item = CartItem(
                    tenant_id=tenant_id,
                    cart_id=cart.id,
                    product_id=product.id,
                    product_name=product.name,
                    quantity=quantity,
                    unit_price=money(product.price),
                    customizations=options,
                )
                cart.items.append(item)
        elif action == "set":
            if not candidates:
                raise CartInputError("Item não está no carrinho")
            candidates[0].quantity = quantity or 0
            candidates[0].unit_price = money(product.price)
            candidates[0].product_name = product.name

    cart.updated_at = datetime.now(UTC)
    conversation.last_activity_at = cart.updated_at
    session.add(CartMutation(
        tenant_id=tenant_id,
        cart_id=cart.id,
        operation_key=operation_key,
        payload_hash=fingerprint,
    ))
    try:
        session.commit()
        session.refresh(cart)
        session.expire(cart, ["items"])
        return _snapshot(cart)
    except (IntegrityError, StaleDataError) as exc:
        session.rollback()
        prior = session.scalar(
            select(CartMutation).where(
                CartMutation.tenant_id == tenant_id,
                CartMutation.operation_key == operation_key,
            )
        )
        if prior is not None:
            if prior.payload_hash != fingerprint:
                raise CartIdempotencyConflict("Chave já usada para outra operação") from exc
            saved_cart = session.scalar(
                select(Cart).options(selectinload(Cart.items)).where(Cart.id == prior.cart_id)
            )
            if saved_cart is not None:
                return _snapshot(saved_cart)
        raise ConcurrentCartUpdate("Carrinho alterado simultaneamente; recarregue e tente novamente") from exc
