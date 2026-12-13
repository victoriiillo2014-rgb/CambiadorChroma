import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")


class SplitManualModifierPreservationTests(unittest.TestCase):
    def test_hair_controls_are_reserved_only_when_hair_reference_is_later(self):
        self.assertIn(
            'if "peinado.jpg" in all_names and "peinado.jpg" not in keep_names:',
            PROMPTS,
        )

    def test_skin_tone_controls_are_reserved_only_when_skin_reference_is_later(self):
        self.assertIn(
            '"tono_piel_referencia.jpg" in all_names',
            PROMPTS,
        )
        self.assertIn(
            '"tono_piel_referencia.jpg" not in keep_names',
            PROMPTS,
        )

    def test_hand_nail_controls_are_not_blocked_by_a_feet_only_reference(self):
        self.assertIn(
            'if "uñas_manos.jpg" in all_names and "uñas_manos.jpg" not in keep_names:',
            PROMPTS,
        )
        self.assertNotIn(
            'if not any(name in keep_names for name in ("uñas_manos.jpg", "uñas_pies.jpg")):',
            PROMPTS,
        )


if __name__ == "__main__":
    unittest.main()
