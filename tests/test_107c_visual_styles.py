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
    def test_every_non_funko_generation_style_uses_spanish(self):
        for style in ("Fotorealista", "Anime", "Pixar", "Pixel Art", "LEGO", "GTA"):
            with self.subTest(style=style):
                prompt = _Prompt(style)
                self.assertEqual(prompt.prompt_language(), "es")
                self.assertNotIn("GLOBAL VISUAL-STYLE CONTRACT", prompt.image_style_prompt_line())
                self.assertNotIn("STYLE ONLY:", prompt.image_style_prompt_line())

    def test_photorealistic_default_prompt_is_spanish(self):
        prompt = _Prompt("Fotorealista")
        self.assertFalse(prompt.image_style_enabled())
        text = prompt.image_style_prompt_line()
        self.assertIn("ESTILO DE FOTOGRAFÍA FOTORREALISTA", text)
        self.assertIn("grano de sensor", text)

    def test_anime_uses_spanish_visual_instructions(self):
        prompt = _Prompt("Anime")
        self.assertTrue(prompt.image_style_enabled())
        text = prompt.image_style_prompt_line()
        self.assertIn("ESTILO DE ILUSTRACIÓN ANIME", text)
        self.assertNotIn("ANIME ILLUSTRATION STYLE ONLY", text)

    def test_all_non_funko_styles_use_their_spanish_blocks(self):
        expected_es = {
            "Pixar": "ESTILO DE ANIMACIÓN 3D DE LARGOMETRAJE",
            "Pixel Art": "ESTILO PIXEL ART",
            "LEGO": "ESTILO DE MINIFIGURA LEGO",
            "GTA": "ESTILO DE ILUSTRACIÓN PROMOCIONAL INSPIRADA EN GTA",
        }
        for style, phrase in expected_es.items():
            with self.subTest(style=style):
                self.assertIn(phrase, _Prompt(style).image_style_prompt_line())

    def test_prompt_language_is_spanish_for_every_style(self):
        self.assertEqual(_Prompt("Fotorealista").prompt_language(), "es")
        self.assertEqual(_Prompt("Anime").prompt_language(), "es")
        self.assertEqual(_Prompt("Funko").prompt_language(), "es")

    def test_funko_instructions_are_spanish_and_keep_required_package_labels(self):
        prompt = _Prompt("Funko")
        text = prompt.image_style_prompt_line()
        self.assertIn("ESTILO EXCLUSIVO DE FIGURA DE VINILO FUNKO POP", text)
        self.assertIn("Cambiador de Vic", text)
        self.assertIn("VINYL FIGURE", text)
        self.assertIn("AGE 14+", text)
        self.assertNotIn("Use BASE for identity", text)
        self.assertIn("Utiliza BASE para la identidad", text)

    def test_gta_prompt_forbids_added_text_and_logos_in_spanish(self):
        text = _Prompt("GTA").image_style_prompt_line()
        for phrase in ("logotipos", "títulos", "marcas de agua", "barras de carga", "Grand Theft Auto"):
            self.assertIn(phrase, text)

    def test_packaged_rule_copy_requires_castilian_for_all_styles_without_touching_masters(self):
        import tempfile

        prompt = _Prompt("Funko")
        with tempfile.TemporaryDirectory() as directory:
            manual_copy, = prompt.write_general_visual_rules_files(directory)
            copied_text = manual_copy.read_text(encoding="utf-8")
            self.assertIn("incluido Funko y Moments", copied_text)
            self.assertIn("COMPLEMENTO DE INTEGRIDAD VISUAL — OCHO CAPAS DE INSPECCIÓN", copied_text)
            self.assertIn("CAPA 8. AUDITORÍA FINAL Y DETECCIÓN DE ANOMALÍAS", copied_text)
            self.assertIn("exclusivamente en castellano", copied_text)
            self.assertNotIn("pueden redactarse en inglés", copied_text)
        original = Path("cambiador/texto_1_integridad_visual.txt").read_text(encoding="utf-8")
        self.assertIn("incluido Funko y Moments", original)
        self.assertNotIn("pueden redactarse en inglés", original)

    def test_generation_prompt_references_one_attached_master_without_embedding_it(self):
        prompt = _Prompt("Fotorealista")
        text = prompt.add_general_visual_rules_instruction("INSTRUCCIÓN DINÁMICA DE PRUEBA")
        self.assertIn("Manual_PERSONA.txt", text)
        self.assertIn("LECTURA OBLIGATORIA DEL MANUAL MAESTRO PERSONA", text)
        self.assertIn("INSTRUCCIONES CONCRETAS DE ESTA GENERACIÓN", text)
        self.assertIn("\n\nINSTRUCCIONES CONCRETAS DE ESTA GENERACIÓN", text)
        self.assertNotIn("\\n\\nINSTRUCCIONES CONCRETAS DE ESTA GENERACIÓN", text)
        self.assertIn("INSTRUCCIÓN DINÁMICA DE PRUEBA", text)
        self.assertNotIn("# TEXTO 1 — INTEGRIDAD VISUAL", text)
        self.assertNotIn("COMPLEMENTO DE INTEGRIDAD VISUAL — OCHO CAPAS DE INSPECCIÓN", text)
        self.assertNotIn("INICIO ÍNTEGRO DE LOS DOCUMENTOS MAESTROS", text)

    def test_funko_personalizes_box_labels_without_forcing_a_new_composition(self):
        text = _Prompt("Funko").image_style_prompt_line()
        for phrase in ("VIC", "COLECCIONISTA", "Cambiador de Vic",
                       "FIGURE COLLECTION", "VINYL FIGURE",
                       "AGE 14+", "17"):
            self.assertIn(phrase, text)
        self.assertNotIn("vertical 3:4", text)
        self.assertNotIn("85–90%", text)
        self.assertNotIn("on a wooden table", text)

    def test_funko_moments_preserves_background_and_selected_pose_authority(self):
        text = _Prompt("Funko", edition="Funko Pop! Moments").image_style_prompt_line()
        self.assertIn("fotografía FONDO real", text)
        self.assertIn("ubicación exacta", text)
        self.assertIn("Reproduce la postura corporal completa", text)
        self.assertNotIn("4:3", text)
        self.assertNotIn("on a wooden table", text)

    def test_lego_does_not_force_standing_pose_baseplate_or_brick_background(self):
        text = _Prompt("LEGO").image_style_prompt_line()
        self.assertIn("Conserva la postura real", text)
        self.assertIn("No obligues a la figura a estar de pie", text)
        self.assertIn("no añadas una base de montaje", text)
        self.assertNotIn("proporción vertical 3:4", text)

    def test_style_prompt_source_has_funko_builder_with_spanish_output(self):
        source = Path("cambiador/prompts.py").read_text(encoding="utf-8")
        self.assertEqual(source.count("def image_style_line_en("), 1)
        self.assertIn("def image_style_line_es(", source)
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
