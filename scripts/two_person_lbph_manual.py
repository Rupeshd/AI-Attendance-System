import cv2
import os
import numpy as np

from recognition.trainer import load_training_data

faces, labels, label_map = load_training_data()

# Keep only RUP001 and sau1077
allowed_names = {"RUP001", "sau1077"}

selected_faces = []
selected_labels = []

for face, label in zip(faces, labels):
    name = label_map[label]

    if name in allowed_names:
        selected_faces.append(face)
        selected_labels.append(label)

selected_labels = np.array(selected_labels)

print("Selected training images:", len(selected_faces))

print("Labels:")
for label in sorted(set(selected_labels)):
    print(label, "=", label_map[label])

live = cv2.imread(
    "debug_live_face.jpg",
    cv2.IMREAD_GRAYSCALE
)

if live is None:
    raise FileNotFoundError("debug_live_face.jpg not found")

configs = [
    (1, 8, 8, 8),
    (2, 8, 8, 8),
]

for radius, neighbors, grid_x, grid_y in configs:

    recognizer = cv2.face.LBPHFaceRecognizer_create(
        radius=radius,
        neighbors=neighbors,
        grid_x=grid_x,
        grid_y=grid_y
    )

    recognizer.train(
        selected_faces,
        selected_labels
    )

    label, distance = recognizer.predict(live)

    print()
    print(
        f"radius={radius}, "
        f"neighbors={neighbors}, "
        f"grid={grid_x}x{grid_y}"
    )

    print("Prediction:", label_map[label])
    print("Distance:", distance)