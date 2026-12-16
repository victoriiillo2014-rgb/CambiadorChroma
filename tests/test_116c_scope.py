"""Pruebas de alcance para los cambios autorizados de Cambiador 1.16c."""
import unittest
from pathlib import Path

from cambiador.constantes import (
    NAIL_LENGTH_DESCRIPTIONS,
    NAIL_LENGTH_LEVELS,
    NAIL_LENGTH_MM,
    NAIL_LENGTH_OPTIONS,
    SKIN_TONE_DESCRIPTIONS,
    SKIN_TONE_PROMPT_DESCRIPTIONS,
)

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")
PROMPTS = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
TEXT1 = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")
VIEWS = (ROOT / "cambiador" / "vistas_imagen.py").read_text(encoding="utf-8")
WORKFLOW = (ROOT / ".github" / "workflows" / "build-1-16b-independent.yml").read_text(encoding="utf-8")


class Cambiador116CScopeTests(unittest.TestCase):
    def test_skin_tone_prompt_descriptions_do_not_change_selector_descriptions(self):
        self.assertEqual(
            SKIN_TONE_DESCRIPTIONS["Blanco nórdico"],
            "Muy pálido, casi blanco.",
        )
        self.assertIn("apenas coge sol", SKIN_TONE_PROMPT_DESCRIPTIONS["Blanco nórdico"])
        self.assertIn("ligeramente menos extrema", SKIN_TONE_PROMPT_DESCRIPTIONS["Porcelana"])
        self.assertIn("matiz ambarino", SKIN_TONE_PROMPT_DESCRIPTIONS["Miel"])
        self.assertIn("rango dinámico", SKIN_TONE_PROMPT_DESCRIPTIONS["Ébano"])
        self.assertIn("SKIN_TONE_PROMPT_DESCRIPTIONS.get(skin)", PROMPTS)

    def test_nail_length_scale_has_the_ten_exact_sizes_and_descriptions(self):
        expected_mm = [5, 8, 11, 14, 17, 20, 23, 26, 29, 32]
        selected_options = NAIL_LENGTH_OPTIONS[1:]
        self.assertEqual(len(selected_options), 10)
        self.assertEqual(list(NAIL_LENGTH_MM.values()), expected_mm)
        self.assertEqual(list(NAIL_LENGTH_LEVELS.values()), list(range(1, 11)))
        self.assertEqual(set(selected_options), set(NAIL_LENGTH_DESCRIPTIONS))
        for option, mm in zip(selected_options, expected_mm):
            with self.subTest(option=option):
                self.assertIn(f"{mm} mm", option)
                self.assertIn(f"{mm} mm", NAIL_LENGTH_DESCRIPTIONS[option])

    def test_no_creative_freedom_principle_and_reference_exclusivity_are_authoritative(self):
        self.assertIn("Principio rector — IMPEDIR LIBERTADES CREATIVAS DE LA IA", TEXT1)
        self.assertIn("La IA no tiene autonomía creativa", TEXT1)
        self.assertIn("Las instrucciones expresas del usuario", TEXT1)
        self.assertIn("Una foto de ropa aporta únicamente la prenda", TEXT1)
        self.assertIn("Una foto de POSE aporta únicamente la postura corporal", TEXT1)
        self.assertIn("Una foto de FONDO aporta únicamente el escenario", TEXT1)
        self.assertIn("EXCLUSIVIDAD ABSOLUTA DE CADA REFERENCIA", PROMPTS)

    def test_garment_fidelity_preserves_exact_wearing_and_adapts_only_physics(self):
        self.assertIn("longitud real de cada manga y si está remangada", TEXT1)
        self.assertIn("abierta o cerrada, abotonada o desabrochada", TEXT1)
        self.assertIn("La adaptación física no autoriza a rediseñar la prenda", TEXT1)
        self.assertIn("FIDELIDAD EXACTA DE PRENDAS", PROMPTS)
        self.assertIn("no la acortes ni alargues", PROMPTS)
        self.assertIn("adapta su curvatura y anchura a la anatomía real", PROMPTS)

    def test_crop_and_person_dialog_x_open_the_next_photo_selector(self):
        self.assertIn('self.win.protocol("WM_DELETE_WINDOW", self._on_window_close)', VIEWS)
        self.assertIn("self.parent.after_idle(self.on_close)", VIEWS)
        self.assertIn("on_close=self._open_file_dialog", VIEWS)
        self.assertIn("PersonSelectionDialog(app, image, on_close=self._open_file_dialog)", VIEWS)

    def test_startup_advice_is_removed_without_replacing_it(self):
        self.assertIn('status_text = ""', APP)
        self.assertNotIn("Consejo: pulsa «Ver»", APP)

    def test_rule_documents_are_inside_internal_and_not_exposed_in_package_root(self):
        self.assertIn("--contents-directory Internal", WORKFLOW)
        self.assertIn('"cambiador/texto_1_integridad_visual.txt;cambiador"', WORKFLOW)
        self.assertIn('"cambiador/complemento_integridad_visual.txt;cambiador"', WORKFLOW)
        self.assertIn("Internal/cambiador/texto_1_integridad_visual.txt", WORKFLOW)
        self.assertIn("Los TXT internos no deben quedar visibles en la raíz", WORKFLOW)
        self.assertNotIn('Copy-Item "cambiador/texto_1_integridad_visual.txt" "$folder/Texto_1_Reglas_generales.txt"', WORKFLOW)


if __name__ == "__main__":
    unittest.main()
