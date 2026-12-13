"""Pruebas de aislamiento de la configuración local de Cambiador 1.12c."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cambiador.constantes import CONFIG_FILE
from cambiador import configuracion


ROOT = Path(__file__).resolve().parents[1]


class LocalConfiguration112aTests(unittest.TestCase):
    def test_config_file_is_next_to_the_application(self):
        self.assertEqual(CONFIG_FILE.parent, ROOT)
        self.assertEqual(CONFIG_FILE.name, "Cambiador_1.12c2_configuracion.json")

    def test_distribution_contains_clean_initial_template(self):
        template_path = ROOT / "Cambiador_1.12c2_configuracion.json"
        data = json.loads(template_path.read_text(encoding="utf-8"))
        self.assertTrue(data["independiente_memoria_limpia_v2"])
        self.assertEqual(data["estilo_imagen"], "Fotorealista")
        self.assertFalse(data["catalogador_instalado"])
        self.assertTrue(all(value is False for value in data["ajustes_iniciales"].values()))
        self.assertEqual(data["directorios"], {})

    def test_corrupt_local_json_reports_error_instead_of_resetting(self):
        with tempfile.TemporaryDirectory() as temporary:
            config_path = Path(temporary) / "Cambiador_1.12c2_configuracion.json"
            config_path.write_text("{ JSON dañado", encoding="utf-8")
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
                with self.assertRaises(RuntimeError):
                    configuracion.load_config()
                self.assertEqual(config_path.read_text(encoding="utf-8"), "{ JSON dañado")


if __name__ == "__main__":
    unittest.main()
