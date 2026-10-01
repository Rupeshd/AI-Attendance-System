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

# ============================================================
# SETTINGS
# ============================================================

# Every 5th image is used for validation.
# The other images are used as the gallery.
VALIDATION_STEP = 5

# ============================================================
# LOAD MODELS
# ============================================================

print("Loading YuNet...")

detector = cv2.FaceDetectorYN.create(
    YUNET_MODEL,
    "",
    (320, 320),
    0.6,
    0.3,
    5000
)

print("Loading SFace...")

face_recognizer = cv2.FaceRecognizerSF_create(
    SFACE_MODEL,
    ""
)

print("Models loaded successfully.\n")


# ============================================================
# DETECT + ALIGN + EMBED
# ============================================================

def get_embedding(image):
    """
    Detect the largest face, align it using YuNet landmarks,
    and generate the SFace embedding.
    """

    if image is None:
        return None

    height, width = image.shape[:2]

    detector.setInputSize((width, height))

    _, faces = detector.detect(image)

    if faces is None or len(faces) == 0:
        return None

    # Pick the largest detected face.
    largest_face = max(
        faces,
        key=lambda face: face[2] * face[3]
    )

    aligned_face = face_recognizer.alignCrop(
        image,
        largest_face
    )

    if aligned_face is None:
        return None

    embedding = face_recognizer.feature(
        aligned_face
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

def cosine_similarity(embedding1, embedding2):

    return float(
        face_recognizer.match(
            embedding1,
            embedding2,
            cv2.FaceRecognizerSF_FR_COSINE
        )
    )


# ============================================================
# LOAD ALL IMAGES
# ============================================================

print("Scanning registered faces...\n")

all_data = {}

for student_name in sorted(
    os.listdir(KNOWN_FACES_DIR)
):

    student_dir = os.path.join(
        KNOWN_FACES_DIR,
        student_name
    )

    if not os.path.isdir(student_dir):
        continue

    images = []

    for filename in sorted(
        os.listdir(student_dir)
    ):

        if not filename.lower().endswith(
            (".jpg", ".jpeg", ".png")
        ):
            continue

        image_path = os.path.join(
            student_dir,
            filename
        )

        image = cv2.imread(image_path)

        embedding = get_embedding(image)

        if embedding is None:

            print(
                f"[SKIP] {student_name}/{filename} "
                f"-> face not detected"
            )

            continue

        images.append(
            {
                "filename": filename,
                "embedding": embedding
            }
        )

    all_data[student_name] = images

    print(
        f"{student_name}: "
        f"{len(images)} usable images"
    )


# ============================================================
# CREATE TRAIN / VALIDATION SPLIT
# ============================================================

gallery = {}
validation = {}

print("\nCreating validation split...\n")

for student_name, images in all_data.items():

    gallery[student_name] = []
    validation[student_name] = []

    for index, item in enumerate(images):

        if index % VALIDATION_STEP == 0:
            validation[student_name].append(item)
        else:
            gallery[student_name].append(item)

    print(
        f"{student_name}: "
        f"gallery={len(gallery[student_name])}, "
        f"validation={len(validation[student_name])}"
    )


# ============================================================
# VALIDATION
# ============================================================

total = 0
correct = 0

genuine_scores = []
impostor_scores = []

results = []

print("\n")
print("=" * 70)
print("SFACE VALIDATION")
print("=" * 70)


for actual_student, validation_images in validation.items():

    for item in validation_images:

        live_embedding = item["embedding"]

        student_best_scores = {}

        # Compare validation image against gallery.
        for student_name, gallery_images in gallery.items():

            scores = []

            for gallery_item in gallery_images:

                score = cosine_similarity(
                    live_embedding,
                    gallery_item["embedding"]
                )

                scores.append(score)

            if scores:
                student_best_scores[student_name] = max(
                    scores
                )

        if not student_best_scores:
            continue

        # Best identity.
        predicted_student = max(
            student_best_scores,
            key=student_best_scores.get
        )

        best_score = student_best_scores[
            predicted_student
        ]

        # Genuine score for the actual student.
        genuine_score = student_best_scores.get(
            actual_student
        )

        # Highest impostor score.
        impostor_scores_for_image = [
            score
            for student, score
            in student_best_scores.items()
            if student != actual_student
        ]

        if impostor_scores_for_image:

            highest_impostor = max(
                impostor_scores_for_image
            )

            impostor_scores.append(
                highest_impostor
            )

        genuine_scores.append(
            genuine_score
        )

        total += 1

        is_correct = (
            predicted_student == actual_student
        )

        if is_correct:
            correct += 1

        results.append(
            (
                actual_student,
                item["filename"],
                predicted_student,
                best_score,
                genuine_score,
                max(impostor_scores_for_image)
                if impostor_scores_for_image
                else None,
                is_correct
            )
        )


# ============================================================
# PRINT INDIVIDUAL RESULTS
# ============================================================

print("\nIndividual validation results:\n")

for (
    actual,
    filename,
    predicted,
    best_score,
    genuine_score,
    highest_impostor,
    is_correct
) in results:

    status = "OK" if is_correct else "WRONG"

    print(
        f"{status:5} "
        f"actual={actual:10} "
        f"predicted={predicted:10} "
        f"score={best_score:.4f} "
        f"genuine={genuine_score:.4f} "
        f"impostor={highest_impostor:.4f} "
        f"{filename}"
    )


# ============================================================
# OVERALL ACCURACY
# ============================================================

print("\n")
print("=" * 70)
print("OVERALL RESULT")
print("=" * 70)

print(
    f"Correct: {correct}/{total}"
)

if total > 0:

    accuracy = (
        correct / total
    ) * 100

    print(
        f"Accuracy: {accuracy:.2f}%"
    )


# ============================================================
# SCORE DISTRIBUTION
# ============================================================

if genuine_scores:

    print("\n")
    print("=" * 70)
    print("GENUINE MATCH SCORES")
    print("=" * 70)

    print(
        f"Minimum : {min(genuine_scores):.4f}"
    )

    print(
        f"Average : {np.mean(genuine_scores):.4f}"
    )

    print(
        f"Maximum : {max(genuine_scores):.4f}"
    )


if impostor_scores:

    print("\n")
    print("=" * 70)
    print("IMPOSTOR MATCH SCORES")
    print("=" * 70)

    print(
        f"Minimum : {min(impostor_scores):.4f}"
    )

    print(
        f"Average : {np.mean(impostor_scores):.4f}"
    )

    print(
        f"Maximum : {max(impostor_scores):.4f}"
    )


# ============================================================
# GAP ANALYSIS
# ============================================================

if genuine_scores and impostor_scores:

    lowest_genuine = min(
        genuine_scores
    )

    highest_impostor = max(
        impostor_scores
    )

    print("\n")
    print("=" * 70)
    print("THRESHOLD ANALYSIS")
    print("=" * 70)

    print(
        f"Lowest genuine score : "
        f"{lowest_genuine:.4f}"
    )

    print(
        f"Highest impostor score: "
        f"{highest_impostor:.4f}"
    )

    print(
        f"Score gap: "
        f"{lowest_genuine - highest_impostor:.4f}"
    )

    if lowest_genuine > highest_impostor:

        suggested_threshold = (
            lowest_genuine +
            highest_impostor
        ) / 2

        print(
            f"\nPossible threshold: "
            f"{suggested_threshold:.4f}"
        )

        print(
            "This is only an initial threshold."
        )

    else:

        print(
            "\nWARNING:"
        )

        print(
            "Genuine and impostor scores overlap."
        )

        print(
            "We need more testing before choosing "
            "an attendance threshold."
        )