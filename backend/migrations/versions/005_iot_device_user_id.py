"""Add explicit user ownership to IoT devices

Revision ID: 005
Revises: 004
Create Date: 2026-07-15
"""
from alembic import op
import sqlalchemy as sa

revision = "005"
down_revision = "004"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "iot_devices",
        sa.Column("user_id", sa.Integer(), nullable=True),
    )
    op.create_index("ix_iot_devices_user_id", "iot_devices", ["user_id"])
    op.execute("UPDATE iot_devices SET user_id = farmer_id WHERE user_id IS NULL")


def downgrade():
    op.drop_index("ix_iot_devices_user_id", table_name="iot_devices")
    op.drop_column("iot_devices", "user_id")
