from flask import Flask, session, request, render_template, redirect, url_for, flash, Response
from auth.authentication import authenticate_user
from database.database import (get_all_students,
                               get_archived_students,
                               get_all_attendance_sessions,
                               get_student_count,
                               get_attendance_session_count,
                               get_today_attendance_session_count,
                               get_student_attendance_summary,
                               get_student_by_id,
                               get_active_attendance_session,
                               complete_attendance_session,
                               get_attendance_session,
                               get_paginated_attendance_sessions)
from student.student_manager import register_student
from recognition.face_registration import (
    capture_face_samples,
    )
from recognition.face_encoding import has_face_samples, get_student_face_directory
from recognition.trainer import train_model
from attendance.attendance_manager import start_attendance_session, end_attendance_session
from database.database import mark_absent_students
from camera.attendance_camera import run_camera_attendance
from database.database import (get_attendance_for_session,
                               get_attendance_counts_for_session,
                               get_overall_attendance_total,
                               get_student_by_student_id,
                               delete_student
                               )
from database.database import (
    get_all_users,
    create_user,
    update_user_role,
    deactivate_user,
    reactivate_user,
    get_user_by_id,
    reset_user_password,
    delete_user
)
from recognition.face_recognition import (
            reload_known_face_database
        )
from database.database import initialize_database
from recognition.face_recognition import known_face_database
from auth.password import hash_password

import shutil
from dotenv import load_dotenv
import os
import io
import csv
import sqlite3
from functools import wraps
browser_attendance_states = {}

app = Flask(__name__)
load_dotenv()

app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

initialize_database()

def admin_required(function):

    @wraps(function)
    def decorated_function(*args, **kwargs):

        if "user_id" not in session:
            return redirect(url_for("login"))

        # Older sessions/tests may contain only user_id.
        # Load the current user information from the database.
        if "role" not in session or "username" not in session:
            from database.database import get_user_by_id

            user = get_user_by_id(session["user_id"])

            if user is None:
                session.clear()
                return redirect(url_for("login"))

            session["username"] = user["username"]
            session["role"] = user["role"]

        if session.get("role") != "admin":
            flash(
                "Administrator access required.",
                "error"
            )
            return redirect(url_for("dashboard"))

        return function(*args, **kwargs)

    return decorated_function

@app.route("/users")
@admin_required
def users():
    users = get_all_users()
    return render_template(
        "users.html",
        users= users
    )

@app.route("/users/create",methods=["POST"])
@admin_required
def create_user_account():
    username = request.form["username"].strip()
    password = request.form["password"]
    role = request.form.get("role","staff")

    if not username:
        flash("Username is required.","error")
        return redirect(url_for("users"))
    if len(password) < 8:
        flash("Passwoed must be at least 8 characters.","error")
        return redirect(url_for("users"))
    if role not in ("admin","staff"):
        flash("Invalid user role.","error")
        return redirect(url_for("users"))

    try:
        create_user(
            username,
            hash_password(password),
            role
        )
        flash(
            f"User '{username}' created successfully.",
            "success"
        )
    except sqlite3.IntegrityError:
        flash(
            f"Username '{username}' already exists.","error"
        )

    return redirect(url_for("users"))

@app.route("/users/<int:user_id>/role", methods = ["POST"])
@admin_required
def change_user_role(user_id):
    user = get_user_by_id(user_id)

    if user is None:
        flash("User not found.","error")
        return redirect(url_for("users"))

    new_role = request.form.get("role")

    if new_role not in ("admin","staff"):
        flash("Invalid user role.","error")
        return redirect(url_for("users"))

    current_role = user["role"]

    if current_role == new_role:
        flash("User role is already set to that value.","error")
        return redirect(url_for("users"))

    #Prevent demoting the last active administrator.
    if(
        user_id == session.get("user_id")
        and current_role == "admin"
        and new_role == "staff"
    ):
        flash(
            "You cannoot remove administrator access from your own account.",
            "error"
        )
        return redirect(url_for("users"))

    if current_role == "admin" and new_role == "staff" and user["active"] == 1:
        active_admins = [
            current_user
            for current_user in get_all_users()
            if current_user["role"] == "admin"
            and current_user["active"] == 1
        ]
        if len(active_admins)<= 1:
            flash(
                "The last acive administration cannot be changed to staff.",
                "success"
            )
            return redirect(url_for("users"))

    update_user_role(user_id, new_role)

    #Keep the logged-in administrator's session role corrent.
    if user_id == session.get("user_id"):
        session["role"] = new_role

    flash(
        f"Role updated for '{user['username']}'",
        "success"
    )
    return redirect(url_for("users"))

