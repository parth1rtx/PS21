import io

import pytest
from app.services.image_security import (
    ImageTooLargeError,
    InvalidImageError,
    load_safe_image,
    sniff_type,
)
from PIL import Image


def make_png(size=(50, 30)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, "white").save(buf, format="PNG")
    return buf.getvalue()


def test_valid_png_loads():
    img = load_safe_image(make_png())
    assert img.mode == "RGB" and img.size == (50, 30)


def test_empty_rejected():
    with pytest.raises(InvalidImageError):
        load_safe_image(b"")


def test_text_file_rejected():
    with pytest.raises(InvalidImageError):
        load_safe_image(b"this is not an image at all")


def test_renamed_html_rejected():
    with pytest.raises(InvalidImageError):
        load_safe_image(b"<html><script>alert(1)</script></html>")


def test_truncated_png_rejected():
    with pytest.raises(InvalidImageError):
        load_safe_image(make_png()[:40])


def test_oversized_upload_rejected():
    with pytest.raises(ImageTooLargeError):
        load_safe_image(b"\x89PNG\r\n\x1a\n" + b"0" * (5 * 1024 * 1024 + 1))


def test_sniff_types():
    assert sniff_type(make_png()) == "PNG"
    assert sniff_type(b"GIF89a....") is None