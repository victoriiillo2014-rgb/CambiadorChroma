import inspect
from pathlib import Path
from types import SimpleNamespace
import unittest

from cambiador.constantes import NAIL_LENGTH_OPTIONS
from cambiador.prompts import PromptMixin

ROOT = Path(__file__).resolve().parents[1]


class PromptPrecision185bTests(unittest.TestCase):

    def test_multiple_references_cannot_mix_face_skin_or_body_identity(self):
        source = inspect.getsource(PromptMixin.build_prompt_detailed)
        fidelity = "\\n".join(PromptMixin.fidelity_lines_es(include_global_overrides=False))
        self.assertIn("JERARQUÍA ESTRICTA CUANDO HAY VARIAS REFERENCIAS SIMULTÁNEAS", source)
        self.assertIn("CONTROL DE CONTAMINACIÓN ENTRE REFERENCIAS", source)
        self.assertIn("BASE como ancla invariable", source)
        self.assertIn("no puede aportar ni un solo rasgo facial", source)
        self.assertIn("no los afines ni reduzcas", fidelity)

    def test_manual_generalizes_reference_isolation_and_base_body_shape(self):
        manual = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")
        self.assertIn("separación estricta por categoría", manual)
        self.assertIn("No promedies ni mezcles identidades", manual)
        self.assertIn("caderas y muslos", manual)
        self.assertIn("cualquier número y combinación de referencias", manual)

    def test_multireference_manual_covers_nail_color_and_footwear_details(self):
        manual = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")
        self.assertIn("tres tiras horizontales", manual)
        self.assertIn("viveza cromática", manual)
        self.assertIn("14 mm", manual)

    def test_selected_size_six_is_twenty_mm_for_both_hands(self):
        option = NAIL_LENGTH_OPTIONS[6]
        dummy = SimpleNamespace(nail_length_var=SimpleNamespace(get=lambda: option))
        line = PromptMixin.nail_size_review_line(dummy)
        self.assertIn("20 mm", line)
        self.assertIn("ambas manos", line)
        self.assertIn("no acortes las uñas", line)
        self.assertIn("posición y orientación del objeto", line)

    def test_selected_length_is_taken_from_the_actual_selector(self):
        source = inspect.getsource(PromptMixin.nail_description)
        self.assertIn("self.nail_length_var.get()", source)
        self.assertIn("NAIL_LENGTH_MM.get", inspect.getsource(PromptMixin.nail_size_review_line))
        self.assertIn("todas las uñas visibles", source)

    def test_any_object_grip_adapts_to_the_hand_not_the_reverse(self):
        manual = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")
        self.assertIn("cualquier objeto que una persona sujete, agarre, sostenga, apoye o manipule", manual)
        self.assertIn("el objeto y el agarre deben adaptarse a la anatomía", manual)
        self.assertIn("nunca deformarla ni acortar las uñas", manual)

    def test_skin_tone_remains_from_base_not_clothing_reference(self):
        manual = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")
        self.assertIn("El tono de piel de cada persona procede de BASE y debe conservarse", manual)
        self.assertIn("no transfieren el tono de piel, el bronceado ni la temperatura cromática", manual)
        self.assertIn("sin aclarar, oscurecer, broncear ni calentar o enfriar artificialmente la piel", manual)

    def test_vickia_preserves_base_skin_tone_in_all_phases(self):
        manual = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")
        self.assertIn("REFUERZO ESPECÍFICO PARA VICKIA", manual)
        self.assertIn("durante todo el proceso y en todas las fases de preparación, composición, integración y revisión", manual)
        self.assertIn("La BASE es la única autoridad para la claridad u oscuridad", manual)
        self.assertIn("sin aclarar, oscurecer, broncear, desaturar ni calentar o enfriar artificialmente su piel", manual)
        self.assertIn("Cuando una persona de la BASE se incorpora a un escenario VickIA", manual)
        self.assertNotIn("mono chroma", manual.lower())

    def test_partially_visible_limbs_keep_anatomical_continuity_and_occlusion(self):
        manual = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")
        self.assertIn("parte corporal aparece solo parcialmente o asoma detrás de otra", manual)
        self.assertIn("continuidad anatómica", manual)
        self.assertIn("oclusiones, perspectiva y puntos de apoyo", manual)
        self.assertIn("no borres una parte visible", manual)

    def test_applied_product_matches_visible_finish_without_guessing(self):
        manual = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")
        self.assertIn("el color o acabado del producto sea visible o pueda identificarse inequívocamente", manual)
        self.assertIn("debe corresponder al acabado que aparece aplicado", manual)
        self.assertIn("No inventes colores", manual)
        self.assertIn("esmaltes, maquillaje, pintura", manual)


if __name__ == "__main__":
    unittest.main()