@app.route("/users/<int:user_id>/toggle", methods=["POST"])
@admin_required
def toggle_user_status(user_id):
    user = get_user_by_id(user_id)

    if user is None:
        flash("User not found.","error")
        return redirect(url_for("users"))
    #An administrator cannot disable own account 
    if user_id == session.get("user_id"):
        flash(
            "You cannot disable your own account.",
            "error"
        )
        return redirect(url_for("users"))

    if user["active"] == 1:
        #Prevent disabling the last active administrator.
        if user["role"] == "admin":
            active_admins=[
                create_user
                for current_user in get_all_users()
                if current_user["role"]=="admin"
                and current_user["active"] == 1
            ]
            if len(active_admins) <= 1:
                flash(
                    "The last active administrator cannot be disabled.",
                    "error"
                )
                return redirect(url_for("users"))
        deactivate_user(user_id)

        flash(
            f"User '{user['username']}' has been deactivated.",
            "success"
        )
    else:
        reactivate_user(user_id)
        flash(
            f"User '{user['username']}' has been activated.","success"
        )
    return redirect(url_for("users"))\

@app.route("/users/<int:user_id>/delete", methods = ["POST"])
@admin_required
def delete_user_account(user_id):

    user = get_user_by_id(user_id)

    if user is None:
        flash("User not found.","error")
        return redirect(url_for("users"))

    #Prevent deleting the currently logged-in account.

    if user_id == session.get("user_id"):
        flash("You cannot delete your own account.","error")
        return redirect(url_for("users"))

    # Protect the last active administrator.
    if user["role"] == "admin" and user["active"] == 1:

        active_admins = [
                current_user
                for current_user in get_all_user()
                if current_user["role"] == "admin"
                and current_user["active"] == 1
        ]
        if len(active_admins)<=1:
            flash(
                "The last active administrator cannot be deleted.","error"
            )
            return redirect(url_for("users"))
        deleted = delete_user(user_id)

        if deleted:
            flash(
                f"User'{user['username']}' was permanently deleted.","success"
            )
        else:
            flash("Unable to delete user.","error")

        return redirect(url_for("users"))



@app.route("/users/<int:user_id>/password", methods=["POST"])
@admin_required
def reset_user_password_route(user_id):
    user = get_user_by_id(user_id)

    if user is None:
        flash("User not found.", "error")
        return redirect(url_for("users"))

    password = request.form.get("password", "")

    if len(password) < 8:
        flash("Password must be at least 8 characters.", "error")
        return redirect(url_for("users"))

    password_hash = hash_password(password)

    reset_user_password(user_id, password_hash)

    flash(f"Password reset successfully for '{user['username']}'.", "success")
    return redirect(url_for("users"))

    
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method =="POST":

        username = request.form["username"]
        password = request.form["password"]

        user = authenticate_user(username, password)

        if user is not None:
            session["user_id"]=user["id"]
            session["username"]=user["username"]
            session["role"]=user["role"]

            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "error")
        return render_template("login.html")
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    student_count = get_student_count()
    session_count = get_attendance_session_count()
    today_session_count = get_today_attendance_session_count()
    active_session = get_active_attendance_session()

    return render_template(
        "dashboard.html",
        username=session["username"],
        student_count = student_count,
        session_count = session_count,
        today_session_count=today_session_count,
        active_session=active_session
        )

