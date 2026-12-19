"""Pruebas de alcance para las tres correcciones de la rama H."""
import json
import os
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from cambiador.prompts import PromptMixin
from cambiador.referencias import image_index_manifest, image_attachment_label, attachment_sequence_manifest
from cambiador.envio_google_api import save_generated_image_webp, has_attached_message_file, send_package
import cambiador.configuracion as config_module
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")
PROMPTS = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
VIEWS = (ROOT / "cambiador" / "vistas_imagen.py").read_text(encoding="utf-8")
CONFIGURATION = (ROOT / "cambiador" / "configuracion.py").read_text(encoding="utf-8")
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



class Cambiador187ScopeTests(unittest.TestCase):
    def test_hair_reference_overrides_base_hair_and_is_first_phase_priority(self):
        self.assertIn("PRIORIDAD ABSOLUTA DE LA REFERENCIA PEINADO", PROMPTS)
        self.assertIn("Esta referencia es la autoridad exclusiva sobre la forma y la textura del cabello y sustituye", PROMPTS)
        self.assertIn('priority_filenames.append(FILE_NAMES.get("peinado"))', PROMPTS)

    def test_old_nail_preservation_checkboxes_are_removed(self):
        self.assertNotIn("No modificar las uñas de las manos", APP)
        self.assertNotIn("No modificar las uñas de los pies", APP)
        self.assertNotIn("keep_hand_nails_check", PROMPTS)
        self.assertNotIn("keep_foot_nails_check", PROMPTS)

    def test_base_upload_always_uses_persona_mono_mode(self):
        start = VIEWS.index("    def _ask_base_type(self):")
        end = VIEWS.index("    def choose(self):", start)
        method = VIEWS[start:end]
        self.assertIn("base_is_normal = False", method)
        self.assertIn('base_description = ""', method)
        self.assertNotIn("askyesnocancel", method)
        self.assertNotIn("choose_normal_photo_mode", method)
        self.assertNotIn("def choose_normal_photo_mode", APP)
        self.assertIn('("base", "1. Persona")', (ROOT / "cambiador" / "constantes.py").read_text(encoding="utf-8"))

    def test_google_api_does_not_send_mensaje_twice(self):
        self.assertTrue(has_attached_message_file(["Texto_1_Reglas_generales.txt", "mensaje.txt"]))
        self.assertTrue(has_attached_message_file(["Texto_1_Reglas_generales.txt", "mensaje_gemini.txt"]))
        self.assertFalse(has_attached_message_file(["Texto_1_Reglas_generales.txt", "mono.jpg"]))

    def test_google_results_directory_is_loaded_saved_and_selectable(self):
        self.assertIn('"google_resultados"', CONFIGURATION)
        self.assertIn('"Resultados de Google"', APP)
        self.assertIn("change_google_results_directory", APP)
        self.assertIn("_google_results_directory(phase_dir.parent)", APP)
        self.assertIn("_google_results_directory(package_dir)", APP)
        original_file = config_module.CONFIG_FILE
        old_clean = os.environ.get("CAMBIADOR_INDEPENDIENTE_LIMPIO")
        with tempfile.TemporaryDirectory() as temporary:
            config_module.CONFIG_FILE = Path(temporary) / "Cambiador_1.86_configuracion.json"
            chosen = str(Path(temporary) / "Google elegido")
            config_module.CONFIG_FILE.write_text(
                json.dumps({"directorios": {"google_resultados": chosen}}),
                encoding="utf-8",
            )
            os.environ.pop("CAMBIADOR_INDEPENDIENTE_LIMPIO", None)
            try:
                loaded = config_module.load_config()
                self.assertEqual(loaded["directorios"]["google_resultados"], chosen)
                self.assertTrue(config_module.save_config(loaded))
                reloaded = config_module.load_config()
                self.assertEqual(reloaded["directorios"]["google_resultados"], chosen)
            finally:
                config_module.CONFIG_FILE = original_file
                if old_clean is None:
                    os.environ.pop("CAMBIADOR_INDEPENDIENTE_LIMPIO", None)
                else:
                    os.environ["CAMBIADOR_INDEPENDIENTE_LIMPIO"] = old_clean

    def test_build_version_is_188(self):
        self.assertIn('os.environ.setdefault("CAMBIADOR_APP_VERSION", "1.88")', APP)
        self.assertIn('APP_VERSION = "1.88"', (ROOT / "cambiador" / "version.py").read_text(encoding="utf-8"))


    def test_each_gemini_image_is_preceded_by_its_own_role_label(self):
        api_source = (ROOT / "cambiador" / "envio_google_api.py").read_text(encoding="utf-8")
        label_position = api_source.index("types.Part.from_text(text=image_attachment_label")
        image_position = api_source.index("types.Part.from_bytes(data=data, mime_type=mime)", label_position)
        self.assertLess(label_position, image_position)
        self.assertIn("for path, data, mime, original_number in image_files:", api_source)

    def test_gemini_receives_full_traditional_texts_and_labels_each_image(self):
        from types import SimpleNamespace
        import sys

        class FakePart:
            @staticmethod
            def from_text(text):
                return ("text", text)

            @staticmethod
            def from_bytes(data, mime_type):
                return ("image", data, mime_type)

        captured = {}

        class FakeChat:
            def send_message(self, parts):
                captured["parts"] = parts
                return SimpleNamespace(candidates=[])

        fake_types = SimpleNamespace(Part=FakePart)
        fake_genai = SimpleNamespace(types=fake_types)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            text_values = [
                ("Texto_1_Reglas_generales.txt", "TEXTO 1 COMPLETO " * 20),
                ("Complemento_Integridad_Visual.txt", "COMPLEMENTO COMPLETO " * 20),
                ("mensaje.txt", "MENSAJE COMPLETO CON TODAS LAS INSTRUCCIONES " * 20),
            ]
            files = []
            for filename, value in text_values:
                target = root / filename
                target.write_text(value, encoding="utf-8")
                files.append(str(target))
            image_values = (
                ("mono.jpg", b"BASE"),
                ("original.jpg", b"BASE"),
                ("peinado.jpg", b"PEINADO"),
                ("fondo.jpg", b"FONDO"),
                ("pose.jpg", b"POSE"),
                ("ropa.jpg", b"ROPA"),
                ("parte_arriba.jpg", b"PARTE ARRIBA"),
                ("parte_abajo.jpg", b"PARTE ABAJO"),
                ("calzado.jpg", b"CALZADO"),
                ("maquillaje.jpg", b"MAQUILLAJE"),
                ("uñas_manos.jpg", "UÑAS MANOS".encode("utf-8")),
                ("uñas_pies.jpg", "UÑAS PIES".encode("utf-8")),
                ("tono_piel_referencia.jpg", b"TONO PIEL"),
            )
            for filename, value in image_values:
                target = root / filename
                target.write_bytes(value)
                files.append(str(target))

            with (
                mock.patch("cambiador.envio_google_api.get_google_cloud_credentials", return_value=object()),
                mock.patch.dict(sys.modules, {"google": SimpleNamespace(genai=fake_genai),
                                               "google.genai": fake_genai,
                                               "google.genai.types": fake_types}),
            ):
                with self.assertRaisesRegex(RuntimeError, "no devolvió ninguna imagen"):
                    send_package(FakeChat(), files, "PROMPT NO DEBE SUSTITUIR mensaje.txt", root / "salida", project_id="proyecto-prueba")

        parts = captured["parts"]
        self.assertEqual([part[1] for part in parts[:3]], [value for _name, value in text_values])
        self.assertEqual(parts[3][0], "text")
        self.assertIn("fotografías duplicadas", parts[3][1])
        self.assertIn("original.jpg", parts[3][1])
        self.assertEqual(parts[4][0], "text")
        self.assertIn("FOTOGRAFÍA BASE", parts[4][1])
        self.assertEqual(parts[5][0], "image")
        self.assertEqual(parts[6][0], "text")
        self.assertIn("IMAGEN 3", parts[6][1])
        self.assertIn("REFERENCIA DE PEINADO", parts[6][1])
        self.assertEqual(parts[7][0], "image")

        # Todas las referencias únicas deben ir precedidas por su etiqueta propia,
        # también las categorías distintas de BASE y PEINADO.
        labeled_parts = parts[4:]
        self.assertEqual(len(labeled_parts), 24)
        expected_roles = (
            "FOTOGRAFÍA BASE",
            "REFERENCIA DE PEINADO",
            "REFERENCIA DE FONDO",
            "REFERENCIA DE POSE",
            "REFERENCIA DE ROPA GENERAL",
            "REFERENCIA DE PARTE DE ARRIBA",
            "REFERENCIA DE PARTE DE ABAJO",
            "REFERENCIA DE CALZADO",
            "REFERENCIA DE MAQUILLAJE",
            "REFERENCIA DE UÑAS DE MANOS",
            "REFERENCIA DE UÑAS DE PIES",
            "REFERENCIA DE TONO DE PIEL",
        )
        for index, role in enumerate(expected_roles):
            label_part = labeled_parts[index * 2]
            image_part = labeled_parts[index * 2 + 1]
            self.assertEqual(label_part[0], "text")
            self.assertIn(f"IMAGEN {index + 1 if index == 0 else index + 2}", label_part[1])
            self.assertIn(role, label_part[1])
            self.assertEqual(image_part[0], "image")

    def test_traditional_manifest_matches_the_actual_image_attachment_order(self):
        files = [
            "Texto_1_Reglas_generales.txt",
            "Complemento_Integridad_Visual.txt",
            "mono.jpg",
            "fondo.jpg",
            "peinado.jpg",
            "mensaje.txt",
        ]
        manifest = attachment_sequence_manifest(files)
        self.assertLess(manifest.index("IMAGEN 1 — ARCHIVO mono.jpg"), manifest.index("IMAGEN 2 — ARCHIVO fondo.jpg"))
        self.assertLess(manifest.index("IMAGEN 2 — ARCHIVO fondo.jpg"), manifest.index("IMAGEN 3 — ARCHIVO peinado.jpg"))
        self.assertIn("REFERENCIA DE PEINADO", image_attachment_label("peinado.jpg", 3))

    def test_google_results_directory_migrates_from_previous_version_only(self):
        original_file = config_module.CONFIG_FILE
        old_clean = os.environ.get("CAMBIADOR_INDEPENDIENTE_LIMPIO")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config_module.CONFIG_FILE = root / "Cambiador_1.86_configuracion.json"
            old_config = root / "Cambiador_1.85_configuracion.json"
            chosen = str(root / "Google elegido")
            old_config.write_text(
                json.dumps({
                    "directorios": {"google_resultados": chosen, "imagenes": "NO_MIGRAR"},
                    "ajustes": {"no_migrar": True},
                }),
                encoding="utf-8",
            )
            os.environ.pop("CAMBIADOR_INDEPENDIENTE_LIMPIO", None)
            try:
                with mock.patch.object(config_module, "app_folder", return_value=root):
                    loaded = config_module.load_config()
                    self.assertEqual(loaded["directorios"]["google_resultados"], chosen)
                    self.assertNotEqual(loaded["directorios"]["imagenes"], "NO_MIGRAR")
            finally:
                config_module.CONFIG_FILE = original_file
                if old_clean is None:
                    os.environ.pop("CAMBIADOR_INDEPENDIENTE_LIMPIO", None)
                else:
                    os.environ["CAMBIADOR_INDEPENDIENTE_LIMPIO"] = old_clean



