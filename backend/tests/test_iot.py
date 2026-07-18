"""
IoT endpoint tests.
Run: pytest tests/test_iot.py -v
"""
import pytest
import json
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch, MagicMock
from app.main import app
from app.database import Base, get_db, get_mongo

TEST_DB_URL = "sqlite:///./test_iot.db"
engine_test = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine_test)
Base.metadata.create_all(bind=engine_test)

mock_mongo = MagicMock()
mock_mongo.__getitem__ = MagicMock(return_value=MagicMock(
    insert_one=MagicMock(return_value=MagicMock(inserted_id="507f1f77bcf86cd799439011"))
))


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()

def override_mongo():
    return mock_mongo


app.dependency_overrides[get_db]    = override_get_db
app.dependency_overrides[get_mongo] = override_mongo
client = TestClient(app)


# ── Helpers ───────────────────────────────────────────────────────────────────
def get_token(email="iot@test.com", password="iotpass12"):
    client.post("/api/v1/auth/register", json={
        "email": email, "full_name": "IoT Farmer", "password": password
    })
    r = client.post("/api/v1/auth/login",
                    data={"username": email, "password": password})
    return r.json()["access_token"]

def register_device(token, device_id="ESP-TEST-001", device_type="esp32_dev_board"):
    return client.post(
        "/api/v1/iot/devices/register",
        json={"device_id": device_id, "field_name": "Test Field", "device_type": device_type},
        headers={"Authorization": f"Bearer {token}"},
    )


# ── Device registration ───────────────────────────────────────────────────────
def test_register_device():
    token = get_token("reg@test.com", "regpass12")
    r = register_device(token, "ESP-REG-001")
    assert r.status_code == 201
    body = r.json()
    assert body["device_id"] == "ESP-REG-001"
    assert body["device_type"] == "esp32_dev_board"
    assert "device_token" in body  # returned once at registration
    assert len(body["device_token"]) == 64  # 32-byte hex


def test_register_device_with_type():
    token = get_token("type@test.com", "typepass12")
    r = register_device(token, "ESP-CAM-001", "ai_thinker_esp32_cam")
    assert r.status_code == 201
    body = r.json()
    assert body["device_type"] == "ai_thinker_esp32_cam"


def test_register_duplicate_device():
    token = get_token("dup@test.com", "duppass12")
    register_device(token, "ESP-DUP-001")
    r2 = register_device(token, "ESP-DUP-001")  # same ID
    assert r2.status_code == 400


