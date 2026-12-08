from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from app import _clipboard_photo_from_data


def test_clipboard_image_is_copied_as_rgb():
    source = Image.new("RGBA", (12, 8), (10, 20, 30, 128))
    image, label = _clipboard_photo_from_data(source)
    assert image is not source
    assert image.mode == "RGB"
    assert image.size == (12, 8)
    assert label == "Imagen del portapapeles"


def test_clipboard_file_list_loads_first_image():
    with TemporaryDirectory() as temp:
        path = Path(temp) / "foto.png"
        Image.new("RGB", (7, 5), (40, 50, 60)).save(path)
        image, label = _clipboard_photo_from_data([str(path)])
        assert image.mode == "RGB"
        assert image.size == (7, 5)
        assert label == "foto.png"


def test_empty_or_unsupported_clipboard_returns_none():
    assert _clipboard_photo_from_data(None) == (None, None)
    assert _clipboard_photo_from_data([]) == (None, None)
    assert _clipboard_photo_from_data("texto") == (None, None)


if __name__ == "__main__":
    test_clipboard_image_is_copied_as_rgb()
    test_clipboard_file_list_loads_first_image()
    test_empty_or_unsupported_clipboard_returns_none()
    print("OK: pegar fotografía desde portapapeles")
