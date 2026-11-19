import cv2
import os
import numpy as np


# ============================================================
# PATHS
# ============================================================

BASE_DIR = os.path.dirname(__file__)

MODEL_DIR = os.path.join(
    BASE_DIR,
    "models"
)

KNOWN_FACES_DIR = os.path.join(
    BASE_DIR,
    "known_faces"
)

SFACE_MODEL_PATH = os.path.join(
    MODEL_DIR,
    "face_recognition_sface_2021dec.onnx"
)

YUNET_MODEL_PATH = os.path.join(
    MODEL_DIR,
    "face_detection_yunet_2023mar.onnx"
)


# ============================================================
# SETTINGS
# ============================================================

# Provisional threshold from our validation test.
# Higher SFace cosine similarity = better match.
RECOGNITION_THRESHOLD = 0.5744


# ============================================================
# LOAD MODELS
# ============================================================

if not os.path.exists(SFACE_MODEL_PATH):
    raise FileNotFoundError(
        f"SFace model not found:\n{SFACE_MODEL_PATH}"
    )

if not os.path.exists(YUNET_MODEL_PATH):
    raise FileNotFoundError(
        f"YuNet model not found:\n{YUNET_MODEL_PATH}"
    )


face_recognizer = cv2.FaceRecognizerSF_create(
    SFACE_MODEL_PATH,
    ""
)


face_detector = cv2.FaceDetectorYN.create(
    YUNET_MODEL_PATH,
    "",
    (320, 320),
    0.6,
    0.3,
    5000
)


# ============================================================
# DETECTOR
# ============================================================

def detect_faces_sface(image):
    """
    Detect faces using YuNet.

    Returns:
        list of YuNet face detections.
    """

    if image is None or image.size == 0:
        return []

    height, width = image.shape[:2]

    face_detector.setInputSize(
        (width, height)
    )

    _, faces = face_detector.detect(
        image
    )

    if faces is None:
        return []

    return faces


# ============================================================
# ALIGNMENT
# ============================================================

def align_face(image, face):
    """
    Align a detected face using SFace alignment.
    """

    if image is None:
        return None

    if face is None:
        return None

    try:

        aligned = face_recognizer.alignCrop(
            image,
            face
        )

        return aligned

    except Exception:
        return None


# ============================================================
# EMBEDDING
# ============================================================

def get_face_embedding(face_image):
    """
    Extract a 128-dimensional SFace embedding.
    """

    if face_image is None:
        return None

    if face_image.size == 0:
        return None

    try:

        embedding = face_recognizer.feature(
            face_image
        )

        if embedding is None:
            return None

        return np.asarray(
            embedding,
            dtype=np.float32
        )

    except Exception:
        return None


# ============================================================
# COSINE SIMILARITY
# ============================================================

def cosine_similarity(
    embedding1,
    embedding2
):
    """
    Calculate SFace cosine similarity.

    Higher = more similar.
    """

    embedding1 = embedding1.reshape(
        1,
        -1
    )

    embedding2 = embedding2.reshape(
        1,
        -1
    )

    return float(
        face_recognizer.match(
            embedding1,
            embedding2,
            cv2.FaceRecognizerSF_FR_COSINE
        )
    )


# ============================================================
# BUILD KNOWN FACE DATABASE
# ============================================================

def build_known_face_database():
    """
    Build SFace embeddings from all registered students.

    Returns:

        {
            "RUP001": [embedding1, embedding2, ...],
            "SAM001": [...],
            ...
        }
    """

    database = {}

    if not os.path.exists(KNOWN_FACES_DIR):
        print(
            "Known faces directory not found:"
        )
        print(
            KNOWN_FACES_DIR
        )
        return database

    student_names = sorted(
        os.listdir(
            KNOWN_FACES_DIR
        )
    )

    for student_name in student_names:

        student_dir = os.path.join(
            KNOWN_FACES_DIR,
            student_name
        )

        if not os.path.isdir(
            student_dir
        ):
            continue

        embeddings = []

        image_names = sorted(
            os.listdir(
                student_dir
            )
        )

        for image_name in image_names:

            image_path = os.path.join(
                student_dir,
                image_name
            )

            image = cv2.imread(
                image_path
            )

            if image is None:
                continue

            faces = detect_faces_sface(
                image
            )

            if len(faces) == 0:
                continue

            
            # New browser-registration samples are already
            # aligned by SFace and saved as 112x112 images.
            if image.shape[:2] == (112, 112):
                aligned = image

            else:
                # Compatibility with older face samples.
                faces = detect_faces_sface(image)

                if len(faces) == 0:
                    continue

                face = max(
                    faces,
                    key=lambda item: item[2] * item[3]
                )

                aligned = align_face(
                    image,
                    face
                )

                if aligned is None:
                    continue

            embedding = get_face_embedding(
                aligned
            )

            if embedding is None:
                continue

            embeddings.append(
                embedding
            )

        database[
            student_name
        ] = embeddings

        print(
            f"{student_name}: "
            f"{len(embeddings)} embeddings"
        )

    return database


