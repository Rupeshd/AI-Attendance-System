import os
import cv2
import numpy as np

from camera.image_processing import normalize_face
from recognition.trainer import KNOWN_FACES_DIR


LIVE_PATH = r"debug_faces\live_face.jpg"

live = cv2.imread(LIVE_PATH, cv2.IMREAD_GRAYSCALE)

if live is None:
    raise FileNotFoundError(f"Could not load {LIVE_PATH}")

live = normalize_face(live)

results = {}

for student in sorted(os.listdir(KNOWN_FACES_DIR)):

    student_dir = os.path.join(KNOWN_FACES_DIR, student)

    if not os.path.isdir(student_dir):
        continue

    faces = []

    for filename in os.listdir(student_dir):

        if not filename.lower().endswith(".jpg"):
            continue

        path = os.path.join(student_dir, filename)

        image = cv2.imread(path, cv2.IMREAD_GRAYSCALE)

        if image is None:
            continue

        image = normalize_face(image)
        faces.append(image)

    if not faces:
        continue

    labels = np.zeros(len(faces), dtype=np.int32)

    model = cv2.face.LBPHFaceRecognizer_create()

    model.train(faces, labels)

    _, distance = model.predict(live)

    results[student] = distance


print()
print("LIVE FACE VS EACH STUDENT")
print("=" * 40)

for student, distance in sorted(
    results.items(),
    key=lambda item: item[1]
):
    print(f"{student:10} distance: {distance:.2f}")

print("=" * 40)