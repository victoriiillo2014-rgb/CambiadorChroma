from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Cambiador110d4IndependienteTests(unittest.TestCase):
    def test_clean_independent_first_run_marker_survives_fallback(self):
        config = (ROOT / "cambiador" / "configuracion.py").read_text(encoding="utf-8")
        load_config = config.split("def load_config():", 1)[1].split("\ndef save_config(", 1)[0]
        fallback = load_config.split("    except Exception as exc:", 1)[1]
        self.assertIn('clean["independiente_memoria_limpia_v2"] = True', fallback)
        self.assertNotIn('clean["independiente_memoria_limpia_v1"] = True', fallback)

    def test_prompt_cleanup_includes_three_month_retention(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('"Últimos 3 meses"', app)
        self.assertIn('"Últimos 3 meses": 90', app)
        self.assertIn("timedelta(days=retention_days)", app)

    def test_vestidor_preparation_is_specific(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("MAILLOT DEPORTIVO TÉCNICO DE COMPETICIÓN", app)
        self.assertIn("MONO DEPORTIVO TÉCNICO DE COMPETICIÓN", app)
        self.assertIn("EXTREMADAMENTE CEÑIDO", app)
        self.assertIn("perneras cortas que terminan en la parte superior del muslo", app)
        self.assertIn("perneras hasta los tobillos", app)
        self.assertIn("vestido_tipo_mono", app)
        self.assertIn("vestido_color_chroma", app)
        self.assertIn("Verde chroma", app)
        self.assertIn("Blanco neutro", app)
        self.assertIn("Azul croma", app)
        self.assertIn("Rosa / magenta", app)
        for asset in ("Vestidor_VickIA.jpg", "Peluqueria_VickIA.jpg", "Unas_VickIA.jpg"):
            self.assertIn(asset, app)
        for scene in ("Vestidor", "Peluquería", "Uñas"):
            self.assertIn(scene, app)
        self.assertIn("Estoy a punto de conocer a VickIA", app)
        self.assertIn("Mirad cómo VickIA me hizo posar", app)
        self.assertIn("chaqueta naranja de cuero y los shorts vaqueros característicos", app)
        self.assertIn("camiseta negra identificativa VickIA", app)

    def test_vestido_mono_and_chroma_color_preferences_are_persisted(self):
        config = (ROOT / "cambiador" / "configuracion.py").read_text(encoding="utf-8")
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('"vestido_tipo_mono": data.get("vestido_tipo_mono", "Largo")', config)
        self.assertIn('"vestido_color_chroma": data.get("vestido_color_chroma", "Verde chroma")', config)
        self.assertIn('"vestido_escenario": data.get("vestido_escenario", "Vestidor")', config)
        self.assertIn('self.cfg["vestido_tipo_mono"]', app)
        self.assertIn('self.cfg["vestido_color_chroma"]', app)
        self.assertIn('self.cfg["vestido_escenario"]', app)
        self.assertIn("if is_vestido and vestido_options is None:", app)

    def test_dress_authority_map_is_mode_specific(self):
        prompts = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        self.assertIn("MODO VESTIDO — MAPA EXCLUSIVO DE AUTORIDAD", prompts)
        self.assertIn('if str(self.clothing_var.get()).strip().lower() == "vestido":', prompts)

    def test_design_preview_uses_adaptive_review_window(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        start = app.index("    def _confirm_design_preview(")
        end = app.index("\n    def ", start + 6)
        method = app[start:end]
        self.assertIn("self._center_window(win, self)", method)
        self.assertIn("ttk.Scrollbar", method)
        self.assertIn('text="Aceptar"', method)


    def test_design_preview_uses_only_final_photo_and_persistent_bottom_actions(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        start = app.index("    def _confirm_design_preview(")
        end = app.index("\n    def ", start + 6)
        method = app[start:end]
        self.assertIn('state.get("final_photo_key", "final_photo")', method)
        self.assertIn('decoded_images.get(final_key)', method)
        self.assertIn('text="Resumen del diseño"', method)
        self.assertIn('buttons.pack(side="bottom", fill="x"', method)
        self.assertIn('text="Cancelar"', method)
        self.assertIn('text="Aceptar"', method)
        self.assertNotIn('decoded_images.get("slot:base")', method)
        self.assertNotIn('decoded_images.get("slot:fondo")', method)

    def test_center_window_respects_monitor_work_area(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        start = app.index("    def _center_window(")
        end = app.index("\n    def ", start + 6)
        method = app[start:end]
        self.assertIn("MonitorFromWindow.restype = ctypes.c_void_p", method)
        self.assertIn("MonitorFromWindow", method)
        self.assertIn("GetMonitorInfoW", method)
        self.assertIn("factor = min(1.0", method)

    def test_splash_message_and_minimum_display_time(self):
        splash = (ROOT / "cambiador" / "pantalla_carga.py").read_text(encoding="utf-8")
        self.assertIn("VickIA está organizando todo.", splash)
        self.assertIn("elapsed < 5.0", splash)
        self.assertIn('font=("Segoe UI", 11, "bold")', splash)
        self.assertIn("image_label.configure(image=frames[0])", splash)
        self.assertLess(splash.index("image_label.configure(image=frames[0])"), splash.index("width, height = root.winfo_reqwidth(), root.winfo_reqheight()"))
        self.assertIn("image_label.image = frames[0]", splash)

    def test_generation_protocol_has_eleven_steps_without_mirror_steps(self):
        text1 = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")
        protocol = text1.split("## SECUENCIA GLOBAL OBLIGATORIA DE 11 PASOS", 1)[1].split("# INTEGRIDAD VISUAL", 1)[0]
        for number in range(1, 12):
            self.assertIn(f"{number}. **", protocol)
        self.assertNotIn("espejo", protocol.lower())
        self.assertIn("POSE determina la postura completa", protocol)
        self.assertIn("FONDO aporta el escenario", protocol)

    def test_output_format_is_preference_order(self):
        constants = (ROOT / "cambiador" / "constantes.py").read_text(encoding="utf-8")
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('OUTPUT_FORMATS = ["WEBP", "PNG", "JPG"]', constants)
        self.assertIn("Preferencia de formato:", app)
        self.assertIn("No garantiza que la IA entregue la imagen en ese formato.", app)

    def test_generation_wait_has_five_second_minimum(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("def _begin_generation_wait", app)
        self.assertIn("remaining = 5.0 - elapsed", app)
        self.assertIn("if not force and remaining > 0:", app)
        self.assertIn("VickIA está preparando la generación.", app)

    def test_vestidor_is_mandatory_and_person_is_barefoot(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("Sustituye toda la ropa de la clienta", app)
        self.assertIn("Los pies deben quedar completamente libres y desnudos", app)
        self.assertIn("sin zapatos, ", app)
        self.assertIn("con la clienta claramente reconocible, VickIA visible y el escenario elegido fielmente reproducido", app)
        self.assertIn("perneras cortas que terminan en la parte superior del muslo", app)
        self.assertIn('"filename": "Escenario_preparacion.jpg"', app)
        clipboard = app.split("def _copy_phase_to_clipboard", 1)[1].split("\n    def ", 1)[0]
        self.assertIn('phase_dir / "Escenario_preparacion.jpg"', clipboard)
        self.assertIn("files.append(str(scene_path))", clipboard)

    def test_countdown_window_has_initial_message(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('win.geometry("390x155")', app)
        self.assertIn('text=f"Esperando a que termines de generar la imagen…', app)
        self.assertIn('state = {"seconds": 60}', app)
        self.assertIn('label.pack(fill="both", expand=True)', app)
        self.assertIn("¿Quieres guardar el diseño generado?", app)
        self.assertIn("Pega aquí una imagen o elige un archivo", app)



    def test_body_hair_removal_checks_all_exposed_zones_in_both_languages(self):
        prompts = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        self.assertIn("ELIMINACIÓN INTEGRAL DEL VELLO CORPORAL VISIBLE", prompts)
        self.assertIn("axilas, hombros, pecho, abdomen, espalda", prompts)
        self.assertIn("muñecas, manos, dedos, muslos, rodillas", prompts)
        self.assertIn("empeines y dedos de los pies", prompts)
        self.assertIn("no debe quedar ningún pelo residual", prompts)
        self.assertIn("COMPLETE VISIBLE BODY-HAIR REMOVAL", prompts)
        self.assertIn("underarms, shoulders, chest, abdomen, back", prompts)
        self.assertIn("instep", prompts.lower())
        self.assertIn("unless Complete Facial Shave is also selected", prompts)

    def test_universal_photo_reference_protocol_and_skin_details(self):
        prompts = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        text1 = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")
        self.assertIn("MAPA UNIVERSAL DE AUTORIDAD DE REFERENCIAS FOTOGRÁFICAS", prompts)
        self.assertIn("BASE también determina el tono y subtono natural de la piel", prompts)
        self.assertIn("PEINADO aporta EXCLUSIVAMENTE EL CABELLO", prompts)
        self.assertIn("POSE, siempre que se haya subido", prompts)
        self.assertIn("CON MONO, CON ROPA o CON UÑAS", prompts)
        self.assertIn("PROTOCOLO GENERAL DE REFERENCIAS", text1)
        self.assertIn("pecas, lunares, manchas, cicatrices", text1)

    def test_pose_reference_is_automatic_when_photo_is_uploaded(self):
        prompts = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("return bool(slot and slot.image is not None)", prompts)
        self.assertIn("Referencia POSE: automática al subir una fotografía", app)
        self.assertNotIn('text="Usar referencia de pose"', app)

    def test_application_version_is_110e(self):
        version = (ROOT / "cambiador" / "version.py").read_text(encoding="utf-8")
        self.assertRegex(version, r'APP_VERSION\s*=\s*"\d+\.\d+[a-z]? independiente"')

    def test_splash_is_connected_to_independent_startup(self):
        launcher = (ROOT / "app_independiente.py").read_text(encoding="utf-8")
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("--cambiador-splash", launcher)
        self.assertIn('CAMBIADOR_START_HIDDEN"] = "1"', launcher)
        self.assertIn('self._start_hidden = os.environ.get("CAMBIADOR_START_HIDDEN") == "1"', app)
        self.assertIn("self.deiconify()", app)


    def test_last_clicks_busy_window_matches_compositor_09a_pattern(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("class AnimatedLoadingWindow:", app)
        self.assertIn('message="Estoy trabajando. Espera un momento…"', app)
        self.assertIn("self.win.overrideredirect(True)", app)
        self.assertIn("width = max(640, parent.winfo_width())", app)
        self.assertIn("height = max(420, parent.winfo_height())", app)
        self.assertIn("self.win.grab_set()", app)
        self.assertIn('bg="#071530"', app)
        self.assertIn("75, self._animate", app)
        self.assertIn("vickia_cambiador_loading.gif", app)
        self.assertNotIn("@_busy_indicator\n    def _copy_clothed_base_two_step", app)
        self.assertIn("# Sin overlay de pantalla completa: este flujo abre selectores modales propios.", app)
        for method in ("_copy_instructions_split", "_copy_instructions_single"):
            self.assertIn(f"@_busy_indicator\n    def {method}", app)


if __name__ == "__main__":
    unittest.main()
