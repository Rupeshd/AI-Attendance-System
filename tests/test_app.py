import app as app_module
from database.database import get_connection


def test_attendance_camera_error(monkeypatch):
    app_module.app.config["TESTING"] = True

    def fake_camera_error(session_id):
        raise RuntimeError("Test camera failure")

    monkeypatch.setattr(
        app_module,
        "run_camera_attendance",
        fake_camera_error
    )

    client = app_module.app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1

    response = client.post(
        "/attendance",
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Attendance camera error: Test camera failure" in response.data

def test_attendance_camera_error_marks_students_absent(monkeypatch):
    app_module.app.config["TESTING"] = True

    def fake_camera_error(session_id):
        raise RuntimeError("Test camera failure")

    monkeypatch.setattr(
        app_module,
        "run_camera_attendance",
        fake_camera_error

    ) 
    client = app_module.app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = 1

    response = client.post("/attendance",follow_redirects =True)
    from database.database import has_active_attendance_session
    print("Active session after test:",has_active_attendance_session())
    assert response.status_code == 200
    assert b"Attendance camera error: Test camera failure" in response.data

    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """SELECT status
            FROM attendance
            WHERE session_id = (
            SELECT MAX (id)
            FROM attendance_sessions)"""
        )
        records = cursor.fetchall()

    assert len(records) == 2
    assert all(record["status"] == "Absent" for record in records)

def test_attendance_rejects_active_session(monkeypatch):
    app_module.app.config["TESTING"] =True

    def fake_start_session():
        raise RuntimeError("An attendance session is already active")

    monkeypatch.setattr(
        app_module,
        "start_attendance_session",
        fake_start_session

    )
    client = app_module.app.test_client()
    with client.session_transaction() as session:
        session["user_id"]=1
    response = client.post("/attendance")

    assert response.status_code == 302
    assert response.location.endswith("/attendance")

    response = client.get(response.location)
    assert b"An attendance session is already active" in response.data

def test_edit_student_preserves_student_id(monkeypatch):

    from database.database import add_student
    from database.database import get_student_by_id
    from database.database import delete_student

    app_module.app.config["TESTING"] = True

    student_code = "EDITTEST"

    student_database_id = add_student(
        student_code,
        "Edit Test Student",
        "Computer Science",
        1,
        "TEST101"
    )

    try:

        client = app_module.app.test_client()

        with client.session_transaction() as session:
            session["user_id"] = 1

        response = client.get(
            f"/students/{student_database_id}/edit"
        )

        assert response.status_code == 200
        assert b"Edit Student" in response.data

        response = client.post(
            f"/students/{student_database_id}/edit",
            data={
                "student_id": "CHANGEDID",
                "name": "Updated Student",
                "department": "Information Technology",
                "semester": "2",
                "course_code": "TEST202"
            }
        )

        assert response.status_code == 302
        assert response.location.endswith("/students")

        updated_student = get_student_by_id(
            student_database_id
        )

        assert updated_student["student_id"] == student_code
        assert updated_student["name"] == "Updated Student"
        assert updated_student["department"] == "Information Technology"
        assert updated_student["semester"] == 2
        assert updated_student["course_code"] == "TEST202"

    finally:

        delete_student(student_database_id)

def test_update_student_face(monkeypatch):

    from recognition import face_registration
    from recognition import trainer

    app_module.app.config["TESTING"] = True

    capture_called = False
    train_called = False

    def fake_capture_face_samples(student_id, sample_count):
        nonlocal capture_called

        assert student_id == "RUP001"
        assert sample_count == 60

        capture_called = True

    def fake_train_model():
        nonlocal train_called
        train_called = True

    monkeypatch.setattr(
        face_registration,
        "capture_face_samples",
        fake_capture_face_samples
    )

    monkeypatch.setattr(
        trainer,
        "train_model",
        fake_train_model
    )

    client = app_module.app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1

    response = client.post(
        "/students/398/face/update"
    )

    assert response.status_code == 302
    assert response.location.endswith("/students")

    assert capture_called is True
    assert train_called is True

def test_update_face_rejects_archived_student():

    from database.database import add_student
    from database.database import deactivate_student
    from database.database import delete_student
    from database.database import get_student_by_id

    app_module.app.config["TESTING"] = True

    student_database_id = add_student(
        "ARCHTEST",
        "Archived Test Student",
        "Computer Science",
        1,
        "TEST101"
    )

    try:
        deactivate_student(student_database_id)

        client = app_module.app.test_client()

        with client.session_transaction() as session:
            session["user_id"] = 1

        response = client.post(
            f"/students/{student_database_id}/face/update",
            follow_redirects=True
        )

        assert response.status_code == 200
        assert (
            b"Cannot update face samples for an archived student."
            in response.data
        )

    finally:
        student = get_student_by_id(student_database_id)

        if student is not None:
            delete_student(student_database_id)

