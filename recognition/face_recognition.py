import cv2
import os 

from recognition.trainer import TRAINER_PATH
from recognition.trainer import load_training_data
from camera.camera import open_camera,release_camera
from camera.image_processing import (
    convert_to_grayscale,
    detect_faces,
    normalize_face
    )

recognizer = cv2.face.LBPHFaceRecognizer_create()
RECOGNITION_THRESHOLD=70.0
label_map={}

def reload_model():
    global recognizer
    global label_map
    
    if not os.path.exists(TRAINER_PATH):
        print("No trained model found. Registeration is required.")
        return False

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read(TRAINER_PATH)

    _,_, label_map = load_training_data()
reload_model()


from collections import deque
recognition_history = deque(maxlen = 5)


def recognize_face(face):
    label, confidence = recognizer.predict(face)
    name = label_map.get(label)

    
    if confidence>RECOGNITION_THRESHOLD:
        name = None
    return name, confidence

def run_live_recognition():
    camera = open_camera()
    try:
        while True:
            ret, frame = camera.read()
            if not ret: 
                print("could not read camera frame.")
                break
            gray = convert_to_grayscale(frame)
            faces = detect_faces(gray)

            for(x,y,w,h)in faces:
                face = gray[y:y+h, x:x+w]
                face = normalize_face(face)
                name, confidence = recognize_face(face)
                print("prediction:",name,"| confidence:",confidence)

                if name is None:
                    display_name = "Unknown"
                else:
                    display_name = name

                cv2.rectangle(frame,
                              (x,y),
                              (x+w, y+h),
                              (0,255,0),
                              2)
                cv2.putText(frame,
                            f"{display_name} ({confidence:.1f})",
                            (x,y-10),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.7,
                            (0,255,0),
                            2
                            )
            cv2.imshow("Face recognition", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q") or key == ord("Q"):
                break
    finally:
        release_camera(camera)
        cv2.destroyAllWindows()

if __name__ == "__main__":
    run_live_recognition()
