import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cambiador import configuracion


class GoogleResultsDirectoryPersistenceTests(unittest.TestCase):
    def test_selected_google_results_directory_survives_config_save_and_reload(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "Cambiador_configuracion.json"
            selected = str(Path(temp_dir) / "mis_resultados_google")
            cfg = {
                "ajustes": {},
                "ajustes_iniciales": {},
                "directorios": configuracion.default_directories(),
                "google_resultados_dir": selected,
            }
            with patch.object(configuracion, "CONFIG_FILE", config_file):
                self.assertTrue(configuracion.save_config(cfg))
                saved = json.loads(config_file.read_text(encoding="utf-8"))
                self.assertEqual(saved["google_resultados_dir"], selected)
                reloaded = configuracion.load_config()
                self.assertEqual(reloaded["google_resultados_dir"], selected)


if __name__ == "__main__":
    unittest.main()
