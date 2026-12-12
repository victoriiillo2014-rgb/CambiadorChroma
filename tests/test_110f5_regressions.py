"""Regresiones funcionales de Cambiador 1.10g2 independiente."""
from pathlib import Path
from datetime import datetime
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image
import app
from cambiador.prompts import PromptMixin

ROOT = Path(__file__).resolve().parents[1]


class Cambiador110f5Regressions(unittest.TestCase):
    def test_multi_phase_continuity_preserves_scene_and_pose_when_not_reattached(self):
        lines = PromptMixin.multi_phase_continuity_lines(
            2, has_background=True, has_pose=True,
            background_in_part=False, pose_in_part=False, english=False,
        )
        text = " ".join(lines)
        self.assertIn("FONDO ya se estableció en una parte anterior", text)
        self.assertIn("conserva exactamente toda esa escena", text)
        self.assertIn("POSE ya se estableció en una parte anterior", text)
        self.assertIn("conserva exactamente toda la postura corporal", text)
        self.assertIn("No deduzcas una postura nueva a partir de FONDO", text)

    def test_multi_phase_continuity_uses_new_references_when_attached(self):
        lines = PromptMixin.multi_phase_continuity_lines(
            3, has_background=True, has_pose=True,
            background_in_part=True, pose_in_part=True, english=True,
        )
        text = " ".join(lines)
        self.assertIn("FONDO is attached in this part", text)
        self.assertIn("POSE is attached in this part", text)
        self.assertIn("never borrow any person's identity", text)

    def test_multi_phase_continuity_does_not_invent_scene_or_pose_without_references(self):
        lines = PromptMixin.multi_phase_continuity_lines(
            2, has_background=False, has_pose=False,
            background_in_part=False, pose_in_part=False, english=False,
        )
        text = " ".join(lines)
        self.assertIn("No se ha adjuntado ninguna referencia FONDO", text)
        self.assertIn("No se ha adjuntado ninguna referencia POSE", text)
        self.assertIn("No inventes movimientos", text)

    def test_body_hair_is_rechecked_in_each_continuation_language(self):
        spanish = PromptMixin.multi_phase_body_hair_review_line(False)
        english = PromptMixin.multi_phase_body_hair_review_line(True)
        for area in ("axilas", "antebrazos", "muñecas", "manos", "muslos", "pantorrillas", "empeines"):
            self.assertIn(area, spanish)
        for area in ("underarms", "forearms", "wrists", "hands", "thighs", "calves", "instep"):
            self.assertIn(area, english)
        self.assertIn("No alteres ningún otro rasgo", spanish)
        self.assertIn("Do not change any other correct feature", english)

    def test_saved_chroma_can_be_loaded_only_by_explicit_user_selection(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertNotIn("def load_reusable_chroma", source)
        self.assertNotIn("Usar chroma guardada", source)

