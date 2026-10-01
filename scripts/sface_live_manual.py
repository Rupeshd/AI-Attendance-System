import os
import cv2
import numpy as np

# ============================================================
# PATHS
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

KNOWN_FACES_DIR = os.path.join(
    BASE_DIR,
    "recognition",
    "known_faces"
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

# Initial threshold ONLY for testing.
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

print("SFace + YuNet loaded.")


# ============================================================
# GET FACE EMBEDDING
# ============================================================

def get_embedding(image):

    height, width = image.shape[:2]

    detector.setInputSize(
        (width, height)
    )

    _, faces = detector.detect(image)

    if faces is None or len(faces) == 0:
        return None, None

    # Largest face.
    face = max(
        faces,
        key=lambda f: f[2] * f[3]
    )

    aligned = face_recognizer.alignCrop(
        image,
        face
    )

    if aligned is None:
        return None, face

    embedding = face_recognizer.feature(
        aligned
    )

    if embedding is None:
        return None, face

    return (
        np.asarray(
            embedding,
            dtype=np.float32
        ),
        face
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

print("\nBuilding registered-face database...\n")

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

        embedding, _ = get_embedding(image)

        if embedding is not None:
            embeddings.append(embedding)

    database[student_name] = embeddings

    print(
        f"{student_name}: "
        f"{len(embeddings)} embeddings"
    )


# ============================================================
# CAMERA
# ============================================================

camera = cv2.VideoCapture(0)

if not camera.isOpened():

    print("\nERROR: Could not open camera.")
    raise SystemExit


print("\n")
print("=" * 70)
print("LIVE SFACE TEST")
print("=" * 70)
print()
print("Registered person -> should get a high score.")
print("Unknown person    -> should get a low score.")
print()
print("Q = quit")
print()


while True:

    success, frame = camera.read()

    if not success:
        print("Could not read camera.")
        break

    embedding, face = get_embedding(frame)

    display = frame.copy()

    if embedding is None:

        cv2.putText(
            display,
            "NO FACE",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 0, 255),
            2
        )

    else:

        x, y, w, h = [
            int(value)
            for value in face[:4]
        ]

        # ----------------------------------------------------
        # Compare against every registered student.
        # Keep the best score for each student.
        # ----------------------------------------------------

        student_scores = {}

        for student_name, embeddings in database.items():

            if not embeddings:
                continue

            best_student_score = -1.0

            for stored_embedding in embeddings:

                score = similarity(
                    embedding,
                    stored_embedding
                )

                if score > best_student_score:
                    best_student_score = score

            student_scores[
                student_name
            ] = best_student_score

        if student_scores:

            # Find best student.
            predicted_student = max(
                student_scores,
                key=student_scores.get
            )

            best_score = student_scores[
                predicted_student
            ]

            # ------------------------------------------------
            # Threshold
            # ------------------------------------------------

            if best_score >= THRESHOLD:

                result = predicted_student
                result_text = (
                    f"KNOWN: {predicted_student}"
                )

                result_color = (
                    0,
                    255,
                    0
                )

            else:

                result = "Unknown"

                result_text = "UNKNOWN"

                result_color = (
                    0,
                    0,
                    255
                )

            # ------------------------------------------------
            # Draw face box
            # ------------------------------------------------

            cv2.rectangle(
                display,
                (x, y),
                (x + w, y + h),
                result_color,
                2
            )

            cv2.putText(
                display,
                result_text,
                (x, max(30, y - 35)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                result_color,
                2
            )

            cv2.putText(
                display,
                f"Best score: {best_score:.3f}",
                (x, max(55, y - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                result_color,
                2
            )

            # ------------------------------------------------
            # Show every student's score.
            # ------------------------------------------------

            text_y = 30

            for student_name in sorted(
                student_scores
            ):

                score = student_scores[
                    student_name
                ]

                cv2.putText(
                    display,
                    f"{student_name}: {score:.3f}",
                    (20, text_y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (255, 255, 255),
                    1
                )

                text_y += 25

    cv2.imshow(
        "Live SFace Test",
        display
    )

    key = cv2.waitKey(1) & 0xFF

    if key == ord("q"):
        break


camera.release()
cv2.destroyAllWindows()

print("\nLive SFace test finished.")