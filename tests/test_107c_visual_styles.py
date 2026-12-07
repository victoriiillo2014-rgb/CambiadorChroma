import unittest
import os
from unittest.mock import patch

from cambiador.configuracion import default_directories

from cambiador.prompts import PromptMixin


class _Value:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value


class _Prompt(PromptMixin):
    def __init__(self, style):
        self.image_style_var = _Value(style)
        self.funko_name = "Vic"
        self.funko_type = "Coleccionista"


class VisualStylePromptTests(unittest.TestCase):
    def test_photorealistic_is_default_and_has_no_style_override(self):
        prompt = _Prompt("Fotorealista")
        self.assertFalse(prompt.image_style_enabled())
        self.assertEqual(prompt.image_style_line_es(), "")
        self.assertEqual(prompt.image_style_line_en(), "")

    def test_anime_uses_the_previously_validated_prompt(self):
        prompt = _Prompt("Anime")
        self.assertTrue(prompt.image_style_enabled())
        self.assertIn("ESTILO VISUAL ANIME ÚNICAMENTE", prompt.image_style_line_es())
        self.assertIn("ANIME VISUAL STYLE ONLY", prompt.image_style_line_en())

    def test_each_new_style_has_its_own_instruction(self):
        expected_es = {
            "Funko": "ESTILO VISUAL FUNKO POP ÚNICAMENTE",
            "Pixar": "ESTILO VISUAL ANIMACIÓN 3D",
            "Pixel Art": "ESTILO VISUAL PIXEL ART ÚNICAMENTE",
            "LEGO": "ESTILO VISUAL MINIFIGURA LEGO ÚNICAMENTE",
            "GTA": "ESTILO VISUAL GTA ÚNICAMENTE",
        }
        for style, phrase in expected_es.items():
            with self.subTest(style=style):
                prompt = _Prompt(style)
                self.assertTrue(prompt.image_style_enabled())
                self.assertIn(phrase, prompt.image_style_line_es())
                self.assertTrue(prompt.image_style_line_en())

    def test_gta_prompt_explicitly_forbids_added_text_and_logos(self):
        prompt = _Prompt("GTA")
        spanish = prompt.image_style_line_es()
        english = prompt.image_style_line_en()
        for phrase in ("SIN TEXTOS NI LOGOTIPOS", "marcas de agua", "barras de carga", "Grand Theft Auto"):
            self.assertIn(phrase, spanish)
        for phrase in ("NO TEXT OR LOGOS", "watermarks", "loading bars", "Grand Theft Auto"):
            self.assertIn(phrase, english)
        self.assertIn("Rockstar Games", spanish)
        self.assertIn("Rockstar Games", english)

    def test_independent_starts_in_standard_windows_pictures_folder(self):
        from pathlib import Path
        expected = Path.home() / "Pictures"
        with patch.dict(os.environ, {"CAMBIADOR_INDEPENDIENTE_LIMPIO": "1"}):
            with patch("cambiador.configuracion.windows_pictures_directory", return_value=expected):
                directories = default_directories()
        self.assertTrue(directories["prompts"].endswith("Modelos"))
        self.assertEqual(Path(directories["imagenes"]), expected)

    def test_funko_personalizes_box_labels_and_defaults_series(self):
        prompt = _Prompt("Funko")
        spanish = prompt.image_style_line_es()
        english = prompt.image_style_line_en()
        self.assertIn("Vic", spanish)
        self.assertIn("Coleccionista", spanish)
        self.assertIn("Cambiador de Vic", spanish)
        self.assertIn("FIGURE COLLECTION", spanish)
        self.assertIn("VINYL FIGURE / FIGURINE EN VINYLE / FIGURA DE VINILO", spanish)
        self.assertIn("AGE 14+", spanish)
        self.assertIn("TIPOGRAFÍA OFICIAL FUNKO", spanish)
        self.assertIn("Cambiador de Vic", english)
        self.assertIn("FIGURE COLLECTION", english)
        self.assertIn("AGE 14+", english)
        self.assertIn("3:4", spanish)
        self.assertIn("85–90%", spanish)
        self.assertIn("Funko Pop figure", english)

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
