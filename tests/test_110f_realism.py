from pathlib import Path
import unittest

from cambiador.prompts import PromptMixin


ROOT = Path(__file__).resolve().parents[1]


class Realism110fTests(unittest.TestCase):
    def test_general_rules_are_attached_to_generated_packages(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("self.general_visual_rules_text()", source)
        rules = PromptMixin.general_visual_rules_text(object())
        self.assertTrue(rules.startswith("Para generar la imagen, ten en cuenta todos estos detalles:"))

    def test_realism_rules_cover_the_requested_anatomy_and_photo_integration(self):
        rules = PromptMixin.general_visual_rules_text(object())
        required = (
            "pliegues y compresiones reales",
            "dedos",
            "empeine, talón y planta",
            "volumen muscular",
            "peso corporal",
            "pliegues de expresión",
            "párpados",
            "labios",
            "relieves y cavidades",
            "nacimiento del cabello",
            "compresión y pliegues de tejido y piel",
            "gradientes naturales",
            "diferencias naturales entre ambos lados",
            "temperatura de color",
        )
        for phrase in required:
            self.assertIn(phrase, rules)

    def test_stylized_modes_keep_anatomical_logic_without_forced_photoreal_skin(self):
        rules = PromptMixin.general_visual_rules_text(object())
        self.assertIn("Estas reglas se adaptan al estilo visual elegido.", rules)
        self.assertIn("No conviertas una figura de vinilo o una ilustración en una fotografía humana", rules)
        self.assertIn("dentro del estilo seleccionado", rules)


if __name__ == "__main__":
    unittest.main()
