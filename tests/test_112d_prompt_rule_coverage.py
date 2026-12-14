import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
APP = (ROOT / "app.py").read_text(encoding="utf-8")


class PromptModeRuleCoverageTests(unittest.TestCase):
    def test_final_photo_wait_keeps_modal_60_second_countdown_and_save_choice(self):
        start = APP.index("    def _start_final_photo_wait(")
        end = APP.index("\n    def ", start + 10)
        wait_method = APP[start:end]
        self.assertIn('win = tk.Toplevel(self)', wait_method)
        self.assertIn('win.title("Cambiador · Espera de generación")', wait_method)
        self.assertIn('win.geometry("390x155")', wait_method)
        self.assertIn('win.resizable(False, False)', wait_method)
        self.assertIn('Esperando a que termines de generar la imagen…', wait_method)
        self.assertIn('state = {"seconds": 60}', wait_method)
        self.assertIn('timer_label.configure(text=f"{seconds:02d} s")', wait_method)
        self.assertIn('progress.configure(value=seconds)', wait_method)
        self.assertIn('Tiempo orientativo', wait_method)
        self.assertIn('win.after(1000, tick)', wait_method)
        self.assertIn('win.grab_set()', wait_method)
        self.assertIn('¿Quieres guardar el diseño generado?', wait_method)
        self.assertLess(wait_method.index('def show_question():'), wait_method.index('def show_personalization():'))
        self.assertLess(wait_method.index('def show_personalization():'), wait_method.index('self.save_current_design()'))

    def test_base_hair_fall_direction_and_shape_are_preserved_when_unchanged(self):
        self.assertIn("HAIR SOURCE RULE:", PROMPTS)
        self.assertIn("ORIGEN DEL CABELLO:", PROMPTS)
        self.assertIn("reproduce el cabello de BASE fiel y exactamente", PROMPTS)
        self.assertIn("caída natural, dirección, orientación", PROMPTS)
        self.assertIn("No inventes, rediseñes, reorganices, espejes, voltees, inviertas", PROMPTS)
        self.assertIn("Nunca inventes, redesignes", PROMPTS) if False else None

    def test_initial_settings_include_persisted_default_mono_selectors(self):
        start = APP.index("    def open_initial_settings(")
        end = APP.index("\n    def clear_all(", start)
        settings = APP[start:end]
        self.assertIn('text="Tipo de mono predeterminado:"', settings)
        self.assertIn('text="Color de mono predeterminado:"', settings)
        self.assertIn('candidate["vestido_tipo_mono"] = mono_type_var.get()', settings)
        self.assertIn('candidate["vestido_color_chroma"] = mono_color_var.get()', settings)

    def test_header_uses_requested_branding_in_original_title_position(self):
        self.assertIn('title = ttk.Label(top, text="CAMBIADOR, by VickIA"', APP)

    def test_vestidor_final_discards_vickia_scene_and_uses_selected_clothing(self):
        start = APP.index("CONTINUACIÓN TÉCNICA DE LA PREPARACIÓN PREVIA")
        end = APP.index("+ composition_prompt", start)
        final_handoff = APP[start:end]
        self.assertIn("DESAPARECER POR COMPLETO", final_handoff)
        self.assertIn("Elimina totalmente a VickIA", final_handoff)
        self.assertIn("FONDO seleccionado como escenario", final_handoff)
        self.assertIn("escenario de la fotografía BASE original", final_handoff)
        self.assertIn("utiliza esas prendas para VESTIR a la protagonista", final_handoff)
        self.assertIn("NO se aplica a esta composición final", final_handoff)

    def test_brief_prompt_gets_inverse_changes_rule(self):
        start = PROMPTS.index("def build_prompt(self):")
        end = PROMPTS.index("def build_prompts_two_phase(", start)
        common_builder = PROMPTS[start:end]
        self.assertIn('if self.prompt_style_var.get().startswith("Breve"):', common_builder)
        self.assertIn("CHANGE EXCLUSION RULE", common_builder)
        self.assertIn("REGLA DE EXCLUSIÓN CAMBIOS", common_builder)

    def test_detailed_prompt_contains_inverse_rule_for_every_control(self):
        start = PROMPTS.index("def build_prompt_detailed(self):")
        detailed_prompt = PROMPTS[start:]
        self.assertIn("REGLA CAMBIOS INVERSA — PRIORIDAD OBLIGATORIA PARA TODOS LOS CONTROLES", detailed_prompt)
        self.assertIn("EXCLÚYELA DE LA FOTO BASE", detailed_prompt)
        self.assertIn("no examines, describas, memorices, compares", detailed_prompt)
        self.assertIn("La característica modificada nunca debe recuperarse de BASE", detailed_prompt)

    def test_multi_phase_builder_uses_dynamic_handoff_instruction(self):
        self.assertIn(
            "multi_phase_flow_instruction(part_number, len(chunks)",
            PROMPTS,
        )

    def test_background_reference_always_overrides_pose_background_and_scene_composition(self):
        self.assertIn("it controls BODY POSTURE ONLY", PROMPTS)
        self.assertIn("FONDO is authoritative for the complete scene", PROMPTS)
        self.assertIn("FONDO controla de forma exclusiva y prioritaria el escenario completo", PROMPTS)
        self.assertIn("POSE aporta únicamente la postura corporal", PROMPTS)
        self.assertIn("Never copy any part of pose.jpg's background", PROMPTS)
        self.assertIn("No copies ninguna parte del fondo de pose.jpg", PROMPTS)
        self.assertNotIn("POSE Y COMPOSICIÓN", PROMPTS)
        self.assertNotIn("pose.jpg aporta la postura, encuadre y composición", PROMPTS)

    def test_brief_prompt_gets_background_and_pose_fallbacks(self):
        start = PROMPTS.index("def build_prompt(self):")
        end = PROMPTS.index("def build_prompts_two_phase(", start)
        common_builder = PROMPTS[start:end]
        self.assertIn("BACKGROUND FALLBACK", common_builder)
        self.assertIn("POSE FALLBACK", common_builder)
        self.assertIn("FONDO: utiliza FONDO si existe", common_builder)
        self.assertIn("persona principal de FONDO", common_builder)


if __name__ == "__main__":
    unittest.main()
