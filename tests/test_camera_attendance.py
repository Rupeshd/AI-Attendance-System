from attendance.attendance_manager import (
    start_attendance_session,
    record_attendance_by_student_code,
    end_attendance_session,
)

from database.database import get_attendance_for_session


def test_camera_attendance(monkeypatch):
    """
    Test attendance recording for a recognized student.

    This test does not use the physical camera or old LBPH
    recognition code.

    It verifies the current attendance manager:
        recognized student
            ↓
        record_attendance_by_student_code()
            ↓
        attendance database
            ↓
        duplicate protection
    """

    # ---------------------------------------------------------
    # Fake database student
    # ---------------------------------------------------------

    fake_student = {
        "id": 1,
        "student_id": "RUP001",
        "name": "Rupesh",
    }

    def fake_get_student_by_student_id(student_code):
        if student_code == "RUP001":
            return fake_student

        return None

    monkeypatch.setattr(
        "attendance.attendance_manager.get_student_by_student_id",
        fake_get_student_by_student_id,
    )

    # ---------------------------------------------------------
    # Fake mark_attendance
    # ---------------------------------------------------------

    attendance_calls = []

    def fake_mark_attendance(
        session_id,
        student_id,
        status,
    ):
        attendance_calls.append(
            (
                session_id,
                student_id,
                status,
            )
        )

        return 1

    monkeypatch.setattr(
        "attendance.attendance_manager.mark_attendance",
        fake_mark_attendance,
    )

    # ---------------------------------------------------------
    # Start attendance session
    # ---------------------------------------------------------

    session_id = start_attendance_session()

    try:

        # -----------------------------------------------------
        # First recognition
        # -----------------------------------------------------

        result_1 = record_attendance_by_student_code(
            session_id,
            "RUP001",
        )

        assert result_1 is True

        # -----------------------------------------------------
        # Second recognition of the same student
        #
        # This should NOT create another attendance record.
        # -----------------------------------------------------

        result_2 = record_attendance_by_student_code(
            session_id,
            "RUP001",
        )

        assert result_2 is True

        # -----------------------------------------------------
        # Verify only one database attendance operation
        # occurred.
        # -----------------------------------------------------

        assert attendance_calls == [
            (
                session_id,
                1,
                "Present",
            )
        ]

    finally:

        end_attendance_session(session_id)