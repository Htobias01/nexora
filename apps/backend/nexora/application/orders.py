"""Caso de uso transacional de criação idempotente de pedido."""

import json
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from apps.backend.nexora.domain.orders import money
from apps.backend.nexora.infrastructure.models import OrderLineRecord, OrderRecord, Product


class OrderInputError(ValueError):
    """Dados do pedido inválidos para o catálogo e tenant atual."""


class IdempotencyConflict(ValueError):
    """A chave foi usada antes com conteúdo diferente."""


@dataclass(frozen=True, slots=True)
class RequestedLine:
    product_id: UUID
    quantity: int


def _request_hash(
    lines: tuple[RequestedLine, ...], delivery_fee: Decimal, discount: Decimal
) -> str:
    normalized = {
        "lines": sorted(
            ((str(line.product_id), line.quantity) for line in lines), key=lambda item: item[0]
        ),
        "delivery_fee": str(money(delivery_fee)),
        "discount": str(money(discount)),
    }
    serialized = json.dumps(normalized, separators=(",", ":"), sort_keys=True)
    return sha256(serialized.encode("utf-8")).hexdigest()


def create_order(
    session: Session,
    *,
    tenant_id: UUID,
    idempotency_key: str,
    lines: tuple[RequestedLine, ...],
    delivery_fee: Decimal = Decimal("0.00"),
    discount: Decimal = Decimal("0.00"),
) -> OrderRecord:
    if not idempotency_key.strip() or len(idempotency_key) > 128:
        raise OrderInputError("Chave de idempotência inválida")
    if not lines or any(line.quantity < 1 for line in lines):
        raise OrderInputError("Pedido precisa de itens com quantidade positiva")
    if len({line.product_id for line in lines}) != len(lines):
        raise OrderInputError("Consolide quantidades repetidas do mesmo produto")
    fee = money(delivery_fee)
    discount_amount = money(discount)
    if fee < 0 or discount_amount < 0:
        raise OrderInputError("Taxa e desconto não podem ser negativos")

    fingerprint = _request_hash(lines, fee, discount_amount)
    existing = session.scalar(
        select(OrderRecord).where(
            OrderRecord.tenant_id == tenant_id,
            OrderRecord.idempotency_key == idempotency_key,
        )
    )
    if existing is not None:
        if existing.request_hash != fingerprint:
            raise IdempotencyConflict("Chave já usada com conteúdo diferente")
        return existing

    product_ids = {line.product_id for line in lines}
    products = session.scalars(
        select(Product).where(
            Product.tenant_id == tenant_id,
            Product.id.in_(product_ids),
            Product.available.is_(True),
        )
    ).all()
    by_id = {product.id: product for product in products}
    if set(by_id) != product_ids:
        raise OrderInputError("Produto inexistente ou indisponível neste estabelecimento")

    order_lines = [
        OrderLineRecord(
            tenant_id=tenant_id,
            product_id=product.id,
            product_name=product.name,
            quantity=requested.quantity,
            unit_price=money(product.price),
        )
        for requested in lines
        for product in [by_id[requested.product_id]]
    ]
    subtotal = money(
        sum((line.unit_price * line.quantity for line in order_lines), Decimal("0.00"))
    )
    total = money(subtotal + fee - discount_amount)
    if discount_amount > subtotal + fee:
        raise OrderInputError("Desconto não pode exceder o total")

    order = OrderRecord(
        tenant_id=tenant_id,
        idempotency_key=idempotency_key,
        request_hash=fingerprint,
        subtotal=subtotal,
        delivery_fee=fee,
        discount=discount_amount,
        total=total,
        lines=order_lines,
    )
    session.add(order)
    try:
        session.commit()
        session.refresh(order)
        return order
    except IntegrityError:
        session.rollback()
        existing = session.scalar(
            select(OrderRecord).where(
                OrderRecord.tenant_id == tenant_id,
                OrderRecord.idempotency_key == idempotency_key,
            )
        )
        if existing is not None and existing.request_hash == fingerprint:
            return existing
        if existing is not None:
            raise IdempotencyConflict("Chave já usada com conteúdo diferente") from None
        raise
