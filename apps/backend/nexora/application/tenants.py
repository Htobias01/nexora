"""Cadastro de tenant e usuário administrador inicial."""

import re

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from apps.backend.nexora.infrastructure.models import Membership, Tenant, TenantRole, User
from apps.backend.nexora.security.auth import password_hash

SLUG_PATTERN = re.compile(r"^[a-z0-9](?:[a-z0-9-]{1,78}[a-z0-9])$")
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class RegistrationConflict(ValueError):
    """E-mail ou slug já cadastrado."""


def register_tenant(
    session: Session,
    *,
    business_name: str,
    slug: str,
    email: str,
    password: str,
) -> tuple[Tenant, User]:
    normalized_email = email.strip().casefold()
    normalized_slug = slug.strip().lower()
    if not 2 <= len(business_name.strip()) <= 160:
        raise ValueError("Nome do estabelecimento deve ter de 2 a 160 caracteres")
    if not SLUG_PATTERN.fullmatch(normalized_slug):
        raise ValueError("Slug deve ter 3 a 80 caracteres: letras minúsculas, números e hífen")
    if not EMAIL_PATTERN.fullmatch(normalized_email) or len(normalized_email) > 254:
        raise ValueError("E-mail inválido")
    if len(password) < 12 or len(password) > 256:
        raise ValueError("Senha deve ter de 12 a 256 caracteres")
    if session.scalar(select(User.id).where(User.email == normalized_email)):
        raise RegistrationConflict("E-mail indisponível")
    if session.scalar(select(Tenant.id).where(Tenant.slug == normalized_slug)):
        raise RegistrationConflict("Slug indisponível")

    tenant = Tenant(name=business_name.strip(), slug=normalized_slug)
    user = User(email=normalized_email, password_hash=password_hash(password))
    session.add_all([tenant, user])
    session.flush()
    session.add(Membership(tenant_id=tenant.id, user_id=user.id, role=TenantRole.ADMIN.value))
    try:
        session.commit()
        session.refresh(tenant)
        session.refresh(user)
        return tenant, user
    except IntegrityError as exc:
        session.rollback()
        raise RegistrationConflict("E-mail ou slug indisponível") from exc
