import os
import cv2
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

KNOWN_FACES_DIR = os.path.join(
    BASE_DIR,
    "recognition",
    "known_faces"
)

UNKNOWN_DIR = os.path.join(
    BASE_DIR,
    "test_unknown_faces"
)

YUNET_MODEL = os.path.join(
    BASE_DIR,
    "recognition",
    "models",
    "face_detection_yunet_2023mar.onnx"
)

SFACE_MODEL = os.path.join(
    BASE_DIR,
    "recognition",
    "models",
    "face_recognition_sface_2021dec.onnx"
)

# Initial threshold only.
# We will NOT consider this the final attendance threshold yet.
THRESHOLD = 0.5744


# ============================================================
# LOAD MODELS
# ============================================================

detector = cv2.FaceDetectorYN.create(
    YUNET_MODEL,
    "",
    (320, 320),
    0.6,
    0.3,
    5000
)

face_recognizer = cv2.FaceRecognizerSF_create(
    SFACE_MODEL,
    ""
)

print("Models loaded successfully.")


# ============================================================
# GET SFACE EMBEDDING
# ============================================================

def get_embedding(image):

    if image is None:
        return None

    height, width = image.shape[:2]

    detector.setInputSize(
        (width, height)
    )

    _, faces = detector.detect(image)

    if faces is None or len(faces) == 0:
        return None

    # Use largest face.
    face = max(
        faces,
        key=lambda f: f[2] * f[3]
    )

    aligned = face_recognizer.alignCrop(
        image,
        face
    )

    if aligned is None:
        return None

    embedding = face_recognizer.feature(
        aligned
    )

    if embedding is None:
        return None

    return np.asarray(
        embedding,
        dtype=np.float32
    )


# ============================================================
# COSINE SIMILARITY
# ============================================================

def similarity(a, b):

    return float(
        face_recognizer.match(
            a,
            b,
            cv2.FaceRecognizerSF_FR_COSINE
        )
    )


# ============================================================
# BUILD KNOWN DATABASE
# ============================================================

print("\nBuilding known-face database...\n")

database = {}

for student_name in sorted(
    os.listdir(KNOWN_FACES_DIR)
):

    student_dir = os.path.join(
        KNOWN_FACES_DIR,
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

        image = cv2.imread(path)

        embedding = get_embedding(image)

        if embedding is None:
            continue

        embeddings.append(
            embedding
        )

    database[student_name] = embeddings

    print(
        f"{student_name}: "
        f"{len(embeddings)} embeddings"
    )


# ============================================================
# TEST UNKNOWN PEOPLE
# ============================================================

print("\n")
print("=" * 70)
print("UNKNOWN PERSON TEST")
print("=" * 70)

unknown_files = sorted(
    os.listdir(UNKNOWN_DIR)
)

total = 0
rejected = 0
false_accepts = 0
skipped = 0

for filename in unknown_files:

    if not filename.lower().endswith(
        (".jpg", ".jpeg", ".png")
    ):
        continue

    path = os.path.join(
        UNKNOWN_DIR,
        filename
    )

    image = cv2.imread(path)

    embedding = get_embedding(image)

    if embedding is None:

        print(
            f"SKIP  {filename} "
            f"-> no face detected"
        )

        skipped += 1
        continue

    total += 1

    # Find best student.
    best_student = "Unknown"
    best_score = -1.0

    for student_name, embeddings in database.items():

        for stored_embedding in embeddings:

            score = similarity(
                embedding,
                stored_embedding
            )

            if score > best_score:

                best_score = score
                best_student = student_name

    # Apply threshold.
    if best_score >= THRESHOLD:

        result = f"FALSE ACCEPT -> {best_student}"

        false_accepts += 1

    else:

        result = "REJECTED -> Unknown"

        rejected += 1

    print(
        f"{filename:20} "
        f"best={best_student:10} "
        f"score={best_score:.4f} "
        f"{result}"
    )


# ============================================================
# SUMMARY
# ============================================================

print("\n")
print("=" * 70)
print("UNKNOWN TEST SUMMARY")
print("=" * 70)

print(
    f"Usable unknown images : {total}"
)

print(
    f"Rejected correctly     : {rejected}"
)

print(
    f"False accepts          : {false_accepts}"
)

print(
    f"Skipped                : {skipped}"
)

if total > 0:

    rejection_rate = (
        rejected / total
    ) * 100

    print(
        f"Rejection rate         : "
        f"{rejection_rate:.2f}%"
    )

print(
    f"\nThreshold used: {THRESHOLD:.4f}"
)