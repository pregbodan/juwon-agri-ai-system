"""
Fertilizer model training script.

Dataset: Download from Kaggle — "Fertilizer Prediction Dataset"
  https://www.kaggle.com/datasets/gdabhishek/fertilizer-prediction

Place CSV at: backend/data/fertilizer_dataset.csv
Run: python training/train_fertilizer.py
"""

import pandas as pd
import numpy as np
import pickle
import json
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix

OUTPUT_DIR = Path("models_store")
DATA_PATH  = Path("data/fertilizer_dataset.csv")


def generate_synthetic_data(n: int = 2000) -> pd.DataFrame:
    """Generate synthetic training data when real dataset is unavailable."""
    rng = np.random.default_rng(42)
    crops = ["maize", "rice", "cassava", "yam", "tomato", "soybean", "wheat", "millet"]
    ferts = {
        "maize":   "NPK 15-15-15", "rice":    "Urea",
        "cassava": "NPK 15-15-15", "yam":     "NPK 15-15-15",
        "tomato":  "DAP",          "soybean": "SSP",
        "wheat":   "CAN",          "millet":  "Urea",
    }
    rows = []
    for _ in range(n):
        crop = rng.choice(crops)
        row  = {
            "Crop Type":        crop,
            "Temparature":      rng.uniform(18, 38),
            "Humidity":         rng.uniform(30, 90),
            "Moisture":         rng.uniform(20, 80),
            "Soil Type":        rng.integers(0, 5),
            "Nitrogen":         rng.uniform(10, 120),
            "Potassium":        rng.uniform(10, 100),
            "Phosphorous":      rng.uniform(5, 80),
            "ph":               rng.uniform(5.0, 8.0),
            "Fertilizer Name":  ferts[crop],
        }
        rows.append(row)
    return pd.DataFrame(rows)


def train():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if DATA_PATH.exists():
        print(f"Loading dataset from {DATA_PATH}")
        df = pd.read_csv(DATA_PATH)
        # Normalize column names from common dataset variants to the expected names
        col_map = {
            "Recommended_Fertilizer": "Fertilizer Name",
            "Fertilizer_Used_Last_Season": "Fertilizer Used Last Season",
            "Crop_Type": "Crop Type",
            "Temperature": "Temparature",
            "Soil_Moisture": "Moisture",
            "Soil_Type": "Soil Type",
            "Soil_pH": "ph",
            "Nitrogen_Level": "Nitrogen",
            "Phosphorus_Level": "Phosphorous",
            "Potassium_Level": "Potassium",
        }
        df.rename(columns=col_map, inplace=True)
        # If soil type is categorical (e.g. Clay/Silt), encode it to numeric
        if "Soil Type" in df.columns and df["Soil Type"].dtype == object:
            le_soil = LabelEncoder()
            df["soil_type_encoded"] = le_soil.fit_transform(df["Soil Type"].astype(str))
            # keep numeric soil column name consistent with synthetic data expectations
            df["Soil Type"] = df["soil_type_encoded"]
    else:
        print("Real dataset not found — generating synthetic training data...")
        df = generate_synthetic_data(3000)

    # Validate target column exists
    if "Fertilizer Name" not in df.columns:
        raise KeyError(
            "Required target column 'Fertilizer Name' not found in dataset. "
            "Available columns: " + ", ".join(list(df.columns))
        )

    print(f"Dataset: {len(df)} rows, {df['Fertilizer Name'].nunique()} fertilizer classes")

    le_crop = LabelEncoder()
    le_fert = LabelEncoder()
    df["crop_encoded"] = le_crop.fit_transform(df["Crop Type"].str.lower())
    df["fert_encoded"] = le_fert.fit_transform(df["Fertilizer Name"])

    feature_cols = [c for c in ["Temparature", "Humidity", "Moisture", "Soil Type",
                                 "Nitrogen", "Potassium", "Phosphorous", "ph",
                                 "crop_encoded"] if c in df.columns]
    X = df[feature_cols].values
    y = df["fert_encoded"].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    rf = RandomForestClassifier(
        n_estimators=300, max_depth=20, min_samples_split=4,
        min_samples_leaf=2, class_weight="balanced",
        random_state=42, n_jobs=-1,
    )
    rf.fit(X_train, y_train)

    y_pred = rf.predict(X_test)
    acc    = accuracy_score(y_test, y_pred)
    print(f"\nTest accuracy : {acc:.4f}")
    print(classification_report(y_test, y_pred, target_names=le_fert.classes_))

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(rf, X, y, cv=cv, scoring="accuracy")
    print(f"5-fold CV     : {cv_scores.mean():.4f} ± {cv_scores.std():.4f}")

    assert acc >= 0.75, f"Accuracy {acc:.4f} below 75% threshold — retrain with more data."

    with open(OUTPUT_DIR / "fertilizer_rf.pkl", "wb") as f:
        pickle.dump(rf, f)
    with open(OUTPUT_DIR / "fertilizer_label_encoder.pkl", "wb") as f:
        pickle.dump({"crop": le_crop, "fertilizer": le_fert}, f)
    with open(OUTPUT_DIR / "fertilizer_features.json", "w") as f:
        json.dump(feature_cols, f)

    print(f"\nModels saved to {OUTPUT_DIR}/")


if __name__ == "__main__":
    train()
