"""Pruebas de alcance para las tres correcciones de la rama H."""
import tempfile
import unittest
from pathlib import Path

from cambiador.prompts import PromptMixin
from cambiador.referencias import image_index_manifest
from cambiador.envio_google_api import save_generated_image_webp
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")
PROMPTS = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
TEXT1 = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")


class HScopeTests(unittest.TestCase):
    def test_generated_image_is_saved_as_real_webp(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "Resultado_Gemini_final_1.webp"
            image = Image.new("RGB", (8, 8), (120, 80, 40))
            saved = save_generated_image_webp(image, target)
            self.assertEqual(saved, str(target))
            self.assertTrue(target.is_file())
            with Image.open(target) as reopened:
                self.assertEqual(reopened.format, "WEBP")
                self.assertEqual(reopened.size, (8, 8))

    def test_autoorder_is_explicit_in_text_one(self):
        self.assertIn("ORDEN DIRECTA DE EJECUCIÓN", TEXT1)
        self.assertIn("No esperes a que el usuario vuelva a pedirte que generes", TEXT1)
        self.assertIn("no respondas únicamente confirmando que has recibido los archivos", TEXT1)

    def test_modifier_descriptions_are_only_spanish_and_centered(self):
        start = APP.index("    def update_modifier_descriptions(")
        end = APP.index("    def on_skin_tone_selected(", start)
        method = APP[start:end]
        self.assertNotIn("_EN", method)
        self.assertIn('justify="center"', method)
        self.assertIn('anchor="center"', method)
        self.assertIn('justify="center", anchor="center"', APP)
        self.assertIn('columnspan=2, sticky="ew"', APP)

    def test_all_active_style_instructions_are_spanish_including_funko(self):
        class Value:
            def __init__(self, value):
                self.value = value

            def get(self):
                return self.value

        class StylePrompt(PromptMixin):
            def __init__(self, style):
                self.image_style_var = Value(style)

        for style in ("Fotorealista", "Anime", "Pixar", "Pixel Art", "LEGO", "GTA"):
            with self.subTest(style=style):
                active = StylePrompt(style).image_style_prompt_line()
                self.assertIn("REGLA GLOBAL DEL ESTILO VISUAL", active)
                self.assertNotIn("PHOTOREALISTIC CAMERA-IMAGE STYLE ONLY", active)
                self.assertNotIn("ANIME ILLUSTRATION STYLE ONLY", active)
                self.assertNotIn("PIXEL ART STYLE ONLY", active)
                self.assertNotIn("LEGO MINIFIGURE STYLE ONLY", active)
                self.assertNotIn("GTA-INSPIRED PROMOTIONAL ILLUSTRATION STYLE ONLY", active)

        funko = StylePrompt("Funko").image_style_prompt_line()
        self.assertIn("ESTILO EXCLUSIVO DE FIGURA DE VINILO FUNKO POP", funko)
        self.assertNotIn("FUNKO POP VINYL FIGURE STYLE ONLY", funko)

    def test_outgoing_style_and_clothing_instructions_avoid_english_terms(self):
        for phrase in (
            "crop top/crop",
            "tipo jumpsuit",
            "pantalón, leggings",
            "shorts seleccionados",
            "render 3D",
            "sombreado cel",
            "cámara DSLR",
            "render pulido por IA",
            "bandeau",
            "cosplay",
            "si tiene piercing",
        ):
            with self.subTest(phrase=phrase):
                self.assertNotIn(phrase, PROMPTS)

        self.assertIn('clothing_type_prompt = {"Body": "Maillot"}', PROMPTS)
        self.assertIn('upper_type_prompt = {"Top": "Prenda superior", "Body": "Maillot"}', PROMPTS)
        self.assertIn('lower_type_prompt = {"Shorts": "Pantalón corto", "Leggings": "Mallas"}', PROMPTS)
        self.assertIn("PERFORACIÓN CORPORAL: utiliza la imagen", PROMPTS)
        self.assertNotIn("PIERCING: utiliza la imagen", PROMPTS)
        self.assertNotIn("No redactes otro prompt", PROMPTS)
        self.assertNotIn("descritos en el prompt", PROMPTS)

    def test_both_master_rules_load_and_are_copied_without_english_terms(self):
        writer = PromptMixin()
        with tempfile.TemporaryDirectory() as temporary:
            copied = writer.write_general_visual_rules_files(temporary)
            self.assertEqual(len(copied), 2)
            self.assertTrue((Path(temporary) / "Texto_1_Reglas_generales.txt").is_file())
            self.assertTrue((Path(temporary) / "Complemento_Integridad_Visual.txt").is_file())

        for filename in ("texto_1_integridad_visual.txt", "complemento_integridad_visual.txt"):
            content = (ROOT / "cambiador" / filename).read_text(encoding="utf-8").lower()
            for term in (
                "bokeh", "denim", "tie-dye", "biker", "leggings", "shorts",
                "crop top", "jumpsuit", "render 3d", "sombreado cel",
                "dslr", "selfie", "flash", "cosplay", "bandeau", "piercing",
            ):
                with self.subTest(filename=filename, term=term):
                    self.assertNotIn(term, content)

    def test_manifest_translates_english_reference_category_labels(self):
        manifest = image_index_manifest(
            "mono.jpg",
            [
                {"filename": "accesorio_01.jpg", "label": "Piercing"},
                {"filename": "ropa_01.jpg", "label": "Shorts"},
            ],
        )
        self.assertIn("Perforación corporal", manifest)
        self.assertIn("Pantalón corto", manifest)
        self.assertNotIn("Piercing", manifest)
        self.assertNotIn("Shorts", manifest)

    def test_pixel_art_is_unmistakably_pixelated_and_distinct_from_anime(self):
        start = PROMPTS.index('if style == "Pixel Art":')
        end = PROMPTS.index('if style == "LEGO":', start)
        pixel = PROMPTS[start:end]
        self.assertIn("auténtica ilustración de píxeles 2D de baja ", pixel)
        self.assertIn("vecino más cercano", pixel)
        self.assertIn("bloques cuadrados de píxeles grandes y diferenciados", pixel)
        self.assertIn("no anime, manga", pixel)
        self.assertIn("vecino más cercano", pixel)


if __name__ == "__main__":
    unittest.main()
