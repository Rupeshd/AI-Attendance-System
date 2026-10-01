import os
import cv2
import numpy as np


MODEL_PATH = os.path.join(
    os.path.dirname(__file__),
    "models",
    "face_recognition_sface_2021dec.onnx"
)

KNOWN_FACES_DIR = os.path.join(
    os.path.dirname(__file__),
    "known_faces"
)


# OpenCV SFace recognizer
face_recognizer = cv2.FaceRecognizerSF_create(
    MODEL_PATH,
    ""
)


def align_face(image, face_box, landmarks):
    """
    Align a detected face using SFace facial landmarks.

    face_box:
        [x, y, width, height]

    landmarks:
        5 facial landmark points returned by SFace detector.
    """

    x, y, w, h = face_box

    face = image[y:y + h, x:x + w]

    if face.size == 0:
        return None

    landmarks = np.asarray(
        landmarks,
        dtype=np.float32
    )

    # SFace expects the landmarks in the
    # original image coordinate system.
    aligned = face_recognizer.alignCrop(
        image,
        face_box,
        landmarks
    )

    return aligned


def get_face_embedding(face_image):
    """
    Generate an SFace embedding from an already
    aligned face image.
    """

    if face_image is None or face_image.size == 0:
        return None

    embedding = face_recognizer.feature(
        face_image
    )

    if embedding is None:
        return None

    return np.asarray(
        embedding,
        dtype=np.float32
    )


def cosine_similarity(
    embedding1,
    embedding2
):
    """
    Calculate cosine similarity between
    two SFace embeddings.
    """

    embedding1 = embedding1.reshape(1, -1)
    embedding2 = embedding2.reshape(1, -1)

    return float(
        face_recognizer.match(
            embedding1,
            embedding2,
            cv2.FaceRecognizerSF_FR_COSINE
        )
    )


def recognize_embedding(
    live_embedding,
    database
):
    """
    Compare a live embedding against all
    registered student embeddings.

    Returns:
        best_name
        best_score
    """

    best_name = "Unknown"
    best_score = -1.0

    for student_name, embeddings in database.items():

        for stored_embedding in embeddings:

            score = cosine_similarity(
                live_embedding,
                stored_embedding
            )

            if score > best_score:
                best_score = score
                best_name = student_name

    return best_name, best_score