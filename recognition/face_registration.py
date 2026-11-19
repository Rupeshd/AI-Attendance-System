import os
import time
import cv2
import numpy as np
import shutil
import uuid

from camera.camera import open_camera, release_camera
from camera.image_processing import (
    convert_to_grayscale,
    detect_faces,
    extract_face_region,
    normalize_face
)
from recognition.face_encoding import get_student_face_directory


DEFAULT_SAMPLE_COUNT = 40
FACE_UPDATE_STAGING_ROOR = os.path.join(
    os.path.dirname(__file__),
    "face_update_staging"
)

FACE_UPDATE_BACKUP_ROOT = os.path.join(
    os.path.dirname(__file__),
    "face_update_backups"
)

MODEL_FILES = [
    os.path.join(
        os.path.dirname(__file__),
        "trainer.yml"
    ),
    os.path.join(
        os.path.dirname(__file__),
        "names.json"
    )
]


def get_saved_sample_count(student_id):
    """
    Return the number of saved JPG face samples for a student.
    """
    student_directory = get_student_face_directory(student_id)

    return len([
        file_name
        for file_name in os.listdir(student_directory)
        if file_name.lower().endswith(".jpg")
    ])


def get_face_update_staging_directory(student_id):
    """
    Return the temporary directory used while replacing 
    an existing student's face samples.
    """

    return os.path.join(
        FACE_UPDATE_BACKUP_ROOT,
        str(student_id)
    )

def prepare_face_update(student_id):
    """
    Prepare a clean staging directory.
    Existing live face samples are NOT touched.
    """ 

    staging_directory = get_face_update_staging_directory(student_id)
    if os.path.isdir(staging_directory):
        shutil.rmtree(staging_directory)

    os.makedirs(
        staging_directory,
        exist_ok=True
    )
    return staging_directory

def get_face_update_sample_count(student_id):
    """
    Count staged face samples for a student.
    """

    staging_directory = get_face_update_staging_directory(
        student_id
    )
    if not os.path.isdir(staging_directory):
        return 0

    return len([
        file_name
        for file_name in os.listdir(staging_directory)
        if file_name.lower().endswith(".jpg")
    ])




def save_browser_face_sample(
    student_id,
    image_bytes,
    max_samples=DEFAULT_SAMPLE_COUNT
):
    """
    Process one browser webcam frame using the same
    YuNet detection and SFace alignment used by attendance.

    Saves an aligned BGR face image for SFace and LBPH.
    """

    # Import here to avoid changing module import order.
    from recognition.face_recognition import (
        detect_faces_sface,
        align_face
    )

    staging_directory = get_face_update_staging_directory(
        student_id
    )

    if os.path.isdir(staging_directory):
        student_directory = staging_directory
        current_count = get_face_update_sample_count(student_id)
    else:
        student_directory = get_student_face_directory(student_id)
        current_count = get_saved_sample_count(student_id)

    if current_count >= max_samples:
        return {
            "saved": False,
            "completed": True,
            "count": current_count,
            "required": max_samples,
            "reason": "sample_limit_reached"
        }

    if not image_bytes:
        return {
            "saved": False,
            "completed": False,
            "count": current_count,
            "required": max_samples,
            "reason": "empty_image"
        }

    image_array = np.frombuffer(
        image_bytes,
        dtype=np.uint8
    )

    frame = cv2.imdecode(
        image_array,
        cv2.IMREAD_COLOR
    )

    if frame is None:
        return {
            "saved": False,
            "completed": False,
            "count": current_count,
            "required": max_samples,
            "reason": "invalid_image"
        }

    # Use the same YuNet detector as live attendance.
    faces = detect_faces_sface(frame)

    if len(faces) == 0:
        return {
            "saved": False,
            "completed": False,
            "count": current_count,
            "required": max_samples,
            "reason": "no_face"
        }

    if len(faces) > 1:
        return {
            "saved": False,
            "completed": False,
            "count": current_count,
            "required": max_samples,
            "reason": "multiple_faces"
        }

    # Align using SFace's facial landmarks.
    aligned_face = align_face(
        frame,
        faces[0]
    )

    if aligned_face is None or aligned_face.size == 0:
        return {
            "saved": False,
            "completed": False,
            "count": current_count,
            "required": max_samples,
            "reason": "alignment_failed"
        }

    sample_number = current_count + 1

    file_path = os.path.join(
        student_directory,
        f"face_{sample_number}.jpg"
    )

    saved = cv2.imwrite(
        file_path,
        aligned_face
    )

    if not saved:
        raise RuntimeError(
            "Could not save aligned face image."
        )

    new_count = sample_number

    return {
        "saved": True,
        "completed": new_count >= max_samples,
        "count": new_count,
        "required": max_samples,
        "reason": "face_saved"
    }

