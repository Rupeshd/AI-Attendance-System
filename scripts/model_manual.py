import os
import cv2
import numpy as np
from collections import Counter

from recognition.face_encoding import KNOWN_FACES_DIR
from camera.image_processing import normalize_face


TEST_EVERY = 5


def load_split_data():
    train_faces = []
    train_labels = []

    test_faces = []
    test_labels = []

    label_map = {}

    student_id = 0

    for student_code in sorted(os.listdir(KNOWN_FACES_DIR)):
        student_directory = os.path.join(
            KNOWN_FACES_DIR,
            student_code
        )

        if not os.path.isdir(student_directory):
            continue

        student_id += 1
        label_map[student_id] = student_code

        image_files = sorted(
            [
                f for f in os.listdir(student_directory)
                if f.lower().endswith(".jpg")
            ]
        )

        for index, image_name in enumerate(image_files):

            image_path = os.path.join(
                student_directory,
                image_name
            )

            image = cv2.imread(
                image_path,
                cv2.IMREAD_GRAYSCALE
            )

            if image is None:
                continue

            image = normalize_face(image)

            # Every 5th image becomes a test image
            if index % TEST_EVERY == 0:
                test_faces.append(image)
                test_labels.append(student_id)
            else:
                train_faces.append(image)
                train_labels.append(student_id)

    return (
        train_faces,
        np.array(train_labels),
        test_faces,
        np.array(test_labels),
        label_map
    )


def main():

    (
        train_faces,
        train_labels,
        test_faces,
        test_labels,
        label_map
    ) = load_split_data()

    print("Training images:", len(train_faces))
    print("Test images:", len(test_faces))
    print("Label map:", label_map)

    recognizer = cv2.face.LBPHFaceRecognizer_create()

    recognizer.train(
        train_faces,
        train_labels
    )

    results = []

    for face, actual_label in zip(
        test_faces,
        test_labels
    ):

        predicted_label, distance = recognizer.predict(face)

        actual_name = label_map.get(
            int(actual_label),
            "UNKNOWN"
        )

        predicted_name = label_map.get(
            int(predicted_label),
            "UNKNOWN"
        )

        results.append(
            (
                actual_name,
                predicted_name,
                distance
            )
        )

        print(
            f"Actual: {actual_name:10s} "
            f"| Predicted: {predicted_name:10s} "
            f"| Distance: {distance:.2f}"
        )

    print("\n================================")
    print("CONFUSION RESULTS")
    print("================================")

    confusion = Counter(
        (actual, predicted)
        for actual, predicted, _ in results
    )

    for (actual, predicted), count in confusion.items():
        print(
            f"{actual:10s} -> "
            f"{predicted:10s}: {count}"
        )

    correct = sum(
        actual == predicted
        for actual, predicted, _ in results
    )

    total = len(results)

    print("\n================================")
    print("ACCURACY")
    print("================================")

    if total > 0:
        accuracy = correct / total * 100
        print(
            f"{correct}/{total} correct "
            f"({accuracy:.2f}%)"
        )


if __name__ == "__main__":
    main()