import inspect
from pathlib import Path
from types import SimpleNamespace
import unittest

from cambiador.constantes import AUTO
from cambiador.prompts import PromptMixin
from cambiador.referencias import image_index_manifest


ROOT = Path(__file__).resolve().parents[1]


class PromptPrecision185Tests(unittest.TestCase):
    def test_single_generation_manifest_does_not_assume_a_previous_image(self):
        manifest = image_index_manifest(
            "original.jpg",
            [{"filename": "fondo.jpg", "label": "FONDO"}],
        )
        self.assertIn("IMAGEN 1 = BASE (original.jpg)", manifest)
        self.assertNotIn("resultado real del paso anterior", manifest)
        self.assertNotIn("fase de continuación", manifest)

    def test_continuation_manifest_uses_the_actual_previous_result(self):
        manifest = image_index_manifest(
            "mono.jpg",
            [{"filename": "ropa.jpg", "label": "ROPA"}],
            continuation_base=True,
        )
        self.assertIn("IMAGEN 1 = resultado real del paso anterior", manifest)
        self.assertNotIn("BASE (mono.jpg)", manifest)
        self.assertIn("ropa.jpg", manifest)

    def test_normal_split_and_vickia_pass_their_real_initial_context(self):
        source = inspect.getsource(PromptMixin.build_prompts_multi_phase)
        self.assertIn("initial_image_is_continuation=False", source)
        self.assertIn("build_prompt_with_context(initial_image_is_continuation)", source)
        self.assertIn("initial_image_is_continuation or part_number > 1", source)
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertNotIn("initial_image_is_continuation=True", app)
        # Los mapas y guías ya incorporados a full_order se cuentan una sola vez.
        self.assertIn("include_hairstyle=True, include_visual_maps=True", app)
        self.assertIn("first_reserved_attachments=0", app)
        self.assertIn("continuation_reserved_attachments=0", app)
        self.assertNotIn("first_reserved_attachments=first_identity_reserve", app)
        self.assertNotIn("continuation_reserved_attachments=continuation_identity_reserve", app)
        self.assertIn("self._skip_vickia_preparation = True", app)
        self.assertIn("self._skip_vickia_preparation = original_skip_vickia", app)
        self.assertIn("NO adjuntes su resultado al flujo normal", app)

    def test_nail_size_is_not_invented_when_selector_is_automatic(self):
        dummy = SimpleNamespace(
            nail_length_var=SimpleNamespace(get=lambda: AUTO)
        )
        self.assertEqual(PromptMixin.nail_size_review_line(dummy), "")
        source = inspect.getsource(PromptMixin.nail_description)
        review = inspect.getsource(PromptMixin.nail_size_review_line)
        self.assertNotIn("uñas negras", source.lower())
        self.assertNotIn("uñas negras", review.lower())
        self.assertNotIn("Tamaño 6 (20 mm)", source)
        self.assertNotIn("Tamaño 6 (20 mm)", review)

    def test_selected_nail_length_respects_real_hand_grip(self):
        review = inspect.getsource(PromptMixin.nail_size_review_line)
        self.assertIn("cualquier objeto", review)
        self.assertIn("mantén el contacto y la función del agarre", review)
        self.assertIn("no deformes los dedos", review)

    def test_background_identity_anchor_uses_stable_facial_features(self):
        dummy = SimpleNamespace(
            slots={"fondo": SimpleNamespace(image=object())},
            _pose_reference_active=lambda: False,
            _scene_option=lambda _name: False,
        )
        scene = PromptMixin.scene_integration_prompt(dummy)
        for phrase in (
            "ANCLAJE DE IDENTIDAD EN FONDO",
            "proporción nasal",
            "distancia entre los ojos",
            "forma de cejas",
            "lunares y pecas",
            "contorno de labios",
            "estructura de mejillas y mandíbula",
            "sonrisa, pómulos y mandíbula no se trasladan a BASE",
        ):
            self.assertIn(phrase, scene)

    def test_keep_aesthetic_option_cannot_transfer_face_geometry_or_expression(self):
        dummy = SimpleNamespace(
            slots={"fondo": SimpleNamespace(image=object())},
            _pose_reference_active=lambda: False,
            _scene_option=lambda name: name == "scene_keep_aesthetic_var",
        )
        scene = PromptMixin.scene_integration_prompt(dummy)
        self.assertIn("DETALLES ESTÉTICOS DE LA ESCENA — CONSERVAR", scene)
        self.assertIn("forma facial, nariz, ojos, cejas, labios, pómulos, mandíbula", scene)
        self.assertIn("No transfieras la identidad, rostro, cuerpo ni anatomía", scene)

    def test_output_contract_preserves_aspect_ratio_without_fixed_pixel_dimensions(self):
        dummy = SimpleNamespace(
            slots={"fondo": SimpleNamespace(image=None)}
        )
        line = PromptMixin.output_framing_line_es(dummy, 354, 523)
        self.assertIn("354:523", line)
        self.assertIn("no se exige una cantidad exacta de píxeles", line)
        self.assertNotIn("354×523", line)
        self.assertNotIn("354 x 523", line)

    def test_manual_does_not_assume_a_split_or_a_previous_result(self):
        manual = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")
        self.assertNotIn("En la primera parte, genera ahora", manual)
        self.assertNotIn("continuar sobre el resultado generado en la parte anterior", manual)
        self.assertNotIn("Complemento_Integridad_Visual.txt", manual)
        self.assertIn("El número de generaciones y el orden de las fases lo determina exclusivamente el mensaje.txt", manual)
        source = inspect.getsource(PromptMixin.general_visual_rules_text)
        self.assertIn("ANEXO DE AUDITORÍA — SOLO PARA LA REVISIÓN POSTERIOR", source)

    def test_vickia_does_not_repeat_or_rename_base_for_normal_flow(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        start = app.index("    def _copy_clothed_base_two_step(")
        end = app.index("    def _copy_instructions_single(", start)
        method = app[start:end]
        self.assertIn('phase_dir = package_dir / f"Flujo_normal_{index}"', method)
        self.assertIn('phase_dir / "original.jpg"', method)
        self.assertNotIn("base_original_fondo_parte_", method)
        self.assertNotIn("fondo_base_original_parte_", method)
        self.assertNotIn("composition_prompt.replace", method)
    def test_previous_result_is_added_only_when_the_actual_flow_has_one(self):
        builder = inspect.getsource(PromptMixin.build_prompt)
        self.assertIn('if bool(getattr(self, "_prompt_continuation_base", False))', builder)
        self.assertIn("RESULTADO PREVIO: IMAGEN 1", builder)
        detailed = inspect.getsource(PromptMixin.build_prompt_detailed)
        self.assertIn("if not self.base_is_normal else", detailed)
        self.assertIn("base_original_fondo.jpg", detailed)

    def test_photorealistic_style_preserves_natural_capture_texture(self):
        source = inspect.getsource(PromptMixin.image_style_prompt_line)
        for phrase in (
            "micrograno real y grano de sensor original",
            "sombras suaves",
            "de catálogo",
            "poros",
        ):
            self.assertIn(phrase, source)


if __name__ == "__main__":
    unittest.main()
