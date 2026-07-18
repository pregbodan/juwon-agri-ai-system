"""Add IoT device and sensor tables

Revision ID: 002
Revises: 001
Create Date: 2026-05-10
"""
from alembic import op
import sqlalchemy as sa

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "iot_devices",
        sa.Column("id",           sa.Integer, primary_key=True),
        sa.Column("device_id",    sa.String(100), unique=True, nullable=False),
        sa.Column("device_token", sa.String(255), nullable=False),
        sa.Column("farmer_id",    sa.Integer, sa.ForeignKey("users.id")),
        sa.Column("field_id",     sa.Integer, nullable=True),
        sa.Column("field_name",   sa.String(255), nullable=True),
        sa.Column("location_lat", sa.Float, nullable=True),
        sa.Column("location_lng", sa.Float, nullable=True),
        sa.Column("is_active",    sa.Boolean, default=True),
        sa.Column("last_seen",    sa.DateTime, nullable=True),
        sa.Column("firmware_ver", sa.String(50), nullable=True),
        sa.Column("created_at",   sa.DateTime),
    )
    op.create_index("ix_iot_devices_device_id", "iot_devices", ["device_id"])

    op.create_table(
        "sensor_readings",
        sa.Column("id",              sa.Integer, primary_key=True),
        sa.Column("device_id",       sa.String(100), sa.ForeignKey("iot_devices.device_id")),
        sa.Column("farmer_id",       sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("field_id",        sa.Integer, nullable=True),
        sa.Column("temperature",     sa.Float),
        sa.Column("humidity",        sa.Float),
        sa.Column("soil_moisture",   sa.Float),
        sa.Column("raw_soil_adc",    sa.Integer),
        sa.Column("lux",             sa.Float),
        sa.Column("raw_ldr_adc",     sa.Integer),
        sa.Column("ldr_digital",     sa.Boolean),
        sa.Column("light_condition", sa.String(50)),
        sa.Column("alert_drought",   sa.Boolean, default=False),
        sa.Column("alert_heat",      sa.Boolean, default=False),
        sa.Column("alert_frost",     sa.Boolean, default=False),
        sa.Column("alert_dark",      sa.Boolean, default=False),
        sa.Column("created_at",      sa.DateTime),
    )
    op.create_index("ix_sensor_readings_device_id", "sensor_readings", ["device_id"])
    op.create_index("ix_sensor_readings_created_at", "sensor_readings", ["created_at"])

    op.create_table(
        "auto_detection_results",
        sa.Column("id",                   sa.Integer, primary_key=True),
        sa.Column("device_id",            sa.String(100), sa.ForeignKey("iot_devices.device_id")),
        sa.Column("farmer_id",            sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("field_id",             sa.Integer, nullable=True),
        sa.Column("pest_detected",        sa.String(255)),
        sa.Column("severity",             sa.String(50)),
        sa.Column("confidence",           sa.Float),
        sa.Column("pesticide_rec",        sa.String(255)),
        sa.Column("compliance_status",    sa.String(50)),
        sa.Column("image_mongo_id",       sa.String(255)),
        sa.Column("temperature_at_cap",   sa.Float, nullable=True),
        sa.Column("soil_moisture_at_cap", sa.Float, nullable=True),
        sa.Column("created_at",           sa.DateTime),
    )
    op.create_index("ix_auto_detections_device_id", "auto_detection_results", ["device_id"])
    op.create_index("ix_auto_detections_created_at", "auto_detection_results", ["created_at"])


def downgrade():
    op.drop_table("auto_detection_results")
    op.drop_table("sensor_readings")
    op.drop_table("iot_devices")
