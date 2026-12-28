"""add reservation_id to payments for integrated ticketing

Revision ID: a1b2c3d4e5f7
Revises: f1e2d3c4b5a6
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a1b2c3d4e5f7"
down_revision: Union[str, None] = "f1e2d3c4b5a6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("payments") as batch_op:
        batch_op.add_column(sa.Column("reservation_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_payments_reservation_id",
            "event_reservations",
            ["reservation_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index("ix_payments_reservation_id", ["reservation_id"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("payments") as batch_op:
        batch_op.drop_index("ix_payments_reservation_id")
        batch_op.drop_constraint("fk_payments_reservation_id", type_="foreignkey")
        batch_op.drop_column("reservation_id")
