"""Photos sent by users: checked and rewritten as plain JPEG before being stored."""
import io

MAX_BYTES = 12 * 1024 * 1024
MAX_SIDE = 1600


def clean_photo(data: bytes) -> bytes:
    """Return a JPEG copy (max 1600 px, no GPS or other metadata). Raises ValueError if it is not a photo."""
    from PIL import Image, ImageOps
    try:
        img = Image.open(io.BytesIO(data))
        if img.format not in ("JPEG", "PNG", "WEBP", "MPO") or img.width * img.height > 60_000_000:
            raise ValueError("unsupported image")
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA", "P"):
            rgba = img.convert("RGBA")
            img = Image.new("RGB", rgba.size, (255, 255, 255))
            img.paste(rgba, mask=rgba.getchannel("A"))
        img = img.convert("RGB")
        img.thumbnail((MAX_SIDE, MAX_SIDE))
        out = io.BytesIO()
        img.save(out, "JPEG", quality=86)
        return out.getvalue()
    except ValueError:
        raise
    except Exception as e:
        raise ValueError(f"not an image: {e}")


PROFILE_SIDE = 512


def profile_photo(data: bytes) -> bytes:
    """Square JPEG for a profile photo, cut a little above the centre because faces are usually there."""
    from PIL import Image, ImageOps
    img = Image.open(io.BytesIO(clean_photo(data)))
    out = io.BytesIO()
    ImageOps.fit(img, (PROFILE_SIDE, PROFILE_SIDE), centering=(0.5, 0.35)).save(out, "JPEG", quality=86)
    return out.getvalue()
