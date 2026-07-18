import numpy as np
import io
import json
import logging
import sys
from pathlib import Path
from PIL import Image

logger = logging.getLogger(__name__)

MODEL_PATH   = Path(__file__).parent.parent.parent / "models_store" / "pesticide_cnn.h5"
CLASSES_PATH = Path(__file__).parent.parent.parent / "models_store" / "pest_classes.json"

IMG_SIZE = (224, 224)

PEST_PESTICIDE_MAP: dict[str, dict] = {
    "aphids":           {"pesticide": "Imidacloprid 20 SL",         "sev_thresh": 0.70},
    "armyworm":         {"pesticide": "Lambda-cyhalothrin 5 EC",     "sev_thresh": 0.60},
    "fall armyworm":    {"pesticide": "Lambda-cyhalothrin 5 EC",     "sev_thresh": 0.60},
    "whitefly":         {"pesticide": "Thiamethoxam 25 WG",          "sev_thresh": 0.65},
    "stemborer":        {"pesticide": "Lambda-cyhalothrin 5 EC",     "sev_thresh": 0.75},
    "leaf blight":      {"pesticide": "Mancozeb 80 WP",              "sev_thresh": 0.55},
    "early blight":     {"pesticide": "Mancozeb 80 WP",              "sev_thresh": 0.55},
    "late blight":      {"pesticide": "Metalaxyl + Mancozeb 72 WP",  "sev_thresh": 0.55},
    "root rot":         {"pesticide": "Metalaxyl 35 SD",             "sev_thresh": 0.80},
    "bacterial wilt":   {"pesticide": "Copper Oxychloride 50 WP",    "sev_thresh": 0.70},
    "powdery mildew":   {"pesticide": "Sulfur 80 WP",                "sev_thresh": 0.50},
    "rust":             {"pesticide": "Propiconazole 25 EC",          "sev_thresh": 0.60},
    "spider mites":     {"pesticide": "Abamectin 1.8 EC",            "sev_thresh": 0.65},
    "thrips":           {"pesticide": "Spinosad 480 SC",             "sev_thresh": 0.65},
    "healthy":          {"pesticide": "No treatment required",        "sev_thresh": 1.00},
}

APPLICATION_TIPS: dict[str, str] = {
    "aphids":        "Spray on underside of leaves. Repeat after 7 days if needed.",
    "armyworm":      "Apply in evening when larvae are active. Ensure good coverage.",
    "whitefly":      "Use yellow sticky traps alongside chemical control.",
    "stemborer":     "Apply at whorl stage. Ensure chemical reaches growing point.",
    "leaf blight":   "Remove and destroy infected plant material before spraying.",
    "root rot":      "Drench the soil around the root zone. Improve drainage.",
    "default":       "Apply in early morning or evening to minimise evaporation. Wear PPE.",
}


class PesticideModel:
    def __init__(self):
        self.model  = None
        self.classes: list[str] = []
        self.load_error: str | None = None
        self._load()

    def _load(self):
        try:
            if MODEL_PATH.exists():
                import tensorflow as tf
                self.model = tf.keras.models.load_model(str(MODEL_PATH), compile=False)
                logger.info("Pesticide CNN loaded from %s", MODEL_PATH)
            if CLASSES_PATH.exists():
                with open(CLASSES_PATH) as f:
                    self.classes = json.load(f)
        except Exception as e:
            self.model = None
            self.load_error = str(e)
            logger.error("Failed to load pesticide model: %s", e)

    @property
    def is_ready(self) -> bool:
        return self.model is not None and bool(self.classes)

    def unavailable_reason(self) -> str:
        if not MODEL_PATH.exists():
            return f"Model file not found: {MODEL_PATH}"
        if not CLASSES_PATH.exists():
            return f"Class file not found: {CLASSES_PATH}"
        if self.load_error:
            return self.load_error
        return f"Model is not loaded. Python runtime: {sys.version.split()[0]}"

    def preprocess(self, image_bytes: bytes) -> np.ndarray:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        img = img.resize(IMG_SIZE, Image.LANCZOS)
        arr = np.array(img, dtype=np.float32) / 255.0
        return np.expand_dims(arr, 0)

    def predict(self, image_bytes: bytes) -> dict:
        if not self.is_ready:
            return self._fallback()
        try:
            X      = self.preprocess(image_bytes)
            preds  = self.model.predict(X, verbose=0)[0]
            top_i  = int(np.argmax(preds))
            pest   = self.classes[top_i].replace("_", " ").lower()
            conf   = float(preds[top_i])
            info   = PEST_PESTICIDE_MAP.get(pest, {"pesticide": "Consult agronomist", "sev_thresh": 0.65})
            return {
                "pest_detected":  pest.title(),
                "confidence":     round(conf, 3),
                "severity":       self._severity(conf, info["sev_thresh"]),
                "pesticide":      info["pesticide"],
                "application_tip": APPLICATION_TIPS.get(pest, APPLICATION_TIPS["default"]),
                "top_predictions": self._top_k(preds, 3),
            }
        except Exception as e:
            logger.error("CNN prediction error: %s", e)
            return self._fallback()

    def _severity(self, conf: float, thresh: float) -> str:
        if conf >= thresh + 0.20: return "Severe"
        if conf >= thresh:        return "Moderate"
        return "Mild"

    def _top_k(self, preds: np.ndarray, k: int) -> list[dict]:
        idxs = np.argsort(preds)[::-1][:k]
        return [{"pest": self.classes[i].replace("_", " ").title(),
                 "probability": round(float(preds[i]), 3)} for i in idxs]

    def _fallback(self) -> dict:
        return {
            "pest_detected":  "Unknown",
            "confidence":     0.0,
            "severity":       "Unknown",
            "pesticide":      "Consult a licensed agronomist",
            "application_tip": APPLICATION_TIPS["default"],
            "top_predictions": [],
        }


pesticide_model = PesticideModel()
