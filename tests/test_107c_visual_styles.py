import unittest
import os
from pathlib import Path
from unittest.mock import patch

from cambiador.configuracion import default_directories
from cambiador.prompts import PromptMixin


class _Value:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value


class _Prompt(PromptMixin):
    def __init__(self, style, edition="Normal", respect_pose=True):
        self.image_style_var = _Value(style)
        self.funko_name = "Vic"
        self.funko_type = "Coleccionista"
        self.funko_series = "Cambiador de Vic"
        self.funko_number = "17"
        self.funko_edition = edition
        self.funko_moments_respect_background_pose = respect_pose


class VisualStylePromptTests(unittest.TestCase):
    def test_photorealistic_default_prompt_is_spanish(self):
        prompt = _Prompt("Fotorealista")
        self.assertFalse(prompt.image_style_enabled())
        text = prompt.image_style_prompt_line()
        self.assertIn("ESTILO DE FOTOGRAFÍA FOTORREALISTA", text)
        self.assertIn("grano de sensor", text)
        self.assertNotIn("PHOTOREALISTIC CAMERA-IMAGE STYLE ONLY", text)
        self.assertEqual(prompt.image_style_line_en(), "")

    def test_anime_uses_spanish_visual_instructions(self):
        prompt = _Prompt("Anime")
        self.assertTrue(prompt.image_style_enabled())
        text = prompt.image_style_prompt_line()
        self.assertIn("ESTILO DE ILUSTRACIÓN ANIME", text)
        self.assertNotIn("ANIME ILLUSTRATION STYLE ONLY", text)
        self.assertEqual(prompt.image_style_line_en(), "")

    def test_only_funko_has_an_english_style_instruction(self):
        expected_es = {
            "Pixar": "ESTILO DE ANIMACIÓN 3D DE LARGOMETRAJE",
            "Pixel Art": "ESTILO PIXEL ART",
            "LEGO": "ESTILO DE MINIFIGURA LEGO",
            "GTA": "ESTILO DE ILUSTRACIÓN PROMOCIONAL INSPIRADA EN GTA",
        }
        for style, phrase in expected_es.items():
            with self.subTest(style=style):
                prompt = _Prompt(style)
                self.assertTrue(prompt.image_style_enabled())
                text = prompt.image_style_prompt_line()
                self.assertIn(phrase, text)
                self.assertEqual(prompt.image_style_line_en(), "")
        funko = _Prompt("Funko").image_style_prompt_line()
        self.assertIn("FUNKO POP VINYL FIGURE STYLE ONLY", funko)

    def test_gta_prompt_forbids_added_text_and_logos_in_spanish(self):
        prompt = _Prompt("GTA")
        text = prompt.image_style_prompt_line()
        for phrase in ("logotipos", "títulos", "marcas de agua", "barras de carga", "Grand Theft Auto"):
            self.assertIn(phrase, text)

    def test_funko_personalizes_box_labels_without_forcing_a_new_composition(self):
        prompt = _Prompt("Funko")
        text = prompt.image_style_line_en()
        for phrase in (
            "VIC", "COLECCIONISTA", "Cambiador de Vic", "FIGURE COLLECTION",
            "VINYL FIGURE / FIGURINE EN VINYLE / FIGURA DE VINILO", "AGE 14+", "17",
        ):
            self.assertIn(phrase, text)
        self.assertNotIn("vertical 3:4", text)
        self.assertNotIn("85–90%", text)
        self.assertNotIn("on a wooden table", text)

    def test_funko_moments_preserves_background_and_selected_pose_authority(self):
        text = _Prompt("Funko", edition="Funko Pop! Moments").image_style_line_en()
        self.assertIn("actual FONDO photograph", text)
        self.assertIn("exact scene location", text)
        self.assertIn("reproduce the complete body posture", text)
        self.assertNotIn("4:3", text)
        self.assertNotIn("on a wooden table", text)

    def test_lego_does_not_force_standing_pose_baseplate_or_brick_background(self):
        text = _Prompt("LEGO").image_style_prompt_line()
        self.assertIn("Conserva la postura real", text)
        self.assertIn("No obligues a la figura a estar de pie", text)
        self.assertIn("no añadas una base de montaje", text)
        self.assertNotIn("proporción vertical 3:4", text)
        self.assertEqual(_Prompt("LEGO").image_style_line_en(), "")

    def test_style_prompt_source_has_no_parallel_spanish_style_builders_or_aspect_overrides(self):
        source = Path("cambiador/prompts.py").read_text(encoding="utf-8")
        self.assertNotIn("def image_style_line_es(", source)
        self.assertNotIn("def anime_style_line_es(", source)
        self.assertNotIn("3:4 específica", source)
        self.assertNotIn("4:3 específica", source)

    def test_independent_starts_in_standard_windows_pictures_folder(self):
        expected = Path.home() / "Pictures"
        with patch.dict(os.environ, {"CAMBIADOR_INDEPENDIENTE_LIMPIO": "1"}):
            with patch("cambiador.configuracion.windows_pictures_directory", return_value=expected):
                directories = default_directories()
        self.assertTrue(directories["modelos_prompts"].endswith("Modelos_Prompts"))
        self.assertEqual(Path(directories["imagenes"]), expected)

    def test_funko_series_question_is_prefilled_and_editable(self):
        source = open("app.py", encoding="utf-8").read()
        self.assertIn('initialvalue=self.funko_series or "Cambiador de Vic"', source)
        self.assertIn('self.funko_series = series.strip() or "Cambiador de Vic"', source)
        self.assertIn('self.cfg["funko_series"] = self.funko_series', source)

    def test_generation_notification_keeps_copied_message_without_auto_open(self):
        source = open("app.py", encoding="utf-8").read()
        self.assertIn("Se ha generado y copiado el paquete", source)
        self.assertNotIn("self.open_last_package()", source)


if __name__ == "__main__":
    unittest.main()
