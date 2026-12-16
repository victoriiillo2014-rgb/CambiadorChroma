"""Pruebas de alcance para las tres correcciones de la rama H."""
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")
PROMPTS = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
TEXT1 = (ROOT / "Internal" / "Reglas_Visuales" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")


class HScopeTests(unittest.TestCase):
    def test_autoorder_is_explicit_in_text_one(self):
        self.assertIn("ORDEN DIRECTA DE EJECUCIÓN", TEXT1)
        self.assertIn("No esperes a que el usuario vuelva a pedirte que generes", TEXT1)
        self.assertIn("no respondas únicamente confirmando que has recibido los archivos", TEXT1)

    def test_part_one_blocks_unsolicited_creative_changes_and_scopes_references(self):
        self.assertIn("CERO LIBERTAD CREATIVA NO SOLICITADA", TEXT1)
        self.assertIn("La fotografía BASE", TEXT1)
        self.assertIn("Una referencia de POSE aporta exclusivamente", TEXT1)
        self.assertIn("No copies elementos incidentales", TEXT1)
        self.assertIn("tono y subtono de BASE", TEXT1)

    def test_rule_documents_live_in_external_installation_directory(self):
        self.assertIn('return app_root / "Internal" / "Reglas_Visuales"', PROMPTS)
        self.assertIn("self.general_visual_rules_directory()", PROMPTS)

    def test_modifier_descriptions_are_only_spanish_and_centered(self):
        start = APP.index("    def update_modifier_descriptions(")
        end = APP.index("    def on_skin_tone_selected(", start)
        method = APP[start:end]
        self.assertNotIn("_EN", method)
        self.assertIn('justify="center"', method)
        self.assertIn('anchor="center"', method)
        self.assertIn('justify="center", anchor="center"', APP)
        self.assertIn('columnspan=2, sticky="ew"', APP)

    def test_style_instructions_are_emitted_in_english(self):
        for start_name, end_name in (
            ("def build_prompt_nails(self):", "def build_prompt_detailed(self):"),
            ("def build_prompt_detailed(self):", "    # MODO GRATUITO"),
        ):
            start = PROMPTS.index(start_name)
            end = PROMPTS.index(end_name, start)
            builder = PROMPTS[start:end]
            self.assertIn("lines.append(self.image_style_line_en())", builder)
            self.assertNotIn("lines.append(self.image_style_line_es())", builder)

    def test_pixel_art_is_unmistakably_pixelated_and_distinct_from_anime(self):
        start = PROMPTS.index("if style == \"Pixel Art\":")
        end = PROMPTS.index('if style == "LEGO":', start)
        pixel = PROMPTS[start:end]
        self.assertIn("genuine low-resolution 2D pixel art", pixel)
        self.assertIn("large, discrete, square pixel blocks", pixel)
        self.assertIn("NOT anime", pixel)
        self.assertIn("nearest-neighbour scaling", pixel)


if __name__ == "__main__":
    unittest.main()