@app.route("/change-password", methods=["GET", "POST"])
@admin_required
def change_password():
    if "user_id" not in session:
        return redirect(url_for("login"))

    from database.database import get_user_by_username
    from database.database import update_user_password
    from auth.password import verify_password, hash_password

    if request.method == "POST":

        current_password = request.form["current_password"]
        new_password = request.form["new_password"]
        confirm_password = request.form["confirm_password"]

        user = get_user_by_username(session["username"])

        if user is None:
            return "User not found", 404

        if not verify_password(
            current_password,
            user["password_hash"]
        ):
            return render_template(
                "change_password.html",
                error="Current password is incorrect."
            )

        if new_password != confirm_password:
            return render_template(
                "change_password.html",
                error="New passwords do not match."
            )

        if len(new_password) < 8:
            return render_template(
                "change_password.html",
                error="New password must be at least 8 characters long."
            )

        new_password_hash = hash_password(new_password)

        update_user_password(
            user["id"],
            new_password_hash
        )

        flash(
            "Password changed successfully.",
            "success"
        )

        return redirect(url_for("dashboard"))

    return render_template("change_password.html")

@app.route("/reports")
@admin_required
def reports():

    if "user_id" not in session:
        return redirect(url_for("login"))

    from database.database import (
        get_paginated_attendance_sessions,
        get_attendance_session_count,
        get_overall_attendance_total
    )

    page = request.args.get("page", 1, type=int)

    if page < 1:
        page = 1

    per_page = 50

    total_sessions = get_attendance_session_count()

    total_pages = (
        (total_sessions + per_page - 1) // per_page
        if total_sessions > 0
        else 1
    )

    if page > total_pages:
        page = total_pages

    sessions = get_paginated_attendance_sessions(
        page,
        per_page
    )

    overall_totals = get_overall_attendance_total()

    attendance_percentage = 0

    if overall_totals["total_records"] > 0:

        attendance_percentage = (
            overall_totals["present"]
            / overall_totals["total_records"]
        ) * 100

    student_summaries = {}

    students = get_all_students()

    for student in students:

        student_id = student["id"]

        summary = get_student_attendance_summary(
            student_id
        )

        if summary["total_classes"] > 0:

            student_percentage = (
                summary["present_count"]
                / summary["total_classes"]
            ) * 100

        else:

            student_percentage = 0

        student_summaries[student_id] = {

            "total_classes":
                summary["total_classes"],

            "present_count":
                summary["present_count"],

            "absent_count":
                summary["absent_count"],

            "attendance_percentage":
                student_percentage
        }

    return render_template(
        "reports.html",

        sessions=sessions,

        overall_totals=overall_totals,

        attendance_percentage=attendance_percentage,

        student_summaries=student_summaries,

        students=students,

        total_sessions=total_sessions,

        current_page=page,

        total_pages=total_pages,

        per_page=per_page
    )

@app.route("/reports/export")
@admin_required
def export_reports():
    if "user_id" not in session:
        return redirect(url_for("login"))
    from database.database import get_connection
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        """SELECT 
                attendance_sessions.id AS session_id,
                attendance_sessions.date,
                attendance_sessions.start_time,
                attendance_sessions.end_time,
                students.student_id,
                students.name,
                students.department,
                students.semester,
                students.course_code,
                attendance.status,
                attendance.timestamp
            FROM attendance
            JOIN attendance_sessions
                ON attendance.session_id = attendance_sessions.id
            JOIN students
                ON attendance.student_id = students.id
            ORDER BY 
                attendance_sessions.date DESC,
                attendance_sessions.id DESC,
                students.name

        """
    )
    records = cursor.fetchall()
    connection.close()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Session ID",
        "Date",
        "Start Time",
        "End Time",
        "Student ID",
        "Name",
        "Department",
        "Semester",
        "course Code",
        "Status",
        "Timestamp"
    ])
    for record in records:
        writer.writerow([
            record["session_id"],
            record["date"],
            record["start_time"] or "",
            record["end_time"] or "",
            record["student_id"],
            record["name"],
            record["department"] or "",
            record["semester"] or "",
            record["course_code"] or "",
            record["status"],
            record["timestamp"]
        ])
    output.seek(0)

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=attendance_reports.csv"
        }
    )

