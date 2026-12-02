"""remove global email uniqueness

Revision ID: 7906e552ad67
Revises: ab34f22eac45
Create Date: 2026-11-23 12:25:43.922731

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7906e552ad67'
down_revision: Union[str, Sequence[str], None] = 'ab34f22eac45'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


from alembic import op


def upgrade() -> None:
    op.drop_constraint(
        "uq_users_email",
        "users",
        type_="unique",
    )


def downgrade() -> None:
    op.create_unique_constraint(
        "uq_users_email",
        "users",
        ["email"],
    )