import json
import logging
from pathlib import Path
from enum import Enum
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.models import ViolationLog

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent.parent / "regulatory_db" / "nafdac_approved.json"


class ComplianceStatus(str, Enum):
    APPROVED   = "Approved"
    RESTRICTED = "Restricted"
    BANNED     = "Banned"
    UNKNOWN    = "Requires Verification"


class ComplianceEngine:
    def __init__(self):
        self.db = self._load_db()

    def _load_db(self) -> dict:
        if DB_PATH.exists():
            with open(DB_PATH, encoding="utf-8") as f:
                return json.load(f)
        logger.warning("Regulatory DB not found at %s", DB_PATH)
        return {"approved": [], "restricted": [], "banned": []}

    def reload(self):
        self.db = self._load_db()

    def validate(self, substance: str, substance_type: str = "pesticide",
                 db_session: Session = None, farmer_id: int = None) -> dict:
        name = substance.strip().lower()

        for item in self.db.get("approved", []):
            if name in item["name"].lower():
                return {
                    "status":          ComplianceStatus.APPROVED,
                    "substance":       substance,
                    "regulatory_body": item.get("regulatory_body", "NAFDAC"),
                    "reg_number":      item.get("reg_number"),
                    "valid_until":     item.get("valid_until"),
                    "notes":           item.get("notes", ""),
                    "alternative":     None,
                    "reason":          None,
                }

        for item in self.db.get("restricted", []):
            if name in item["name"].lower():
                self._log(substance, "RESTRICTED", db_session, farmer_id)
                alt = self._find_alternative(item.get("category"))
                return {
                    "status":          ComplianceStatus.RESTRICTED,
                    "substance":       substance,
                    "regulatory_body": "NAFDAC / FMARD",
                    "reg_number":      item.get("reg_number"),
                    "reason":          item.get("reason", "Restricted — licensed use only"),
                    "alternative":     alt,
                    "valid_until":     None,
                    "notes":           item.get("notes", ""),
                }

        for item in self.db.get("banned", []):
            if name in item["name"].lower():
                self._log(substance, "BANNED", db_session, farmer_id)
                alt = self._find_alternative(item.get("category"))
                return {
                    "status":          ComplianceStatus.BANNED,
                    "substance":       substance,
                    "regulatory_body": "NAFDAC",
                    "reg_number":      None,
                    "reason":          item.get("reason", "Banned substance"),
                    "alternative":     alt,
                    "valid_until":     None,
                    "notes":           "",
                }

        return {
            "status":          ComplianceStatus.UNKNOWN,
            "substance":       substance,
            "regulatory_body": "NAFDAC",
            "reg_number":      None,
            "reason":          "Not found in regulatory database",
            "alternative":     None,
            "valid_until":     None,
            "notes":           "Consult NAFDAC or a licensed agronomist before use.",
        }

    def _find_alternative(self, category: str) -> str | None:
        if not category:
            return None
        for item in self.db.get("approved", []):
            if item.get("category") == category:
                return item["name"]
        return None

    def _log(self, substance: str, violation_type: str,
             db_session: Session = None, farmer_id: int = None):
        logger.warning("[COMPLIANCE %s] %s", violation_type, substance)
        if db_session:
            entry = ViolationLog(
                substance=substance,
                violation_type=violation_type,
                farmer_id=farmer_id,
            )
            db_session.add(entry)
            db_session.commit()


compliance_engine = ComplianceEngine()
