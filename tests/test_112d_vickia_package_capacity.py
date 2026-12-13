import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")
PROMPTS = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")


class VickiaPackageCapacityTests(unittest.TestCase):
    def test_composition_capacity_depends_on_original_background_attachment(self):
        self.assertIn(
            "first_reserved_attachments=1 + (1 if use_original_base_background else 0)",
            APP,
        )

    def test_prompt_splitter_accepts_bounded_first_part_capacity(self):
        self.assertIn(
            "def build_prompts_multi_phase(",
            PROMPTS,
        )
        self.assertIn(
            "first_part_capacity, continuation_capacity = attachment_reference_capacities(",
            PROMPTS,
        )

    def test_bangs_modifier_is_included_in_base_exclusion_summary(self):
        start = APP.index("        setting_features = (")
        end = APP.index("        )", start)
        setting_block = APP[start:end]
        self.assertIn("('bangs_var', 'Automático', 'flequillo', 'cabello')", setting_block)

    def test_vickia_composition_checks_attachment_limit_and_duplicate_names(self):
        start = APP.index("    def _copy_clothed_base_two_step(")
        end = APP.index("    def _copy_instructions_single(", start)
        method = APP[start:end]
        self.assertIn("if len(order) > 8 or len(order) + 2 > 10:", method)
        self.assertIn("if len(filenames) != len(set(filenames)):", method)


if __name__ == "__main__":
    unittest.main()
