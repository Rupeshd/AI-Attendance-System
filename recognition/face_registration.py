import cv2
import os
import time

from camera.camera import open_camera, release_camera
from camera.image_processing import convert_to_grayscale, detect_faces
from recognition.face_encoding import get_student_face_directory

def capture_face_samples(student_id, sample_count=20):
    student_directory = get_student_face_directory(student_id)

    camera = open_camera()
    print("Camera object", camera)
    last_saved_time = 0
    capture_interval  = 0.7
    try:
        sample_number = len([
            file_name
            for file_name in os.listdir(student_directory)
            if file_name.lower().endswith(".jpg")
        ])

        new_samples =0
        samples_needed = sample_count - sample_number
        while new_samples< samples_needed:
            ret, frame = camera.read()

            if not ret:
                raise RuntimeError("Could not read camera frame")
            gray = convert_to_grayscale(frame)
            faces = detect_faces(gray)
            for (x,y,w,h) in faces:
                cv2.rectangle(
                    frame,
                    (x,y),
                    (x+w,y+h),
                    (0,255,0),
                    2
                )
            cv2.imshow("face registration",frame)
            key = cv2.waitKey(1) & 0xFF
            if key==ord("q") or key == ord("Q"):
                raise RuntimeError("Face registration cancelled by user")

            if len(faces) ==1 and time.time() - last_saved_time >= capture_interval:
                x,y,w,h = faces[0]
                face = gray[y:y+h, x:x+w]
                sample_number+=1
                new_samples+=1
                file_path = f"{student_directory}/face_{sample_number}.jpg"
                cv2.imwrite(file_path, face)

                last_saved_time = time.time()
                print(f"Face saved: {new_samples}/{samples_needed}")

        return new_samples
    finally:
        release_camera(camera)
        cv2.destroyAllWindows()

def run_registration():
    student_name = input("Enter student name : ").strip()

    if not student_name: 
        print("Student name cannot be empty.")
        return

    student_directory = get_student_face_directory(student_name)
    print("Saving face samples to:", student_directory)
    camera = open_camera()
    print("Camera opened successfully.")
    print("Press Q to quit.")
    saved_count = len([
        file_name
        for file_name in os.listdir(student_directory)
        if file_name.lower().endswith(".jpg")
    ])
    last_saved_time = 0
    capture_interval  = 0.7
    try:
        while True:
            ret, frame = camera.read()
            if not ret: 
                print("Could not read camera frame.")
                break
            gray = convert_to_grayscale(frame)
            faces = detect_faces(gray)
            print("Faces detected:", len(faces))
            for (x, y ,w,h) in faces:
                cv2.rectangle(
                    frame,
                    (x,y),
                    (x+w,y+h),
                    (0,255,0),
                    2
                )

                cv2.putText(
                    frame,
                    "Face detected",
                    (x,y-10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0,255,0),
                    2
                )
                if (len(faces)==1 
                    and saved_count <40
                    and time.time()-last_saved_time >= capture_interval 
                    ):
                    face = gray[y:y+h, x:x+w]
                    sample_number +=1
                    new_samples +=1 
                    file_path = os.path.join(
                        student_directory,
                        f"face_{sample_number}.jpg"
                    )

                    saved = cv2.imwrite(file_path,face)
                    if not saved: 
                        raise RuntimeError("Could not save face image")
                    last_saved_time = time.time()
                    print("Face Saved.",file_path)

                cv2.putText(
                    frame,
                    f"saved: {saved_count}/40",
                    (20,40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0,0,0),
                    2
                )
            cv2.imshow("Student Face Registration", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q") or key== ord("Q"):
                break

            if saved_count >=40:
                print("Registration completed!")
                break
    finally:
        release_camera(camera)
        cv2.destroyAllWindows()

if __name__ == "__main__":
    run_registration()