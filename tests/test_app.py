import app as app_module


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