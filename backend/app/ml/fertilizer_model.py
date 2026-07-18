import numpy as np
import pickle
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

MODEL_PATH   = Path(__file__).parent.parent.parent / "models_store" / "fertilizer_rf.pkl"
ENCODER_PATH = Path(__file__).parent.parent.parent / "models_store" / "fertilizer_label_encoder.pkl"

FEATURE_NAMES = ["ph", "nitrogen", "phosphorus", "potassium", "moisture", "temperature", "crop_encoded"]

DOSAGE_BASE: dict[str, float] = {
    "NPK 15-15-15": 200, "Urea": 150, "SSP": 100,
    "MOP": 120,          "CAN": 180,  "DAP": 130,
    "Ammonium Sulphate": 160, "Triple Superphosphate": 110,
}

SCHEDULES: dict[str, list[str]] = {
    "maize":   ["Apply at planting (basal)", "Top-dress at 4 WAP", "Top-dress at 8 WAP"],
    "rice":    ["Basal at transplanting", "Top-dress at tillering (3 WAP)", "Panicle initiation (6 WAP)"],
    "cassava": ["Apply at planting", "Side-dress at 3 months"],
    "yam":     ["Apply at mounding", "Top-dress at sprouting"],
    "tomato":  ["Pre-planting incorporation", "First fruit set", "Fruit development stage"],
    "soybean": ["Apply at planting", "Foliar at flowering"],
    "wheat":   ["Pre-planting", "Top-dress at tillering", "Boot stage"],
    "millet":  ["Apply at planting", "Top-dress at 5 WAP"],
}


class FertilizerModel:
    def __init__(self):
        self.model = None
        self.crop_encoder = None
        self.fert_encoder = None
        self._load()

    def _load(self):
        try:
            if MODEL_PATH.exists() and ENCODER_PATH.exists():
                with open(MODEL_PATH, "rb") as f:
                    self.model = pickle.load(f)
                with open(ENCODER_PATH, "rb") as f:
                    encoders = pickle.load(f)
                    self.crop_encoder = encoders.get("crop")
                    self.fert_encoder = encoders.get("fertilizer")
                logger.info("Fertilizer model loaded from %s", MODEL_PATH)
            else:
                logger.warning("Fertilizer model not found — using rule-based fallback")
        except Exception as e:
            logger.error("Failed to load fertilizer model: %s", e)

    def predict(self, soil: dict) -> dict:
        if self.model is None:
            return self._rule_based(soil)

        try:
            crop_enc = self.crop_encoder.transform([soil["crop_type"]])[0]
            X = np.array([[
                soil["ph"], soil["nitrogen"], soil["phosphorus"],
                soil["potassium"], soil["moisture"], soil["temperature"],
                crop_enc
            ]])
            pred_enc   = self.model.predict(X)[0]
            probs      = self.model.predict_proba(X)[0]
            confidence = float(np.max(probs))
            fert_name  = self.fert_encoder.inverse_transform([pred_enc])[0]
            xai        = self._shap_explanation(X)
        except Exception as e:
            logger.error("Prediction error: %s", e)
            return self._rule_based(soil)

        return {
            "fertilizer_type": fert_name,
            "confidence_score": round(confidence, 3),
            "explanation":      self._build_explanation(xai, soil),
            "xai_features":    xai,
            "dosage":           self._dosage(fert_name, soil),
            "schedule":         SCHEDULES.get(soil["crop_type"], ["Apply as directed"]),
        }

    def _shap_explanation(self, X: np.ndarray) -> list[dict]:
        try:
            import shap
            explainer = shap.TreeExplainer(self.model)
            sv = explainer.shap_values(X)
            vals = sv[0] if isinstance(sv, list) else sv[0]
            pairs = sorted(zip(FEATURE_NAMES, np.abs(vals)), key=lambda x: x[1], reverse=True)
            return [{"feature": f, "importance": round(float(v), 4)} for f, v in pairs[:5]]
        except Exception:
            return [{"feature": f, "importance": 0.0} for f in FEATURE_NAMES[:5]]

    def _build_explanation(self, xai: list[dict], soil: dict) -> str:
        top = xai[:3]
        readable = {
            "ph": f"soil pH of {soil['ph']}",
            "nitrogen": f"nitrogen at {soil['nitrogen']} kg/ha",
            "phosphorus": f"phosphorus at {soil['phosphorus']} kg/ha",
            "potassium": f"potassium at {soil['potassium']} kg/ha",
            "moisture": f"soil moisture at {soil['moisture']}%",
            "temperature": f"temperature at {soil['temperature']}°C",
            "crop_encoded": f"crop type ({soil['crop_type']})",
        }
        parts = [readable.get(f["feature"], f["feature"]) for f in top]
        return f"Recommendation driven by: {', '.join(parts)}."

    def _dosage(self, fert: str, soil: dict) -> float:
        base  = DOSAGE_BASE.get(fert, 150)
        ph_adj = 1 + abs(soil["ph"] - 6.5) * 0.04
        n_adj  = 1 + max(0, 100 - soil["nitrogen"]) / 1000
        return round(base * ph_adj * n_adj, 1)

    def _rule_based(self, soil: dict) -> dict:
        if soil["nitrogen"] < 40:
            fert = "Urea"
        elif soil["phosphorus"] < 25:
            fert = "SSP"
        elif soil["potassium"] < 30:
            fert = "MOP"
        else:
            fert = "NPK 15-15-15"

        return {
            "fertilizer_type":  fert,
            "confidence_score": 0.72,
            "explanation":      "Rule-based fallback: model not yet trained.",
            "xai_features":    [{"feature": "nitrogen", "importance": 0.5},
                                 {"feature": "ph", "importance": 0.3}],
            "dosage":           self._dosage(fert, soil),
            "schedule":         SCHEDULES.get(soil["crop_type"], ["Apply as directed"]),
        }


fertilizer_model = FertilizerModel()
