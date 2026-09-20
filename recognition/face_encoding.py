import os

KNOWN_FACES_DIR = os.path.join(
    os.path.dirname(__file__),
    "known_faces"
)

def get_student_face_directory(student_name):
    student_directory = os.path.join(
        KNOWN_FACES_DIR,
        student_name
    )
    os.makedirs(student_directory, exist_ok=True)
    return student_directory

def has_face_samples(student_name):
    student_directory = get_student_face_directory(student_name)

    face_files = [
        file_name
        for file_name in os.listdir(student_directory)
        if file_name.lower().endswith(".jpg")
    ]
    return len(face_files)>=40