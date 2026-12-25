"""Validação de transições operacionais de pedido."""

from apps.backend.nexora.infrastructure.models import ALLOWED_TRANSITIONS, OrderState


def transition(current: OrderState, requested: OrderState) -> OrderState:
    if requested not in ALLOWED_TRANSITIONS[current]:
        raise ValueError(f"Transição inválida: {current.value} -> {requested.value}")
    return requested
