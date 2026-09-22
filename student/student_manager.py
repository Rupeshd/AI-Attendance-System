import re
import sqlite3
from database.database import add_student,get_all_students, get_all_attendance_sessions,get_student_by_student_id, update_student

def register_student(
        student_id,
        name,
        department = None,
        semester = None,
        course_code = None
):
    if not student_id or not student_id.strip():
        raise ValueError("Student ID is required")
    
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,30}", student_id.strip()):
         raise ValueError(
        "Student ID may contain only letters, numbers,hyphens, and underscores"
         )

    if not name or not name.strip():
        raise ValueError("Student name is required")
    try:    
        return add_student(
            student_id,
            name,
            department,
            semester,
            course_code
        )
    except sqlite3.IntegrityError:
        raise ValueError("Student ID already exists")

def get_students():
    return get_all_students()

def find_student(student_id):
    return get_student_by_student_id(student_id)

def update_student_record(
        student_database_id,
        student_id,
        name,
        department=None,
        semester=None,
        course_code=None
):
    if not student_id or not student_id.strip():
        raise ValueError("Student Id is required")
    
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,30}", student_id.strip()):
         raise ValueError(
        "Student ID may contain only letters, numbers,hyphens, and underscores"
         )
    if not name or not name.strip():
        raise ValueError("Student name is required")

    try:
        update_student(
            student_database_id,
            student_id,
            name,
            department,
            semester,
            course_code
        )
    except sqlite3.IntegrityError:
        raise ValueError("Student ID already exists")