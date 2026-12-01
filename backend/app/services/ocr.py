import os
import shutil
from pathlib import Path

from PIL import Image, ImageOps

try:  # OpenCV is optional; Pillow is the fallback
    import cv2
    import numpy as np
except ImportError:  # pragma: no cover
    cv2 = None

import pytesseract
from pytesseract import Output

_DEFAULT_WINDOWS_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


class OcrUnavailableError(RuntimeError):
    """Tesseract is not installed or could not run."""


def _configure_tesseract() -> bool:
    cmd = os.environ.get("PHISHGUARD_TESSERACT_CMD")
    if cmd and Path(cmd).exists():
        pytesseract.pytesseract.tesseract_cmd = cmd
        return True
    found = shutil.which("tesseract")
    if found:
        pytesseract.pytesseract.tesseract_cmd = found
        return True
    if Path(_DEFAULT_WINDOWS_PATH).exists():
        pytesseract.pytesseract.tesseract_cmd = _DEFAULT_WINDOWS_PATH
        return True
    return False


def tesseract_available() -> bool:
    return _configure_tesseract()


def preprocess(img: Image.Image) -> Image.Image:
    """Make text easier to read: enlarge small images, grayscale, boost contrast."""
    w, h = img.size
    if max(w, h) < 1200:  # small screenshots OCR badly; scale up
        scale = 1200 / max(w, h)
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    gray = ImageOps.grayscale(img)
    if cv2 is not None:
        arr = np.array(gray)
        arr = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(arr)
        return Image.fromarray(arr)
    return ImageOps.autocontrast(gray)


def ocr_image(img: Image.Image) -> tuple[str, int, float | None]:
    """Return (text, word_count, mean_word_confidence_0_to_100)."""
    if not _configure_tesseract():
        raise OcrUnavailableError("Tesseract is not installed")
    try:
        data = pytesseract.image_to_data(preprocess(img), output_type=Output.DICT, timeout=30)
    except (pytesseract.TesseractError, RuntimeError, OSError) as exc:
        raise OcrUnavailableError("OCR could not run on this image") from exc
    words, confs = [], []
    for word, conf in zip(data["text"], data["conf"]):
        word = word.strip()
        try:
            conf = float(conf)
        except ValueError:
            continue
        if word and conf >= 0:
            words.append(word)
            confs.append(conf)
    mean = sum(confs) / len(confs) if confs else None
    return " ".join(words), len(words), mean    