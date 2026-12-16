"""Pruebas de alcance para los cambios autorizados de Cambiador 1.16c."""
import unittest
from pathlib import Path

from cambiador.prompts import PromptMixin
from cambiador.referencias import image_index_manifest, multi_phase_flow_instruction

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
GENERATOR2 = (ROOT / "cambiador" / "generador_2.py").read_text(encoding="utf-8")
PROMPTS += "\n" + GENERATOR2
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

    def test_nail_selector_label_and_descriptions_do_not_repeat_size(self):
        self.assertIn('combo_row(nails_f, 1, "Tamaño:"', APP)
        for option, description in NAIL_LENGTH_DESCRIPTIONS.items():
            with self.subTest(option=option):
                self.assertNotIn("Tamaño", description)

    def test_selected_checkboxes_and_skin_tone_reach_spanish_prompt_rules(self):
        class Value:
            def __init__(self, value):
                self.value = value

            def get(self):
                return self.value

        class AdjustmentPrompt(PromptMixin):
            def __init__(self):
                self.chest_var = Value("Sin cambios")
                self.figure_var = Value("Sin cambios")
                self.height_var = Value("Sin cambios")
                self.build_var = Value("Sin cambios")
                self.skin_tone_var = Value("Ébano")
                self.lower_clothing_var = Value("Falda")
                self.upper_clothing_var = Value("Camiseta")
                self.crop_mode_var = Value(False)
                self.makeup_references = []
                self.check_vars = {
                    "sin_vello_facial": Value(True),
                    "sin_bulto": Value(True),
                    "sin_vello": Value(True),
                    "piel_suave": Value(True),
                    "maquillaje_natural": Value(True),
                    "reducir_falda_shorts": Value(True),
                }

        rules = AdjustmentPrompt().adjustment_lines()
        joined = "\n".join(rules)
        self.assertIn("AF" + "EITADO FACIAL COMPLETO", joined)
        self.assertIn("elimina también la sombra gris, azulada u oscura de la barba", joined)
        self.assertIn("aspecto delicadamente suavizado y feminizado", joined)
        self.assertIn("INSPECCIÓN FINAL OBLIGATORIA", joined)
        self.assertIn("No debe quedar ningún pelo residual", joined)
        self.assertIn("MAQUILLAJE NATURAL FEMENINO", joined)
        self.assertIn("maquillaje femenino sutil de diario", joined)
        self.assertIn("conserva la textura realista de la piel", joined)
        self.assertIn("SILUETA:", joined)
        self.assertIn("ELIMINACIÓN INTEGRAL DEL VELLO CORPORAL VISIBLE", joined)
        self.assertIn("PIEL:", joined)
        self.assertIn("REDUCCIÓN DE FALDA / SHORTS", joined)
        self.assertIn("TONO DE PIEL", joined)
        self.assertIn("rango dinámico", joined)
        self.assertNotIn("COMPLETE FACIAL SHAVE", joined)
        self.assertNotIn("NATURAL FEMININE MAKEUP", joined)

    def test_all_facial_expression_checkboxes_generate_spanish_instructions(self):
        class Value:
            def __init__(self, value):
                self.value = value

            def get(self):
                return self.value

        keys = (
            "importar_sonrisa",
            "importar_mirada",
            "importar_inclinacion_actitud",
            "importar_cejas",
            "importar_apertura_ojos",
            "importar_mejillas",
        )

        class ExpressionPrompt(PromptMixin):
            def __init__(self):
                self.check_vars = {key: Value(True) for key in keys}

        selected = ExpressionPrompt().selected_expression_imports()
        self.assertEqual(selected, list(keys))
        lines = PromptMixin.expression_import_lines_es(2, "pose.jpg", selected)
        joined = "\n".join(lines)
        for marker in (
            "IMPORTAR SONRISA",
            "IMPORTAR MIRADA",
            "INCLINACIÓN Y ACTITUD",
            "EXPRESIÓN DE CEJAS",
            "APERTURA DE OJOS",
            "EXPRESIÓN DE MEJILLAS",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, joined)
        self.assertNotIn("ONLY", joined)
        self.assertNotIn("TRANSFER", joined)

    def test_selected_nail_size_is_rechecked_exactly_in_final_prompt_review(self):
        class Value:
            def get(self):
                return NAIL_LENGTH_OPTIONS[-1]

        class NailReviewPrompt(PromptMixin):
            def __init__(self):
                self.nail_length_var = Value()

        review = NailReviewPrompt().final_generation_review_line()
        self.assertIn("TAMAÑO DE UÑAS — MEDIDA Y REFERENCIA VISUAL OBLIGATORIAS", review)
        self.assertIn("exactamente 32 mm", review)
        self.assertIn("self.nail_size_review_line()", PROMPTS)
        self.assertIn("nail_size_review = self.nail_size_review_line()", PROMPTS)
        self.assertIn("corrige cualquier diferencia", review)
        self.assertIn("Tamaño 6 (20 mm)", review)
        self.assertIn("calibra proporcionalmente cada una de las diez opciones", review)
        self.assertIn("cutícula", review)
        self.assertIn("no deben parecer pegadas", review.lower())
        self.assertNotIn("ENGLISH", review)

    def test_only_funko_uses_english_in_any_prompt_language_route(self):
        class Value:
            def __init__(self, value):
                self.value = value

            def get(self):
                return self.value

        class StylePrompt(PromptMixin):
            def __init__(self, style):
                self.image_style_var = Value(style)

        non_funko_styles = (
            "Fotorealista", "Anime", "Pixar", "Pixel Art", "LEGO", "GTA",
        )
        for style in non_funko_styles:
            with self.subTest(style=style):
                prompt = StylePrompt(style)
                self.assertEqual(prompt.prompt_language(), "es")
                self.assertEqual(prompt.image_style_line_en(), "")
                style_text = prompt.image_style_prompt_line()
                self.assertIn("REGLA GLOBAL DEL ESTILO VISUAL", style_text)
                self.assertNotIn("GLOBAL VISUAL-STYLE CONTRACT", style_text)
                self.assertNotIn("FUNKO POP VINYL FIGURE STYLE ONLY", style_text)
                manifest = image_index_manifest(
                    "mono.jpg", [{"filename": "pose.jpg", "label": "Pose"}],
                    language=prompt.prompt_language(),
                )
                phase = multi_phase_flow_instruction(
                    1, 2, language=prompt.prompt_language(),
                )
                self.assertIn("MAPA DE IMÁGENES NUMERADAS", manifest)
                self.assertNotIn("NUMBERED IMAGE ROLE MAP", manifest)
                self.assertIn("FLUJO OBLIGATORIO DE DOS PARTES", phase)
                self.assertNotIn("MANDATORY TWO-PART HANDOFF", phase)

        funko = StylePrompt("Funko")
        self.assertEqual(funko.prompt_language(), "en")
        self.assertIn("FUNKO POP VINYL FIGURE STYLE ONLY", funko.image_style_prompt_line())
        self.assertIn("NUMBERED IMAGE ROLE MAP", image_index_manifest(
            "mono.jpg", [], language=funko.prompt_language(),
        ))
        self.assertIn("MANDATORY TWO-PART HANDOFF", multi_phase_flow_instruction(
            1, 2, language=funko.prompt_language(),
        ))

        # Todos los puntos de ensamblado reales comparten el mismo selector de idioma.
        self.assertEqual(PROMPTS.count("language=self.prompt_language()"), 2)
        self.assertEqual(PROMPTS.count("language = self.prompt_language()"), 1)
        self.assertNotIn('language=("en" if self.selected_image_style()', PROMPTS)

    def test_non_funko_prompt_has_no_english_pose_reference_fallback(self):
        self.assertNotIn(
            "reference exclusively for the selected facial expression features",
            PROMPTS,
        )
        self.assertIn(
            "referencia exclusivamente para los rasgos de expresión facial seleccionados",
            PROMPTS,
        )

    def test_spanish_reference_manifest_keeps_exclusive_role_detail(self):
        manifest = image_index_manifest(
            "mono.jpg",
            [
                {"filename": "fondo.jpg", "label": "Fondo"},
                {"filename": "pose.jpg", "label": "Pose"},
                {"filename": "unas_manos.jpg", "label": "Uñas de manos"},
                {"filename": "maquillaje.jpg", "label": "Maquillaje"},
            ],
            language="es",
        )
        self.assertIn("FUNCIÓN EXCLUSIVA: la escena y el fondo completos únicamente", manifest)
        self.assertIn("la postura corporal completa únicamente", manifest)
        self.assertIn("el diseño de las uñas de las manos", manifest)
        self.assertIn("la categoría de maquillaje o cosmética seleccionada", manifest)
        self.assertNotIn("EXCLUSIVE ROLE", manifest)
        self.assertNotIn("Do not copy", manifest)

    def test_non_funko_multi_phase_instruction_is_spanish(self):
        instruction = multi_phase_flow_instruction(1, 2, language="es")
        self.assertIn("FLUJO OBLIGATORIO DE DOS PARTES", instruction)
        self.assertNotIn("MANDATORY TWO-PART HANDOFF", instruction)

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
        self.assertIn("Adapta la anchura, curvatura, grosor y dirección de cada uña", PROMPTS)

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
