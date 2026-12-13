import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cambiador import configuracion
from cambiador.constantes import CONFIG_FILE


class IndependentConfiguration112dTests(unittest.TestCase):
    def test_new_version_uses_its_own_configuration_file(self):
        self.assertEqual(CONFIG_FILE.name, "Cambiador_1.12d_configuracion.json")

    def test_first_run_is_clean_and_marked_checkboxes_return_on_next_run(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config_path = root / "Cambiador_1.12d_configuracion.json"
            directories = {
                "modelos": str(root / "Modelos"),
                "prompts": str(root / "Prompts"),
                "imagenes": str(root / "Imágenes"),
                "disenos": str(root / "Diseños"),
            }
            with patch.object(configuracion, "CONFIG_FILE", config_path), \
                 patch.object(configuracion, "default_directories", return_value=directories), \
                 patch.dict(os.environ, {"CAMBIADOR_INDEPENDIENTE_LIMPIO": "1"}):
                first_run = configuracion.load_config()
                self.assertTrue(
                    all(value is False for value in first_run["ajustes_iniciales"].values())
                )
                self.assertTrue(first_run["independiente_memoria_limpia_v2"])

                first_run["ajustes_iniciales"]["sin_bulto"] = True
                first_run["ajustes_iniciales"]["piel_suave"] = True
                self.assertTrue(configuracion.save_config(first_run))

                reopened = configuracion.load_config()
                self.assertTrue(reopened["ajustes_iniciales"]["sin_bulto"])
                self.assertTrue(reopened["ajustes_iniciales"]["piel_suave"])
                self.assertFalse(reopened["ajustes_iniciales"]["sin_vello"])
                self.assertEqual(reopened["directorios"], directories)


if __name__ == "__main__":
    unittest.main()
