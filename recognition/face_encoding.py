import os
import re

KNOWN_FACES_DIR = os.path.join(
    os.path.dirname(__file__),
    "known_faces"
)

def get_student_face_directory(student_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,30}", student_id.strip()):
        raise ValueError("Invalid Student ID for face directory")
    student_directory = os.path.join(
        KNOWN_FACES_DIR,
        student_id
    )
    os.makedirs(student_directory, exist_ok=True)
    return student_directory

def has_face_samples(student_id):
    student_directory = os.path.join(
        KNOWN_FACES_DIR,
        student_id
    )
    if not os.path.isdir(student_directory):
        return False

    face_files = [
        file_name
        for file_name in os.listdir(student_directory)
        if file_name.lower().endswith(".jpg")
    ]
    return len(face_files)>=40