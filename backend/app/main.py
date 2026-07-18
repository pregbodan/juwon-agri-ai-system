from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from sqlalchemy import inspect, text
from app.routers import auth, fertilizer, pesticide, compliance, dashboard, iot
from app.database import engine, Base
from app.config import settings
from app.models import models, iot_models  # noqa: ensure all tables registered

Base.metadata.create_all(bind=engine)


def _ensure_iot_device_columns() -> None:
    inspector = inspect(engine)
    if "iot_devices" not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns("iot_devices")}
    statements: list[str] = []
    added_device_type = False
    added_user_id = False

    if "device_type" not in columns:
        statements.append(
            "ALTER TABLE iot_devices ADD COLUMN device_type VARCHAR(50) DEFAULT 'esp32_dev_board'"
        )
        added_device_type = True

    if "user_id" not in columns:
        statements.append(
            "ALTER TABLE iot_devices ADD COLUMN user_id INTEGER"
        )
        added_user_id = True

    with engine.begin() as conn:
        for statement in statements:
            conn.execute(text(statement))

        if "user_id" in columns or added_user_id:
            conn.execute(text(
                "UPDATE iot_devices SET user_id = farmer_id WHERE user_id IS NULL"
            ))
        if "device_type" in columns or added_device_type:
            conn.execute(text(
                "UPDATE iot_devices SET device_type = COALESCE(device_type, 'esp32_dev_board')"
            ))


_ensure_iot_device_columns()

app = FastAPI(
    title="AgriAI Recommendation System",
    description="AI-powered fertilizer & pesticide recommendations with NAFDAC/FMARD regulatory compliance.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router,        prefix="/api/v1/auth",        tags=["Authentication"])
app.include_router(fertilizer.router,  prefix="/api/v1/fertilizer",  tags=["Fertilizer"])
app.include_router(pesticide.router,   prefix="/api/v1/pesticide",   tags=["Pesticide"])
app.include_router(compliance.router,  prefix="/api/v1/compliance",  tags=["Compliance"])
app.include_router(dashboard.router,   prefix="/api/v1/dashboard",   tags=["Dashboard"])
app.include_router(iot.router,         prefix="/api/v1/iot",          tags=["IoT / ESP32"])


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy", "version": "1.0.0"}
