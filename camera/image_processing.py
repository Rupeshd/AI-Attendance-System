import cv2
import numpy as np


face_detector = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)


def convert_to_grayscale(frame):
    return cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)


def detect_faces(gray_frame):
    faces = face_detector.detectMultiScale(
        gray_frame,
        scaleFactor=1.1,
        minNeighbors=6,
        minSize=(60, 60)
    )

    return faces


def extract_face_region(gray_frame, x, y, w, h, margin_ratio=0.20):
    """
    Extract a slightly expanded face region.

    The same crop strategy should be used during:
    - registration
    - training
    - live recognition

    This reduces recognition changes caused by small Haar
    detection box movements.
    """

    frame_height, frame_width = gray_frame.shape[:2]

    margin_x = int(w * margin_ratio)
    margin_y = int(h * margin_ratio)

    x1 = max(0, x - margin_x)
    y1 = max(0, y - margin_y)

    x2 = min(frame_width, x + w + margin_x)
    y2 = min(frame_height, y + h + margin_y)

    face = gray_frame[y1:y2, x1:x2]

    return face



def normalize_face(face):
    """
    Normalize a detected face without stretching it.

    1. Convert the face crop to a square using padding.
    2. Resize to a consistent 160x160 image.
    3. Apply histogram equalization.
    """

    height, width = face.shape[:2]

    # Make the crop square without stretching the face
    size = max(height, width)

    padded = np.zeros((size, size), dtype=np.uint8)

    y_offset = (size - height) // 2
    x_offset = (size - width) // 2

    padded[
        y_offset:y_offset + height,
        x_offset:x_offset + width
    ] = face

    # Resize every face to the same dimensions
    face = cv2.resize(
        padded,
        (160, 160),
        interpolation=cv2.INTER_AREA
    )

    # Normalize lighting/contrast
    face = cv2.equalizeHist(face)

    return face