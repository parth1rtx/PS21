import io

import pytest
from app.main import app
from app.services.ocr import tesseract_available
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

client = TestClient(app)
needs_ocr = pytest.mark.skipif(not tesseract_available(), reason="Tesseract not installed")


def png_bytes(lines):
    img = Image.new("RGB", (1000, 600), "white")
    d = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=40)
    for i, line in enumerate(lines):
        d.text((80, 60 + i * 85), line, fill="black", font=font)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def post(data, url=None, name="shot.png"):
    return client.post("/api/v1/analyze/screenshot",
                       files={"file": (name, data, "image/png")},
                       data={"url": url} if url else {})


def test_non_image_rejected():
    assert post(b"not an image").status_code == 422


def test_empty_file_rejected():
    assert post(b"").status_code == 422


def test_oversized_rejected():
    assert post(b"\x89PNG\r\n\x1a\n" + b"0" * (5 * 1024 * 1024 + 10)).status_code == 413


def test_bad_url_rejected():
    assert post(png_bytes(["hello"]), url="ftp://example.com").status_code == 422


@needs_ocr
def test_brand_mismatch_flagged():
    r = post(png_bytes(["PayPal", "Sign in", "Password", "PayPal"]),
             url="http://paypa1-secure-login.xyz/signin")
    assert r.status_code == 200
    ids = [e["id"] for e in r.json()["evidence"]]
    assert "screenshot.brand_domain_mismatch" in ids
    assert r.json()["probability"] is None


@needs_ocr
def test_matching_domain_is_consistent_not_flagged():
    r = post(png_bytes(["PayPal", "Sign in", "Password"]), url="https://www.paypal.com/signin")
    ids = [e["id"] for e in r.json()["evidence"]]
    assert "screenshot.brand_domain_consistent" in ids
    assert "screenshot.brand_domain_mismatch" not in ids


@needs_ocr
def test_never_says_legitimate():
    r = post(png_bytes(["Sunrise Bakery", "Fresh bread"]), url="http://example.com")
    assert r.json()["label"] == "unknown"