"""Regresiones heredadas verificadas en Cambiador 1.12a independiente."""
from pathlib import Path
import unittest

import app
from cambiador.version import APP_VERSION
from cambiador.constantes import SLOTS


ROOT = Path(__file__).resolve().parents[1]


class Cambiador110d2Tests(unittest.TestCase):
    def test_version_is_112a_independent(self):
        self.assertEqual(app.APP_VERSION, APP_VERSION)
        self.assertTrue(APP_VERSION.endswith("independiente"))

    def test_pose_slot_remains_and_compositor_trait_block_is_not_added(self):
        self.assertIn(("pose", "9. Pose"), SLOTS)
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertNotIn("Rasgos a conservar de esta persona en la composición final", source)

    def test_prompt_requires_preflight_analysis_in_both_languages(self):
        source = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        self.assertIn("PRE-GENERATION CONFIGURATION ANALYSIS — REQUIRED", source)
        self.assertIn("ANÁLISIS PREVIO DE CONFIGURACIÓN — OBLIGATORIO", source)
        self.assertIn("head inclination, body posture", source)
        self.assertIn("inclinación de cabeza, postura corporal", source)

    def test_four_person_realism_is_explicit_in_prompt_and_text1(self):
        prompt = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        text1 = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")
        self.assertIn("composiciones de cuatro personas", prompt)
        self.assertIn("Composiciones con varias personas", text1)
        self.assertIn("nunca transfieras detalles de una persona a otra", text1)

    def test_general_nail_coherence_rule_covers_hands_and_feet(self):
        text1 = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")
        self.assertIn("Coherencia de longitud, forma y estilo de las uñas", text1)
        self.assertIn("uñas de los pies", text1)
        self.assertIn("todos los estilos visuales", text1)

    def test_background_upload_identifies_main_person_when_multiple_people_appear(self):
        source = (ROOT / "cambiador" / "vistas_imagen.py").read_text(encoding="utf-8")
        prompt = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        self.assertIn("¿Cuántas personas aparecen en esta imagen?", source)
        self.assertIn("class PersonSelectionDialog", source)
        self.assertIn("background_person_selection", source)
        self.assertIn("USER-SELECTED MAIN PERSON IN BACKGROUND", prompt)
        self.assertIn("IDENTIFICACIÓN AUTORITATIVA DE LA PERSONA PRINCIPAL DEL FONDO", prompt)

    def test_background_person_selection_is_saved_with_designs(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('"background_person_count": getattr(self, "background_person_count", None)', source)
        self.assertIn('"background_person_selection": (', source)
        self.assertIn('self.background_person_selection = (', source)


if __name__ == "__main__":
    unittest.main()
