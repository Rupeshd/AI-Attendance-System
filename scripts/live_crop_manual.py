import cv2

from recognition.trainer import TRAINER_PATH
from recognition.trainer import load_training_data
from camera.image_processing import normalize_face


recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.read(TRAINER_PATH)

_, _, label_map = load_training_data()

image = cv2.imread(
    "live_face.jpg",
    cv2.IMREAD_GRAYSCALE
)

if image is None:
    raise FileNotFoundError(
        "live_face.jpg not found"
    )

image = normalize_face(image)

label, distance = recognizer.predict(image)

print("Predicted label:", label)
print("Predicted name:", label_map.get(label))
print("Distance:", distance)