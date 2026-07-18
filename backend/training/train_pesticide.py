"""
Pesticide / pest detection CNN training script.

Dataset: PlantVillage — https://www.kaggle.com/datasets/emmarex/plantdisease
  Or: https://github.com/spMohanty/PlantVillage-Dataset

Place images at: backend/data/PlantVillage/<class_name>/*.jpg
Run: python training/train_pesticide.py
"""

import json
import os
from pathlib import Path

import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, Model
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.callbacks import (
    EarlyStopping, ModelCheckpoint, ReduceLROnPlateau, TensorBoard
)
from tensorflow.keras.preprocessing.image import ImageDataGenerator

IMG_SIZE   = (224, 224)
BATCH_SIZE = 32
EPOCHS_HEAD = 15
EPOCHS_FINE = 30
DATA_DIR    = Path("data/PlantVillage")
OUTPUT_DIR  = Path("models_store")


def build_model(num_classes: int) -> Model:
    base = MobileNetV2(weights="imagenet", include_top=False, input_shape=(*IMG_SIZE, 3))
    base.trainable = False

    inputs  = tf.keras.Input(shape=(*IMG_SIZE, 3))
    x       = base(inputs, training=False)
    x       = layers.GlobalAveragePooling2D()(x)
    x       = layers.Dense(512, activation="relu")(x)
    x       = layers.BatchNormalization()(x)
    x       = layers.Dropout(0.4)(x)
    x       = layers.Dense(256, activation="relu")(x)
    x       = layers.Dropout(0.3)(x)
    outputs = layers.Dense(num_classes, activation="softmax")(x)

    return Model(inputs, outputs), base


def train():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if not DATA_DIR.exists():
        print("PlantVillage dataset not found at data/PlantVillage/")
        print("Download from Kaggle and extract to backend/data/PlantVillage/")
        print("Creating dummy model structure for testing...")
        _create_dummy_model()
        return

    aug = ImageDataGenerator(
        rescale=1.0 / 255,
        rotation_range=25,
        width_shift_range=0.15,
        height_shift_range=0.15,
        shear_range=0.1,
        zoom_range=0.2,
        horizontal_flip=True,
        brightness_range=[0.8, 1.2],
        fill_mode="nearest",
        validation_split=0.20,
    )
    val_aug = ImageDataGenerator(rescale=1.0 / 255, validation_split=0.20)

    train_ds = aug.flow_from_directory(
        DATA_DIR, target_size=IMG_SIZE, batch_size=BATCH_SIZE,
        subset="training", shuffle=True,
    )
    val_ds = val_aug.flow_from_directory(
        DATA_DIR, target_size=IMG_SIZE, batch_size=BATCH_SIZE,
        subset="validation", shuffle=False,
    )

    num_classes = len(train_ds.class_indices)
    print(f"Classes: {num_classes}")

    model, base = build_model(num_classes)
    model.compile(
        optimizer=tf.keras.optimizers.Adam(1e-3),
        loss="categorical_crossentropy",
        metrics=["accuracy", tf.keras.metrics.Precision(), tf.keras.metrics.Recall()],
    )
    model.summary()

    callbacks = [
        EarlyStopping(patience=5, restore_best_weights=True, monitor="val_accuracy"),
        ReduceLROnPlateau(factor=0.5, patience=3, min_lr=1e-6, monitor="val_accuracy"),
        ModelCheckpoint(str(OUTPUT_DIR / "pesticide_cnn.h5"), save_best_only=True,
                        monitor="val_accuracy", verbose=1),
    ]

    print("\n=== Phase 1: Training head layers ===")
    model.fit(train_ds, validation_data=val_ds, epochs=EPOCHS_HEAD, callbacks=callbacks)

    print("\n=== Phase 2: Fine-tuning top layers ===")
    base.trainable = True
    for layer in base.layers[:-40]:
        layer.trainable = False

    model.compile(
        optimizer=tf.keras.optimizers.Adam(1e-5),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )
    model.fit(train_ds, validation_data=val_ds, epochs=EPOCHS_FINE, callbacks=callbacks)

    val_loss, val_acc, *_ = model.evaluate(val_ds)
    print(f"\nFinal val accuracy: {val_acc:.4f}")
    assert val_acc >= 0.75, f"Val accuracy {val_acc:.4f} below 75% target."

    class_map = {v: k for k, v in train_ds.class_indices.items()}
    classes   = [class_map[i].replace("___", " ").replace("_", " ").lower()
                 for i in range(num_classes)]
    with open(OUTPUT_DIR / "pest_classes.json", "w") as f:
        json.dump(classes, f, indent=2)

    print(f"CNN + class map saved to {OUTPUT_DIR}/")


def _create_dummy_model():
    """Create a placeholder model so the app starts without real training data."""
    dummy = tf.keras.Sequential([
        tf.keras.layers.InputLayer(input_shape=(*IMG_SIZE, 3)),
        tf.keras.layers.GlobalAveragePooling2D(),
        tf.keras.layers.Dense(8, activation="softmax"),
    ])
    dummy.compile(optimizer="adam", loss="categorical_crossentropy")
    dummy.save(str(OUTPUT_DIR / "pesticide_cnn.h5"))
    classes = ["aphids", "armyworm", "whitefly", "stemborer",
               "leaf blight", "root rot", "powdery mildew", "healthy"]
    with open(OUTPUT_DIR / "pest_classes.json", "w") as f:
        json.dump(classes, f, indent=2)
    print("Dummy model created — replace with real trained model before production use.")


if __name__ == "__main__":
    train()
