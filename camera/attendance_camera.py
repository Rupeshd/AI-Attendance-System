import cv2

from collections import Counter

from recognition.face_recognition import (
    recognize_faces_in_frame
)

from camera.camera import (
    open_camera,
    release_camera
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

    cv2.namedWindow(
        "Attendance Camera",
        cv2.WINDOW_NORMAL
    )

    try:

        while True:

            ret, frame = camera.read()

            if not ret:
                raise RuntimeError(
                    "Could not read camera frame"
                )

            # ==================================================
            # SFace + YuNet
            # ==================================================

            detections = recognize_faces_in_frame(
                frame
            )

            # Track which students were actually seen
            # in this frame.
            students_seen_this_frame = set()

            for detection in detections:

                student_code = (
                    detection["student_code"]
                )

                confidence = (
                    detection["confidence"]
                )

                x, y, w, h = (
                    detection["box"]
                )

                # ==================================================
                # UNKNOWN
                # ==================================================

                if student_code is None:

                    display_name = "Unknown"

                    cv2.rectangle(
                        frame,
                        (x, y),
                        (x + w, y + h),
                        (0, 0, 255),
                        2
                    )

                    cv2.putText(
                        frame,
                        f"Unknown ({confidence:.3f})",
                        (x, max(25, y - 10)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (0, 0, 255),
                        2
                    )

                    continue

                # ==================================================
                # STUDENT INFORMATION
                # ==================================================

                student = (
                    get_student_by_student_id(
                        student_code
                    )
                )

                if student is not None:

                    student_name = (
                        student["name"]
                    )

                else:

                    student_name = (
                        student_code
                    )

                # ==================================================
                # PREVENT DUPLICATE HISTORY
                # ==================================================

                if (
                    student_code
                    not in students_seen_this_frame
                ):

                    students_seen_this_frame.add(
                        student_code
                    )

                    history = (
                        recognition_history.setdefault(
                            student_code,
                            []
                        )
                    )

                    history.append(
                        student_code
                    )

                    # Keep last 3 frames.
                    if len(history) > 3:

                        history.pop(0)

                else:

                    history = (
                        recognition_history.get(
                            student_code,
                            []
                        )
                    )

                # ==================================================
                # DEFAULT STATUS
                # ==================================================

                status = "Recognized"

                # ==================================================
                # THREE-FRAME CONFIRMATION
                # ==================================================

                if len(history) == 3:

                    most_common_student_code, count = (
                        Counter(
                            history
                        ).most_common(1)[0]
                    )

                    if (
                        count == 3
                        and
                        most_common_student_code
                        not in marked_names_codes
                    ):

                        result = (
                            record_attendance_by_student_code(
                                session_id,
                                most_common_student_code
                            )
                        )

                        if result:

                            marked_names_codes.add(
                                most_common_student_code
                            )

                            recognition_history.pop(
                                most_common_student_code,
                                None
                            )

                            status = "Present"

                    elif (
                        most_common_student_code
                        in marked_names_codes
                    ):

                        status = "Already Present"

                # ==================================================
                # DISPLAY
                # ==================================================

                if status == "Present":

                    display_name = (
                        f"{student_name} - PRESENT"
                    )

                elif status == "Already Present":

                    display_name = (
                        f"{student_name} - PRESENT"
                    )

                else:

                    display_name = (
                        f"{student_name}"
                    )

                # ==================================================
                # DRAW FACE BOX
                # ==================================================

                cv2.rectangle(
                    frame,
                    (x, y),
                    (x + w, y + h),
                    (0, 255, 0),
                    2
                )

                # ==================================================
                # NAME
                # ==================================================

                cv2.putText(
                    frame,
                    display_name,
                    (
                        x,
                        max(25, y - 10)
                    ),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2
                )

                # ==================================================
                # SFace SCORE
                # ==================================================

                cv2.putText(
                    frame,
                    f"Score: {confidence:.3f}",
                    (
                        x,
                        y + h + 25
                    ),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (0, 255, 0),
                    2
                )

            # ==================================================
            # SHOW CAMERA
            # ==================================================

            cv2.imshow(
                "Attendance Camera",
                frame
            )

            cv2.setWindowProperty(
                "Attendance Camera",
                cv2.WND_PROP_TOPMOST,
                1
            )

            key = cv2.waitKey(10) & 0xFF

            if (
                key == ord("q")
                or
                key == ord("Q")
            ):
                break

    finally:

        release_camera(
            camera
        )

        cv2.destroyAllWindows()

def process_browser_attendance_frame(
    image_bytes,
    session_id,
    marked_names_codes,
    recognition_history
):
    """
    Process one browser webcam frame using
    YuNet + SFace.

    Multiple faces can be detected in the same frame.

    Each recognized student keeps an independent
    recognition history.

    A student must be recognized consistently
    across three frames before attendance is marked.
    """

    import numpy as np
    import cv2

    # ==================================================
    # DECODE BROWSER IMAGE
    # ==================================================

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

    # ==================================================
    # SFace + YuNet
    # ==================================================

    sface_results = recognize_faces_in_frame(
        frame
    )

    detections = []
    newly_marked = []

    students_seen_this_frame = set()

    # ==================================================
    # PROCESS EVERY DETECTED FACE
    # ==================================================

    for result in sface_results:

        student_code = result[
            "student_code"
        ]

        confidence = result[
            "confidence"
        ]

        x, y, w, h = result[
            "box"
        ]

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
                    3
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

            student_name = student[
                "name"
            ]

        else:

            student_name = student_code

        # ==================================================
        # PREVENT DUPLICATE HISTORY
        # ==================================================

        duplicate_in_frame = (
            student_code
            in students_seen_this_frame
        )

        if not duplicate_in_frame:

            students_seen_this_frame.add(
                student_code
            )

            # ==============================================
            # INDEPENDENT STUDENT HISTORY
            # ==============================================

            history = (
                recognition_history.setdefault(
                    student_code,
                    []
                )
            )

            history.append(
                student_code
            )

            # Keep only the last 3 recognized frames.
            if len(history) > 3:

                history.pop(0)

        else:

            history = (
                recognition_history.get(
                    student_code,
                    []
                )
            )

        status = "Recognized"

        # ==================================================
        # THREE-FRAME CONFIRMATION
        # ==================================================

        if len(history) == 3:

            (
                most_common_student_code,
                count
            ) = Counter(
                history
            ).most_common(1)[0]

            # ==============================================
            # MARK ATTENDANCE
            # ==============================================

            if (
                count == 3
                and
                most_common_student_code
                not in marked_names_codes
            ):

                result = (
                    record_attendance_by_student_code(
                        session_id,
                        most_common_student_code
                    )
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

            # ==============================================
            # ALREADY PRESENT
            # ==============================================

            elif (
                most_common_student_code
                in marked_names_codes
            ):

                status = "Already Present"

        # ==================================================
        # ADD DETECTION RESULT
        # ==================================================

        detections.append({
            "student_code": student_code,
            "student_name": student_name,
            "display_name": student_name,
            "confidence": round(
                float(confidence),
                3
            ),
            "status": status,
            "box": {
                "x": int(x),
                "y": int(y),
                "width": int(w),
                "height": int(h)
            }
        })

    # ==================================================
    # RETURN RESULTS
    # ==================================================

    return {
        "detections": detections,
        "newly_marked": newly_marked
    }