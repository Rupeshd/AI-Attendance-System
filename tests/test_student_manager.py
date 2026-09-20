from student.student_manager import register_student, find_student,get_students
from database.database import get_student, delete_student

def test_register_student():
    student_database_id = register_student(
        "TEST012",
        "Manager Test",
        "Computer Science",
        6,
        "CS601"
    )

    try: 
        student = get_student(student_database_id)

        assert student is not None
        assert student["student_id"]=="TEST012"
        assert student["name"]=="Manager Test"
        assert student["department"]=="Computer Science"
        assert student["semester"]==6
        assert student["course_code"]=="CS601"

    finally:
        delete_student(student_database_id)

def test_register_student_requires_student_id():
    try:
        register_student(
            "",
            "Missing ID Test",
            "Computer Science",
            6,
            "CS601"
        )
        assert False, "Expected ValueError for missing student ID"

    except ValueError as error:
        assert str(error) == "Student ID is required"

def test_register_student_requires_name():
    try: 
        register_student(
            "TEST013",
            "",
            "Computer Science",
            6,
            "CS601"
        )

        assert False, "Expected ValueError for missing student name"

    except ValueError as error:
        assert str(error) == "Student name is required"

def test_register_student_reject_duplicate_student_id():
    student_database_id = register_student(
        "TEST014",
        "First Student",
        "Computer Science",
        6,
        "CS601"
    )
    try:
        try:
            register_student(
                "TEST014",
                "Second Student",
                "Computer Science",
                6,
                "CS601"
            )
            assert False, "Expected ValueError for duplicate student ID"

        except ValueError as error:
            assert str(error)  == "Student ID already exists"

    finally:
        delete_student(student_database_id)

def test_find_student():
    student_database_id = register_student(
        "TEST015",
        "Find Student Test",
        "Computer Science",
        6,
        "CS601"
    )

    try:
        student = find_student("TEST015")

        assert student is not None
        assert student["id"] == student_database_id
        assert student["student_id"] == "TEST015"
        assert student["name"] == "Find Student Test"

    finally:
        delete_student(student_database_id)

def test_get_students():
    student_database_id = register_student(
        "TEST016",
        "Get Students Test",
        "Computer Science",
        6,
        "CS601"
    )

    try:
        students = get_students()

        found = None
        for student in students:
            if student["id"] == student_database_id:
                found = student
                break

        assert found is not None
        assert found["student_id"]=="TEST016"
        assert found["name"]=="Get Students Test"

    finally:
        delete_student(student_database_id)
