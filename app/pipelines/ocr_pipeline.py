import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import cv2
from typing import Optional
from app.pipelines.preprocessing import (
    resize_image, apply_blue_mask, adaptive_threshold,
    get_bottom_crop, get_wider_crop
)
from app.pipelines.regex_parser import extract_expiry_from_text
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Lazy-load EasyOCR reader (expensive to initialize)
_reader = None

def get_reader():
    global _reader
    if _reader is None:
        import easyocr
        _reader = easyocr.Reader(['en'], gpu=False)  # Set gpu=True if CUDA available
        logger.info("EasyOCR reader initialized")
    return _reader


def run_ocr_pipeline(image_path: str) -> Optional[str]:
    """
    Full OCR pipeline: load → preprocess → OCR → regex → expiry string.
    Returns a string like "JAN 2026" or None.
    """
    reader = get_reader()
    img = cv2.imread(image_path)

    if img is None:
        logger.error(f"Could not read image: {image_path}")
        return None

    img = resize_image(img)
    bottom_crop = get_bottom_crop(img)

    # ── Pass 1: Blue mask + CLAHE ─────────────────────────────────────────
    enhanced = apply_blue_mask(bottom_crop)
    texts = reader.readtext(
        enhanced,
        detail=0, paragraph=False,
        text_threshold=0.3, low_text=0.2, mag_ratio=2.0
    )
    texts += reader.readtext(
        bottom_crop,
        detail=0, paragraph=False,
        text_threshold=0.4, low_text=0.3, mag_ratio=1.5
    )

    full_text = " ".join(texts).upper()
    logger.info(f"OCR Pass 1 text: {full_text}")

    expiry = extract_expiry_from_text(full_text)
    if expiry:
        logger.info(f"Expiry found (pass 1): {expiry}")
        return expiry

    # ── Pass 2: Adaptive threshold fallback (foil/dot-matrix) ────────────
    logger.warning("Pass 1 failed — running fallback OCR")
    fallback_crop = get_wider_crop(img)
    import cv2 as _cv2
    gray_fb = _cv2.cvtColor(fallback_crop, _cv2.COLOR_BGR2GRAY)
    th = adaptive_threshold(gray_fb)

    fallback_texts = reader.readtext(
        th,
        detail=0, paragraph=False,
        text_threshold=0.15, low_text=0.1, mag_ratio=3.0,
        contrast_ths=0.1, adjust_contrast=0.7
    )
    fallback_text = " ".join(fallback_texts).upper()
    logger.info(f"OCR Pass 2 text: {fallback_text}")

    expiry = extract_expiry_from_text(fallback_text)
    if expiry:
        logger.info(f"Expiry found (pass 2): {expiry}")
        return expiry

    logger.warning("Expiry date not found in image")
    return None
