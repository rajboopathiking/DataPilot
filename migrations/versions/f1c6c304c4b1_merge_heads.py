"""merge heads

Revision ID: f1c6c304c4b1
Revises: b1028167d457, f573f522fae9
Create Date: 2026-11-23 12:38:42.504560

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f1c6c304c4b1'
down_revision: Union[str, Sequence[str], None] = ('b1028167d457', 'f573f522fae9')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
