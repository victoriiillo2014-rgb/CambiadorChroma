"""Regresiones funcionales de Cambiador 1.10f5 independiente."""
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
        class Slot:
            def set_image(self, image, source_path=None):
                self.image = image
                self.source_path = source_path

        class Status:
            def configure(self, **kwargs):
                self.kwargs = kwargs

        with TemporaryDirectory() as tmp:
            image_path = Path(tmp) / "prepared.webp"
            Image.new("RGB", (20, 30), (10, 200, 30)).save(image_path, "WEBP")
            dummy = SimpleNamespace(
                cfg={"directorios": {"modelos": tmp}},
                slots={"base": Slot()},
                base_is_normal=True,
                base_description="con ropa",
                update_photo_mode_ui=lambda: None,
                update_scene_controls=lambda: None,
                status=Status(),
            )
            with patch("app.filedialog.askopenfilename", return_value=str(image_path)), \
                 patch("app.messagebox.askyesno", return_value=True):
                app.App.load_reusable_chroma(dummy)
            self.assertFalse(dummy.base_is_normal)
            self.assertEqual(dummy.base_description, "")
            self.assertEqual(dummy.slots["base"].source_path, str(image_path))
            self.assertEqual(dummy.slots["base"].image.size, (20, 30))

    def test_saved_chroma_is_copied_to_user_selected_path_with_matching_format(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "prepared.jpg"
            destination = Path(tmp) / "saved.webp"
            Image.new("RGB", (24, 18), (30, 60, 90)).save(source, "JPEG")
            dummy = SimpleNamespace(cfg={"directorios": {"imagenes": tmp, "modelos": tmp}})
            with patch("app.filedialog.askopenfilename", return_value=str(source)), \
                 patch("app.filedialog.asksaveasfilename", return_value=str(destination)), \
                 patch("app.messagebox.showinfo"):
                app.App.save_reusable_chroma(dummy)
            self.assertTrue(destination.is_file())
            with Image.open(destination) as result:
                self.assertEqual(result.format, "WEBP")
                self.assertEqual(result.size, (24, 18))

    def test_prompt_cleanup_targets_only_timestamp_named_files_and_folders(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            old_folder = root / "20260101_120000"
            old_folder.mkdir()
            old_file = root / "20260102_120000.txt"
            old_file.write_text("temporary", encoding="utf-8")
            ordinary = root / "Original_del_usuario"
            ordinary.mkdir()
            invalid_date = root / "20261301_120000"
            invalid_date.mkdir()
            recent = root / "20260109_120000.txt"
            recent.write_text("keep", encoding="utf-8")
            candidates = app._timestamp_cleanup_candidates(root, datetime(2026, 1, 5))
            # Windows puede devolver rutas con distinta capitalización/alias 8.3
            # al resolver el directorio temporal; comparar rutas normalizadas.
            normalized = {path.resolve() for path in candidates}
            self.assertEqual(normalized, {old_folder.resolve(), old_file.resolve()})
            self.assertNotIn(ordinary.resolve(), normalized)
            self.assertNotIn(invalid_date.resolve(), normalized)
            self.assertNotIn(recent.resolve(), normalized)

    def test_funko_moments_description_has_no_deluxe_wording(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('"Funko Pop! Moments": "Diorama panorámico:', source)
        self.assertNotIn("Diorama panorámico Deluxe", source)

    def test_google_ai_button_uses_the_requested_label_and_url(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('text="Abrir Google IA"', source)
        self.assertIn("https://www.google.com/webhp?hl=es", source)

    def test_chroma_controls_are_attached_only_to_base_slot(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('self.slots["base"], text="Guardar chroma preparada…"', source)
        self.assertIn('self.slots["base"], text="Usar chroma guardada…"', source)
        self.assertIn("def save_reusable_chroma(self):", source)
        self.assertIn("def load_reusable_chroma(self):", source)
        self.assertIn("no identifica personas ni relaciona fotografías automáticamente", source)

    def test_multi_phase_builder_applies_continuity_and_hair_review(self):
        source = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        start = source.index("def build_prompts_multi_phase")
        end = source.index("\n    # -------------", start)
        method = source[start:end]
        self.assertIn("self.multi_phase_continuity_lines(", method)
        self.assertIn("saved_checks.get(\"sin_vello\", False)", method)
        self.assertIn("self.multi_phase_body_hair_review_line(", method)


    def test_dress_mode_pose_authority_matches_global_priority(self):
        source = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        start = source.index("# En modo Vestido, cada referencia conserva su autoridad")
        end = source.index("has_head_accessory =", start)
        dress_block = source[start:end]
        self.assertIn("If no POSE is uploaded and FONDO contains a person", dress_block)
        self.assertIn("utiliza la postura de la persona principal seleccionada de FONDO", dress_block)
        self.assertNotIn("ignore that person's identity, clothing and posture", dress_block)
        self.assertNotIn("ignora su identidad, ropa y postura", dress_block)

    def test_dress_multiphase_can_use_background_pose_when_no_pose_reference_exists(self):
        source = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        self.assertIn("if \"pose.jpg\" not in phase2_names and \"fondo.jpg\" in phase2_names", source)
        self.assertIn("use the selected main person's posture from FONDO", source)
        self.assertIn("utiliza la postura de la persona principal seleccionada de FONDO", source)

    def test_final_countdown_question_uses_compositor_sized_window(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        start = source.index("def _start_final_photo_wait")
        end = source.index("def precargar_diseno", start)
        wait_block = source[start:end]
        self.assertIn('win.geometry("390x155")', wait_block)
        self.assertIn('win.geometry("410x175")', wait_block)
        self.assertIn("Esperando a que termines de generar la imagen", wait_block)
        self.assertIn("60", wait_block)



if __name__ == "__main__":
    unittest.main()
