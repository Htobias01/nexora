"""API autenticada para cadastro, catálogo e pedidos."""

import os
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from apps.backend.nexora.application.orders import (
    IdempotencyConflict,
    OrderInputError,
    RequestedLine,
    create_order,
)
from apps.backend.nexora.application.tenants import RegistrationConflict, register_tenant
from apps.backend.nexora.infrastructure.database import get_session
from apps.backend.nexora.infrastructure.models import (
    Membership,
    OrderRecord,
    Product,
    Tenant,
    TenantRole,
    User,
)
from apps.backend.nexora.security.auth import (
    InvalidToken,
    create_access_token,
    ensure_auth_secret,
    read_access_token,
    verify_password,
)

app = FastAPI(title="NEXORA API", version="0.1.0")
bearer_scheme = HTTPBearer(auto_error=False)
DbSession = Annotated[Session, Depends(get_session)]
BearerCredentials = Annotated[
    HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
]


class RegisterInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    business_name: str = Field(min_length=2, max_length=160)
    slug: str = Field(min_length=3, max_length=80)
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=12, max_length=256)


class LoginInput(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)


class ProductInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    available: bool = True


class RequestedLineInput(BaseModel):
    product_id: UUID
    quantity: int = Field(ge=1, le=1000)


class OrderInput(BaseModel):
    lines: list[RequestedLineInput] = Field(min_length=1, max_length=100)
    delivery_fee: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=12, decimal_places=2)
    discount: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=12, decimal_places=2)


def current_user(credentials: BearerCredentials, session: DbSession) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciais inválidas",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    try:
        ensure_auth_secret()
        user_id = read_access_token(credentials.credentials)
    except InvalidToken as exc:
        raise unauthorized from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="Autenticação não configurada") from exc
    user = session.get(User, user_id)
    if user is None or not user.active:
        raise unauthorized
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def tenant_membership(tenant_id: UUID, user: CurrentUser, session: DbSession) -> Membership:
    membership = session.get(Membership, (tenant_id, user.id))
    if membership is None:
        raise HTTPException(status_code=404, detail="Estabelecimento não encontrado")
    return membership


TenantMembership = Annotated[Membership, Depends(tenant_membership)]


def require_roles(*roles: TenantRole):
    allowed = {role.value for role in roles}

    def dependency(membership: TenantMembership) -> Membership:
        if membership.role not in allowed:
            raise HTTPException(status_code=403, detail="Permissão insuficiente")
        return membership

    return dependency


def product_view(product: Product) -> dict[str, object]:
    return {
        "id": product.id,
        "tenant_id": product.tenant_id,
        "name": product.name,
        "description": product.description,
        "price": product.price,
        "available": product.available,
    }


def order_view(order: OrderRecord) -> dict[str, object]:
    return {
        "id": order.id,
        "tenant_id": order.tenant_id,
        "status": order.status,
        "subtotal": order.subtotal,
        "delivery_fee": order.delivery_fee,
        "discount": order.discount,
        "total": order.total,
        "created_at": order.created_at,
        "lines": [
            {
                "product_id": line.product_id,
                "product_name": line.product_name,
                "quantity": line.quantity,
                "unit_price": line.unit_price,
                "line_total": line.unit_price * line.quantity,
            }
            for line in order.lines
        ],
    }


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "version": app.version}


@app.get("/health/ready", tags=["system"])
def readiness(session: Annotated[Session, Depends(get_session)]) -> dict[str, str]:
    try:
        session.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="database unavailable") from exc
    return {"status": "ready", "version": app.version}


@app.post("/auth/register", status_code=201, tags=["auth"])
def register(payload: RegisterInput, session: DbSession) -> dict[str, object]:
    if os.getenv("NEXORA_ALLOW_SELF_SIGNUP", "false").casefold() != "true":
        raise HTTPException(status_code=403, detail="Cadastro público desativado")
    try:
        ensure_auth_secret()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="Autenticação não configurada") from exc
    try:
        tenant, user = register_tenant(
            session,
            business_name=payload.business_name,
            slug=payload.slug,
            email=payload.email,
            password=payload.password,
        )
    except RegistrationConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
        "user_id": user.id,
        "tenant_id": tenant.id,
    }


