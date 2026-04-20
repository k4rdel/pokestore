"""add collencion table

Revision ID: 7d1c9a8f2b31
Revises: b69d0204b33a
Create Date: 2026-04-08 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "7d1c9a8f2b31"
down_revision = "b69d0204b33a"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "collencion",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("card_id", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "card_id", name="uq_collencion_user_card"),
    )


def downgrade():
    op.drop_table("collencion")
