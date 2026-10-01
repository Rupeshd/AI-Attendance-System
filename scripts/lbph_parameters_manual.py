import cv2
import os
import numpy as np

from recognition.trainer import load_training_data

LIVE_IMAGE = "debug_live_face.jpg"

live = cv2.imread(LIVE_IMAGE, cv2.IMREAD_GRAYSCALE)

if live is None:
    raise FileNotFoundError(LIVE_IMAGE)

faces, labels, label_map = load_training_data()

print("Training images:", len(faces))
print("Live image:", live.shape)
print()
print("Testing LBPH configurations...")
print()

configs = [
    {
        "radius": 1,
        "neighbors": 8,
        "grid_x": 8,
        "grid_y": 8,
    },
    {
        "radius": 2,
        "neighbors": 8,
        "grid_x": 8,
        "grid_y": 8,
    },
    {
        "radius": 1,
        "neighbors": 16,
        "grid_x": 8,
        "grid_y": 8,
    },
    {
        "radius": 2,
        "neighbors": 16,
        "grid_x": 8,
        "grid_y": 8,
    },
    {
        "radius": 1,
        "neighbors": 8,
        "grid_x": 12,
        "grid_y": 12,
    },
    {
        "radius": 2,
        "neighbors": 8,
        "grid_x": 12,
        "grid_y": 12,
    },
]

for config in configs:

    recognizer = cv2.face.LBPHFaceRecognizer_create(
        radius=config["radius"],
        neighbors=config["neighbors"],
        grid_x=config["grid_x"],
        grid_y=config["grid_y"],
    )

    recognizer.train(faces, labels)

    label, distance = recognizer.predict(live)

    name = label_map.get(label, "Unknown")

    print(
        f"radius={config['radius']} "
        f"neighbors={config['neighbors']} "
        f"grid={config['grid_x']}x{config['grid_y']}"
    )

    print(
        f"    prediction={name} "
        f"distance={distance:.2f}"
    )

    print()