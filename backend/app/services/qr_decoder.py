import cv2
import numpy as np

def decode_qr_image(image_bytes: bytes) -> str | None:
    """
    decode uploaded image, returns the decoded qr content.
    Returns none if no QR code is detected.

    """
    if not image_bytes:
        raise ValueError("The Uploaded image is empty")

    image_array = np.frombuffer(image_bytes, dtype=np.uint8)

    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        raise ValueError("The uploaded file is not a valid image")

    detector = cv2.QRCodeDetector()

    decoded_data, points, _ = detector.detectAndDecode(image)

    if not decoded_data:
        return None
    return decoded_data.strip()