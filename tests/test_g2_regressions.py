"""Regresiones protegidas para la distribución independiente 1.10g2."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cambiador import configuracion


class IndependentConfigTests(unittest.TestCase):
    def test_first_run_starts_with_all_checkboxes_off(self):
        with tempfile.TemporaryDirectory() as temporary:
            config_path = Path(temporary) / "Cambiador_1.10g2_configuracion.json"
            directories = {
                "modelos": str(Path(temporary) / "Modelos"),
                "props": "",
                "prompts": str(Path(temporary) / "Modelos"),
                "imagenes": str(Path(temporary) / "Imágenes"),
                "disenos": str(Path(temporary) / "Diseños"),
            }
            with patch.object(configuracion, "CONFIG_FILE", config_path), \
                 patch.object(configuracion, "default_directories", return_value=directories), \
                 patch.dict(os.environ, {"CAMBIADOR_INDEPENDIENTE_LIMPIO": "1"}):
                result = configuracion.load_config()
                self.assertTrue(result["ajustes_iniciales"])
                self.assertTrue(all(value is False for value in result["ajustes_iniciales"].values()))
                self.assertTrue(result["independiente_memoria_limpia_v2"])
                self.assertTrue(config_path.is_file())

    def test_g2_settings_persist_after_clean_first_run(self):
        with tempfile.TemporaryDirectory() as temporary:
            config_path = Path(temporary) / "Cambiador_1.10g2_configuracion.json"
            directories = {
                "modelos": str(Path(temporary) / "Modelos"),
                "props": "",
                "prompts": str(Path(temporary) / "Modelos"),
                "imagenes": str(Path(temporary) / "Imágenes"),
                "disenos": str(Path(temporary) / "Diseños"),
            }
            with patch.object(configuracion, "CONFIG_FILE", config_path), \
                 patch.object(configuracion, "default_directories", return_value=directories), \
                 patch.dict(os.environ, {"CAMBIADOR_INDEPENDIENTE_LIMPIO": "1"}):
                result = configuracion.load_config()
                result["ajustes_iniciales"]["sin_bulto"] = True
                self.assertTrue(configuracion.save_config(result))
                reloaded = configuracion.load_config()
                self.assertTrue(reloaded["ajustes_iniciales"]["sin_bulto"])
                self.assertTrue(all(
                    value is False
                    for key, value in reloaded["ajustes_iniciales"].items()
                    if key != "sin_bulto"
                ))


class G2InterfaceRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.app_source = (root / "app.py").read_text(encoding="utf-8")
        cls.prompt_source = (root / "cambiador" / "prompts.py").read_text(encoding="utf-8")

    def test_base_slot_has_no_chroma_save_or_reuse_controls(self):
        self.assertNotIn("Guardar chroma preparada", self.app_source)
        self.assertNotIn("Usar chroma guardada", self.app_source)
        self.assertNotIn("def save_reusable_chroma", self.app_source)
        self.assertNotIn("def load_reusable_chroma", self.app_source)

    def test_split_generation_window_has_expected_controls(self):
        self.assertIn("Pulsar para copiar", self.app_source)
        self.assertIn("COPIAR PARTE {index + 1}", self.app_source)
        self.assertIn("Volver al selector", self.app_source)
        self.assertIn("def _copy_phase_to_clipboard", self.app_source)

    def test_last_click_overlay_is_full_window_and_modal(self):
        self.assertIn("Pantalla modal que cubre Cambiador", self.app_source)
        self.assertIn("self.win.grab_set()", self.app_source)
        self.assertIn("Estoy trabajando. Espera un momento…", self.app_source)

    def test_startup_welcome_and_facial_shaving_check_are_present(self):
        self.assertIn("VickIA está organizando todo. Ve pensando cuál será tu próximo proyecto…", self.app_source)
        self.assertIn("INSPECCIÓN FINAL OBLIGATORIA", self.prompt_source)


if __name__ == "__main__":
    unittest.main()
