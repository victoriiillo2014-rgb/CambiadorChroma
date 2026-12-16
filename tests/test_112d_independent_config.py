import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cambiador import configuracion
from cambiador.constantes import CONFIG_FILE


class IndependentConfiguration112dTests(unittest.TestCase):
    def test_new_version_uses_its_own_configuration_file(self):
        self.assertEqual(CONFIG_FILE.name, "Cambiador_1.16c_independiente_configuracion.json")

    def test_default_work_folder_is_unified_and_fixed_next_to_executable(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pictures = root / "Pictures"
            with patch.object(configuracion, "app_folder", return_value=root), \
                 patch.object(configuracion, "windows_pictures_directory", return_value=pictures):
                directories = configuracion.default_directories()
            self.assertEqual(Path(directories["modelos_prompts"]), root / "Modelos_Prompts")
            self.assertNotIn("modelos", directories)
            self.assertNotIn("prompts", directories)
            self.assertEqual(Path(directories["disenos"]), root / "Diseños")
            self.assertEqual(Path(directories["imagenes"]), pictures)
            for name in ("Modelos_Prompts", "Diseños"):
                self.assertTrue((root / name).is_dir())

    def test_previous_separate_work_folders_are_replaced_by_fixed_unified_folder(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            documents = root / "Documents"
            pictures = root / "Pictures"
            executable_folder = root / "Cambiador"
            custom_models = root / "Mi carpeta de modelos"
            config_path = root / "config.json"
            old_dirs = {
                "modelos": str(documents / "Modelos"),
                "prompts": str(documents / "Prompts"),
                "imagenes": str(pictures),
                "disenos": str(executable_folder / "Diseños"),
            }
            data = {
                "ajustes": {},
                "ajustes_iniciales": {},
                "directorios": old_dirs,
                "independiente_memoria_limpia_v2": True,
            }
            config_path.write_text(json.dumps(data), encoding="utf-8")
            with patch.object(configuracion, "CONFIG_FILE", config_path), \
                 patch.object(configuracion, "app_folder", return_value=executable_folder), \
                 patch.object(configuracion, "windows_documents_directory", return_value=documents), \
                 patch.object(configuracion, "windows_pictures_directory", return_value=pictures), \
                 patch.dict(os.environ, {"CAMBIADOR_INDEPENDIENTE_LIMPIO": "1"}):
                migrated = configuracion.load_config()
                self.assertEqual(Path(migrated["directorios"]["modelos_prompts"]), executable_folder / "Modelos_Prompts")
                self.assertNotIn("modelos", migrated["directorios"])
                self.assertNotIn("prompts", migrated["directorios"])
                self.assertEqual(Path(migrated["directorios"]["disenos"]), executable_folder / "Diseños")
                self.assertEqual(Path(migrated["directorios"]["imagenes"]), pictures)

                data["directorios"]["modelos"] = str(custom_models)
                config_path.write_text(json.dumps(data), encoding="utf-8")
                custom = configuracion.load_config()
                self.assertEqual(Path(custom["directorios"]["modelos_prompts"]), executable_folder / "Modelos_Prompts")

    def test_first_run_is_clean_and_marked_checkboxes_return_on_next_run(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config_path = root / "Cambiador_1.16b_independiente_configuracion.json"
            directories = {
                "modelos_prompts": str(root / "Modelos_Prompts"),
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
