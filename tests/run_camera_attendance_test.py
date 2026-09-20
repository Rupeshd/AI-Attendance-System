from attendance.attendance_manager import (
    start_attendance_session,
    end_attendance_session
)
from database.database import get_attendance_for_session
from camera.attendance_camera import run_camera_attendance

session_id = start_attendance_session()
print("Attendance session started: ", session_id)

try:
    run_camera_attendance(session_id)
    records = get_attendance_for_session(session_id)
    print("Attendance records:")
    for record in records:
        print(dict(record))
finally:
    end_attendance_session(session_id)
    print("Attendance session completed.")