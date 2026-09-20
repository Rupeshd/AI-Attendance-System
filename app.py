from flask import Flask, session, request, render_template, redirect, url_for, flash
from auth.authentication import authenticate_user
from database.database import (get_all_students,
                               get_archived_students,
                               get_all_attendance_sessions,
                               get_student_count,
                               get_attendance_session_count,
                               get_today_attendance_session_count,
                               get_student_attendance_summary)
from student.student_manager import register_student
from recognition.face_registration import capture_face_samples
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
import shutil
from dotenv import load_dotenv
import os

app = Flask(__name__)
load_dotenv()

app.secret_key = os.getenv("SECRET_KEY")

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

    return render_template(
        "dashboard.html",
        username=session["username"],
        student_count = student_count,
        session_count = session_count,
        today_session_count=today_session_count
        )

@app.route("/reports")
def reports():
    if "user_id" not in session:
        return redirect(url_for("login"))

    sessions = get_all_attendance_sessions()
    overall_totals = get_overall_attendance_total()
    attendance_percentage = 0
    if overall_totals["total_records"]>0:
        attendance_percentage=(
            overall_totals["present"]/overall_totals["total_records"])*100
    session_counts = {}

    student_summaries = {}
    for student in get_all_students():
        student_id = student["id"]

        summary = get_student_attendance_summary(student_id)

        if summary["total_classes"]>0:
            student_percentage =(
                summary["present_count"]
                /summary["total_classes"]
            )*100
        else:
            student_percentage = 0

        student_summaries[student_id] = {
            "total_classes": summary["total_classes"],
            "present_count": summary["present_count"],
            "absent_count": summary["absent_count"],
            "attendance_percentage": student_percentage
        }

    for attendance_session in sessions:
        session_id = attendance_session["id"]
        session_counts[session_id] = get_attendance_counts_for_session(session_id)

    return render_template(
        "reports.html",
        sessions=sessions,
        session_counts=session_counts,
        overall_totals=overall_totals,
        attendance_percentage=attendance_percentage,
        student_summaries=student_summaries,
        students=get_all_students()
    )

@app.route("/students")
def students():
    if "user_id" not in session:
        return redirect(url_for("login"))

    students=get_all_students()
    return render_template("students.html",students=students)

@app.route("/students/archived")
def archived_students():
    if "user_id" not in session:
        return redirect(url_for("login"))

    students = get_archived_students()
    return render_template(
        "archived_students.html",
        students=students
    )

@app.route("/students/<int:student_id>/restore",methods =["POST"])
def restore_student(student_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    from database.database import reactivate_student
    reactivate_student(student_id)
    flash("Student restored successfully.","success")
    return redirect(url_for("archived_students"))

@app.route("/students/<int:student_id>/archive", methods=["POST"])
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
        session_id = start_attendance_session()

        try:
            run_camera_attendance(session_id)
        except Exception as error:
            flash(f"Attendance camera error: {error}","error")
            return redirect(url_for("attendance"))
        finally:
            end_attendance_session(session_id)

        mark_absent_students(session_id)
        records = get_attendance_for_session(session_id)

        return render_template(
            "attendance.html",
            records=records,
            session_id = session_id
        )

    return render_template("attendance.html")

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

    return render_template(
        "student_attendance_history.html",
        student=student,
        records=records
    )

@app.route("/attendance/history/<int:session_id>")
def attendance_history_detail(session_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    from database.database import get_attendance_for_session
    
    records = get_attendance_for_session(session_id)

    return render_template(
        "attendance_session_detail.html",
        session_id = session_id,
        records=records
    )

@app.route("/students/register", methods=["GET","POST"])
def register_student_page():
    if "user_id" not in session:
        return redirect(url_for("login"))
    if request.method == "POST":
        student_id = request.form["student_id"]
        name = request.form["name"]
        department = request.form.get("department")
        semester= request.form.get("semester")
        course_code = request.form.get("course_code")
        try:
            register_student(
                student_id,
                name,
                department,
                semester,
                course_code
            )
            if not has_face_samples(name):
                capture_face_samples(name,40)

                if not has_face_samples(name):
                    student =  get_student_by_student_id(student_id)
                    if student:
                        delete_student(student["id"])

                    shutil.rmtree(
                        get_student_face_directory(name),
                        ignore_errors=True
                    )
                    raise ValueError("Face registration was incomplete. Please capture all 40 samples.")

            train_model()
        except ValueError as error:
            return render_template(
                "register.html",
                error=str(error),
                student_id=student_id,
                name=name,
                department=department,
                semester=semester,
                course_code=course_code
            )
        flash("Student registered successfully.", "success")
        return redirect(url_for("students"))
    
    return render_template("register.html")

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