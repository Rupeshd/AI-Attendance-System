from database.database import get_student_by_student_id
from database.database import mark_attendance
from database.database import get_attendance_for_session
from database.database import create_attendance_session
from database.database import complete_attendance_session

def start_attendance_session():
    from datetime import datetime
    now = datetime.now()

    session_id = create_attendance_session(
        now.strftime("%Y-%m-%d"),
        now.strftime("%H:%M:%S")
    )
    return session_id

def end_attendance_session(session_id):
    from datetime import datetime

    end_time = datetime.now().strftime("%H:%M:%S")
    complete_attendance_session(
        session_id,
        end_time
    )

marked_students = {}

def record_attendance(session_id, student_code, status="Present"):
    student = get_student_by_student_id(student_code)
    if student is None:
        return False

    mark_attendance(session_id,student["id"],status)
    return True

def record_attendance_by_name(session_id, student_name):
    if session_id in marked_students and student_name.lower() in marked_students[session_id]:
        return True
    from database.database import get_all_students

    students = get_all_students()
    for student in students:
        if student["name"].lower() == student_name.lower():
            marked_students.setdefault(session_id, set()).add(student_name.lower())
            return record_attendance(session_id, student["student_id"])
    return False