def commit_face_update(student_id,train_and_reload):
    """
    Atomically replace an existing student's face samples.
    If training or model reloading fails:
        -restore old face samples
        -restore old trainer files
    
    If everything succeeds:
        -keep new faces samples
        -remove backups
    """

    staging_directory = get_face_update_staging_directory(student_id)
    live_directory = get_student_face_directory(student_id)
    staged_count = get_face_update_sample_count(student_id)

    if staged_count < DEFAULT_SAMPLE_COUNT:
        raise RuntimeError(
            f"Face registration requires"
            f"{DEFAULT_SAMPLE_COUNT} samples."
            f"Only {staged_count} were captured."
        )

    os.makedirs(FACE_UPDATE_BACKUP_ROOT,
                exist_ok=True)

    backup_directory = os.path.join(
        FACE_UPDATE_BACKUP_ROOT,
        f"{student_id}_{uuid.uuid4().hex}"
    )
    os.makedirs(
        backup_directory,
        exist_ok=True
    )
    backup_face_directory = os.path.join(
        backup_directory,
        "known_faces"
    )
    os.makedirs(backup_face_directory,exist_ok=True)
    model_backup_directry = os.path.join(backup_directory,"model")
    os.makedirs(model_backup_directry,exist_ok=True)
    backup_live_directory = os.path.join(backup_face_directory,str(student_id))
    try:
        #Back up the current face samples.
        if os.path.isdir(live_directory):
            shutil.move(live_directory,backup_face_directory)

        #Put the staged face samples in the live location.

        shutil.move(
            staging_directory,
            live_directory
        )

        #Back up the existing trained model files.
        for model_file in MODEL_FILES:
            if os.path.exists(model_file):
                shutil.copy2(
                    model_file,
                    os.path.join(model_backup_directry,
                                 os.path.basename(model_file)
                                 )
                )
        try:
            train_and_reload()

        except Exception:
            if os.path.isdir(live_directory):
                shutil.rmtree(
                    live_directory
                )

            if os.path.isdir(backup_live_directory):
                shutil.move(
                    backup_live_directory,
                    live_directory
                )

            #Remove newly generate model files.
            for model_file in MODEL_FILES:
                if os.path.exists(model_file):
                    os.remove(model_file)

            #Restore old model files.
            for model_file in MODEL_FILES:
                backup_model = os.path.join(
                    model_backup_directry,
                    os.path.basename(model_file)
                )
                if os.path.exists(backup_model):
                    shutil.copy2(
                        backup_model,
                        model_file
                    )
            raise

        #Everything succeeeded.
        shutil.rmtree(
            backup_directory,
            ignore_errors = True
        )
        return True

    except Exception:
        #Clean up staging if something failed before
        #the inner transaction could handle it.
        if os.path.isdir(staging_directory):
            shutil.rmtree(
                staging_directory,
                ignore_errors=True
            )

        #If the old live directory was moved away but
        #hasn't been restored yet, restore it.
        if (
            not os.path.isdir(live_directory)
            and os.path.isdir(backup_live_directory)
        ):
            shutil.move(
                backup_live_directory,
                live_directory
            )
        raise






def clear_face_samples(student_id):
    """
    Delete all existing JPG face samples for a student.
    Used when completely re-registering an existing student's face.
    """

    student_directory = get_student_face_directory(student_id)

    delete_count = 0
    for file_name in os.listdir(student_directory):
        if file_name.lower().endswith(".jpg"):
            file_name = os.path.join(
                student_directory,
                file_name
            )
            os.remove(file_name)
            delete_count +=1

    return delete_count
        

def capture_face_samples(
    student_id,
    sample_count=DEFAULT_SAMPLE_COUNT
):
    """
    Legacy desktop-camera registration.

    This remains available for compatibility while the
    browser-based registration workflow is added.
    """

    student_directory = get_student_face_directory(student_id)

    camera = open_camera()

    last_saved_time = 0
    capture_interval = 0.7

    try:
        sample_number = get_saved_sample_count(student_id)

        new_samples = 0
        samples_needed = max(
            0,
            sample_count - sample_number
        )

        while new_samples < samples_needed:

            ret, frame = camera.read()

            if not ret:
                raise RuntimeError(
                    "Could not read camera frame."
                )

            gray = convert_to_grayscale(frame)
            faces = detect_faces(gray)

            for (x, y, w, h) in faces:
                cv2.rectangle(
                    frame,
                    (x, y),
                    (x + w, y + h),
                    (0, 255, 0),
                    2
                )

            cv2.imshow(
                "Face Registration",
                frame
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q") or key == ord("Q"):
                raise RuntimeError(
                    "Face registration cancelled by user."
                )

            if (
                len(faces) == 1
                and time.time() - last_saved_time >= capture_interval
            ):
                x, y, w, h = faces[0]
                face = extract_face_region(
                    gray,
                    x,
                    y,
                    w,
                    h,
                    margin_ratio=0.20
                )
                if face.size == 0:
                    raise RuntimeError("Invalid face region detected.")
                                

                face = normalize_face(face)

                sample_number += 1
                new_samples += 1

                file_path = os.path.join(
                    student_directory,
                    f"face_{sample_number}.jpg"
                )

                saved = cv2.imwrite(
                    file_path,
                    face
                )

                if not saved:
                    raise RuntimeError(
                        "Could not save face image."
                    )

                last_saved_time = time.time()

                print(
                    f"Face saved: "
                    f"{new_samples}/{samples_needed}"
                )

        return new_samples

    finally:
        release_camera(camera)
        cv2.destroyAllWindows()


def run_registration():
    """
    Standalone desktop registration utility.
    """

    student_id = input(
        "Enter student ID: "
    ).strip()

    if not student_id:
        print(
            "Student ID cannot be empty."
        )
        return

    student_directory = get_student_face_directory(
        student_id
    )

    print(
        "Saving face samples to:",
        student_directory
    )

    try:
        new_samples = capture_face_samples(
            student_id,
            DEFAULT_SAMPLE_COUNT
        )

        print(
            f"Registration completed. "
            f"{new_samples} new samples captured."
        )

    except RuntimeError as error:
        print(
            f"Registration failed: {error}"
        )


if __name__ == "__main__":
    run_registration()