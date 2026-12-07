import tempfile
import unittest
import zipfile
from pathlib import Path
from PIL import Image

from cambiador.disenos import (
    image_to_png_bytes,
    png_bytes_to_image,
    read_design_archive,
    write_design_archive,
)


class DesignArchiveTests(unittest.TestCase):
    def test_round_trip_keeps_complete_design_and_all_reference_images(self):
        image = Image.new("RGB", (13, 9), (24, 120, 210))
        encoded = image_to_png_bytes(image)
        state = {
            "version": 1,
            "variables": {"image_style_var": "Anime", "checks": {"sin_vello": True}},
            "base_is_normal": True,
            "base_description": "con ropa",
            "accessories": [{"kind": "Reloj", "location": "Izquierda", "image_key": "accessory:0"}],
            "images": ["slot:base", "accessory:0"],
        }
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "Diseno_20261207_120000.cdesign"
            write_design_archive(target, state, {"slot:base": encoded, "accessory:0": encoded})
            loaded_state, loaded_images = read_design_archive(target)
            self.assertEqual(loaded_state, state)
            self.assertEqual(set(loaded_images), {"slot:base", "accessory:0"})
            restored = png_bytes_to_image(loaded_images["slot:base"])
            self.assertEqual(restored.size, (13, 9))
            self.assertEqual(restored.getpixel((0, 0)), (24, 120, 210))
            with zipfile.ZipFile(target) as archive:
                self.assertIn("design.json", archive.namelist())
                self.assertIn("images/slot/base.png", archive.namelist())
                self.assertIn("images/accessory/0.png", archive.namelist())

    def test_rejects_archive_missing_embedded_reference(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "incompleto.cdesign"
            with zipfile.ZipFile(target, "w") as archive:
                archive.writestr("design.json", '{"version": 1, "images": ["slot:base"]}')
            with self.assertRaisesRegex(ValueError, "Faltan imágenes"):
                read_design_archive(target)

    def test_rejects_invalid_archive_without_design_manifest(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "incorrecto.cdesign"
            with zipfile.ZipFile(target, "w") as archive:
                archive.writestr("images/slot/base.png", b"")
            with self.assertRaisesRegex(ValueError, "design.json"):
                read_design_archive(target)


if __name__ == "__main__":
    unittest.main()
