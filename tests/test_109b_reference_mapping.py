import tempfile
import unittest
from pathlib import Path

from cambiador.referencias import image_index_manifest, ordered_package_files


class ReferenceIndexTests(unittest.TestCase):
    def test_manifest_numbers_references_in_supplied_attachment_order(self):
        refs = [
            {"filename": "peinado.jpg", "label": "referencia de cabello"},
            {"filename": "maquillaje_ref_001.jpg", "label": "maquillaje facial completo"},
            {"filename": "accesorio_ref_001.jpg", "label": "Complementos de cabeza: diadema"},
        ]
        manifest = image_index_manifest("original.jpg", refs, language="es")
        self.assertIn("IMAGEN 2 = peinado.jpg", manifest)
        self.assertIn("IMAGEN 3 = maquillaje_ref_001.jpg", manifest)
        self.assertIn("IMAGEN 4 = accesorio_ref_001.jpg", manifest)

    def test_package_file_order_is_base_then_references_then_prompt(self):
        refs = [
            {"filename": "peinado.jpg"},
            {"filename": "maquillaje_ref_001.jpg"},
            {"filename": "accesorio_ref_001.jpg"},
        ]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("original.jpg", "peinado.jpg", "maquillaje_ref_001.jpg",
                         "accesorio_ref_001.jpg", "mensaje.txt"):
                (root / name).write_bytes(b"x")
            ordered = ordered_package_files(root, "original.jpg", refs)
            self.assertEqual(
                [path.name for path in ordered],
                ["original.jpg", "peinado.jpg", "maquillaje_ref_001.jpg",
                 "accesorio_ref_001.jpg", "mensaje.txt"],
            )

    def test_missing_reference_fails_instead_of_silently_shifting_indexes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "mono.jpg").write_bytes(b"x")
            (root / "mensaje.txt").write_text("prompt", encoding="utf-8")
            with self.assertRaisesRegex(FileNotFoundError, "Faltan archivos"):
                ordered_package_files(root, "mono.jpg", [{"filename": "missing.jpg"}])


if __name__ == "__main__":
    unittest.main()
