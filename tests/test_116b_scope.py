import unittest
from pathlib import Path

from cambiador.prompts import PromptMixin
from cambiador.referencias import image_index_manifest


ROOT = Path(__file__).resolve().parents[1]
VIEWS = (ROOT / "cambiador" / "vistas_imagen.py").read_text(encoding="utf-8")
PROMPTS = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")


class _Image:
    def __init__(self, value):
        self.image = value


class _FramingPrompt(PromptMixin):
    def __init__(self, style, has_background=True, has_pose=False):
        self.image_style_var = type("Value", (), {"get": lambda _self: style})()
        self.base_is_normal = False
        self.base_description = ""
        self.slots = {"fondo": _Image(object() if has_background else None)}
        self.has_pose = has_pose
    def _pose_reference_active(self):
        return self.has_pose


class CropAndStyleScopeTests(unittest.TestCase):
    def test_both_image_selection_dialogs_have_separate_select_and_pan_modes(self):
        for class_name, next_class in (
            ("class HairCropDialog:", "class PersonSelectionDialog:"),
            ("class PersonSelectionDialog:", "class ImageSlot("),
        ):
            start = VIEWS.index(class_name)
            end = VIEWS.index(next_class, start)
            dialog = VIEWS[start:end]
            with self.subTest(dialog=class_name):
                self.assertIn('self.mode = tk.StringVar(master=parent, value="select")', dialog)
                self.assertIn('text="Mover foto"', dialog)
                self.assertIn('text="Seleccionar zona"', dialog) if "HairCropDialog" in class_name else self.assertIn('text="Seleccionar persona"', dialog)
                self.assertIn('self.canvas.bind("<MouseWheel>", self._wheel_zoom)', dialog)
                self.assertIn('self.canvas.bind("<Button-4>", self._wheel_zoom_linux)', dialog)
                self.assertIn("self.canvas.scan_mark(event.x, event.y)", dialog)
                self.assertIn("self.canvas.scan_dragto(event.x, event.y, gain=1)", dialog)

    def test_zoom_is_anchored_to_pointer_and_keeps_selection_in_original_coordinates(self):
        for class_name, next_class in (
            ("class HairCropDialog:", "class PersonSelectionDialog:"),
            ("class PersonSelectionDialog:", "class ImageSlot("),
        ):
            start = VIEWS.index(class_name)
            end = VIEWS.index(next_class, start)
            dialog = VIEWS[start:end]
            with self.subTest(dialog=class_name):
                self.assertIn("def _zoom_at(self, factor, event=None):", dialog)
                self.assertIn("self.canvas.canvasx(anchor_x) / self.scale", dialog)
                self.assertIn("self.canvas.canvasy(anchor_y) / self.scale", dialog)
                self.assertIn("self.canvas.xview_moveto(", dialog)
                self.assertIn("self.canvas.yview_moveto(", dialog)
                self.assertIn("if self.selection is not None:", dialog)

    def test_crop_and_person_selection_return_coordinates_from_original_image(self):
        crop_start = VIEWS.index("class HairCropDialog:")
        person_start = VIEWS.index("class PersonSelectionDialog:")
        image_slot_start = VIEWS.index("class ImageSlot(")
        crop = VIEWS[crop_start:person_start]
        person = VIEWS[person_start:image_slot_start]
        self.assertIn("self.result = self.image.crop((left, top, right, bottom))", crop)
        self.assertIn("x = self.canvas.canvasx(event.x) / self.scale", crop)
        self.assertIn("x = self.canvas.canvasx(event.x) / (self.image.width * self.scale)", person)
        self.assertIn("self.result = (left, top, right, bottom)", person)

    def test_numbered_reference_map_assigns_one_exclusive_role_in_actual_order(self):
        references = [
            {"filename": "fondo.jpg", "label": "8. Fondo"},
            {"filename": "ropa.jpg", "label": "5. Ropa general"},
            {"filename": "pose.jpg", "label": "9. Pose"},
            {"filename": "calzado.jpg", "label": "10. Calzado"},
        ]
        manifest = image_index_manifest("mono.jpg", references, language="en")
        self.assertIn("IMAGE 1 = BASE (mono.jpg)", manifest)
        self.assertIn("IMAGE 2 = fondo.jpg", manifest)
        self.assertIn("complete scene and background only", manifest)
        self.assertIn("IMAGE 3 = ropa.jpg", manifest)
        self.assertIn("clothing design only", manifest)
        self.assertIn("IMAGE 4 = pose.jpg", manifest)
        self.assertIn("complete body posture only", manifest)
        self.assertIn("IMAGE 5 = calzado.jpg", manifest)
        self.assertIn("footwear only", manifest)
        garment_map = image_index_manifest(
            "mono.jpg",
            [
                {"filename": "parte_arriba.jpg", "label": "6. Parte de arriba"},
                {"filename": "parte_abajo.jpg", "label": "7. Parte de abajo"},
            ],
            language="en",
        )
        self.assertIn("upper-garment design only", garment_map)
        self.assertIn("lower-garment design only", garment_map)

    def test_pose_photo_used_only_for_expression_is_not_mapped_as_body_pose(self):
        manifest = image_index_manifest(
            "mono.jpg",
            [
                {
                    "filename": "pose.jpg",
                    "label": "pose.jpg — reference exclusively for the selected facial expression features",
                }
            ],
            language="en",
        )
        self.assertIn("only the selected facial expression features", manifest)
        self.assertNotIn("complete body posture only", manifest)

    def test_reference_numbers_are_reassigned_when_optional_photos_are_absent(self):
        manifest = image_index_manifest(
            "original.jpg",
            [
                {"filename": "fondo.jpg", "label": "Fondo"},
                {"filename": "calzado.jpg", "label": "Calzado"},
            ],
            language="en",
        )
        self.assertIn("IMAGE 2 = fondo.jpg", manifest)
        self.assertIn("IMAGE 3 = calzado.jpg", manifest)
        self.assertNotIn("IMAGE 4 =", manifest)

    def test_fondo_controls_framing_for_every_style_including_funko_and_lego(self):
        for style in ("Fotorealista", "Anime", "Funko", "Pixar", "Pixel Art", "LEGO", "GTA"):
            with self.subTest(style=style):
                prompt = _FramingPrompt(style, has_background=True)
                line = prompt.output_framing_line_es(1200, 800)
                self.assertIn("proporción de fondo.jpg", line)
                self.assertNotIn("3:4", line)
                self.assertNotIn("4:3", line)

    def test_pose_reference_never_overrides_base_framing_when_fondo_is_absent(self):
        for style in ("Fotorealista", "Anime", "Funko", "Pixar", "Pixel Art", "LEGO", "GTA"):
            with self.subTest(style=style):
                prompt = _FramingPrompt(style, has_background=False, has_pose=True)
                line = prompt.output_framing_line_es(1200, 800)
                self.assertIn("proporción de BASE", line)
                self.assertNotIn("pose.jpg", line)

    def test_without_fondo_every_style_keeps_base_framing(self):
        for style in ("Funko", "LEGO", "Funko Pop! Moments"):
            with self.subTest(style=style):
                prompt = _FramingPrompt(style, has_background=False)
                line = prompt.output_framing_line_es(1200, 800)
                self.assertIn("proporción de BASE", line)
                self.assertNotIn("3:4", line)
                self.assertNotIn("4:3", line)


if __name__ == "__main__":
    unittest.main()
