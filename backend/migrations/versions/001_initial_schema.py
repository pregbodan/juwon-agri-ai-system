"""Initial schema

Revision ID: 001
Revises: 
Create Date: 2026-05-10
"""
from alembic import op
import sqlalchemy as sa

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id",              sa.Integer, primary_key=True),
        sa.Column("email",           sa.String(255), unique=True, nullable=False),
        sa.Column("full_name",       sa.String(255)),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("is_active",       sa.Boolean, default=True),
        sa.Column("role",            sa.String(50), default="farmer"),
        sa.Column("created_at",      sa.DateTime),
    )
    op.create_table(
        "soil_readings",
        sa.Column("id",           sa.Integer, primary_key=True),
        sa.Column("farmer_id",    sa.Integer, sa.ForeignKey("users.id")),
        sa.Column("ph",           sa.Float, nullable=False),
        sa.Column("nitrogen",     sa.Float),
        sa.Column("phosphorus",   sa.Float),
        sa.Column("potassium",    sa.Float),
        sa.Column("moisture",     sa.Float),
        sa.Column("temperature",  sa.Float),
        sa.Column("crop_type",    sa.String(100)),
        sa.Column("location_lat", sa.Float),
        sa.Column("location_lng", sa.Float),
        sa.Column("created_at",   sa.DateTime),
    )
    op.create_table(
        "recommendations",
        sa.Column("id",                 sa.Integer, primary_key=True),
        sa.Column("farmer_id",          sa.Integer, sa.ForeignKey("users.id")),
        sa.Column("soil_reading_id",    sa.Integer, sa.ForeignKey("soil_readings.id"), nullable=True),
        sa.Column("rec_type",           sa.String(50)),
        sa.Column("substance_name",     sa.String(255)),
        sa.Column("dosage",             sa.Float, nullable=True),
        sa.Column("application_method", sa.String(255), nullable=True),
        sa.Column("confidence_score",   sa.Float),
        sa.Column("compliance_status",  sa.String(50)),
        sa.Column("regulatory_ref",     sa.String(255), nullable=True),
        sa.Column("explanation",        sa.Text, nullable=True),
        sa.Column("pest_detected",      sa.String(255), nullable=True),
        sa.Column("severity",           sa.String(50), nullable=True),
        sa.Column("image_mongo_id",     sa.String(255), nullable=True),
        sa.Column("created_at",         sa.DateTime),
    )
    op.create_table(
        "violation_logs",
        sa.Column("id",             sa.Integer, primary_key=True),
        sa.Column("farmer_id",      sa.Integer, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("substance",      sa.String(255)),
        sa.Column("violation_type", sa.String(50)),
        sa.Column("endpoint",       sa.String(255), nullable=True),
        sa.Column("created_at",     sa.DateTime),
    )


def downgrade():
    op.drop_table("violation_logs")
    op.drop_table("recommendations")
    op.drop_table("soil_readings")
    op.drop_table("users")
