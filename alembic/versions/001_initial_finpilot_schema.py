"""Initial normalized FinPilot PostgreSQL schema

Revision ID: 001_initial
Revises:
"""
from alembic import op

revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    from FinPilot.modules.models import Base
    Base.metadata.create_all(bind)


def downgrade():
    bind = op.get_bind()
    from FinPilot.modules.models import Base
    Base.metadata.drop_all(bind)
