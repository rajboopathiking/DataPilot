"""add_unique_constraint_to_organizations_slug

Revision ID: 91a9d7da5ea0
Revises: f1c6c304c4b1
Create Date: 2026-11-23 12:53:19.443956

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '91a9d7da5ea0'
down_revision: Union[str, Sequence[str], None] = 'f1c6c304c4b1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column(
        'organizations',
        'slug',
        existing_type=sa.String(),
        type_=sa.String(length=100),
        nullable=False,
    )
    op.create_index(
        op.f('ix_organizations_slug'),
        'organizations',
        ['slug'],
        unique=True,
    )
    op.create_unique_constraint(
        op.f('uq_organizations_slug'),
        'organizations',
        ['slug'],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        op.f('uq_organizations_slug'),
        'organizations',
        type_='unique',
    )
    op.drop_index(
        op.f('ix_organizations_slug'),
        table_name='organizations',
    )
    op.alter_column(
        'organizations',
        'slug',
        existing_type=sa.String(length=100),
        type_=sa.String(),
        nullable=True,
    )
