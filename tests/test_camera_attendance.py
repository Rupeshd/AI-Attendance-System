import cv2

from recognition.face_recognition import recognize_face
from camera.camera import open_camera, release_camera
from camera.image_processing import convert_to_grayscale,detect_faces

from attendance.attendance_manager import (
    start_attendance_session,
    record_attendance_by_name,
    end_attendance_session
)

from database.database import get_attendance_for_session

def test_camera_attendance():
    session_id = start_attendance_session()
    print("Attendance session: ", session_id)

    camera = open_camera()
    marked_names = set()

    try:
        while True:
            ret, frame = camera.read()
            if not ret:
                raise RuntimeError("could not read camera frame")
            gray = convert_to_grayscale(frame)
            faces = detect_faces(gray)
            for (x,y,w,h) in faces:
                face = gray[y:y+h, x:x+w]
                name, confidence = recognize_face(face)

                if name is not None: 
                    print(
                        f"Recognized: {name}"
                        f"(Confidence: {confidence:.1f})"

                    )

                    if name not in marked_names:
                        result = record_attendance_by_name(
                            session_id,
                            name
                        )
                        print(
                            f"Attendance recorded for {name}: "
                            f"{result}"
                            )
                        if result:
                            marked_names.add(name)
                cv2.rectangle(
                    frame,
                    (x,y),
                    (x+w, y+h),
                    (0,255,0),
                    2
                )
            cv2.imshow("Camera Attendance Test: ", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q") or key == ord("Q"):
                break
    finally:
        release_camera(camera)
        cv2.destroyAllWindows()

        end_attendance_session(session_id)
    records=get_attendance_for_session(session_id)
    print("\n Final attendance records:")
    for record in records:
        print(dict(record))
    assert len(records)>=1
    

                    
