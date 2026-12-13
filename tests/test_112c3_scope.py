from pathlib import Path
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


class Cambiador112c3ScopeTests(unittest.TestCase):
    def method(self, name, next_name):
        start = APP.index(f"    def {name}(")
        next_marker = f"def {next_name}("
        end = APP.index(next_marker, start)
        return APP[start:end]

    def test_distribution_identity_is_112c3_3(self):
        self.assertIn('APP_VERSION = "1.12c3-4 independiente"', VERSION)
        self.assertIn('os.environ["CAMBIADOR_APP_VERSION"] = "1.12c3-4 independiente"', APP)
        self.assertIn("1.12c3-4 independiente", VERSION_INFO)
        self.assertIn("Cambiador_1.12c3-4_configuracion.json", WORKFLOW)
        self.assertIn("Cambiador-1.12c3-4-independiente.zip", WORKFLOW)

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
        self.assertIn('os.environ["CAMBIADOR_APP_VERSION"] = "1.12c3-4 independiente"', APP)
        self.assertIn('garment_reference = next(', APP)
        self.assertIn('"filename": "prenda_seleccionada.jpg"', APP)
        self.assertIn("VickIA debe sostener", APP)
        self.assertIn("REGLA ESPECÍFICA DE ROPA", APP)
        self.assertIn("la clienta recuperada de la imagen intermedia", APP)

    def test_missing_reference_fallback_rules_are_explicit(self):
        self.assertIn("SCENE FALLBACK RULE — FONDO AND POSE", PROMPTS)
        self.assertIn("MISSING COMPONENT FALLBACK", PROMPTS)
        self.assertIn("Si no hay FONDO", INTEGRITY_RULES)
        self.assertIn("Si no hay POSE", INTEGRITY_RULES)

    def test_configuration_json_is_resolved_inside_application_folder(self):
        self.assertIn("_CONFIG_DIR = _APP_ROOT", CONSTANTS)
        self.assertIn("str(_CONFIG_DIR / f\"Cambiador_{_VERSION_FOR_FILE}_configuracion.json\")", CONSTANTS)


if __name__ == "__main__":
    unittest.main()
