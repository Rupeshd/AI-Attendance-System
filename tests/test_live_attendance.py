from attendance.attendance_manager import(
    start_attendance_session,
    record_attendance_by_name,
    end_attendance_session
)

from database.database import get_attendance_for_session

def test_live_attendance_flow():
    # 1. start attendance session
    session_id = start_attendance_session()

    print("Session Id: ", session_id)

    #2 simulate the name returned by face recognition
    student_name = "Rupesh"
    #3 Record attendance
    result = record_attendance_by_name(
        session_id,
        student_name
    )
    print("Attendance recoreded: ", result)
    #4 read attendance from database 
    records = get_attendance_for_session(session_id)
    print("Attendance Records: ")
    for record in records:
        print(dict(record))

    #5 verify attendance exists
    assert result is True 
    assert len(records) == 1
    #6 End session 
    end_attendance_session(session_id)
    print("attendance session completed.")