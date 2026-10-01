import cv2

from recognition.face_recognition import (
    known_face_database,
    recognize_embedding
)

print("SFace database loaded.")

print()
print("Students found:")

for student, embeddings in known_face_database.items():
    print(
        f"{student}: {len(embeddings)} embeddings"
    )

live = cv2.imread(
    "debug_live_face.jpg"
)

if live is None:
    raise FileNotFoundError(
        "debug_live_face.jpg not found"
    )

print()
print("Generating live embedding...")

# The current recognition module expects
# an already extracted/aligned embedding.
#
# For this compatibility test, use the same
# YuNet + SFace pipeline as the production system.
from recognition.face_recognition import (
    get_face_embedding
)

live_embedding = get_face_embedding(live)

if live_embedding is None:
    raise RuntimeError(
        "Could not generate live embedding"
    )

student_code, score = recognize_embedding(
    live_embedding
)

print()
print("SFACE RESULT")
print("Prediction:", student_code)
print("Cosine similarity:", score)