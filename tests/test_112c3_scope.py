from pathlib import Path
import json
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")
VERSION = (ROOT / "cambiador" / "version.py").read_text(encoding="utf-8")
WORKFLOW = (ROOT / ".github" / "workflows" / "build-1-12c3-independent.yml").read_text(encoding="utf-8")
VERSION_INFO = (ROOT / "version_info.txt").read_text(encoding="utf-8")
CLIPBOARD = (ROOT / "cambiador" / "portapapeles.py").read_text(encoding="utf-8")
PROMPTS = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
CONSTANTS = (ROOT / "cambiador" / "constantes.py").read_text(encoding="utf-8")
INTEGRITY_RULES = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")
CONFIG_TEMPLATE = ROOT / "Cambiador_1.12d_configuracion.json"
CONFIGURATION = (ROOT / "cambiador" / "configuracion.py").read_text(encoding="utf-8")


class Cambiador112c3ScopeTests(unittest.TestCase):
    def method(self, name, next_name):
        start = APP.index(f"    def {name}(")
        next_marker = f"def {next_name}("
        end = APP.index(next_marker, start)
        return APP[start:end]

    def test_distribution_identity_is_112d(self):
        self.assertIn('APP_VERSION = "1.12d independiente"', VERSION)
        self.assertIn('os.environ["CAMBIADOR_APP_VERSION"] = "1.12d independiente"', APP)
        self.assertIn("1.12d independiente", VERSION_INFO)
        self.assertIn("Cambiador_1.12d_configuracion.json", WORKFLOW)
        self.assertIn("Cambiador-1.12d-independiente.zip", WORKFLOW)

    def test_phase_copy_preserves_c2_file_order_and_d4_clipboard_protocol(self):
        method = self.method("_copy_phase_to_clipboard", "_show_multi_phase_window")
        rules = method.index('files.append(str(rules_path))')
        base = method.index('files.append(str(base_path))')
        scene = method.index('files.append(str(scene_path))')
        refs = method.index('files.append(str(reference_path))')
        message = method.index('files.append(str(message_path))')
        self.assertLess(rules, base)
        self.assertLess(base, scene)
        self.assertLess(scene, refs)
        self.assertLess(refs, message)
        self.assertIn("publish_clipboard_payload(file_data, text_data)", method)
        self.assertIn("user32.SetClipboardData(15, hdrop)", CLIPBOARD)
        self.assertIn("user32.SetClipboardData(13, htext)", CLIPBOARD)

    def test_single_phase_package_order_is_preserved(self):
        method = self.method("_copy_instructions_single", "_report_startup_error")
        rules = method.index('"Texto_1_Reglas_generales.txt"')
        base = method.index('package_dir / base_filename')
        refs = method.index('for item in order:')
        message = method.index('package_dir / "mensaje.txt"')
        self.assertLess(rules, base)
        self.assertLess(base, refs)
        self.assertLess(refs, message)
        self.assertIn("create_model_package(self.cfg)", method)

    def test_busy_guard_covers_generation_entry_points(self):
        for name in ("_copy_instructions_split", "_copy_clothed_base_two_step", "_copy_instructions_single"):
            marker = f"    @_busy_indicator\n    def {name}("
            self.assertIn(marker, APP)


    def test_windows_clipboard_uses_checked_payload_and_releases_untransferred_memory(self):
        self.assertIn("build_clipboard_payload(files, prompt)", APP)
        self.assertIn("publish_clipboard_payload(file_data, text_data)", APP)
        self.assertIn("kernel32.GlobalFree(hdrop)", CLIPBOARD)
        self.assertIn("kernel32.GlobalFree(htext)", CLIPBOARD)
        self.assertIn("clipboard_open = False", CLIPBOARD)
        self.assertIn("hdrop = None", CLIPBOARD)
        self.assertIn("htext = None", CLIPBOARD)


    def test_single_phase_copy_failure_does_not_start_final_wait(self):
        method = self.method("_copy_instructions_single", "_report_startup_error")
        copy_start = method.index("publish_clipboard_payload")
        error_path = method[method.index("except Exception as e:", copy_start):]
        self.assertIn("            return", error_path)
        self.assertLess(error_path.index("            return"), error_path.index("self.last_package_dir"))

    def test_build_runs_scope_tests_before_packaging(self):
        self.assertIn("python -m unittest discover -s tests -p \"test_112c3_scope.py\" -v", WORKFLOW)
        self.assertLess(WORKFLOW.index("Ejecutar pruebas de regresión"), WORKFLOW.index("Construir aplicación independiente"))

    def test_vestidor_carries_selected_garment_to_vickia_and_keeps_identity_separate(self):
        self.assertIn('os.environ["CAMBIADOR_APP_VERSION"] = "1.12d independiente"', APP)
        self.assertIn('garment_reference = next(', APP)
        self.assertIn('"filename": "prenda_seleccionada.jpg"', APP)
        self.assertIn("VickIA debe sostener", APP)
        self.assertIn("REGLA ESPECÍFICA DE ROPA", APP)
        self.assertIn("la clienta original de la fotografía BASE", APP)

    def test_missing_reference_fallback_rules_are_explicit(self):
        self.assertIn("SCENE FALLBACK RULE — FONDO AND POSE", PROMPTS)
        self.assertIn("MISSING COMPONENT FALLBACK", PROMPTS)
        self.assertIn("Si no hay FONDO", INTEGRITY_RULES)
        self.assertIn("Si no hay POSE", INTEGRITY_RULES)


    def test_vestidor_first_package_includes_selected_garment_in_clipboard_order(self):
        method = self.method("_copy_clothed_base_two_step", "_copy_instructions_single")
        copy_method = self.method("_copy_phase_to_clipboard", "_show_multi_phase_window")
        self.assertIn('"filename": "prenda_seleccionada.jpg"', method)
        self.assertIn('preparation_dir / "prenda_seleccionada.jpg"', method)
        self.assertIn("preparation_order.append(", method)
        self.assertIn("for item in references:", copy_method)
        self.assertIn('reference_path = phase_dir / item["filename"]', copy_method)

    def test_second_package_attaches_base_when_background_reference_is_missing(self):
        method = self.method("_copy_clothed_base_two_step", "_copy_instructions_single")
        copy_method = self.method("_copy_phase_to_clipboard", "_show_multi_phase_window")
        self.assertIn('self.slots["fondo"].image is None', method)
        self.assertIn('phase_dir / "base_referencia_original.jpg"', method)
        self.assertIn('base_fallback_path = phase_dir / "base_referencia_original.jpg"', copy_method)
        self.assertIn("files.append(str(base_fallback_path))", copy_method)
        self.assertIn("porque no se ha seleccionado FONDO", method)
        self.assertIn("si tampoco se ha seleccionado", method)
        self.assertIn("si hay una POSE seleccionada", method)

    def test_vestidor_second_part_keeps_base_identity_and_selected_garment(self):
        method = self.method("_copy_clothed_base_two_step", "_copy_instructions_single")
        self.assertIn("la clienta/protagonista es SIEMPRE la misma", method)
        self.assertIn("fotografía BASE original", method)
        self.assertIn("intermedia conserva la continuidad del escenario", method)
        self.assertIn("La ropa seleccionada debe aplicarse exclusivamente", method)
        self.assertNotIn("No vuelvas a utilizar ni solicites la fotografía original", method)

    def test_final_wait_uses_compositor_close_protocol_without_deleting_saved_design(self):
        method = self.method("_start_final_photo_wait", "precargar_diseno")
        self.assertIn('state = {"seconds": 60}', method)
        self.assertIn('win.protocol("WM_DELETE_WINDOW", close_wait)', method)
        self.assertIn("self._cleanup_pending_package()", method)
        self.assertIn("close_phase_window()", method)
        self.assertNotIn("current_path.unlink", method[method.index("def close_wait():"):])

    def test_112d_config_template_and_default_directories(self):
        data = json.loads(CONFIG_TEMPLATE.read_text(encoding="utf-8"))
        self.assertEqual(data["ajustes"], {})
        self.assertEqual(data["directorios"], {})
        self.assertTrue(data["independiente_memoria_limpia_v2"])
        self.assertIn('models_dir = root / "Modelos"', CONFIGURATION)
        self.assertIn('prompts_dir = root / "Prompts"', CONFIGURATION)
        self.assertIn('designs_dir = root / "Diseños"', CONFIGURATION)
        self.assertIn('props_dir = root / "Props"', CONFIGURATION)
        self.assertIn("images_dir = windows_pictures_directory()", CONFIGURATION)
    def test_configuration_json_is_resolved_inside_application_folder(self):
        self.assertIn("_CONFIG_DIR = _APP_ROOT", CONSTANTS)
        self.assertIn("str(_CONFIG_DIR / f\"Cambiador_{_VERSION_FOR_FILE}_configuracion.json\")", CONSTANTS)


if __name__ == "__main__":
    unittest.main()
