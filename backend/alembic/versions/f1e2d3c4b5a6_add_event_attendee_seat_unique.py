"""add unique constraint on event attendee seat

Revision ID: f1e2d3c4b5a6
Revises: d1e2f3a4b5c6
Create Date: 2026-12-09
"""

from typing import Sequence, Union

from alembic import op

revision: str = "f1e2d3c4b5a6"
down_revision: Union[str, None] = "d1e2f3a4b5c6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("event_attendees") as batch_op:
        batch_op.create_unique_constraint("uq_event_attendee_seat", ["seat_id"])


def downgrade() -> None:
    with op.batch_alter_table("event_attendees") as batch_op:
        batch_op.drop_constraint("uq_event_attendee_seat", type_="unique")
