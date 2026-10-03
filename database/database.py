import sqlite3
import os


DATABASE_PATH = os.path.join(os.path.dirname(__file__), "attendance.db")

def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

def get_user_by_username(username):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(""" 
        SELECT*
        FROM users 
        WHERE username = ?
        AND active = 1
""",(username,))
    user = cursor.fetchone()
    connection.close()
    return user

def get_user_by_id(user_id):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        """
            SELECT *
            FROM users
            WHERE id =?
        """,(user_id,)
    )
    user = cursor.fetchone()
    connection.close()
    return user

def get_all_users():
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        """ SELECT
                id,
                username,
                role,
                active,
                created_at
            FROM users
            ORDER BY username
        """)
    users = cursor.fetchall()
    connection.close()
    return users

def create_user(username, password_hash, role ="staff"):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            """INSERT INTO users(
                    username,
                    password_hash,
                    role,
                    active
                    )
                    VALUES (?,?,?,1)""",(
                        username,
                        password_hash,
                        role
                    )
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()

def update_user_role(user_id, role):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
            UPDATE users
            SET role =?
            WHERE id = ?
        """,(role,user_id)
    )
    updated = cursor.rowcount > 0

    connection.commit()
    connection.close()
    return updated

def deactivate_user(user_id):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        """ UPDATE users
        SET active=0
        WHERE id = ?
        """,(user_id,)
    )
    updated = cursor.rowcount > 0
    connection.commit()
    connection.close()
    return updated

def reactivate_user(user_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """UPDATE users
        SET active = 1
        WHERE id =?
        """,(user_id,)
    )
    updated = cursor.rowcount > 0
    connection.commit()
    connection.close()

    return updated

def get_all_user():
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        """
        SELECT 
            id,
            username,
            role,
            active,
            created_at
        FROM users
        ORDER BY username
        """
    )
    users = cursor.fetchall()
    connection.close()

    return users
def create_user(username,password_hash, role="staff"):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO users(
            username,
            password_hash,
            role,
            active)
            VALUES (?,?,?,1)
            """,(username,password_hash,role)
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()

def update_user_role(user_id, role):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE users
        SET role = ?
        WHERE id = ?
    """, (
        role,
        user_id
    ))

    updated = cursor.rowcount > 0

    connection.commit()
    connection.close()

    return updated

def deactive_user(user_id):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        """
            UPDATE users
            SET active = 0
            WHERE id =?
        """,(user_id,)
    )
    updated = cursor.rowcount >0
    connection.commit()
    connection.close()
    return updated

def reactive_user(user_id):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        """
        UPDATE users
        SET active =1
        WHERE id =?
        """,(user_id,)
    )
    updated = cursor.rowcount > 0
    connection.commit()
    connection.close()
    return updated

def update_user_password(user_id, password_hash):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE users
        SET password_hash = ?
        WHERE id = ?
    """, (
        password_hash,
        user_id
    ))

    connection.commit()
    connection.close()

def reset_user_password(user_id, password_hash):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE users
        SET password_hash = ?
        WHERE id = ?
    """, (
        password_hash,
        user_id
    ))

    updated = cursor.rowcount > 0

    connection.commit()
    connection.close()

    return updated


def initialize_database():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'admin',
            active INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
  """)
    cursor.execute("PRAGMA table_info(users)")
    user_columns = [column["name"] for column in cursor.fetchall()]

    if "active" not in user_columns:
        cursor.execute("""
            ALTER TABLE users
            ADD COLUMN active INTEGER NOT NULL DEFAULT 1
        """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            department TEXT,
            semester INTEGER,
            course_code TEXT,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
  """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT,
            status TEXT NOT NULL DEFAULT 'active'
        )
  """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (session_id)
                REFERENCES attendance_sessions(id),

            FOREIGN KEY (student_id)
                REFERENCES students(id),

            UNIQUE(session_id, student_id)
        )
  """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT NOT NULL,
            action TEXT NOT NULL,
            target TEXT,
            details TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (user_id)
                REFERENCES users(id)
    )
""")
    
    connection.commit()
    connection.close()

def add_student(student_id, name, department=None, semester=None, course_code=None):
    connection = get_connection()
    try: 
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO students (
            student_id,
            name,
            department,
            semester,
            course_code
            )
            VALUES (?,?,?,?,?)
    """,(
        student_id,
        name,
        department,
        semester,
        course_code
    ))

        connection.commit()
        student_database_id = cursor.lastrowid
        return student_database_id
    finally:
        connection.close()

def get_all_students():
    connection = get_connection()
    cursor =connection.cursor()

    cursor.execute("""
        SELECT * 
        FROM students 
        WHERE active = 1
        ORDER BY name
 """)
    students = cursor.fetchall()
    connection.close()
    return students

def get_archived_students():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(""" 
        SELECT *
        FROM students 
        WHERE active = 0
        ORDER BY name
