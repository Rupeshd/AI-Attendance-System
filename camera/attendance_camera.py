import cv2
import numpy as np

from collections import Counter

from recognition.face_recognition import recognize_face

from camera.camera import (
    open_camera,
    release_camera
)

from camera.image_processing import (
    convert_to_grayscale,
    detect_faces
)

from attendance.attendance_manager import (
    record_attendance_by_student_code
)

from database.database import (
    get_student_by_student_id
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


def process_browser_attendance_frame(
    image_bytes,
    session_id,
    marked_names_codes,
    recognition_history
):
    """
    Process one browser webcam frame.

    Multiple faces can be detected in the same frame.
    Each recognized student keeps an independent
    recognition history.

    A student must be recognized consistently across
    three separate frames before attendance is marked.

    Each student is added to recognition history only
    once per frame.
    """

    import numpy as np
    import cv2

    from collections import Counter

    image_array = np.frombuffer(
        image_bytes,
        dtype=np.uint8
    )

    frame = cv2.imdecode(
        image_array,
        cv2.IMREAD_COLOR
    )

    if frame is None:
        raise RuntimeError(
            "Could not decode browser camera frame."
        )

    gray = convert_to_grayscale(frame)

    faces = detect_faces(gray)

    detections = []
    newly_marked = []

    # --------------------------------------------------
    # IMPORTANT:
    # Prevent one student from being added multiple
    # times if the detector returns duplicate/overlapping
    # detections for the same face in one frame.
    # --------------------------------------------------

    students_seen_this_frame = set()

    for (x, y, w, h) in faces:

        face = gray[
            y:y + h,
            x:x + w
        ]

        student_code, confidence = recognize_face(
            face
        )

        # ==================================================
        # UNKNOWN FACE
        # ==================================================

        if student_code is None:

            detections.append({
                "student_code": None,
                "student_name": None,
                "display_name": "Unknown",
                "confidence": round(
                    float(confidence),
                    1
                ),
                "status": "Unknown",
                "box": {
                    "x": int(x),
                    "y": int(y),
                    "width": int(w),
                    "height": int(h)
                }
            })

            continue

        # ==================================================
        # GET STUDENT INFORMATION
        # ==================================================

        student = get_student_by_student_id(
            student_code
        )

        if student is not None:
            student_name = student["name"]
        else:
            student_name = student_code

        # ==================================================
        # DUPLICATE STUDENT IN SAME FRAME
        # ==================================================

        duplicate_in_frame = (
            student_code in students_seen_this_frame
        )

        if not duplicate_in_frame:

            students_seen_this_frame.add(
                student_code
            )

            # ==============================================
            # INDEPENDENT RECOGNITION HISTORY
            # ==============================================

            history = recognition_history.setdefault(
                student_code,
                []
            )

            history.append(student_code)

            # Keep only the last 3 frames.
            if len(history) > 3:
                history.pop(0)

        else:

            # Use the existing history without adding
            # another confirmation for the same frame.
            history = recognition_history.get(
                student_code,
                []
            )

        status = "Recognized"

        # ==================================================
        # THREE-FRAME CONFIRMATION
        # ==================================================

        if len(history) == 3:

            most_common_student_code, count = Counter(
                history
            ).most_common(1)[0]

            # ------------------------------------------------
            # Student has appeared consistently in 3 frames.
            # ------------------------------------------------

            if (
                count == 3
                and most_common_student_code
                not in marked_names_codes
            ):

                result = record_attendance_by_student_code(
                    session_id,
                    most_common_student_code
                )

                if result:

                    marked_names_codes.add(
                        most_common_student_code
                    )

                    recognition_history.pop(
                        most_common_student_code,
                        None
                    )

                    newly_marked.append(
                        most_common_student_code
                    )

                    status = "Present"

            # ------------------------------------------------
            # Already marked earlier in this session.
            # ------------------------------------------------

            elif (
                most_common_student_code
                in marked_names_codes
            ):

                status = "Already Present"

        # ==================================================
        # ADD DETECTION
        # ==================================================

        detections.append({
            "student_code": student_code,
            "student_name": student_name,
            "display_name": student_name,
            "confidence": round(
                float(confidence),
                1
            ),
            "status": status,
            "box": {
                "x": int(x),
                "y": int(y),
                "width": int(w),
                "height": int(h)
            }
        })

    # ======================================================
    # RETURN ALL DETECTIONS
    # ======================================================

    return {
        "detections": detections,
        "newly_marked": newly_marked
    }