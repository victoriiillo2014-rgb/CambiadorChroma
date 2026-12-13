"""Pruebas de integridad del archivo portable .cdesign."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from cambiador import disenos


class DesignArchive112cTests(unittest.TestCase):
    def test_round_trip_and_final_photo_attachment_preserve_references(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "modelo.cdesign"
            base = Image.new("RGB", (8, 6), "red")
            final = Image.new("RGB", (5, 7), "blue")
            images = {"slot:base": disenos.image_to_png_bytes(base)}
            state = {"version": 1, "images": ["slot:base"], "label": "prueba"}
            disenos.write_design_archive(path, state, images)
            disenos.attach_final_photo(path, final)
            restored_state, restored_images = disenos.read_design_archive(path)
            self.assertEqual(restored_state["label"], "prueba")
            self.assertIn("slot:base", restored_images)
            self.assertIn("final_photo", restored_images)
            self.assertEqual(disenos.png_bytes_to_image(restored_images["final_photo"]).size, (5, 7))

    def test_failed_replacement_keeps_previous_design_and_removes_temp(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / "modelo.cdesign"
            disenos.write_design_archive(path, {"version": 1, "images": [], "label": "anterior"}, {})
            with patch("cambiador.disenos.zipfile.ZipFile", side_effect=OSError("fallo simulado")):
                with self.assertRaises(OSError):
                    disenos.write_design_archive(path, {"version": 1, "images": [], "label": "nuevo"}, {})
            state, images = disenos.read_design_archive(path)
            self.assertEqual(state["label"], "anterior")
            self.assertEqual(images, {})
            self.assertEqual(list(root.iterdir()), [path])


if __name__ == "__main__":
    unittest.main()