@app.post("/auth/login", tags=["auth"])
def login(payload: LoginInput, session: DbSession) -> dict[str, object]:
    try:
        ensure_auth_secret()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="Autenticação não configurada") from exc
    user = session.scalar(select(User).where(User.email == payload.email.strip().casefold()))
    if user is None or not user.active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=401,
            detail="E-mail ou senha inválidos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"access_token": create_access_token(user.id), "token_type": "bearer"}


@app.get("/auth/me", tags=["auth"])
def me(user: CurrentUser, session: DbSession) -> dict[str, object]:
    memberships = session.scalars(
        select(Membership).where(Membership.user_id == user.id)
    ).all()
    tenant_ids = [membership.tenant_id for membership in memberships]
    tenants = {
        tenant.id: tenant
        for tenant in session.scalars(select(Tenant).where(Tenant.id.in_(tenant_ids))).all()
    }
    return {
        "id": user.id,
        "email": user.email,
        "is_platform_admin": user.is_platform_admin,
        "tenants": [
            {
                "id": membership.tenant_id,
                "name": tenants[membership.tenant_id].name,
                "slug": tenants[membership.tenant_id].slug,
                "role": membership.role,
            }
            for membership in memberships
        ],
    }


@app.get("/tenants/{tenant_id}/products", tags=["catalog"])
def list_products(
    tenant_id: UUID,
    membership: Annotated[
        Membership,
        Depends(
            require_roles(
                TenantRole.ADMIN,
                TenantRole.MANAGER,
                TenantRole.ATTENDANT,
                TenantRole.ORDER_OPERATOR,
                TenantRole.AUDITOR,
            )
        ),
    ],
    session: DbSession,
) -> list[dict[str, object]]:
    products = session.scalars(
        select(Product).where(Product.tenant_id == membership.tenant_id).order_by(Product.name)
    ).all()
    return [product_view(product) for product in products]


@app.post("/tenants/{tenant_id}/products", status_code=201, tags=["catalog"])
def add_product(
    tenant_id: UUID,
    payload: ProductInput,
    membership: Annotated[
        Membership, Depends(require_roles(TenantRole.ADMIN, TenantRole.MANAGER))
    ],
    session: DbSession,
) -> dict[str, object]:
    del tenant_id
    product = Product(tenant_id=membership.tenant_id, **payload.model_dump())
    session.add(product)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=409, detail="Não foi possível salvar o produto") from exc
    session.refresh(product)
    return product_view(product)


@app.post("/tenants/{tenant_id}/orders", status_code=201, tags=["orders"])
def add_order(
    tenant_id: UUID,
    payload: OrderInput,
    membership: Annotated[
        Membership,
        Depends(
            require_roles(
                TenantRole.ADMIN,
                TenantRole.MANAGER,
                TenantRole.ATTENDANT,
                TenantRole.ORDER_OPERATOR,
            )
        ),
    ],
    session: DbSession,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=128)],
) -> dict[str, object]:
    del tenant_id
    try:
        order = create_order(
            session,
            tenant_id=membership.tenant_id,
            idempotency_key=idempotency_key,
            lines=tuple(
                RequestedLine(product_id=line.product_id, quantity=line.quantity)
                for line in payload.lines
            ),
            delivery_fee=payload.delivery_fee,
            discount=payload.discount,
        )
    except IdempotencyConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except OrderInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return order_view(order)


@app.get("/tenants/{tenant_id}/orders/{order_id}", tags=["orders"])
def get_order(
    tenant_id: UUID,
    order_id: UUID,
    membership: Annotated[
        Membership,
        Depends(
            require_roles(
                TenantRole.ADMIN,
                TenantRole.MANAGER,
                TenantRole.ATTENDANT,
                TenantRole.ORDER_OPERATOR,
                TenantRole.AUDITOR,
            )
        ),
    ],
    session: DbSession,
) -> dict[str, object]:
    del tenant_id
    order = session.scalar(
        select(OrderRecord)
        .options(selectinload(OrderRecord.lines))
        .where(OrderRecord.tenant_id == membership.tenant_id, OrderRecord.id == order_id)
    )
    if order is None:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    return order_view(order)