""")
    students = cursor.fetchall()
    connection.close()
    return students

def get_student(student_database_id):
    connection = get_connection()
    cursor=connection.cursor()

    cursor.execute("""
        SELECT * FROM students 
        where id =?
 """, (student_database_id,))
    student = cursor.fetchone()
    connection.close()
    return student

def get_student_by_student_id(student_id):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(""" 
        SELECT * FROM students
        WHERE student_id=?
""",(student_id,))
    student = cursor.fetchone()
    connection.close()

    return student

def get_student_by_id(student_database_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(""" 
        SELECT *
        FROM students
        WHERE id = ?
""",(student_database_id,))
    student = cursor.fetchone()
    connection.close()
    return student

def update_student(
        student_database_id,
        student_id,
        name,
        department=None,
        semester=None,
        course_code=None
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE students 
        SET 
            student_id = ?,
            name = ?,
            department = ?,
            semester = ?,
            course_code = ?
        WHERE id = ?
 """, (
     student_id,
     name,
     department,
     semester,
     course_code,
     student_database_id
 ))

    connection.commit()
    connection.close()

def deactivate_student(student_database_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(""" 
        UPDATE students
        SET active = 0
        WHERE id =?
""",(student_database_id,))
    connection.commit()
    connection.close()

def reactivate_student(student_database_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(""" 
        UPDATE students 
        SET active = 1
        WHERE id = ?
""", (student_database_id,))
    connection.commit()
    connection.close()

def delete_student(student_database_id):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(""" 
        SELECT COUNT(*)
        FROM attendance
        WHERE student_id =?
""",(student_database_id,))
    
    attendance_count = cursor.fetchone()[0]

    if attendance_count > 0:
        connection.close()
        return False

    cursor.execute("""
        DELETE FROM students 
        WHERE id = ? 
""",(student_database_id,))
    
    delete = cursor.rowcount >0 

    connection.commit()
    connection.close()

    return delete

def get_active_attendance_session():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """ SELECT * 
        FROM attendance_sessions
        WHERE status = 'active'
        ORDER BY id DESC
        LIMIT 1"""
    )
    session = cursor.fetchone()
    connection.close()
    return session

def has_active_attendance_session():
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        """SELECT id
        FROM attendance_sessions
        WHERE status = 'active'
        LIMIT 1
        """
    )
    session = cursor.fetchone()
    connection.close()
    return session is not None

def create_attendance_session(date, start_time):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(""" 
        INSERT INTO attendance_sessions (
        date,
        start_time,
        status
        )
        VALUES (?,?,'active')
""",(
    date, 
    start_time
))
    connection.commit()
    session_id = cursor.lastrowid
    connection.close()

    return session_id

def get_attendance_session(session_id):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(""" 
        SELECT * 
        FROM attendance_sessions
        WHERE id = ?
""", (session_id,))
    session = cursor.fetchone()
    connection.close()
    return session

def get_all_attendance_sessions():
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(""" 
        SELECT * 
        FROM attendance_sessions
        ORDER BY date DESC, start_time DESC
""")
    sessions = cursor.fetchall()
    connection.close()
    return sessions

def get_student_count():
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        """ SELECT COUNT(*) AS total 
        FROM students
        """
    )
    result = cursor.fetchone()
    connection.close()
    return result["total"]

def get_attendance_session_count():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """ SELECT COUNT (*) AS total
        FROM attendance_sessions
        """
    )
    result = cursor.fetchone()
    connection.close()
    return result["total"]

def complete_attendance_session(session_id, end_time):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("""
        UPDATE attendance_sessions 
        SET 
            end_time = ?,
            status = 'completed'
        WHERE id = ?
""",(
    end_time, 
    session_id
))
    connection.commit()
    connection.close()

def complete_all_active_sessions(end_time):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(""" 
        UPDATE attendance_sessions
        SET end_time =?, status = 'completed'
        WHERE status = 'active'
""",(end_time,))

    connection.commit()
    connection.close()

def delete_attendance_session(session_id):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(""" 
        DELETE FROM attendance_sessions
        WHERE id=?
""", (session_id,))
    connection.commit()
    connection.close()

def mark_attendance(session_id, student_id, status):
    from datetime import datetime
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(""" 
        INSERT OR IGNORE INTO attendance(
        session_id,
        student_id,
        status,
        timestamp
        )
        VALUES(?,?,?,?)
""",(
    session_id,
    student_id,
    status,
    datetime.now()
))
    connection.commit()
    if cursor.rowcount == 0:
        attendance_id = None
    else:
        attendance_id = cursor.lastrowid

    connection.close()
    
    return attendance_id

def get_attendance_for_session(session_id):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(""" 
        SELECT 
            attendance.id,
            attendance.session_id,
            attendance.student_id,
            students.student_id AS student_code,
            students.name,
            attendance.status,
            attendance.timestamp
        FROM attendance
        JOIN students
            ON attendance.student_id = students.id
        WHERE attendance.session_id=?
        ORDER BY attendance.timestamp
""",(session_id,))
    attendance_records = cursor.fetchall()
    connection.close()
    return attendance_records

