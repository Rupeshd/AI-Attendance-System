from database.database import (
    add_student, 
    get_student, 
    get_student_by_student_id,
    delete_student, 
    update_student, 
    create_attendance_session, 
    get_attendance_session,
    get_all_attendance_sessions,
    complete_attendance_session,
    delete_attendance_session,
    delete_attendance_for_session,
    mark_attendance,
    get_attendance_for_session,
    get_attendance_for_student,
    get_student_attendance_summary,
    deactivate_student,
    reactivate_student,
    get_archived_students,
    get_all_students
)


def test_add_and_get_student():
    student_database_id = add_student(
        "TEST001",
        "Test Student",
        "Computer Science",
        6,
        "CS601"
    )

    try:
        student = get_student(student_database_id)

        assert student is not None
        assert student["student_id"] == "TEST001"
        assert student["name"] == "Test Student"
        assert student["department"] == "Computer Science"
        assert student["semester"] == 6
        assert student["course_code"] == "CS601"

    finally:
        delete_student(student_database_id)

def test_get_student_by_student_id():
    student_database_id = add_student(
        "TEST007",
        "Lookup Test",
        "Computer Science",
        6,
        "CS601"
    )
    try: 
        student = get_student_by_student_id("TEST007")
        assert student is not None
        assert student["id"] == student_database_id
        assert student["student_id"] == "TEST007"
        assert student["name"] == "Lookup Test"

    finally:
        delete_student(student_database_id)

def test_update_student():
    student_database_id = add_student(
        "TEST002",
        "Original Name",
        "Computer Science",
        6,
        "CS601"
    )

    try:
        update_student(
            student_database_id,
            "TEST002",
            "Updated Name",
            "Computer Engineering",
            7,
            "CE701"
        )

        student = get_student(student_database_id)

        assert student["name"] == "Updated Name"
        assert student["department"] == "Computer Engineering"
        assert student["semester"] == 7
        assert student["course_code"] == "CE701"

    finally:
        delete_student(student_database_id)

def test_delete_student():
    student_database_id = add_student(
        "TEST003",
        "Delete Test",
        "Computer Science",
        6,
        "CS601"
    )

    delete_student(student_database_id)

    student = get_student(student_database_id)

    assert student is None


def test_complete_attendance_session():
    session_id = create_attendance_session(
        "2026-09-18",
        "22:00:00"
    )
    try:
        complete_attendance_session(
            session_id,
            "22:10:00"
        )
        session = get_attendance_session(session_id)

        assert session["end_time"] == "22:10:00"
        assert session["status"] == "completed"
    finally:
        delete_attendance_session(session_id)

def test_create_attendance_session():
    session_id = create_attendance_session(
        "2026-09-18",
        "22:00:00"
    )

    try:
        session = get_attendance_session(session_id)
        assert session is not None
        assert session["date"]=="2026-09-18"
        assert session["start_time"] == "22:00:00"
        assert session["end_time"] is None
        assert session["status"]=="active"

    finally:
        delete_attendance_session(session_id)

def test_get_all_attendance_session():
    session_id_1 = create_attendance_session(
        "2026-09-18",
        "10:00:00"
    )
    session_id_2 = create_attendance_session(
        "2026-09-18",
        "11:00:00"
    )
    try:
        sessions = get_all_attendance_sessions()
        assert len(sessions)>=2
        session_ids = [session["id"]for session in sessions]

        assert session_id_1 in session_ids
        assert session_id_2 in session_ids
    finally:
        delete_attendance_session(session_id_1)
        delete_attendance_session(session_id_2)



def test_mark_attendance():
    student_database_id = add_student(
        "TEST004",
        "Attendance Test",
        "Computer Science",
        6,
        "cs601"
    )
    session_id = create_attendance_session(
        "2026-09-18",
        "22:00:00"
    )
    try: 
        attendance_id = mark_attendance(
            session_id,
            student_database_id,
            "Present"
        )
        assert attendance_id is not None

    finally:
        delete_attendance_for_session(session_id)
        delete_attendance_session(session_id)
        delete_student(student_database_id)
        

def test_get_attendance_for_session():
    student_database_id = add_student(
        "TEST005",
        "Attendance Retrieval Test",
        "Computer Science",
        6,
        "CS601"
    )
    session_id = create_attendance_session(
        "2026-09-18",
        "22:00:00"
    )
    try: 
        mark_attendance(
            session_id,
            student_database_id,
            "Present"
        )
        records = get_attendance_for_session(session_id)

        assert len(records) ==1
        assert records[0]["student_id"]== student_database_id
        assert records[0]["student_code"]=="TEST005"
        assert records[0]["name"]=="Attendance Retrieval Test"
        assert records[0]["status"]=="Present"

    finally:
        delete_attendance_for_session(session_id)
        delete_attendance_session(session_id)
        delete_student(student_database_id)

