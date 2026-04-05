import cv2
import numpy as np


def resize_image(img, scale: float = 1.7):
    """Scale up image for better OCR accuracy."""
    return cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)


def apply_blue_mask(crop):
    """
    Isolate blue-tinted text regions (common on medicine strips).
    Returns the masked grayscale enhanced image.
    """
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    lower_blue = np.array([90, 40, 40])
    upper_blue = np.array([160, 255, 255])
    mask = cv2.inRange(hsv, lower_blue, upper_blue)

    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)

    masked = cv2.bitwise_and(crop, crop, mask=mask)
    gray = cv2.cvtColor(masked, cv2.COLOR_BGR2GRAY)

    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    return clahe.apply(gray)


def adaptive_threshold(gray):
    """
    Best for foil / dot-matrix printing.
    Inverted binary threshold using Gaussian method.
    """
    return cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        31, 5
    )


def get_bottom_crop(img, top_fraction: float = 0.65):
    """Crop the bottom portion of the image where expiry usually appears."""
    h, w = img.shape[:2]
    return img[int(h * top_fraction):h, 0:w]


def get_wider_crop(img, top_fraction: float = 0.55):
    """Slightly wider crop used in fallback OCR pass."""
    h, w = img.shape[:2]
    return img[int(h * top_fraction):h, 0:w]