@app.route("/students")
@admin_required
def students():
    if "user_id" not in session:
        return redirect(url_for("login"))

    students=get_all_students()
    return render_template("students.html",students=students)

@app.route("/students/<int:student_id>/edit", methods = ["GET","POST"])
@admin_required
def edit_students(student_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    import sqlite3
    from database.database import get_student_by_id
    from database.database import update_student
    student = get_student_by_id(student_id)

    if student is None:
        return "Student not found",404
    if request.method =="POST":
        student_code = student["student_id"]
        name = request.form["name"].strip()
        department = request.form.get("department") or None
        semester = request.form.get("semester") or None
        course_code = request.form.get("course_code") or None

        try:
            if semester is not None:
                semester = int(semester)

            update_student(
                student_id,
                student_code,
                name,
                department,
                semester,
                course_code
            )
            flash("Student information updated successfully.","success")
            return redirect(url_for("students"))
        except (ValueError, sqlite3.IntegrityError):
            return render_template(
                "edit_student.html",
                student=student,
                error="Unable to update student information."
            )
    return render_template(
        "edit_student.html",
        student=student
    )

@app.route("/students/<int:student_id>/face/update", methods=["POST"])
@admin_required
def update_student_face(student_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    from database.database import get_student_by_id
    from recognition.face_registration import capture_face_samples
    from recognition.trainer import train_model

    student = get_student_by_id(student_id)

    if student is None:
        return "Student not found", 404

    if student["active"]!=1:
        flash(
            "Cannot update face samples for an archived student."
            "error"
        )
        return redirect(url_for("students"))

    try:
        capture_face_samples(
            student["student_id"],
            60
        )

        train_model()

        flash(
            "Student face samples updated and model retrained successfully.",
            "success"
        )

    except (ValueError, RuntimeError) as error:
        flash(
            f"Face update failed: {error}",
            "error"
        )

    return redirect(url_for("students"))

@app.route("/students/<int:student_id>/face/update-browser",
           methods = ["GET"])
@admin_required
def update_student_face_browser(student_id):
    student = get_student_by_id(student_id)
    if student is None:
        return "Student not found",404
    if student["active"] !=1:
        flash(
            "Cannot update face data for an archived student.",
            "error"
        )
        return redirect(url_for("students"))

    return render_template(
        "register.html",
        capture_mode = True,
        registered_student_id = student["student_id"],
        registered_student_name = student["name"],
        required_samples = 40,
        replace_existing = True
    )
    
@app.route(
        "/students/<string:student_code>/face/prepare-update", methods = ["POST"]
)
@admin_required
def prepare_student_face_update(student_code):

    student = get_student_by_student_id(
        student_code
    )

    if student is None:
        return {
            "success": False,
            "error": "Student not found."
        }, 404

    if student["active"] != 1:
        return {
            "success": False,
            "error": (
                "Cannot update face data for an archived student."
            )
        }, 400

    try:

        from recognition.face_registration import (
            prepare_face_update
        )

        prepare_face_update(
            student_code
        )

        return {
            "success": True,
            "message": (
                "Face update prepared safely."
            )
        }

    except Exception as error:

        return {
            "success": False,
            "error": str(error)
        }, 500


@app.route("/students/archived")
@admin_required
def archived_students():
    if "user_id" not in session:
        return redirect(url_for("login"))

    students = get_archived_students()
    return render_template(
        "archived_students.html",
        students=students
    )

@app.route("/students/<int:student_id>/restore",methods =["POST"])
@admin_required
def restore_student(student_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    from database.database import reactivate_student
    reactivate_student(student_id)
    flash("Student restored successfully.","success")
    return redirect(url_for("archived_students"))

@app.route("/students/<int:student_id>/delete",methods = ["POST"])
@admin_required
def permanently_delete_student(student_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    student = get_student_by_id(student_id)

    if student is None:
        flash("Student not found.","error")
        return redirect(url_for("archived_students"))

    if student["active"] == 1:
        flash(
            "Active students can be permanently deleted. Archive the student first.",
            "error"
            )
        return redirect(url_for("students"))
    deleted = delete_student(student_id)
    if not deleted:
        flash("Student cannot be permanently deleted because attendance history exists.","error")
        return redirect(url_for("archived_students"))

    face_folder = os.path.join(
        app.root_path,
        "recognition",
        "known_faces",
        student["student_id"]
    )
    if os.path.isdir(face_folder):
        shutil.rmtree(face_folder)
        from recognition.trainer import train_model
        try:
            train_model()
        except ValueError:
            pass

    flash("Student permanently deleted.","success")
    return redirect(url_for("archived_students"))

@app.route("/students/<int:student_id>/archive", methods=["POST"])
@admin_required
def archive_students(student_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    
    from database.database import deactivate_student

    deactivate_student(student_id)
    flash("Student archived successfully.","success")
    return redirect(url_for("students"))

@app.route("/attendance", methods = ["GET","POST"])
def attendance():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        try:
            session_id = start_attendance_session()
            
        except RuntimeError as error:
            flash(str(error), "error")
            return redirect(url_for("attendance"))

        camera_error = None

        try:
            run_camera_attendance(session_id)
        except Exception as error:
            camera_error = error
        finally:
            end_attendance_session(session_id)

        if camera_error:
            flash(f"Attendance camera error: {camera_error}", "error")

        mark_absent_students(session_id)
        records = get_attendance_for_session(session_id)
        attendance_session = get_attendance_session(session_id)

        return render_template(
            "attendance.html",
            records=records,
            session_id = session_id,
            attendance_session = attendance_session
        )
    active_session = get_active_attendance_session()
    return render_template("attendance.html",active_session=active_session)

@app.route(
    "/attendance/browser/start",
    methods=["POST"]
)
def start_browser_attendance():

    if "user_id" not in session:
        return redirect(url_for("login"))

    session_id = None

    try:

        session_id = start_attendance_session()

        

        browser_attendance_states[
            session_id
        ] = {
            "marked_names_codes": set(),
            "recognition_history": {}
        }

        attendance_session = (
            get_attendance_session(
                session_id
            )
        )

        return render_template(
            "attendance.html",
            browser_mode=True,
            session_id=session_id,
            attendance_session=attendance_session,
            active_session=attendance_session,
            records=None
        )

    except RuntimeError as error:

        flash(
            str(error),
            "error"
        )

        return redirect(
            url_for("attendance")
        )

    except Exception as error:

        if session_id is not None:

            try:
                end_attendance_session(
                    session_id
                )
            except Exception:
                pass

        flash(
            f"Could not start browser attendance: {error}",
            "error"
        )

        return redirect(
            url_for("attendance")
        )


@app.route(
    "/attendance/browser/<int:session_id>/frame",
    methods=["POST"]
)
def browser_attendance_frame(session_id):

    if "user_id" not in session:
        return {
            "success": False,
            "error": "Authentication required."
        }, 401

    active_session = (
        get_active_attendance_session()
    )

    if (
        active_session is None
        or active_session["id"] != session_id
    ):
        return {
            "success": False,
            "error": "Attendance session is no longer active."
        }, 400

    state = browser_attendance_states.get(
        session_id
    )

    if state is None:
        return {
            "success": False,
            "error": "Browser attendance session not found."
        }, 400

    image_bytes = request.get_data()

    if not image_bytes:
        return {
            "success": False,
            "error": "No camera frame received."
        }, 400

    try:

        from camera.attendance_camera import (
            process_browser_attendance_frame
        )

        result = process_browser_attendance_frame(
            image_bytes,
            session_id,
            state["marked_names_codes"],
            state["recognition_history"]
        )

        return {
            "success": True,
            **result
        }

    except Exception as error:

        return {
            "success": False,
            "error": str(error)
        }, 500


@app.route(
    "/attendance/browser/<int:session_id>/end",
    methods=["POST"]
)
def end_browser_attendance(session_id):

    if "user_id" not in session:
        return {
            "success": False,
            "error": "Authentication required."
        }, 401

    active_session = (
        get_active_attendance_session()
    )

    if (
        active_session is None
        or active_session["id"] != session_id
    ):
        return {
            "success": False,
            "error": "Attendance session is no longer active."
        }, 400

    try:

        end_attendance_session(
            session_id
        )

        mark_absent_students(
            session_id
        )

        browser_attendance_states.pop(
            session_id,
            None
        )

        return {
            "success": True,
            "redirect_url": url_for(
                "attendance_history_detail",
                session_id=session_id
            )
        }

    except Exception as error:

        return {
            "success": False,
            "error": str(error)
        }, 500

@app.route("/attendance/history")
def attendance_history():
    if "user_id" not in session:
        return redirect(url_for("login"))

    sessions = get_all_attendance_sessions()
    session_counts ={} 
    for attendance_session in sessions:
        session_id = attendance_session["id"]
        session_counts[session_id]=get_attendance_counts_for_session(
            session_id
        )
    return render_template(
        "attendance_history.html",
        sessions = sessions,
        session_counts=session_counts
    )

@app.route("/attendance/active")
def active_attendance():
    if "user_id" not in session:
        return redirect(url_for("login"))

    active_session = get_active_attendance_session()
    return render_template(
        "active_attendance.html",
        active_session = active_session
    )

@app.route("/attendance/active/end", methods=["POST"])
def end_active_attendance():
    if "user_id" not in session:
        return redirect(url_for("login"))
    active_session = get_active_attendance_session()

    if active_session is None:
        flash("There is no active attendance session.","error")
        return redirect(url_for("active_attendance"))

    from datetime import datetime
    complete_attendance_session(
        active_session["id"],
        datetime.now().strftime("%H:%M:%S")
    )
    flash("Active attendance session ended successfully.","success")
    return redirect(url_for("active_attendance"))

@app.route("/students/<int:student_id>/attendance")
def student_attendance_history(student_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    from database.database import get_student_by_id
    from database.database import get_attendance_for_student

    student = get_student_by_id(student_id)

    if student is None:
        return "Student not found", 404

    records = get_attendance_for_student(student_id)
    total_sessions = len(records)
    present_count = sum(
        1 for record in records
        if record["status"] =="Present"
    )
    absent_count = sum(
        1 for record in records
        if record["status"]=="Absent"
    )
    attendance_rate = (
        (present_count/total_sessions)* 100
        if total_sessions>0
        else 0
    )

    return render_template(
        "student_attendance_history.html",
        student=student,
        records=records,
        total_sessions = total_sessions,
        present_count = present_count,
        absent_count = absent_count,
        attendance_rate = attendance_rate
    )

@app.route("/attendance/history/<int:session_id>")
def attendance_history_detail(session_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    from database.database import get_attendance_for_session
    
    records = get_attendance_for_session(session_id)
    attendance_session = get_attendance_session(session_id)

    return render_template(
        "attendance_session_detail.html",
        session_id = session_id,
        records=records,
        attendance_session = attendance_session
    )


@app.route("/students/register", methods=["GET","POST"])
@admin_required
def register_student_page():
    if request.method == "POST":
        student_id = request.form.get("student_id","").strip()
        name = request.form.get("name","").strip()
        department = request.form.get("department","").strip()

        semester_value = request.form.get("semester","").strip()
        semester = request.form.get("course_code","").strip()

        course_code = request.form.get("course_code","").strip()

        if not student_id:
            return render_template(
                "register.html",
                error = "Student Id is required.",
                student_id=student_id,
                name=name,
                department = department,
                semester=semester,
                course_code = course_code
            )
        if not name:
            return render_template(
                "register.html",
                error = "student Name is required.",
                student_id=student_id,
                name=name,
                department=department,
                semester=semester,
                course_code=course_code
            )
        try:
            register_student(
                student_id,
                name,
                department,
                semester,
                course_code
            )
        except Exception as error:
            return render_template(
                "register.html",
                error = f"Student registration failed: {error}",
                student_id=student_id,
                name=name,
                department=department,
                semester = semester,
                course_code=course_code
            )
        return render_template(
            "register.html",
            capture_mode =True,
            registered_student_id = student_id,
            registered_student_name=name,
            required_samples = 40
        )
        
    return render_template("register.html")

@app.route("/students/<string:student_code>/face/capture", methods = ["POST"])
@admin_required
def capture_student_face(student_code):
    from recognition.face_registration import(
        save_browser_face_sample
    )
    student = get_student_by_student_id(student_code)
    if student is None:
        return {
            "success":False,
            "error":"student not found."
        }, 404
    if student["active"]!=1:
        return {
            "success":False,
            "error":"Cannot capture face data for an archived student."
        },400

    image_bytes = request.get_data()
    if not image_bytes:
        return {
            "success":False,
            "error":"No image data was received."
        },400
    
    try:
        result = save_browser_face_sample(
            student_code,
            image_bytes,
            40
        )
        return{
            "success":True,
            **result
        }
    except Exception as error:
        return {
            "success": False,
            "error":str(error)
        }, 500


@app.route("/students/<student_code>/face/complete",methods=["POST"])
@admin_required
def complete_student_face_registration(student_code):

    student = get_student_by_student_id(
        student_code
    )

    if student is None:
        return {
            "success": False,
            "error": "Student not found."
        }, 404

    if student["active"] != 1:
        return {
            "success": False,
            "error": (
                "Cannot complete face registration "
                "for an archived student."
            )
        }, 400

    try:

        from recognition.face_registration import (
            get_face_update_staging_directory,
            get_face_update_sample_count,
            commit_face_update
        )

        staging_directory = (
            get_face_update_staging_directory(
                student_code
            )
        )

        # Existing-student browser update.
        if os.path.isdir(staging_directory):

            staged_count = (
                get_face_update_sample_count(
                    student_code
                )
            )

            if staged_count < 40:
                return {
                    "success": False,
                    "error": (
                        f"Only {staged_count}/40 "
                        "face samples captured."
                    )
                }, 400

            
            def train_and_reload():
                train_model()

                database = reload_known_face_database()

                student_embeddings = database.get(
                    student_code,
                    []
                )

                if not student_embeddings:
                    raise RuntimeError(
                        "SFace could not generate embeddings "
                        "for the updated student."
                    )
                

            commit_face_update(
                student_code,
                train_and_reload
            )

        # New-student browser registration.
        else:

            if not has_face_samples(
                student_code
            ):
                return {
                    "success": False,
                    "error": "No face samples were found."
                }, 400

            
            train_model()

            database = reload_known_face_database()

            student_embeddings = database.get(
                student_code,
                []
            )

            if not student_embeddings:
                raise RuntimeError(
                    "SFace could not generate embeddings "
                    "for the new student. Please check the "
                    "captured face samples."
                )
            

        return {
            "success": True,
            "message": (
                "Face registration completed and "
                "model trained successfully."
            )
        }

    except Exception as error:

        return {
            "success": False,
            "error": (
                f"Model training failed: {error}"
            )
        }, 500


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

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.","success")
    return redirect(url_for("login"))

@app.route("/")
def home():
    return redirect(url_for("login"))
if __name__ == "__main__":
    app.run(debug=True)