"""Regras puras de pedidos; sem dependência de canal, banco ou IA."""

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from enum import StrEnum
from uuid import UUID, uuid4


CENT = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    if not value.is_finite():
        raise ValueError("Valor monetário deve ser finito")
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True, slots=True)
class OrderLine:
    product_id: UUID
    name: str
    quantity: int
    unit_price: Decimal

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Produto precisa de nome")
        if self.quantity < 1:
            raise ValueError("Quantidade deve ser positiva")
        if money(self.unit_price) < 0:
            raise ValueError("Preço não pode ser negativo")

    @property
    def total(self) -> Decimal:
        return money(money(self.unit_price) * self.quantity)


class OrderStatus(StrEnum):
    DRAFT = "draft"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    AWAITING_PAYMENT = "awaiting_payment"
    CONFIRMED = "confirmed"
    PREPARING = "preparing"
    READY = "ready"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class Order:
    tenant_id: UUID
    lines: tuple[OrderLine, ...]
    delivery_fee: Decimal = Decimal("0.00")
    discount: Decimal = Decimal("0.00")
    id: UUID = field(default_factory=uuid4)
    status: OrderStatus = OrderStatus.DRAFT

    def __post_init__(self) -> None:
        if not self.lines:
            raise ValueError("Pedido precisa ter ao menos um item")
        if money(self.delivery_fee) < 0 or money(self.discount) < 0:
            raise ValueError("Taxa e desconto não podem ser negativos")
        if self.discount > self.subtotal + money(self.delivery_fee):
            raise ValueError("Desconto não pode exceder o total")

    @property
    def subtotal(self) -> Decimal:
        return money(sum((line.total for line in self.lines), Decimal("0.00")))

    @property
    def total(self) -> Decimal:
        return money(self.subtotal + money(self.delivery_fee) - money(self.discount))