class GeminiPromptAdapterTests(unittest.TestCase):
    def test_adapter_keeps_master_prompt_complete_and_maps_real_attachments(self):
        from cambiador.adaptador_gemini import build_gemini_prompt

        master = (
            "INSTRUCCIÓN DINÁMICA DE PRUEBA — conservar todos los cambios seleccionados.\n"
            "REVISIÓN FINAL COMPLETA — no omitir ninguna comprobación."
        )
        files = [
            "Texto_1_Reglas_generales.txt",
            "Complemento_Integridad_Visual.txt",
            "mono.jpg",
            "peinado.jpg",
            "fondo.jpg",
        ]
        adapted = build_gemini_prompt(master, files)

        self.assertIn("INSTRUCCIONES PARA GEMINI", adapted)
        self.assertIn("MAPA DE ADJUNTOS DE ESTE ENVÍO", adapted)
        self.assertIn("IMAGEN 1 — ARCHIVO mono.jpg", adapted)
        self.assertIn("IMAGEN 2 — ARCHIVO peinado.jpg", adapted)
        self.assertIn("REFERENCIA DE PEINADO", adapted)
        self.assertIn("IMAGEN 3 — ARCHIVO fondo.jpg", adapted)
        self.assertIn("REFERENCIA DE FONDO", adapted)
        self.assertTrue(adapted.endswith(master + "\n===== FIN DEL PROMPT MAESTRO ====="))
        self.assertEqual(adapted.count(master), 1)

    def test_adapter_numbers_continuation_references_after_previous_result(self):
        from cambiador.adaptador_gemini import build_gemini_prompt

        adapted = build_gemini_prompt(
            "PROMPT MAESTRO DE CONTINUACIÓN",
            ["Texto_1_Reglas_generales.txt", "pose.jpg", "ropa.jpg"],
        )
        self.assertIn("IMAGEN 2 — ARCHIVO pose.jpg", adapted)
        self.assertIn("IMAGEN 3 — ARCHIVO ropa.jpg", adapted)
        self.assertIn("imagen 1 es el último resultado generado", adapted)

    def test_certified_app_uses_gemini_copy_without_changing_traditional_prompt(self):
        self.assertIn("def _prepare_gemini_package(", APP)
        self.assertIn('message_path = package_dir / "mensaje.txt"', APP)
        self.assertIn("original_prompt = message_path.read_text(encoding=\"utf-8-sig\")", APP)
        self.assertIn("return [str(message_path), *image_files], original_prompt", APP)
        self.assertNotIn("rewrite_for_gemini(master_prompt)", APP)
        self.assertNotIn('message_path = package_dir / "mensaje_gemini.txt"', APP)
        self.assertIn('MODEL_NAME = "gemini-nano-banana-3"', (ROOT / "cambiador" / "envio_google_api.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
