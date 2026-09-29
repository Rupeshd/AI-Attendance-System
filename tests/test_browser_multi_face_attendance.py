import numpy as np

import camera.attendance_camera as attendance_camera


def setup_fake_browser_frame(monkeypatch, face_boxes):
    """
    Replace the image/camera dependencies with safe
    in-memory test data.

    No real camera is opened.
    No real image files are modified.
    """

    fake_frame = np.zeros(
        (720, 1280, 3),
        dtype=np.uint8
    )

    monkeypatch.setattr(
        attendance_camera.cv2,
        "imdecode",
        lambda image_array, mode: fake_frame
    )

    monkeypatch.setattr(
        attendance_camera,
        "convert_to_grayscale",
        lambda frame: frame
    )

    monkeypatch.setattr(
        attendance_camera,
        "detect_faces",
        lambda gray: face_boxes
    )


def test_two_students_are_marked_independently(
    monkeypatch
):
    """
    Simulate two different students appearing
    together for three consecutive frames.

    Expected:
        RUP001 -> Present
        SUS001 -> Present

    Each student must receive an independent
    three-frame confirmation.
    """

    face_boxes = [
        (100, 100, 180, 180),
        (500, 120, 180, 180)
    ]

    setup_fake_browser_frame(
        monkeypatch,
        face_boxes
    )

    students = {
        "RUP001": {
            "student_id": "RUP001",
            "name": "Rupesh"
        },
        "SUS001": {
            "student_id": "SUS001",
            "name": "Susan"
        }
    }

    monkeypatch.setattr(
        attendance_camera,
        "get_student_by_student_id",
        lambda student_code:
            students.get(student_code)
    )

    recognition_sequence = [
        ("RUP001", 42.0),
        ("SUS001", 45.0)
    ]

    recognition_index = {
        "value": 0
    }

    def fake_recognize_face(face):
        index = recognition_index["value"]

        recognition_index["value"] += 1

        return recognition_sequence[
            index % len(recognition_sequence)
        ]

    monkeypatch.setattr(
        attendance_camera,
        "recognize_face",
        fake_recognize_face
    )

    attendance_calls = []

    def fake_record_attendance(
        session_id,
        student_code
    ):
        attendance_calls.append(
            (session_id, student_code)
        )

        return True

    monkeypatch.setattr(
        attendance_camera,
        "record_attendance_by_student_code",
        fake_record_attendance
    )

    marked_names_codes = set()

    recognition_history = {}

    session_id = 9001

    # ----------------------------------------------
    # Frame 1
    # ----------------------------------------------

    result_1 = (
        attendance_camera
        .process_browser_attendance_frame(
            b"fake-frame",
            session_id,
            marked_names_codes,
            recognition_history
        )
    )

    assert len(
        result_1["detections"]
    ) == 2

    assert result_1["newly_marked"] == []

    assert recognition_history == {
        "RUP001": ["RUP001"],
        "SUS001": ["SUS001"]
    }


    # ----------------------------------------------
    # Frame 2
    # ----------------------------------------------

    result_2 = (
        attendance_camera
        .process_browser_attendance_frame(
            b"fake-frame",
            session_id,
            marked_names_codes,
            recognition_history
        )
    )

    assert len(
        result_2["detections"]
    ) == 2

    assert result_2["newly_marked"] == []

    assert recognition_history == {
        "RUP001": [
            "RUP001",
            "RUP001"
        ],
        "SUS001": [
            "SUS001",
            "SUS001"
        ]
    }


    # ----------------------------------------------
    # Frame 3
    # ----------------------------------------------

    result_3 = (
        attendance_camera
        .process_browser_attendance_frame(
            b"fake-frame",
            session_id,
            marked_names_codes,
            recognition_history
        )
    )

    assert len(
        result_3["detections"]
    ) == 2

    assert set(
        result_3["newly_marked"]
    ) == {
        "RUP001",
        "SUS001"
    }

    assert marked_names_codes == {
        "RUP001",
        "SUS001"
    }

    assert attendance_calls == [
        (9001, "RUP001"),
        (9001, "SUS001")
    ]

    assert recognition_history == {}



def test_duplicate_detection_does_not_mark_same_student_twice(
    monkeypatch
):
    """
    Simulate a face detector returning the same student's
    face twice in one frame.

    The same student must still receive only one
    attendance record.
    """

    face_boxes = [
        (100, 100, 180, 180),
        (105, 105, 178, 178),
        (500, 120, 180, 180)
    ]

    setup_fake_browser_frame(
        monkeypatch,
        face_boxes
    )

    students = {
        "RUP001": {
            "student_id": "RUP001",
            "name": "Rupesh"
        },
        "SUS001": {
            "student_id": "SUS001",
            "name": "Susan"
        }
    }

    monkeypatch.setattr(
        attendance_camera,
        "get_student_by_student_id",
        lambda student_code:
            students.get(student_code)
    )

    recognition_sequence = [
        ("RUP001", 42.0),
        ("RUP001", 43.0),
        ("SUS001", 45.0)
    ]

    recognition_index = {
        "value": 0
    }

    def fake_recognize_face(face):
        index = recognition_index["value"]

        recognition_index["value"] += 1

        return recognition_sequence[
            index % len(recognition_sequence)
        ]

    monkeypatch.setattr(
        attendance_camera,
        "recognize_face",
        fake_recognize_face
    )

    attendance_calls = []

    def fake_record_attendance(
        session_id,
        student_code
    ):
        attendance_calls.append(
            (session_id, student_code)
        )

        return True

    monkeypatch.setattr(
        attendance_camera,
        "record_attendance_by_student_code",
        fake_record_attendance
    )

    marked_names_codes = set()

    recognition_history = {}

    session_id = 9002


    # ----------------------------------------------
    # Three simulated frames
    # ----------------------------------------------

    for _ in range(3):

        result = (
            attendance_camera
            .process_browser_attendance_frame(
                b"fake-frame",
                session_id,
                marked_names_codes,
                recognition_history
            )
        )

        assert len(
            result["detections"]
        ) == 3


    # ----------------------------------------------
    # Both students should be present.
    # ----------------------------------------------

    assert marked_names_codes == {
        "RUP001",
        "SUS001"
    }


    # ----------------------------------------------
    # CRITICAL:
    # Only one database attendance call per student.
    # ----------------------------------------------

    assert attendance_calls == [
        (9002, "RUP001"),
        (9002, "SUS001")
    ]