def test_list_devices():
    token = get_token("list@test.com", "listpass1")
    register_device(token, "ESP-LIST-001")
    r = client.get("/api/v1/iot/devices",
                   headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert any(d["device_id"] == "ESP-LIST-001" for d in r.json())
    assert all("device_type" in d for d in r.json())
    assert all(d.get("user_id") is not None for d in r.json())


def test_list_devices_is_user_scoped():
    token_a = get_token("scopea@test.com", "scopepass1")
    token_b = get_token("scopeb@test.com", "scopepass2")
    register_device(token_a, "ESP-SCOPE-A")
    register_device(token_b, "ESP-SCOPE-B")

    res_a = client.get("/api/v1/iot/devices", headers={"Authorization": f"Bearer {token_a}"})
    res_b = client.get("/api/v1/iot/devices", headers={"Authorization": f"Bearer {token_b}"})

    assert res_a.status_code == 200
    assert res_b.status_code == 200
    assert any(d["device_id"] == "ESP-SCOPE-A" for d in res_a.json())
    assert not any(d["device_id"] == "ESP-SCOPE-B" for d in res_a.json())
    assert any(d["device_id"] == "ESP-SCOPE-B" for d in res_b.json())
    assert not any(d["device_id"] == "ESP-SCOPE-A" for d in res_b.json())


def test_delete_device():
    token = get_token("del@test.com", "delpass12")
    register_device(token, "ESP-DEL-001")
    r = client.delete(
        "/api/v1/iot/devices/ESP-DEL-001",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 204

    r2 = client.get(
        "/api/v1/iot/devices",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r2.status_code == 200
    assert not any(d["device_id"] == "ESP-DEL-001" for d in r2.json())


# ── Sensor ingestion ──────────────────────────────────────────────────────────
SENSOR_PAYLOAD = {
    "device_id":       "ESP-SENS-001",
    "field_id":        1,
    "temperature":     28.5,
    "humidity":        65.0,
    "soil_moisture":   42.0,
    "lux":             35000.0,
    "light_condition": "Bright",
    "raw_soil_adc":    1800,
    "raw_ldr_adc":     600,
    "ldr_digital":     True,
}

def _setup_device(device_id="ESP-SENS-001"):
    token = get_token(f"{device_id}@t.com", "sensorpass1")
    reg = register_device(token, device_id)
    return reg.json()["device_token"]

def test_sensor_reading_accepted():
    device_token = _setup_device("ESP-SENS-001")
    r = client.post(
        "/api/v1/iot/sensor-reading",
        json=SENSOR_PAYLOAD,
        headers={"X-Device-Token": device_token, "X-Device-ID": "ESP-SENS-001"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "ok"
    assert "reading_id" in body
    assert "alerts" in body
    assert "advice" in body


def test_sensor_reading_drought_alert():
    device_token = _setup_device("ESP-DROUGHT-001")
    dry_payload = {**SENSOR_PAYLOAD, "device_id": "ESP-DROUGHT-001", "soil_moisture": 10.0}
    r = client.post(
        "/api/v1/iot/sensor-reading",
        json=dry_payload,
        headers={"X-Device-Token": device_token, "X-Device-ID": "ESP-DROUGHT-001"},
    )
    assert r.status_code == 201
    alerts = r.json()["alerts"]
    assert any("drought" in a.lower() or "dry" in a.lower() for a in alerts)


def test_sensor_reading_heat_alert():
    device_token = _setup_device("ESP-HEAT-001")
    hot_payload = {**SENSOR_PAYLOAD, "device_id": "ESP-HEAT-001", "temperature": 42.0}
    r = client.post(
        "/api/v1/iot/sensor-reading",
        json=hot_payload,
        headers={"X-Device-Token": device_token, "X-Device-ID": "ESP-HEAT-001"},
    )
    assert r.status_code == 201
    alerts = r.json()["alerts"]
    assert any("heat" in a.lower() for a in alerts)


def test_invalid_device_token():
    r = client.post(
        "/api/v1/iot/sensor-reading",
        json=SENSOR_PAYLOAD,
        headers={"X-Device-Token": "bad-token", "X-Device-ID": "ESP-SENS-001"},
    )
    assert r.status_code == 403


def test_latest_readings():
    token = get_token("latest@test.com", "latestpa1")
    reg   = register_device(token, "ESP-LATEST-001")
    dt    = reg.json()["device_token"]
    # Send a reading first
    client.post(
        "/api/v1/iot/sensor-reading",
        json={**SENSOR_PAYLOAD, "device_id": "ESP-LATEST-001"},
        headers={"X-Device-Token": dt, "X-Device-ID": "ESP-LATEST-001"},
    )
    r = client.get("/api/v1/iot/latest",
                   headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    data = r.json()
    assert any(d["device_id"] == "ESP-LATEST-001" for d in data)


# ── Alert service unit tests ───────────────────────────────────────────────────
def test_alert_service_drought():
    from app.services.alert_service import evaluate_alerts
    result = evaluate_alerts("test-dev", 28, 60, 15.0, 30000, True)
    assert result.drought is True

def test_alert_service_frost():
    from app.services.alert_service import evaluate_alerts
    result = evaluate_alerts("test-dev", 3.0, 50, 50.0, 20000, True)
    assert result.frost is True

def test_alert_service_nominal():
    from app.services.alert_service import evaluate_alerts
    result = evaluate_alerts("test-dev", 27, 65, 45.0, 40000, True)
    assert result.drought is False
    assert result.heat    is False
    assert result.frost   is False