# ============================================================
# LOAD KNOWN FACE DATABASE
# ============================================================

known_face_database = (
    build_known_face_database()
)


def reload_known_face_database():
    """
    Rebuild the SFace database after student registration.

    Update the existing dictionary in place so modules
    that imported known_face_database keep the same reference.
    """

    rebuilt_database = build_known_face_database()

    known_face_database.clear()
    known_face_database.update(rebuilt_database)

    total_embeddings = sum(
        len(embeddings)
        for embeddings in known_face_database.values()
    )

    print(
        f"[SFace] Database refreshed: "
        f"{len(known_face_database)} students, "
        f"{total_embeddings} embeddings"
    )

    return known_face_database


# ============================================================
# RECOGNIZE EMBEDDING
# ============================================================

def recognize_embedding(
    live_embedding
):
    """
    Compare one live embedding against
    every registered student's embeddings.

    Returns:

        student_code
        best_similarity
    """

    if live_embedding is None:
        return None, 0.0

    best_student = None
    best_score = -1.0

    for (
        student_code,
        embeddings
    ) in known_face_database.items():

        student_best_score = -1.0

        for stored_embedding in embeddings:

            score = cosine_similarity(
                live_embedding,
                stored_embedding
            )
            if score > student_best_score:
                student_best_score=score

            if score > best_score:
                best_score = score
                best_student = student_code

            print(
                f"[SFace DEBUG] {student_code} "
                f"best similarity = {student_best_score:.4f}"
                    )

            

    # No registered faces available.
    if best_student is None:
        return None, 0.0

    print(
    f"[SFace DEBUG] Best student: {best_student}, "
    f"Similarity: {best_score:.4f}, "
    f"Threshold: {RECOGNITION_THRESHOLD:.4f}, "
    f"Students in DB: {len(known_face_database)}, "
    f"Total embeddings: "
    f"{sum(len(v) for v in known_face_database.values())}"
)

    # Reject below threshold.
    if best_score < RECOGNITION_THRESHOLD:
        return None, best_score

    return (
        best_student,
        best_score
    )


# ============================================================
# RECOGNIZE ONE FACE IMAGE
# ============================================================

def recognize_face(face_image):
    """
    Compatibility function for the existing
    attendance code.

    Input:
        BGR camera frame.

    Returns:
        student_code, similarity
    """

    if face_image is None:
        return None, 0.0

    if face_image.size == 0:
        return None, 0.0

    faces = detect_faces_sface(
        face_image
    )

    if len(faces) == 0:
        return None, 0.0

    # Use the largest detected face.
    face = max(
        faces,
        key=lambda item:
        item[2] * item[3]
    )

    aligned = align_face(
        face_image,
        face
    )

    if aligned is None:
        return None, 0.0

    embedding = get_face_embedding(
        aligned
    )

    if embedding is None:
        return None, 0.0

    return recognize_embedding(
        embedding
    )


# ============================================================
# RECOGNIZE ALL FACES IN A FRAME
# ============================================================

def recognize_faces_in_frame(frame):
    """
    Detect and recognize ALL faces in a frame.

    This is the function that the attendance
    camera should use.

    Returns:

        [
            {
                "student_code": "RUP001",
                "confidence": 0.85,
                "box": (x, y, w, h)
            },
            ...
        ]
    """

    results = []

    if frame is None:
        return results

    faces = detect_faces_sface(
        frame
    )

    for face in faces:

        x = int(face[0])
        y = int(face[1])
        w = int(face[2])
        h = int(face[3])

        aligned = align_face(
            frame,
            face
        )

        if aligned is None:
            continue

        embedding = get_face_embedding(
            aligned
        )

        if embedding is None:
            continue

        student_code, score = (
            recognize_embedding(
                embedding
            )
        )

        results.append({
            "student_code": student_code,
            "confidence": float(score),
            "box": (
                x,
                y,
                w,
                h
            )
        })

    return results





# ============================================================
# INFORMATION
# ============================================================

print(
    "SFace recognition system loaded."
)

print(
    f"Registered students: "
    f"{len(known_face_database)}"
)

print(
    f"Recognition threshold: "
    f"{RECOGNITION_THRESHOLD}"
)