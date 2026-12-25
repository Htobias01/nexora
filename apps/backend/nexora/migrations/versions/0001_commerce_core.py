"""Create tenant, product, order and order-line tables."""

from alembic import op

from apps.backend.nexora.infrastructure.models import Base

revision = "0001_commerce_core"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
