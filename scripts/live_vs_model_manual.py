import cv2
import os

from recognition.trainer import TRAINER_PATH, load_training_data

recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.read(TRAINER_PATH)

_, _, label_map = load_training_data()

live = cv2.imread("debug_live_face.jpg", cv2.IMREAD_GRAYSCALE)

if live is None:
    raise FileNotFoundError("debug_live_face.jpg not found")

print("Live image shape:", live.shape)

label, distance = recognizer.predict(live)

print()
print("LIVE RESULT")
print("Predicted:", label_map.get(label, "Unknown"))
print("Distance:", distance)

print()
print("Closest training images:")

results = []

root = "recognition/known_faces"

for student in os.listdir(root):
    student_dir = os.path.join(root, student)

    if not os.path.isdir(student_dir):
        continue

    for filename in os.listdir(student_dir):
        if not filename.lower().endswith(".jpg"):
            continue

        path = os.path.join(student_dir, filename)
        image = cv2.imread(path, cv2.IMREAD_GRAYSCALE)

        if image is None:
            continue

        # IMPORTANT:
        # Training images are already normalized.
        label, distance = recognizer.predict(image)

        results.append(
            (distance, student, filename, label_map.get(label))
        )

results.sort()

for distance, actual, filename, predicted in results[:15]:
    print(
        f"{distance:7.2f} | "
        f"actual={actual:8s} | "
        f"predicted={predicted:8s} | "
        f"{filename}"
    )