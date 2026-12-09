import unittest
from pathlib import Path

import app


class Cambiador110c3RegressionTests(unittest.TestCase):
    def test_additional_instructions_are_in_saved_design_summary(self):
        state = {
            "variables": {"checks": {}, "image_style_var": "Fotorealista"},
            "images": [],
            "accessories": [],
            "makeup_references": [],
            "tattoos": [],
            "extra_text": "Conservar el diseño de referencia y los detalles indicados.",
        }
        sections = app.App._design_change_summary(None, state)
        self.assertEqual(
            sections[3],
            ("Instrucciones adicionales", "Conservar el diseño de referencia y los detalles indicados."),
        )

    def test_additional_instruction_section_is_present_when_empty(self):
        state = {
            "variables": {"checks": {}, "image_style_var": "Fotorealista"},
            "images": [],
            "accessories": [],
            "makeup_references": [],
            "tattoos": [],
        }
        sections = app.App._design_change_summary(None, state)
        self.assertEqual(sections[3], ("Instrucciones adicionales", "No añadiste instrucciones adicionales."))

    def test_text1_has_required_opening_and_phone_reference_rule(self):
        text1 = Path("cambiador/texto_1_integridad_visual.txt").read_text(encoding="utf-8")
        self.assertTrue(text1.startswith("Para generar la imagen, ten en cuenta todos estos detalles:"))
        self.assertIn("aparezca en cualquiera de las fotografías de referencia", text1)

    def test_version_is_110c3(self):
        self.assertEqual(app.APP_VERSION, "1.10c3 independiente")


if __name__ == "__main__":
    unittest.main()
