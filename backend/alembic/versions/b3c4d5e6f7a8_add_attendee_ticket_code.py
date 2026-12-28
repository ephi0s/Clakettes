"""add unique ticket_code to event_attendees for door check-in

Revision ID: b3c4d5e6f7a8
Revises: a1b2c3d4e5f7
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b3c4d5e6f7a8"
down_revision: Union[str, None] = "a1b2c3d4e5f7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("event_attendees") as batch_op:
        batch_op.add_column(sa.Column("ticket_code", sa.String(64), nullable=True))
        batch_op.create_unique_constraint("uq_event_attendee_ticket_code", ["ticket_code"])
        batch_op.create_index("ix_event_attendees_ticket_code", ["ticket_code"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("event_attendees") as batch_op:
        batch_op.drop_index("ix_event_attendees_ticket_code")
        batch_op.drop_constraint("uq_event_attendee_ticket_code", type_="unique")
        batch_op.drop_column("ticket_code")
