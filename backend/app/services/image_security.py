import io

from PIL import Image, UnidentifiedImageError

MAX_BYTES = 5 * 1024 * 1024      # 5 MB upload limit
MAX_PIXELS = 25_000_000          # blocks "decompression bomb" images
MAX_SIDE = 8000                  # longest allowed side in pixels


class InvalidImageError(ValueError):
    """Rejected image. The message is safe to show to users."""


class ImageTooLargeError(InvalidImageError):
    pass


def sniff_type(data: bytes) -> str | None:
    """Identify the real type from the first bytes, ignoring file name and declared type."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    if data.startswith(b"\xff\xd8\xff"):
        return "JPEG"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "WEBP"
    return None


def load_safe_image(data: bytes) -> Image.Image:
    """Validate raw bytes and return a clean RGB image held in memory only."""
    if not data:
        raise InvalidImageError("The uploaded file is empty")
    if len(data) > MAX_BYTES:
        raise ImageTooLargeError("The image is larger than 5 MB")
    if sniff_type(data) is None:
        raise InvalidImageError("Unsupported file type. Upload a PNG, JPEG or WebP image")
    try:
        probe = Image.open(io.BytesIO(data))
        width, height = probe.size  # reads the header only
        if width * height > MAX_PIXELS or max(width, height) > MAX_SIDE:
            raise ImageTooLargeError("The image dimensions are too large")
        probe.verify()  # structural integrity check
        img = Image.open(io.BytesIO(data))  # verify() invalidates the first handle
        img.load()
        return img.convert("RGB")  # new pixel-only copy: metadata is dropped
    except InvalidImageError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise InvalidImageError("The file could not be read as a valid image") from exc