"""Add device type to IoT devices

Revision ID: 004
Revises: 003
Create Date: 2026-07-15
"""
from alembic import op
import sqlalchemy as sa

revision = "004"
down_revision = "003"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "iot_devices",
        sa.Column(
            "device_type",
            sa.String(50),
            nullable=False,
            server_default="esp32_dev_board",
        ),
    )


def downgrade():
    op.drop_column("iot_devices", "device_type")
