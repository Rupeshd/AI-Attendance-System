import numpy as np

import camera.attendance_camera as attendance_camera


def setup_fake_browser_frame(monkeypatch):
    """
    Replace browser image decoding with a safe
    in-memory frame.

    No real camera is opened.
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


def test_two_students_are_marked_independently(
    monkeypatch
):
    """
    Simulate two different students appearing
    together for three consecutive frames.

    Expected:
        RUP001 -> Present
        SUS001 -> Present

    Each student has an independent
    three-frame confirmation history.
    """

    setup_fake_browser_frame(monkeypatch)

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

    def fake_recognize_faces_in_frame(frame):
        return [
            {
                "student_code": "RUP001",
                "confidence": 0.90,
                "box": (100, 100, 180, 180)
            },
            {
                "student_code": "SUS001",
                "confidence": 0.91,
                "box": (500, 120, 180, 180)
            }
        ]

    monkeypatch.setattr(
        attendance_camera,
        "recognize_faces_in_frame",
        fake_recognize_faces_in_frame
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

    # Frame 1
    result_1 = (
        attendance_camera
        .process_browser_attendance_frame(
            b"fake-frame",
            session_id,
            marked_names_codes,
            recognition_history
        )
    )

    assert len(result_1["detections"]) == 2
    assert result_1["newly_marked"] == []

    assert recognition_history == {
        "RUP001": ["RUP001"],
        "SUS001": ["SUS001"]
    }

    # Frame 2
    result_2 = (
        attendance_camera
        .process_browser_attendance_frame(
            b"fake-frame",
            session_id,
            marked_names_codes,
            recognition_history
        )
    )

    assert len(result_2["detections"]) == 2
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

    # Frame 3
    result_3 = (
        attendance_camera
        .process_browser_attendance_frame(
            b"fake-frame",
            session_id,
            marked_names_codes,
            recognition_history
        )
    )

    assert len(result_3["detections"]) == 2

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
    Simulate the detector returning the same student
    twice in one frame.

    The student must receive only one attendance record.
    """

    setup_fake_browser_frame(monkeypatch)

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

    def fake_recognize_faces_in_frame(frame):
        return [
            {
                "student_code": "RUP001",
                "confidence": 0.90,
                "box": (100, 100, 180, 180)
            },
            {
                "student_code": "RUP001",
                "confidence": 0.89,
                "box": (105, 105, 178, 178)
            },
            {
                "student_code": "SUS001",
                "confidence": 0.91,
                "box": (500, 120, 180, 180)
            }
        ]

    monkeypatch.setattr(
        attendance_camera,
        "recognize_faces_in_frame",
        fake_recognize_faces_in_frame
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

    # Three simulated frames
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

    assert marked_names_codes == {
        "RUP001",
        "SUS001"
    }

    # Exactly one attendance call per student.
    assert attendance_calls == [
        (9002, "RUP001"),
        (9002, "SUS001")
    ]