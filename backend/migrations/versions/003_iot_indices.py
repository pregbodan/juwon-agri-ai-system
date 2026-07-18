"""Add field_id column to iot_devices

Revision ID: 003
Revises: 002
Create Date: 2026-05-10
"""
from alembic import op
import sqlalchemy as sa

revision = "003"
down_revision = "002"
branch_labels = None
depends_on = None


def upgrade():
    # field_id on IoTDevice is already in 002 — this migration is a placeholder
    # for any future schema additions to the IoT tables.
    # Example: add firmware_ver index
    try:
        op.create_index("ix_iot_devices_farmer_id", "iot_devices", ["farmer_id"])
    except Exception:
        pass  # index may already exist


def downgrade():
    try:
        op.drop_index("ix_iot_devices_farmer_id", "iot_devices")
    except Exception:
        pass