def test_duplicate_attendance():
    student_database_id = add_student(
        "TEST006",
        "Duplicate Attendance Test",
        "Computer Science",
        6,
        "CS601"
    ) 
    session_id = create_attendance_session(
        "2026-09-18",
        "22:00:00"
    )
    try:
        first_result = mark_attendance(
            session_id,
            student_database_id,
            "Present"
        )
        second_result = mark_attendance(
            session_id,
            student_database_id,
            "Present"
        )

        assert first_result is not None
        assert second_result is None
        records = get_attendance_for_session(session_id)

        assert len(records) == 1
    finally:
        delete_attendance_for_session(session_id)
        delete_attendance_session(session_id)
        delete_student(student_database_id)

def test_get_attendance_for_student():
    student_database_id = add_student(
        "TEST008",
        "Student History Test",
        "Computer Science",
        6,
        "CS601"
    )

    session_id = create_attendance_session(
        "2026-09-18",
        "22:00:00"
    )

    try:
        mark_attendance(
            session_id,
            student_database_id,
            "Present"
        )

        records = get_attendance_for_student(student_database_id)

        assert len(records) == 1
        assert records[0]["student_id"] == student_database_id
        assert records[0]["student_code"] == "TEST008"
        assert records[0]["name"] == "Student History Test"
        assert records[0]["status"] == "Present"
        assert records[0]["date"] == "2026-09-18"

    finally:
        delete_attendance_for_session(session_id)
        delete_attendance_session(session_id)
        delete_student(student_database_id)

def test_get_student_attendance_summary():
    student_database_id = add_student(
        "TEST009",
        "Summary Test",
        "Computer Science",
        6,
        "CS601"
    )

    session_id_1 = create_attendance_session(
        "2026-09-16",
        "10:00:00"
    )

    session_id_2 = create_attendance_session(
        "2026-09-17",
        "10:00:00"
    )

    session_id_3 = create_attendance_session(
        "2026-09-18",
        "10:00:00"
    )

    try:
        mark_attendance(
            session_id_1,
            student_database_id,
            "Present"
        )

        mark_attendance(
            session_id_2,
            student_database_id,
            "Present"
        )

        mark_attendance(
            session_id_3,
            student_database_id,
            "Absent"
        )

        summary = get_student_attendance_summary(student_database_id)

        assert summary["total_classes"] == 3
        assert summary["present_count"] == 2
        assert summary["absent_count"] == 1

    finally:
        delete_attendance_for_session(session_id_1)
        delete_attendance_for_session(session_id_2)
        delete_attendance_for_session(session_id_3)

        delete_attendance_session(session_id_1)
        delete_attendance_session(session_id_2)
        delete_attendance_session(session_id_3)

        delete_student(student_database_id)

def test_student_attendance_summary_with_no_records():
    student_database_id =add_student(
        "TEST010",
        "No Attendance Test",
        "Computer Science",
        6,
        "CS601"
    )
    try:
        summary = get_student_attendance_summary(student_database_id)
        assert summary["Total_classes"]==0
        assert summary["Present_count"]==0
        assert summary["Absent_count"]==0\

    finally:
        delete_student(student_database_id)

def test_duplicate_student_id():
    student_database_id = add_student(
        "TEST011",
        "First Student",
        "Computer Science",
        6,
        "CS601"
    )
    try:
        try:
            add_student(
                "TEST011",
                "Second Student",
                "Computer Science",
                6,
                "CS601"
            )
            assert False, "Duplication student id should not be allowed"

        except Exception:
            pass
    finally:
        delete_student(student_database_id)

def test_archive_and_restore_student():
    student_database_id = add_student(
        "TEST012",
        "Archive Test Student",
        "Computer Science",
        6,
        "CS601"
    )
    try:
        deactivate_student(student_database_id)
        active_students = get_all_students()
        assert not any(
            student["id"] == student_database_id
            for student in active_students
        )
        
        reactivate_student(student_database_id)
        active_students = get_all_students()
        assert any(
            student["id"] == student_database_id
            for student in active_students
        )
        
    finally:
        delete_student(student_database_id)

def test_has_active_attendance_sessioin():
    from database.database import (
        create_attendance_session,
        has_active_attendance_session,
        complete_attendance_session
    )
    session_id = create_attendance_session(
        "2026-09-21",
        "10:00:00"
    )
    try: 
        assert has_active_attendance_session () is True
    finally:
        complete_attendance_session(
            session_id,
            "10:01:00"
        )
    assert has_active_attendance_session() is False

def test_get_active_attendance_session():
    from database.database import(
        create_attendance_session,
        get_active_attendance_session,
        complete_attendance_session
    )

    session_id = create_attendance_session(
        "2026-09-21",
        "18:00:00"
    )
    try:
        active_session = get_active_attendance_session()

        assert active_session is not None
        assert active_session["id"] == session_id
        assert active_session["status"] == "active"
    finally:
        complete_attendance_session(
            session_id,
            "18:01:00"
        )