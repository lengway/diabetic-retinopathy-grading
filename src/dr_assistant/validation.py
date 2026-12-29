"""Upload checks. They run before the model and use file content, not the file name."""
import io

from PIL import Image, ImageOps

MAX_BYTES = 20 * 1024 * 1024
MAX_PIXELS = 40_000_000
MIN_SIDE = 224  # too few pixels for small lesions; an engineering limit, the smallest APTOS photo has 358 px
SIGNATURES = (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n")  # JPEG, PNG


class ApiError(Exception):
    """An error with a clear text for the user."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


class UploadError(ApiError):
    pass


def decode_upload(data: bytes, upright: bool = False) -> Image.Image:
    """upright: turn a phone photo the way it was held (EXIF)."""
    if len(data) == 0:
        raise UploadError(422, "empty_file", "The file is empty.")
    if len(data) > MAX_BYTES:
        raise UploadError(413, "file_too_large", "The file is larger than 20 MiB.")
    if not data.startswith(SIGNATURES):
        raise UploadError(415, "unsupported_format", "Only JPG and PNG images are supported.")
    try:
        image = Image.open(io.BytesIO(data), formats=("JPEG", "PNG"))
        # The size is read from the header, so a huge image is rejected before it is decoded.
        if image.width * image.height > MAX_PIXELS:
            raise UploadError(413, "too_many_pixels", "The image has more than 40 million pixels.")
        if min(image.size) < MIN_SIDE:
            raise UploadError(422, "image_too_small", f"The image is too small. Each side must be at least {MIN_SIDE} pixels.")
        return (ImageOps.exif_transpose(image) if upright else image).convert("RGB")
    except UploadError:
        raise
    except Image.DecompressionBombError:
        raise UploadError(413, "too_many_pixels", "The image has more than 40 million pixels.") from None
    except Exception:
        raise UploadError(422, "corrupt_image", "The image cannot be read.") from None
