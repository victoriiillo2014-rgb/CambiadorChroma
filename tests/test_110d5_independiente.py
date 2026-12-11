from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Cambiador110d4IndependienteTests(unittest.TestCase):
    def test_vestidor_preparation_is_specific(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("perneras cortas que terminan en la parte superior del muslo", app)
        self.assertIn("perneras largas hasta los tobillos", app)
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
        self.assertIn("Sostiene una percha a la altura del torso", app)
        self.assertIn("el conjunto exacto que la clienta llevará en la transformación posterior", app)
        self.assertIn("sostiene una tablet orientada hacia la clienta y la cámara", app)
        self.assertIn("diseño exacto de manicura y pedicura", app)
        self.assertIn("presentation_refs = [", app)
        self.assertIn("preparation_order.extend(presentation_refs)", app)
        self.assertIn("camiseta negra identificativa VickIA", app)

    def test_clothed_base_always_opens_mono_style_and_color_options(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        start = app.index("    def _copy_clothed_base_two_step(")
        end = app.index("\n    def ", start + 6)
        method = app[start:end]
        self.assertIn('str(self.base_description).strip().lower() == "con ropa"', method)
        self.assertIn("bool(self.base_is_normal)", method)
        self.assertIn("self._ask_vestido_chroma_options() if is_vestido else None", method)
        self.assertNotIn('self.clothing_var.get()).strip().lower() == "vestido"', method)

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
        self.assertIn("if elapsed < 5.0:", app)
        self.assertIn("VickIA está preparando la generación.", app)

    def test_vestidor_is_mandatory_and_person_is_barefoot(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("Sustituye por completo el fondo original", app)
        self.assertIn("Los pies deben quedar totalmente desnudos", app)
        self.assertIn("sin zapatos, ", app)
        self.assertIn("VickIA es la anfitriona y debe aparecer en la imagen final de preparación", app)
        self.assertIn("perneras cortas que terminan en la parte superior del muslo", app)
        self.assertIn('"filename": "Escenario_preparacion.jpg"', app)
        clipboard = app.split("def _copy_phase_to_clipboard", 1)[1].split("\n    def ", 1)[0]
        self.assertIn('phase_dir / "Escenario_preparacion.jpg"', clipboard)
        self.assertIn("files.append(str(scene_path))", clipboard)

    def test_countdown_window_has_initial_message(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('text="Preparando la cuenta atrás…"', app)
        self.assertIn('text=f"Esperando que generes el modelo', app)

    def test_hair_reference_uses_dedicated_crop_and_preserves_left_right_orientation(self):
        views = (ROOT / "cambiador" / "vistas_imagen.py").read_text(encoding="utf-8")
        prompts = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        self.assertIn('crop_label = "PELO / cabello" if self is app.slots.get("peinado") else self.base_title', views)
        self.assertIn("seleccionar solo el cabello", views)
        self.assertIn("lado izquierdo de la imagen sigue siendo el izquierdo", prompts)
        self.assertIn("No espejes, voltees horizontalmente ni inviertas la referencia", prompts)

    def test_vickia_preparation_flow_uses_selected_scene_mono_and_color(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        prompts = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        self.assertIn('scene_name = vestido_options["escenario"] if is_vestido else ""', app)
        self.assertIn('f"Copiar preparación con VickIA — {scene_name}"', app)
        self.assertIn("f\"{vestido_options['color']}", app)
        self.assertIn('vestido_options["tipo"] == "Corto"', app)
        self.assertIn('"Peluquería": ("Peluqueria_VickIA.jpg", "estilista")', app)
        self.assertIn("Peluquería · VickIA estilista y clienta en el sillón", app)
        self.assertIn('BASE (image 1, the result of the previous VickIA preparation step)', prompts)
        self.assertIn('BASE (imagen 1, resultado del paso previo de preparación con VickIA)', prompts)
        self.assertNotIn("mono azul en el vestidor VickIA", app)
        self.assertNotIn("previous Vestidor step", prompts)

    def test_creation_workflow_has_ordered_eleven_stage_protocol(self):
        prompts = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        self.assertIn("Execute the creation workflow in this exact order", prompts)
        self.assertIn("inventaría todas las imágenes adjuntas por nombre e índice", prompts)
        self.assertIn("valida anatomía, apoyos, agarres y oclusiones", prompts)
        self.assertIn("compara cada detalle con su referencia de autoridad", prompts)
        self.assertIn("última imagen generada como lienzo acumulado", prompts)

    def test_application_version_is_110d5(self):
        version = (ROOT / "cambiador" / "version.py").read_text(encoding="utf-8")
        self.assertIn('APP_VERSION = "1.10d5 independiente"', version)

    def test_splash_is_connected_to_independent_startup(self):
        launcher = (ROOT / "app_independiente.py").read_text(encoding="utf-8")
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("--cambiador-splash", launcher)
        self.assertIn('CAMBIADOR_START_HIDDEN"] = "1"', launcher)
        self.assertIn('self._start_hidden = os.environ.get("CAMBIADOR_START_HIDDEN") == "1"', app)
        self.assertIn("self.deiconify()", app)


if __name__ == "__main__":
    unittest.main()
