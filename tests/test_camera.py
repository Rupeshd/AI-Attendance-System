import cv2
from camera.camera import release_camera 
from camera.image_processing import convert_to_grayscale, detect_faces
def test_camera_releases():
    class FakeCamera:
        def __init__(self):
            self.released = False
        def release(self):
            self.released = True
    camera = FakeCamera()
    release_camera(camera)
    assert camera.released is True

def test_convert_to_grayscale():
    image = cv2.imread(
        r"recognition\known_faces\RUP001\face_1.jpg"
    )

    gray = convert_to_grayscale(image)
    assert gray is not None
    assert len(gray.shape) == 2

def test_detect_faces():
    image = cv2.imread(
        r"recognition\known_faces\RUP001\face_1.jpg"
    )

    gray = convert_to_grayscale(image)
    faces = detect_faces(gray)
    assert len(faces) >=1