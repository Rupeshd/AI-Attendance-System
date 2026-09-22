import cv2
from collections import Counter
from recognition.face_recognition import recognize_face
from camera.camera import open_camera, release_camera
from camera.image_processing import convert_to_grayscale, detect_faces

from attendance.attendance_manager import (
    record_attendance_by_student_code
)

def run_camera_attendance(session_id):
    camera = open_camera()
    marked_names_codes = set()
    recognition_history = {}
    cv2.namedWindow("Attendance Camera",cv2.WINDOW_NORMAL)
    try:
        while True:
            ret, frame = camera.read()

            if not ret: 
                raise RuntimeError("Could not read camera frame")

            gray = convert_to_grayscale(frame)
            faces = detect_faces(gray)
            for (x,y,w,h) in faces:
                face = gray[y:y+h, x:x+w]

                student_code,confidence = recognize_face(face)

                if student_code is not None:
                    history = recognition_history.setdefault(
                        student_code,
                        []
                    )
                    history.append(student_code)
                    if len(history)>3:
                        history.pop(0)

                    if len(history) == 3:
                        most_common_student_code, count = Counter(
                            history
                        ).most_common(1)[0]
                        if count == 3 and most_common_student_code not in marked_names_codes:
                            result = record_attendance_by_student_code(
                                session_id,
                                most_common_student_code
                            )
                            if result:
                                marked_names_codes.add(most_common_student_code)
                                recognition_history.pop(most_common_student_code,None)
                        display_name = most_common_student_code
                    else:
                        display_name = student_code
                else:
                    display_name="Unknown"

                cv2.rectangle(
                    frame,
                    (x,y),
                    (x+w, y+h),
                    (0,255,0),
                    2
                )
                cv2.putText(
                    frame,
                    f"{display_name} ({confidence:.1f})",
                    (x,y-10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0,255,0),
                    2
                )
            cv2.imshow("Attendance Camera", frame)
            cv2.setWindowProperty(
                "Attendance Camera",
                cv2.WND_PROP_TOPMOST,
                1
            )
            key = cv2.waitKey(10) & 0xFF
            if key == ord("q") or key == ord("Q"):
                break
    finally:
        release_camera(camera)
        cv2.destroyAllWindows()