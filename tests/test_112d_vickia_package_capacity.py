import unittest
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")
CONSTANTS = (ROOT / "cambiador" / "constantes.py").read_text(encoding="utf-8")
VERSION = (ROOT / "cambiador" / "version.py").read_text(encoding="utf-8")
CONFIGURATION = (ROOT / "cambiador" / "configuracion.py").read_text(encoding="utf-8")
PROMPTS = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")


class VickiaPackageCapacityTests(unittest.TestCase):
    def test_independent_distribution_starts_clean_once_and_reports_1_84_vickia(self):
        self.assertIn(
            'os.environ.setdefault("CAMBIADOR_APP_VERSION", "1.84 - Modo VickIA completo")',
            APP,
        )
        self.assertIn(
            'os.environ["CAMBIADOR_INDEPENDIENTE_LIMPIO"] = "1"',
            APP,
        )
        self.assertIn('APP_VERSION = "1.84 - Modo VickIA completo"', VERSION)
        self.assertIn(
            'clean_independent = os.environ.get("CAMBIADOR_INDEPENDIENTE_LIMPIO") == "1"',
            CONFIGURATION,
        )
        self.assertIn('{key: False for key in CHECK_DEFAULTS}', CONFIGURATION)

    def test_composition_capacity_always_reserves_original_base_for_each_vickia_block(self):
        self.assertIn("first_fixed_attachments=2", APP)
        self.assertIn("continuation_fixed_attachments=2", APP)
        self.assertIn("first_reserved_attachments=1", APP)
        self.assertIn("continuation_reserved_attachments=1", APP)

    def test_prompt_splitter_accepts_bounded_first_part_capacity(self):
        self.assertIn(
            "def build_prompts_multi_phase(",
            PROMPTS,
        )
        self.assertIn(
            "first_part_capacity, continuation_capacity = attachment_reference_capacities(",
            PROMPTS,
        )

    def test_all_specific_checkboxes_are_included_in_base_exclusion_summary(self):
        constants_start = CONSTANTS.index("CHECK_OPTIONS = [")
        constants_end = CONSTANTS.index("]", constants_start)
        checkbox_keys = re.findall(
            r'\("([^"]+)",\s*"[^"]+"\)',
            CONSTANTS[constants_start:constants_end],
        )
        mapping_start = APP.index("        check_features = {")
        mapping_end = APP.index("        for key, variable in self.check_vars.items():", mapping_start)
        mapping = APP[mapping_start:mapping_end]
        self.assertEqual(len(checkbox_keys), 12)
        for key in checkbox_keys:
            with self.subTest(key=key):
                self.assertIn(f"'{key}':", mapping)

    def test_all_bottom_manual_modifiers_are_included_in_base_exclusion_summary(self):
        start = APP.index("        setting_features = (")
        end = APP.index("        )", start)
        setting_block = APP[start:end]
        expected = (
            "chest_var", "figure_var", "height_var", "build_var",
            "skin_tone_var", "hair_color_var", "bangs_var", "hairstyle_var",
            "hair_length_var", "hair_custom_var", "skin_custom_var",
            "nail_length_var", "nail_shape_var", "nail_finish_var",
            "garment_length_var", "sleeves_var",
        )
        for variable in expected:
            with self.subTest(variable=variable):
                self.assertIn(f"('{variable}',", setting_block)

    def test_vickia_identity_comes_from_generated_person_and_original_base_is_repeated(self):
        start = APP.index("    def _copy_clothed_base_two_step(")
        end = APP.index("    def _copy_instructions_single(", start)
        method = APP[start:end]
        self.assertIn("use_original_base_as_primary = False", method)
        self.assertIn("first_reserved_attachments=1", method)
        self.assertIn("continuation_reserved_attachments=1", method)
        loop_start = method.index(
            "for index, (composition_prompt, order) in enumerate(composition_parts, start=1):"
        )
        loop_end = method.index("except Exception as e:", loop_start)
        composition_loop = method[loop_start:loop_end]
        self.assertIn("'filename': 'base_original_fondo.jpg'", composition_loop)
        self.assertIn("De la imagen recién generada, coge la persona que lleva el mono ajustado.", composition_loop)
        self.assertIn("Esa persona es la misma que aparece en la fotografía BASE original.", composition_loop)
        self.assertIn("no sustituye ", composition_loop)
        self.assertIn("a esa persona como referencia de identidad.", composition_loop)
        self.assertIn("if index == 1 else", composition_loop)
        self.assertIn("De la imagen generada en la parte anterior", composition_loop)
        self.assertIn("if is_vestido:", composition_loop)
        self.assertIn("if use_original_base_background:", composition_loop)

    def test_original_base_is_background_reference_not_vickia_identity(self):
        start = APP.index("    def _copy_clothed_base_two_step(")
        end = APP.index("    def _copy_instructions_single(", start)
        method = APP[start:end]
        self.assertIn("BASE original — referencia del fondo; no sustituye la identidad de la persona del mono", method)
        self.assertIn("no hay una referencia FONDO seleccionada. Consulta esta fotografía para recuperar", method)
        self.assertIn("esa fuente conserva la autoridad", method)
        self.assertIn("La protagonista final es la misma persona identificada en la imagen recién generada", method)

    def test_vestidor_clothing_references_are_presented_by_vickia_on_hanger(self):
        self.assertIn(
            "ropa que llena los percheros, estanterías y zonas de exposición del FONDO debe ser variada",
            APP,
        )
        self.assertIn(
            "aleatoria e inventada libremente para decorar el vestidor",
            APP,
        )
        self.assertIn(
            "VickIA sostiene y presenta claramente delante de ella, en una percha, la prenda o conjunto",
            APP,
        )
        self.assertIn(
            "haz que VickIA la sostenga y la enseñe claramente",
            APP,
        )
        self.assertIn(
            "La clienta conserva exclusivamente el mono chroma indicado en este paso.",
            APP,
        )

    def test_vestidor_clothing_references_are_saved_and_attached_in_first_phase(self):
        start = APP.index("    def _copy_clothed_base_two_step(")
        end = APP.index("    def _copy_instructions_single(", start)
        method = APP[start:end]
        self.assertIn(
            'clothing_reference_names = {"ropa.jpg", "parte_arriba.jpg", "parte_abajo.jpg"}',
            method,
        )
        self.assertIn("for ref_index, item in enumerate(preparation_clothing_refs, start=3):", method)
        self.assertIn("preparation_order.extend(preparation_clothing_refs)", method)
        self.assertIn("for item in preparation_order:", method)
        self.assertIn("reference_path = preparation_dir / item[\"filename\"]", method)
        self.assertIn("preparation_dir / item[\"filename\"]", method)
        copy_start = APP.index("    def _copy_phase_to_clipboard(")
        copy_end = APP.index("    def _show_multi_phase_window(", copy_start)
        copy_method = APP[copy_start:copy_end]
        self.assertIn("for item in references:", copy_method)
        self.assertIn("reference_path = phase_dir / item[\"filename\"]", copy_method)
        self.assertIn("files.append(str(reference_path))", copy_method)


    def test_peluqueria_and_nails_show_the_uploaded_reference_in_the_vickia_preparation(self):
        start = APP.index("    def _copy_clothed_base_two_step(")
        end = APP.index("    def _copy_instructions_single(", start)
        method = APP[start:end]
        self.assertIn('"Peluquería": (\n                    "peinado.jpg"', method)
        self.assertIn('"Uñas": (\n                    "uñas_manos.jpg"', method)
        self.assertIn("VickIA sostiene el libro con una mano y señala con el índice de la otra", method)
        self.assertIn("VickIA sostiene la tablet con una mano y señala con el índice de la otra", method)
        self.assertIn("preparation_order.extend(preparation_scene_refs)", method)
        self.assertIn("for item in preparation_order:", method)

    def test_original_hair_and_nail_references_are_applied_again_in_the_final_composition(self):
        start = APP.index("    def _copy_clothed_base_two_step(")
        end = APP.index("    def _copy_instructions_single(", start)
        method = APP[start:end]
        self.assertIn('"peinado.jpg" in composition_filenames', method)
        self.assertIn('"uñas_manos.jpg" in composition_filenames', method)
        self.assertIn("REFERENCIA ORIGINAL peinado.jpg", method)
        self.assertIn("REFERENCIA ORIGINAL uñas_manos.jpg", method)
        self.assertIn("Esa fotografía, no el libro generado en ", method)
        self.assertIn("la preparación, es la autoridad visual definitiva", method)
        self.assertIn("no la pantalla de la tablet generada en la preparación", method)
        self.assertIn('clothing_reference_names = {"ropa.jpg", "parte_arriba.jpg", "parte_abajo.jpg"}', method)

    def test_vickia_composition_checks_attachment_limit_and_duplicate_names(self):
        start = APP.index("    def _copy_clothed_base_two_step(")
        end = APP.index("    def _copy_instructions_single(", start)
        method = APP[start:end]
        self.assertIn("if len(order) > 7 or len(order) + 3 > 10:", method)
        self.assertIn("if len(order) > 8 or len(order) + 2 > 10:", method)
        self.assertIn("if len(filenames) != len(set(filenames)):", method)


    def test_final_photo_wait_uses_valid_tk_frame_options_and_opens_save_question(self):
        start = APP.index("    def _start_final_photo_wait(")
        end = APP.index("    def precargar_diseno(", start)
        method = APP[start:end]
        self.assertIn("frame.configure(padx=18, pady=18)", method)
        self.assertIn("frame.configure(padx=16, pady=16)", method)
        self.assertNotIn("frame.configure(padding=", method)
        self.assertIn("if seconds <= 0:\n                show_question()", method)

    def test_final_pose_and_hair_rules_are_spanish_in_the_active_builder(self):
        start = PROMPTS.index("def build_prompt(self):")
        end = PROMPTS.index("def build_prompts_two_phase(", start)
        active_builder = PROMPTS[start:end]
        self.assertNotIn("english = False", active_builder)
        self.assertNotIn("if english:", active_builder)
        self.assertIn("AUTORIDAD FINAL DE LA POSTURA CORPORAL — ORDEN ESTRICTO DE PRIORIDAD", active_builder)
        self.assertIn("BLOQUEO DEL CABELLO ORIGINAL DE BASE EN EL MONTAJE FINAL", active_builder)
        detailed = PROMPTS[PROMPTS.index("def build_prompt_detailed(self):"):]
        self.assertIn("lines.append(self.image_style_prompt_line())", detailed)

    def test_pose_photo_is_automatic_and_has_priority_in_mono_and_vickia(self):
        self.assertIn("return bool(slot and slot.image is not None)", PROMPTS)
        self.assertIn(
            'if self._pose_reference_active():\n            priority_filenames.append(FILE_NAMES.get("pose"))',
            PROMPTS,
        )
        self.assertIn("FIDELIDAD ABSOLUTA DE LA POSE", PROMPTS)
        self.assertIn("POSE es la autoridad para la postura corporal completa", (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8"))
        start = APP.index("    def _copy_clothed_base_two_step(")
        end = APP.index("    def _copy_instructions_single(", start)
        vickia = APP[start:end]
        self.assertIn(
            'and self.slots["pose"].image is None',
            vickia,
        )
        active_start = PROMPTS.index("def build_prompt(self):")
        active_end = PROMPTS.index("def build_prompts_two_phase(", active_start)
        active_builder = PROMPTS[active_start:active_end]
        self.assertIn("AUTORIDAD FINAL DE LA POSTURA CORPORAL", active_builder)
        self.assertIn("FONDO", active_builder)


if __name__ == "__main__":
    unittest.main()