def get_attendance_for_student(student_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            attendance.id,
            attendance.session_id,
            attendance.student_id,
            students.student_id AS student_code,
            students.name,
            attendance.status,
            attendance.timestamp,
            attendance_sessions.date,
            attendance_sessions.start_time,
            attendance_sessions.end_time
        FROM attendance
        JOIN students
            ON attendance.student_id = students.id
        JOIN attendance_sessions
            ON attendance.session_id = attendance_sessions.id
        WHERE attendance.student_id = ?
        ORDER BY attendance.timestamp
    """, (student_id,))

    attendance_records = cursor.fetchall()
    connection.close()

    return attendance_records

def get_student_attendance_summary(student_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(""" 
        SELECT
            COUNT(*) AS total_classes,
            COALESCE(SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END),0) AS present_count,
            COALESCE(SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END),0) AS absent_count
        FROM attendance
        WHERE student_id = ?
""",(student_id,))
    summary = cursor.fetchone()
    connection.close()
    return summary

def delete_attendance_for_session(session_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(""" 
        DELETE FROM attendance
        WHERE session_id =? 
""",(session_id,))

    connection.commit()
    connection.close()

from datetime import datetime

def mark_absent_students(session_id):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        """SELECT id 
        FROM students
        WHERE active = 1 
        AND id NOT IN (
            SELECT student_id
            FROM attendance
            WHERE session_id=?
            )
            """,
            (session_id,))
    absent_students = cursor.fetchall()
    for student in absent_students:
        cursor.execute(""" 
            INSERT INTO attendance(
                session_id,
                student_id,
                status,
                timestamp
                )
                VALUES(?,?,?,?)
""", (session_id, student["id"], "Absent", datetime.now()))
    connection.commit()
    connection.close()

def get_attendance_counts_for_session(session_id):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """ SELECT
                COUNT(*) AS total,
                COALESCE(SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END),0) AS present,
                COALESCE(SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END),0) AS absent
            FROM attendance
            WHERE session_id = ?
""",(session_id,))
    result = cursor.fetchone()
    connection.close()
    return result

def get_today_attendance_session_count():
    from datetime import datetime
    today = datetime.now().strftime("%Y-%m-%d")

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """ SELECT COUNT(*) AS total 
        FROM attendance_sessions
        WHERE date = ? 
        """,
    (today,))
    result = cursor.fetchone()
    connection.close()
    return result["total"]

def get_overall_attendance_total():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """ 
        SELECT
            COUNT(*) AS total_records,
            COALESCE(SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END),0) AS present,
            COALESCE(SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END), 0) AS absent
        FROM attendance
""" 
    )
    result = cursor.fetchone()
    connection.close()
    return result

def add_audit_log(user_id, username, action, target=None, details=None):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO audit_logs (
            user_id,
            username,
            action,
            target,
            details
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        user_id,
        username,
        action,
        target,
        details
    ))

    connection.commit()
    connection.close()


def get_all_audit_logs():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            id,
            user_id,
            username,
            action,
            target,
            details,
            timestamp
        FROM audit_logs
        ORDER BY id DESC
    """)

    logs = cursor.fetchall()
    connection.close()

    return logs

def get_paginated_attendance_sessions(
    page,
    per_page=50
):

    offset = (page - 1) * per_page

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            attendance_sessions.id,
            attendance_sessions.date,
            attendance_sessions.start_time,
            attendance_sessions.end_time,
            attendance_sessions.status,

            COALESCE(
                SUM(
                    CASE
                        WHEN attendance.status = 'Present'
                        THEN 1
                        ELSE 0
                    END
                ),
                0
            ) AS present,

            COALESCE(
                SUM(
                    CASE
                        WHEN attendance.status = 'Absent'
                        THEN 1
                        ELSE 0
                    END
                ),
                0
            ) AS absent

        FROM attendance_sessions

        LEFT JOIN attendance
            ON attendance.session_id =
               attendance_sessions.id

        GROUP BY
            attendance_sessions.id,
            attendance_sessions.date,
            attendance_sessions.start_time,
            attendance_sessions.end_time,
            attendance_sessions.status

        ORDER BY
            attendance_sessions.date DESC,
            attendance_sessions.id DESC

        LIMIT ?
        OFFSET ?
        """,
        (per_page, offset)
    )

    sessions = cursor.fetchall()

    connection.close()

    return sessions

def delete_user(user_id):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        #keep audit history, but remove the account refrence.
        cursor.execute(
            """
            UPDATE audit_logs
            SET user_id = NULL
            WHERE user_id = ?
            """,
            (user_id,)
        )
        deleted = cursor.rowcount > 0
        connection.commit()
        return deleted 
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()
    print("Database initialized successfully.")
    print(f"Database location: {DATABASE_PATH}")