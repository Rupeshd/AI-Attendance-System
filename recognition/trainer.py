import os
import cv2
import numpy as np
from recognition.face_encoding import KNOWN_FACES_DIR
from camera.image_processing import normalize_face

recognizer = cv2.face.LBPHFaceRecognizer_create()
TRAINER_PATH = os.path.join(os.path.dirname(__file__),
                            "trainer.yml")

def load_training_data():
    faces = []
    labels = []
    label_map = {}
    student_id = 0
    for student_code in sorted(os.listdir(KNOWN_FACES_DIR)):
        student_directory = os.path.join(
            KNOWN_FACES_DIR,
            student_code
        )
        if not os.path.isdir(student_directory):
            continue
        student_id += 1
        label_map[student_id] = student_code
        for image_name in os.listdir(student_directory):
            if not image_name.lower().endswith(".jpg"):
                continue

            image_path = os.path.join(
                student_directory,
                image_name
                )

            image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

            if image is None:
                continue

            faces.append(normalize_face(image))
            labels.append(student_id)
    return faces, np.array(labels), label_map

def train_model():
    faces, labels, label_map = load_training_data()

    if not faces:
        raise ValueError("No trainning images found")

    if len(faces) != len(labels): 
        raise ValueError("Training Images and labels are inconsistent")

    recognizer.train(faces, labels)
    recognizer.write(TRAINER_PATH)
    return len(faces), label_map

if __name__ =="__main__":
    count, label_map = train_model()
    print(f"Training completed: {count} images")
    print("Label map:",label_map)