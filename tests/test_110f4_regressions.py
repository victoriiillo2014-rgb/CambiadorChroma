from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Cambiador110f4RegressionTests(unittest.TestCase):
    def test_dress_mode_part_two_preserves_scene_and_pose_when_their_refs_were_in_part_one(self):
        prompts = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        start = prompts.index("def build_prompts_two_phase(self, full_order=None):")
        end = prompts.index("\n    def ", start + 10)
        method = prompts[start:end]
        self.assertIn('saved_vars.get("clothing_var", "")', method)
        self.assertIn('if "fondo.jpg" in phase2_names', method)
        self.assertIn('if "pose.jpg" in phase2_names', method)
        self.assertIn("conserva EXACTAMENTE la escena completa de la imagen", method)
        self.assertIn("conserva EXACTAMENTE la postura corporal de la parte 1", method)
        self.assertIn("Modifica únicamente las nuevas categorías asignadas a la parte 2.", method)

    def test_body_hair_selection_is_rechecked_in_part_two(self):
        prompts = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        start = prompts.index("def build_prompts_two_phase(self, full_order=None):")
        end = prompts.index("\n    def ", start + 10)
        method = prompts[start:end]
        self.assertIn('if saved_checks.get("sin_vello", False):', method)
        self.assertIn("COMPROBACIÓN FINAL DE ELIMINACIÓN DEL VELLO CORPORAL", method)
        for area in ("axilas", "antebrazos", "muñecas", "manos", "muslos", "pantorrillas", "empeines"):
            self.assertIn(area, method)

    def test_single_phase_body_hair_rule_checks_follicle_dots_and_shadow(self):
        prompts = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        self.assertIn("no debe quedar ningún pelo residual, vello fino, punto oscuro de folículo ni sombra de vello", prompts)
        self.assertIn("no residual hair, fine body hair, dark follicle dots or visible hair shadow may remain", prompts)

    def test_existing_design_review_and_active_vestidor_assets_remain_in_place(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        workflow = (ROOT / ".github" / "workflows" / "build-1.10f5-independiente.yml").read_text(encoding="utf-8")
        start = app.index("    def _confirm_design_preview(")
        end = app.index("\n    def ", start + 6)
        preview = app[start:end]
        self.assertIn('text="Aceptar"', preview)
        self.assertIn('text="Cancelar"', preview)
        self.assertIn("self._center_window(win, self)", preview)
        self.assertIn("Vestidor_VickIA.jpg", app)
        self.assertIn("Vestidor_VickIA.jpg", workflow)
        self.assertNotIn("Vestidor.jpg", workflow)


if __name__ == "__main__":
    unittest.main()