def test_change_password_success():

    from database.database import get_user_by_username
    from auth.password import verify_password

    app_module.app.config["TESTING"] = True

    client = app_module.app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["username"] = "admin"

    user = get_user_by_username("admin")

    original_hash = user["password_hash"]

    response = client.post(
        "/change-password",
        data={
            "current_password": "admin123",
            "new_password": "TestPassword123",
            "confirm_password": "TestPassword123"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith("/dashboard")

    updated_user = get_user_by_username("admin")

    assert verify_password(
        "TestPassword123",
        updated_user["password_hash"]
    )

    # Restore the original password hash.
    from database.database import update_user_password

    update_user_password(
        updated_user["id"],
        original_hash
    )

def test_change_password_wrong_current_password():

    app_module.app.config["TESTING"] = True

    client = app_module.app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["username"] = "admin"

    response = client.post(
        "/change-password",
        data={
            "current_password": "wrong-password",
            "new_password": "TestPassword123",
            "confirm_password": "TestPassword123"
        }
    )

    assert response.status_code == 200
    assert b"Current password is incorrect." in response.data

def test_change_password_mismatched_password():
    app_module.app.config["TESTING"]=True
    client = app_module.app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["username"] = "admin"

    response = client.post(
        "/change-password",
        data = {
            "current_password":"admin123",
            "new_password":"TestPassword123",
            "confirm_password":"DifferentPassword123"
        }
    )

    assert response.status_code == 200 
    assert b"New passwords do not match." in response.data

def test_change_password_too_short():
    app_module.app.config["TESTING"]=True
    client = app_module.app.test_client()

    with client.session_transaction() as session:
        session["user_id"]=1
        session["username"]="admin"

    response = client.post(
        "/change-password",
        data = {
            "current_password":"admin123",
            "new_password":"short",
            "confirm_password":"short"
        }
    )

    assert response.status_code == 200
    assert b"New password must be at least 8 characters long." in response.data

def test_logout_clears_session():
    app_module.app.config["TESTING"] = True
    client = app_module.app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["username"]="admin"
        session["role"]="admin"

    response = client.get(
        "/logout",
        follow_redirects = True
    )
    assert response.status_code == 200 
    assert b"login" in response.data.lower()
    with client.session_transaction() as session:
        assert "user_id" not in session 
        assert "username" not in session 
        assert "role" not in session

def test_login_success():
    app_module.app.config["TESTING"] =True
    client = app_module.app.test_client()
    response = client.post(
        "/login",
        data = {
            "username":"admin",
            "password":"admin123"
        }
    )
    assert response.status_code == 302
    assert response.location.endswith("/dashboard")

    with client.session_transaction() as session:
        assert session["user_id"] == 1
        assert session["username"] == "admin"
        assert session["role"] == "admin"

def test_login_invalid_credentials():
    app_module.app.config["TESTING"] = True
    client = app_module.app.test_client()

    response = client.post(
        "/login",
        data = {
            "username":"admin",
            "password":"wrong-password"
        }
    )
    assert response.status_code == 200
    assert b"Invalid username or password." in response.data
    with client.session_transaction() as session:
        assert "user_id" not in session
        assert "username" not in session
        assert "role" not in session

def test_dashboard_requires_login():
    app_module.app.config["TESTING"] =True
    client = app_module.app.test_client()
    response = client.get(
        "/dashboard"
    )
    assert response.status_code == 302
    assert response.location.endswith("/login")


def test_students_requires_login():
    app_module.app.config["TESTING"] = True
    client = app_module.app.test_client()
    response = client.get(
        "/students"
    )

    assert response.status_code == 302
    assert response.location.endswith("/login")

def test_reports_requires_login():
    app_module.app.config["TESTING"] = True
    client = app_module.app.test_client()
    response = client.get(
        "/reports"
    )

    assert response.status_code == 302
    assert response.location.endswith("/login")

def test_attendance_requires_login():
    app_module.app.config["TESTING"] = True
    client = app_module.app.test_client()
    response = client.get(
        "/attendance"
    )

    assert response.status_code == 302
    assert response.location.endswith("/login")

def test_attendance_history_requires_login():
    app_module.app.config["TESTING"] = True
    client = app_module.app.test_client()
    response = client.get(
        "/attendance/history"
    )

    assert response.status_code == 302
    assert response.location.endswith("/login")

def test_active_attendance_requires_login():
    app_module.app.config["TESTING"] = True
    client = app_module.app.test_client()
    response = client.get(
        "/attendance/active"
    )

    assert response.status_code == 302
    assert response.location.endswith("/login")

def test_attendance_history_detail_requires_login():
    app_module.app.config["TESTING"] = True
    client = app_module.app.test_client()
    response = client.get(
        "/attendance/history/1892"
    )

    assert response.status_code == 302
    assert response.location.endswith("/login")

def test_student_attendance_history_requires_login():
    app_module.app.config["TESTING"] = True
    client = app_module.app.test_client()
    response = client.get(
        "/students/398/attendance"
    )

    assert response.status_code == 302
    assert response.location.endswith("/login")

def test_change_password_requires_login():
    app_module.app.config["TESTING"] = True
    client = app_module.app.test_client()
    response = client.get(
        "/change-password"
    )

    assert response.status_code == 302
    assert response.location.endswith("/login")

def test_export_reports_requires_login():
    app_module.app.config["TESTING"] = True
    client = app_module.app.test_client()
    response = client.get(
        "/reports/export"
    )

    assert response.status_code == 302
    assert response.location.endswith("/login")

def test_register_student_requires_login():
    app_module.app.config["TESTING"] = True
    client = app_module.app.test_client()
    response = client.get(
        "/students/register"
    )

    assert response.status_code == 302
    assert response.location.endswith("/login")

def test_archived_students_requires_login():
    app_module.app.config["TESTING"] = True
    client = app_module.app.test_client()
    response = client.get(
        "/students/archived"
    )

    assert response.status_code == 302
    assert response.location.endswith("/login")

def test_archive_and_restore_student():
    from database.database import(
        add_student,
        get_student_by_id,
        deactivate_student,
        reactivate_student,
        delete_student
    )

    app_module.app.config["TESTING"] = True
    student_database_id = add_student(
        "ARCHIVETEST",
        "Archive Test Student",
        "Computer Science",
        1,
        "TEST100"
    )
    try:
        client = app_module.app.test_client()
        with client.session_transaction() as session:
            session["user_id"]= 1
        #student should initially be active.
        student = get_student_by_id(student_database_id)
        assert student["active"] == 1
        response = client.post(
            f"/students/{student_database_id}/archive"
        )

        assert response.status_code == 302
        assert response.location.endswith("/students")

        archived_student = get_student_by_id(
            student_database_id
        )
        assert archived_student["active"] == 0

        #restore the student
        response = client.post(
            f"/students/{student_database_id}/restore"
        )

        assert response.status_code == 302
        assert response.location.endswith("/students/archived")

        restored_student = get_student_by_id(
            student_database_id
        )
        assert restored_student["active"]==1

    finally:
        student = get_student_by_id(student_database_id)
        if student is not None:
            delete_student(student_database_id)

def test_archive_student_requires_login():
    app_module.app.config["TESTING"] = True

    client = app_module.app.test_client()

    response = client.post(
        "/students/398/archive"
    )
    assert response.status_code == 302
    assert response.location.endswith("/login")

def test_restore_student_requires_login():
    app_module.app.config["TESTING"]=True
    client = app_module.app.test_client()
    response = client.post(
        "/students/398/restore"
    )
    assert response.status_code == 302
    assert response.location.endswith("/login")

def test_permanently_delete_archived_student():

    from database.database import (
        add_student,
        get_student_by_id,
        deactivate_student,
        delete_student
    )

    app_module.app.config["TESTING"] = True

    student_database_id = add_student(
        "DELETETEST",
        "Delete Test Student",
        "Computer Science",
        1,
        "TEST300"
    )

    try:

        client = app_module.app.test_client()

        with client.session_transaction() as session:
            session["user_id"] = 1

        # Archive the student first.
        deactivate_student(student_database_id)

        student = get_student_by_id(student_database_id)

        assert student is not None
        assert student["active"] == 0

        # Permanently delete the archived student.
        response = client.post(
            f"/students/{student_database_id}/delete"
        )

        assert response.status_code == 302
        assert response.location.endswith("/students/archived")

        # Student should no longer exist.
        deleted_student = get_student_by_id(
            student_database_id
        )

        assert deleted_student is None

    finally:

        # Safe cleanup in case the test fails before deletion.
        student = get_student_by_id(student_database_id)

        if student is not None:
            delete_student(student_database_id)

def test_permanent_delete_blocked_when_attendance_history_exists():

    from database.database import (
        add_student,
        get_student_by_id,
        deactivate_student,
        delete_student,
        create_attendance_session,
        mark_attendance,
        delete_attendance_for_session,
        delete_attendance_session,
        complete_attendance_session
    )

    app_module.app.config["TESTING"] = True

    student_database_id = add_student(
        "HISTORYDELETE",
        "History Delete Test",
        "Computer Science",
        1,
        "TEST400"
    )

    session_id = create_attendance_session(
        "2026-09-22",
        "16:00:00"
    )

    try:

        client = app_module.app.test_client()

        with client.session_transaction() as session:
            session["user_id"] = 1

        # Archive the student first.
        deactivate_student(student_database_id)

        # Give the student attendance history.
        mark_attendance(
            session_id,
            student_database_id,
            "Present"
        )

        # Complete the attendance session.
        complete_attendance_session(
            session_id,
            "16:01:00"
        )

        response = client.post(
            f"/students/{student_database_id}/delete"
        )

        assert response.status_code == 302
        assert response.location.endswith("/students/archived")

        # Student must still exist because attendance history exists.
        student = get_student_by_id(
            student_database_id
        )

        assert student is not None
        assert student["active"] == 0

    finally:

        delete_attendance_for_session(session_id)
        delete_attendance_session(session_id)

        student = get_student_by_id(
            student_database_id
        )

        if student is not None:
            delete_student(student_database_id)

def test_permanent_delete_requires_login():
    app_module.app.config["TESTING"] = True
    clinet = app_module.app.test_client()

    response = clinet.post(
        "/students/398/delete"
    )

    assert response.status_code == 302
    assert response.location.endswith("/login")

def test_permanent_delete_blocked_for_active_student():

    from database.database import (
        add_student,
        get_student_by_id,
        delete_student
    )

    app_module.app.config["TESTING"] = True

    student_database_id = add_student(
        "ACTIVEDELETE",
        "Active Delete Test",
        "Computer Science",
        1,
        "TEST500"
    )

    try:

        client = app_module.app.test_client()

        with client.session_transaction() as session:
            session["user_id"] = 1

        # Student should initially be active.
        student = get_student_by_id(student_database_id)

        assert student is not None
        assert student["active"] == 1

        # Attempt to permanently delete the active student.
        response = client.post(
            f"/students/{student_database_id}/delete"
        )

        assert response.status_code == 302
        assert response.location.endswith("/students")

        # Student must still exist and remain active.
        student = get_student_by_id(student_database_id)

        assert student is not None
        assert student["active"] == 1

    finally:

        student = get_student_by_id(student_database_id)

        if student is not None:
            # Temporary test student has no attendance history.
            delete_student(student_database_id)

def test_permanent_delete_retrains_face_model(monkeypatch):

    from pathlib import Path

    from database.database import (
        add_student,
        get_student_by_id,
        deactivate_student,
        delete_student
    )

    import recognition.trainer as trainer

    app_module.app.config["TESTING"] = True

    train_called = False

    def fake_train_model():
        nonlocal train_called
        train_called = True
        return 0, {}

    monkeypatch.setattr(
        trainer,
        "train_model",
        fake_train_model
    )

    student_database_id = add_student(
        "RETRAINTEST",
        "Retrain Test Student",
        "Computer Science",
        1,
        "TEST600"
    )

    face_folder = (
        Path(app_module.app.root_path)
        / "recognition"
        / "known_faces"
        / "RETRAINTEST"
    )

    face_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    test_image = face_folder / "test.jpg"
    test_image.write_bytes(b"test")

    try:

        client = app_module.app.test_client()

        with client.session_transaction() as session:
            session["user_id"] = 1

        deactivate_student(student_database_id)

        response = client.post(
            f"/students/{student_database_id}/delete"
        )

        assert response.status_code == 302
        assert response.location.endswith("/students/archived")

        assert train_called is True
        assert not face_folder.exists()

        student = get_student_by_id(
            student_database_id
        )

        assert student is None

    finally:

        if face_folder.exists():
            import shutil
            shutil.rmtree(face_folder)

        student = get_student_by_id(
            student_database_id
        )

        if student is not None:
            delete_student(student_database_id)

def test_reload_model_refreshes_label_map(monkeypatch):

    import recognition.face_recognition as face_recognition

    app_module.app.config["TESTING"] = True

    class FakeRecognizer:

        def read(self, path):
            self.path = path

    fake_recognizer = FakeRecognizer()

    monkeypatch.setattr(
        face_recognition.cv2.face,
        "LBPHFaceRecognizer_create",
        lambda: fake_recognizer
    )

    def fake_load_training_data():
        return [], [], {
            1: "RUP001",
            2: "SAM001"
        }

    monkeypatch.setattr(
        face_recognition,
        "load_training_data",
        fake_load_training_data
    )

    face_recognition.reload_model()

    assert face_recognition.recognizer is fake_recognizer

    assert face_recognition.label_map == {
        1: "RUP001",
        2: "SAM001"
    }

import pytest


@pytest.mark.parametrize(
    "method, path",
    [
        ("GET", "/students"),
        ("GET", "/reports"),
        ("GET", "/reports/export"),
        ("GET", "/change-password"),
        ("GET", "/students/register"),
        ("GET", "/students/398/edit"),
        ("POST", "/students/398/face/update"),
        ("POST", "/students/398/archive"),
        ("POST", "/students/398/restore"),
        ("POST", "/students/398/delete"),
        ("GET", "/users"),
        ("POST", "/users/create"),
        ("POST", "/users/2/role"),
        ("POST", "/users/2/toggle"),
        ("POST", "/users/2/password"),
    ]
)
def test_non_admin_blocked_from_admin_routes(method, path):

    app_module.app.config["TESTING"] = True

    client = app_module.app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["username"] = "staff"
        session["role"] = "staff"

    response = client.open(
        path,
        method=method
    )

    assert response.status_code == 302
    assert response.location.endswith("/dashboard")


def test_staff_cannot_access_user_management():
    app_module.app.config["TESTING"] = True

    client = app_module.app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["username"] = "staff"
        session["role"] = "staff"

    response = client.get("/users")

    assert response.status_code == 302
    assert response.location.endswith("/dashboard")


def test_unauthenticated_user_cannot_access_user_management():
    app_module.app.config["TESTING"] = True

    client = app_module.app.test_client()

    response = client.get("/users")

    assert response.status_code == 302
    assert response.location.endswith("/login")


def test_admin_can_access_user_management():
    app_module.app.config["TESTING"] = True

    client = app_module.app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["username"] = "admin"
        session["role"] = "admin"

    response = client.get("/users")

    assert response.status_code == 200

def test_admin_can_reset_user_password():
    app_module.app.config["TESTING"] = True

    from auth.password import hash_password, verify_password
    from database.database import (
        create_user,
        get_user_by_username,
        get_connection,
    )

    username = "reset_test_user"

    connection = get_connection()
    connection.execute(
        "DELETE FROM users WHERE username = ?",
        (username,)
    )
    connection.commit()
    connection.close()

    try:
        user_id = create_user(
            username,
            hash_password("OldPassword123"),
            "staff"
        )

        client = app_module.app.test_client()

        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "admin"
            session["role"] = "admin"

        response = client.post(
            f"/users/{user_id}/password",
            data={
                "password": "NewPassword123"
            }
        )

        assert response.status_code == 302
        assert response.location.endswith("/users")

        user = get_user_by_username(username)

        assert user is not None
        assert verify_password(
            "NewPassword123",
            user["password_hash"]
        )

    finally:
        connection = get_connection()
        connection.execute(
            "DELETE FROM users WHERE username = ?",
            (username,)
        )
        connection.commit()
        connection.close()

def test_admin_password_reset_rejects_short_password():
    app_module.app.config["TESTING"] = True

    from auth.password import hash_password, verify_password
    from database.database import (
        create_user,
        get_user_by_username,
        get_connection,
    )

    username = "reset_short_test"

    connection = get_connection()
    connection.execute(
        "DELETE FROM users WHERE username = ?",
        (username,)
    )
    connection.commit()
    connection.close()

    try:
        user_id = create_user(
            username,
            hash_password("OldPassword123"),
            "staff"
        )

        client = app_module.app.test_client()

        with client.session_transaction() as session:
            session["user_id"] = 1
            session["username"] = "admin"
            session["role"] = "admin"

        response = client.post(
            f"/users/{user_id}/password",
            data={
                "password": "123"
            }
        )

        assert response.status_code == 302
        assert response.location.endswith("/users")

        user = get_user_by_username(username)

        assert user is not None
        assert verify_password(
            "OldPassword123",
            user["password_hash"]
        )

    finally:
        connection = get_connection()
        connection.execute(
            "DELETE FROM users WHERE username = ?",
            (username,)
        )
        connection.commit()
        connection.close()

def test_admin_password_reset_handles_missing_user():
    app_module.app.config["TESTING"] = True

    client = app_module.app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["username"] = "admin"
        session["role"] = "admin"

    response = client.post(
        "/users/999999/password",
        data={
            "password": "NewPassword123"
        }
    )

    assert response.status_code == 302
    assert response.location.endswith("/users")




