import cv2
import numpy as np

from recognition.sface_recognition import (
    face_recognizer,
    cosine_similarity,
    get_face_embedding,
    recognize_embedding,
)


YUNET_MODEL = (
    "recognition/models/"
    "face_detection_yunet_2023mar.onnx"
)

LIVE_IMAGE = "debug_live_face.jpg"


# --------------------------------------------------
# Load YuNet face detector
# --------------------------------------------------

detector = cv2.FaceDetectorYN.create(
    YUNET_MODEL,
    "",
    (320, 320),
    0.6,
    0.3,
    5000
)


# --------------------------------------------------
# Load live image
# --------------------------------------------------

image = cv2.imread(LIVE_IMAGE)

if image is None:
    raise FileNotFoundError(
        f"Could not read {LIVE_IMAGE}"
    )


height, width = image.shape[:2]

detector.setInputSize(
    (width, height)
)


# --------------------------------------------------
# Detect face + landmarks
# --------------------------------------------------

_, faces = detector.detect(image)

if faces is None or len(faces) == 0:
    raise RuntimeError(
        "YuNet did not detect a face"
    )


print("Faces detected:", len(faces))


# Use the largest detected face
face = max(
    faces,
    key=lambda f: f[2] * f[3]
)


x, y, w, h = face[:4]

print(
    f"Face box: "
    f"x={int(x)}, "
    f"y={int(y)}, "
    f"w={int(w)}, "
    f"h={int(h)}"
)


# YuNet returns:
#
# x, y, w, h,
# right_eye_x, right_eye_y,
# left_eye_x, left_eye_y,
# nose_x, nose_y,
# right_mouth_x, right_mouth_y,
# left_mouth_x, left_mouth_y,
# score
#
# SFace alignCrop expects the entire
# detection row.

aligned = face_recognizer.alignCrop(
    image,
    face
)


if aligned is None:
    raise RuntimeError(
        "SFace alignment failed"
    )


print(
    "Aligned face shape:",
    aligned.shape
)


# --------------------------------------------------
# Generate SFace embedding
# --------------------------------------------------

embedding = get_face_embedding(
    aligned
)

if embedding is None:
    raise RuntimeError(
        "Could not generate SFace embedding"
    )


print(
    "Embedding shape:",
    embedding.shape
)


# --------------------------------------------------
# Build database from existing faces
#
# For this first aligned test, we need to
# generate aligned embeddings for the
# registered images as well.
# --------------------------------------------------

import os


database = {}

known_faces_root = "recognition/known_faces"


for student_name in sorted(
    os.listdir(known_faces_root)
):

    student_dir = os.path.join(
        known_faces_root,
        student_name
    )

    if not os.path.isdir(student_dir):
        continue

    embeddings = []

    for filename in sorted(
        os.listdir(student_dir)
    ):

        if not filename.lower().endswith(
            (".jpg", ".jpeg", ".png")
        ):
            continue

        path = os.path.join(
            student_dir,
            filename
        )

        registered_image = cv2.imread(
            path
        )

        if registered_image is None:
            continue

        rh, rw = registered_image.shape[:2]

        detector.setInputSize(
            (rw, rh)
        )

        _, registered_faces = detector.detect(
            registered_image
        )

        if (
            registered_faces is None
            or len(registered_faces) == 0
        ):
            continue

        registered_face = max(
            registered_faces,
            key=lambda f: f[2] * f[3]
        )

        aligned_registered = (
            face_recognizer.alignCrop(
                registered_image,
                registered_face
            )
        )

        registered_embedding = (
            get_face_embedding(
                aligned_registered
            )
        )

        if registered_embedding is not None:
            embeddings.append(
                registered_embedding
            )

    if embeddings:
        database[student_name] = embeddings

    print(
        f"{student_name}: "
        f"{len(embeddings)} aligned embeddings"
    )


# --------------------------------------------------
# Recognize live face
# --------------------------------------------------

name, score = recognize_embedding(
    embedding,
    database
)


print()
print("==============================")
print("ALIGNED SFACE RESULT")
print("==============================")
print("Prediction:", name)
print("Cosine similarity:", score)
print("==============================")