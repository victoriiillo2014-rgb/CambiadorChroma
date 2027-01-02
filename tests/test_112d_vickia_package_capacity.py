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
    def test_independent_distribution_starts_clean_once_and_reports_1_90c(self):
        self.assertIn(
            'os.environ.setdefault("CAMBIADOR_APP_VERSION", "1.90c")',
            APP,
        )
        self.assertIn(
            'os.environ["CAMBIADOR_INDEPENDIENTE_LIMPIO"] = "1"',
            APP,
        )
        self.assertRegex(VERSION, r'APP_VERSION = "1\.90c"')
        self.assertIn(
            'clean_independent = os.environ.get("CAMBIADOR_INDEPENDIENTE_LIMPIO") == "1"',
            CONFIGURATION,
        )
        self.assertIn('{key: False for key in CHECK_DEFAULTS}', CONFIGURATION)

    def test_vickia_preparation_is_separate_from_normal_generation(self):
        start = APP.index("    def _copy_clothed_base_two_step(")
        end = APP.index("    def _copy_instructions_single(", start)
        method = APP[start:end]
        self.assertIn(
            "full_order, include_hairstyle=True, include_visual_maps=True",
            method,
        )
        self.assertIn("first_reserved_attachments=0", method)
        self.assertIn("continuation_reserved_attachments=0", method)
        self.assertNotIn("first_identity_reserve", method)
        self.assertNotIn("continuation_identity_reserve", method)
        self.assertNotIn("include_hairstyle=False", method)
        self.assertNotIn("has_scene_references", method)
        self.assertNotIn("initial_image_is_continuation=True", method)
        self.assertIn('phase_dir = package_dir / f"Flujo_normal_{index}"', method)
        self.assertIn('phase_dir / "original.jpg"', method)
        self.assertIn("NO adjuntes su resultado al flujo normal", method)
        self.assertNotIn("base_original_fondo_parte_", method)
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

    def test_vickia_result_is_not_used_as_normal_identity_or_continuation(self):
        start = APP.index("    def _copy_clothed_base_two_step(")
        end = APP.index("    def _copy_instructions_single(", start)
        method = APP[start:end]
        self.assertIn("INCORPORAR A LA PERSONA BASE EN EL PUESTO VACÍO", method)
        self.assertIn("original.jpg", method)
        self.assertIn("VickIA desaparece del proceso", method)
        self.assertIn("flujo normal es exactamente el mismo", method)
        self.assertNotIn("resultado generado en el paso previo: BASE con mono chroma", method)
        self.assertNotIn("initial_image_is_continuation=True", method)
    def test_normal_flow_uses_original_base_without_vickia_assets(self):
        start = APP.index("    def _copy_clothed_base_two_step(")
        end = APP.index("    def _copy_instructions_single(", start)
        method = APP[start:end]
        normal_start = method.index("for index, (normal_prompt, order)")
        normal_flow = method[normal_start:]
        self.assertIn('phase_dir = package_dir / f"Flujo_normal_{index}"', normal_flow)
        self.assertIn('phase_dir / "original.jpg"', normal_flow)
        self.assertNotIn("Escenario_preparacion.jpg", normal_flow)
        self.assertNotIn("base_original_fondo", normal_flow)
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
            "La persona BASE conserva exclusivamente el mono chroma indicado en este paso.",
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

    def test_vickia_and_normal_parts_validate_duplicates_and_attachment_limits(self):
        start = APP.index("    def _copy_clothed_base_two_step(")
        end = APP.index("    def _copy_instructions_single(", start)
        method = APP[start:end]
        self.assertIn("if len(filenames) != len(set(filenames)):", method)
        copy_start = APP.index("    def _copy_phase_to_clipboard(")
        copy_end = APP.index("    def _show_multi_phase_window(", copy_start)
        copy_method = APP[copy_start:copy_end]
        self.assertIn("if len(files) > 10:", copy_method)
        self.assertIn("if len(files) != len(set(files)):", copy_method)

    def test_hairstyle_is_not_sent_twice_and_pose_uses_photo_plus_supplementary_skeleton(self):
        identity_start = APP.index('prepared = result["prepared_hairstyle_reference"]')
        identity_end = APP.index("self._identity_analysis = result", identity_start)
        identity = APP[identity_start:identity_end]
        self.assertNotIn('"filename": "peinado_cabello.jpg"', identity)
        self.assertNotIn('"filename": "peinado_cabello.jpg"', identity)
        self.assertIn('"filename": "peinado_rostro_rejilla.jpg"', identity)

        prep = (ROOT / "cambiador" / "preparador_identidad.py").read_text(encoding="utf-8")
        self.assertIn("pose.jpg es la AUTORIDAD VISUAL PRINCIPAL", prep)
        self.assertIn("pose_esqueleto.jpg es una ayuda para resolver dudas anatómicas", prep)
        self.assertIn("En cuclillas, conserva profundidad de flexión", prep)
        self.assertIn("PRESENCIA O AUSENCIA DE FLEQUILLO", PROMPTS)
        self.assertIn("elimina el flequillo de BASE", PROMPTS)
        self.assertIn("pose_esqueleto.jpg es su guía anatómica complementaria", PROMPTS)

    def test_vickia_copy_uses_first_normal_phase_for_manual_and_descriptive_labels(self):
        copy_start = APP.index("    def _copy_phase_to_clipboard(")
        window_start = APP.index("    def _show_multi_phase_window(", copy_start)
        copy_method = APP[copy_start:window_start]
        self.assertIn("manual_step_numbers=(1,)", copy_method)
        self.assertIn("step_number in manual_step_numbers", copy_method)
        window_start = APP.index("    def _show_multi_phase_window(")
        window_end = APP.index("    def _ask_vestido_chroma_options(", window_start)
        window_method = APP[window_start:window_end]
        self.assertIn("manual_step_numbers=manual_step_numbers", window_method)

        start = APP.index("    def _copy_clothed_base_two_step(")
        end = APP.index("    def _copy_instructions_single(", start)
        method = APP[start:end]
        self.assertIn("manual_step_numbers=(1, 2)", method)
        self.assertIn("Copiar PARTE {index + 1}: {phase_name} ({detail})", method)
        self.assertIn("Copiar PERSONA — paso previo VickIA (", method)
        self.assertIn('("pose", "POSE"), ("fondo", "FONDO"), ("peinado", "PEINADO")', method)

    def test_vickia_labels_reuse_normal_phase_reference_descriptions(self):
        start = APP.index("        # En VickIA se reutiliza el mismo criterio descriptivo")
        end = APP.index("            intro = (", APP.index("        if is_vestido:", start))
        labels = APP[start:end]
        self.assertIn("Copiar PARTE {index + 1}: {phase_name} ({detail})", labels)
        for category in ("POSE", "FONDO", "PEINADO", "ROPA", "CALZADO", "UÑAS"):
            self.assertIn(f'"{category}"', labels)
        self.assertIn("manual_step_numbers=(1, 2)", APP)

    def test_normal_copy_still_uses_first_button_for_manual(self):
        window_start = APP.index("    def _show_multi_phase_window(")
        window_end = APP.index("    def _ask_vestido_chroma_options(", window_start)
        method = APP[window_start:window_end]
        self.assertIn("manual_step_numbers=(1,)", method)
        self.assertIn("manual_step_numbers=manual_step_numbers", method)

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
        self.assertIn("AUTORIDAD DE POSTURA Y ESCENA", active_builder)
        self.assertIn("BLOQUEO DEL CABELLO ORIGINAL DE BASE EN EL MONTAJE FINAL", active_builder)
        detailed = PROMPTS[PROMPTS.index("def build_prompt_detailed(self):"):]
        self.assertIn("lines.append(self.image_style_prompt_line())", detailed)

    def test_pose_and_hairstyle_references_have_first_phase_priority(self):
        self.assertIn("return bool(slot and slot.image is not None)", PROMPTS)
        self.assertIn('phase_names = ("PERSONA", "VESTUARIO", "DETALLES")', PROMPTS)
        self.assertIn('persona_tokens = (', PROMPTS)
        self.assertIn('"pose", "fondo", "peinado"', PROMPTS)
        self.assertIn('active_phases = [("PERSONA", grouped[0])]', PROMPTS)
        self.assertIn("FIDELIDAD ABSOLUTA DE LA POSE", PROMPTS)
        self.assertIn("POSE es la autoridad para la postura corporal completa", (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8"))

if __name__ == "__main__":
    unittest.main()
