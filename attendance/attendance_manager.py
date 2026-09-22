from database.database import get_student_by_student_id
from database.database import mark_attendance
from database.database import get_attendance_for_session
from database.database import create_attendance_session
from database.database import complete_attendance_session,has_active_attendance_session

def start_attendance_session():
    from datetime import datetime
    if has_active_attendance_session():
        raise RuntimeError("An attendance session is already active")
    now = datetime.now()
    
    return create_attendance_session(
        now.strftime("%Y-%m-%d"),
        now.strftime("%H:%M:%S")
    )
    
def end_attendance_session(session_id):
    from datetime import datetime

    end_time = datetime.now().strftime("%H:%M:%S")
    complete_attendance_session(
        session_id,
        end_time
    )
    marked_students.pop(session_id, None)

marked_students = {}

def record_attendance(session_id, student_code, status="Present"):
    student = get_student_by_student_id(student_code)
    if student is None:
        return False

    attendance_id = mark_attendance(
        session_id,
        student["id"],
        status
    )
    return attendance_id is not None

def record_attendance_by_student_code(session_id, student_code):
    if session_id in marked_students and student_code in marked_students[session_id]:
        return True
    
    student = get_student_by_student_id(student_code)
    
    if student is None:
        return False

    result = record_attendance(session_id,student_code)
    if result:
        marked_students.setdefault(session_id,set()).add(student_code)
    return result
