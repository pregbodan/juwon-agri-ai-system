"""
Unit + integration tests.
Run: pytest tests/ -v
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db
from app.services.compliance_engine import ComplianceEngine, ComplianceStatus

# ── In-memory SQLite for tests ─────────────────────────────────────────────────
TEST_DB_URL = "sqlite:///./test.db"
engine_test = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine_test)
Base.metadata.create_all(bind=engine_test)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


# ── Helpers ───────────────────────────────────────────────────────────────────

def register_and_login(email="farmer@test.com", password="testpass1"):
    client.post("/api/v1/auth/register", json={
        "email": email, "full_name": "Test Farmer", "password": password
    })
    r = client.post("/api/v1/auth/login",
                    data={"username": email, "password": password})
    return r.json()["access_token"]


# ── Auth tests ────────────────────────────────────────────────────────────────

def test_register():
    r = client.post("/api/v1/auth/register", json={
        "email": "new@test.com", "full_name": "New User", "password": "securepass1"
    })
    assert r.status_code == 201
    assert r.json()["email"] == "new@test.com"


def test_login():
    client.post("/api/v1/auth/register", json={
        "email": "login@test.com", "full_name": "Login User", "password": "loginpass1"
    })
    r = client.post("/api/v1/auth/login",
                    data={"username": "login@test.com", "password": "loginpass1"})
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_me():
    token = register_and_login("me@test.com", "mepass123")
    r = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == "me@test.com"


# ── Compliance tests ──────────────────────────────────────────────────────────

def test_compliance_engine_approved():
    engine = ComplianceEngine()
    result = engine.validate("NPK 15-15-15", "fertilizer")
    assert result["status"] == ComplianceStatus.APPROVED


def test_compliance_engine_banned():
    engine = ComplianceEngine()
    result = engine.validate("DDT", "insecticide")
    assert result["status"] == ComplianceStatus.BANNED
    assert result["alternative"] is not None


def test_compliance_engine_restricted():
    engine = ComplianceEngine()
    result = engine.validate("Chlorpyrifos 48 EC", "pesticide")
    assert result["status"] == ComplianceStatus.RESTRICTED


def test_compliance_endpoint():
    token = register_and_login("comp@test.com", "comppass1")
    r = client.post("/api/v1/compliance/check",
                    json={"substance": "DDT", "substance_type": "insecticide"},
                    headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["status"] == "Banned"


# ── Fertilizer tests ──────────────────────────────────────────────────────────

SOIL_PAYLOAD = {
    "ph": 6.5, "nitrogen": 45, "phosphorus": 30,
    "potassium": 60, "moisture": 42, "temperature": 28,
    "crop_type": "maize"
}


def test_fertilizer_recommendation():
    token = register_and_login("fert@test.com", "fertpass1")
    r = client.post("/api/v1/fertilizer/recommend",
                    json=SOIL_PAYLOAD,
                    headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    body = r.json()
    assert "fertilizer_type"  in body
    assert "dosage_kg_per_ha" in body
    assert "compliance_status" in body
    assert "confidence_score" in body
    assert body["compliance_status"] in ("Approved", "Requires Verification")


def test_soil_input_validation():
    token = register_and_login("val@test.com", "valpass12")
    bad_payload = {**SOIL_PAYLOAD, "ph": 15}  # Invalid pH
    r = client.post("/api/v1/fertilizer/recommend",
                    json=bad_payload,
                    headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 422


# ── Health test ───────────────────────────────────────────────────────────────

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"
