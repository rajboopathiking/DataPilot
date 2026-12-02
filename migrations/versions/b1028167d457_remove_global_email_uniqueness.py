"""remove global email uniqueness

Revision ID: b1028167d457
Revises: 7906e552ad67
Create Date: 2026-11-23 12:27:36.047416

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b1028167d457'
down_revision: Union[str, Sequence[str], None] = '7906e552ad67'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


from alembic import op


def upgrade() -> None:
    op.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS uq_users_email;")
    op.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS users_email_key;")
    op.execute("DROP INDEX IF EXISTS ix_users_email;")



def downgrade() -> None:
    op.create_unique_constraint(
        "uq_users_email",
        "users",
        ["email"],
    )
