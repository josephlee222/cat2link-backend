import os
import tempfile

from PIL import Image

# Widths the public thumbnail endpoint will produce. Restricting these keeps
# the on-disk cache bounded and stops callers from requesting arbitrary sizes.
THUMBNAIL_WIDTHS = (400, 800, 1200)
DEFAULT_THUMBNAIL_WIDTH = 800
THUMBNAIL_DIR_NAME = "thumbs"


def _variant_path(source_path, width):
    directory, filename = os.path.split(source_path)
    stem, _ = os.path.splitext(filename)
    return os.path.join(directory, THUMBNAIL_DIR_NAME, f"{stem}_w{width}.webp")


def get_resized_variant(source_path, width):
    """Return the path of a cached, resized WEBP copy of source_path.

    The variant is generated on first request and reused afterwards. Images
    narrower than ``width`` are not upscaled.
    """
    variant_path = _variant_path(source_path, width)
    if os.path.exists(variant_path) and os.path.getmtime(variant_path) >= os.path.getmtime(source_path):
        return variant_path

    os.makedirs(os.path.dirname(variant_path), exist_ok=True)
    with Image.open(source_path) as img:
        img.thumbnail((width, width * 10), Image.Resampling.LANCZOS)
        # Write to a temp file and rename so concurrent requests never read a
        # half-written image.
        fd, tmp_path = tempfile.mkstemp(dir=os.path.dirname(variant_path), suffix=".webp")
        os.close(fd)
        try:
            img.save(tmp_path, "WEBP", quality=80, method=4)
            os.replace(tmp_path, variant_path)
        except Exception:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            raise
    return variant_path


def delete_resized_variants(source_path):
    """Remove every cached variant of source_path."""
    for width in THUMBNAIL_WIDTHS:
        path = _variant_path(source_path, width)
        if os.path.exists(path):
            os.remove(path)
