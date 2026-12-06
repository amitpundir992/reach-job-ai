"""add email draft tables

Revision ID: f5bb7f0a962e
Revises: a0d7b23bf413
Create Date: 2026-12-06 09:59:34.719410

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f5bb7f0a962e'
down_revision: Union[str, None] = 'a0d7b23bf413'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
