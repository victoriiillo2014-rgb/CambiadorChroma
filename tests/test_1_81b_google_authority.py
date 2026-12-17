from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
TEXT1 = (ROOT / "cambiador" / "texto_1_integridad_visual.txt").read_text(encoding="utf-8")
COMPLEMENT = (ROOT / "cambiador" / "complemento_integridad_visual.txt").read_text(encoding="utf-8")


class GoogleAuthorityTests(unittest.TestCase):
    def test_explicit_authority_map_covers_main_reference_categories(self):
        for phrase in (
            "MAPA GENERAL DE AUTORIDAD — QUÉ MANDA SOBRE QUÉ",
            "IDENTIDAD, rostro, rasgos faciales, piel y anatomía no seleccionados: manda BASE",
            "PEINADO: si hay fotografía en la casilla PEINADO, esa referencia manda sobre el cabello de BASE",
            "POSE: si hay fotografía POSE, manda sobre toda la postura corporal",
            "FONDO: manda sobre escenario, entorno, objetos, perspectiva",
            "ROPA, PARTE DE ARRIBA y PARTE DE ABAJO",
            "La imagen generada en una fase anterior sirve para continuidad, pero nunca desplaza estas autoridades",
            "AUTORIDAD FINAL DE LA POSTURA CORPORAL — ORDEN ESTRICTO DE PRIORIDAD",
            "Jerarquía única: FONDO define escena y encuadre",
            "POSE REFERENCE LOCK",
            "REGLA CAMBIOS INVERSA — PRIORIDAD OBLIGATORIA PARA TODOS LOS CONTROLES",
        ):
            self.assertIn(phrase, PROMPTS)

    def test_both_complete_master_documents_are_embedded_in_prompt(self):
        self.assertIn("===== INICIO ÍNTEGRO DE LOS DOCUMENTOS MAESTROS =====", PROMPTS)
        self.assertIn("===== FIN DE LOS DOCUMENTOS MAESTROS =====", PROMPTS)
        self.assertGreater(len(TEXT1.splitlines()), 400)
        self.assertGreater(len(COMPLEMENT.splitlines()), 700)
        self.assertTrue(COMPLEMENT.strip())


    def test_priority_rules_are_appended_to_every_built_prompt(self):
        self.assertIn("from .referencias import reference_priority_rules_es", PROMPTS)
        self.assertIn("prompt += \"\\n\\n\" + reference_priority_rules_es(order)", PROMPTS)

    def test_priority_rules_explicitly_cover_pose_background_and_footwear(self):
        references = (ROOT / "cambiador" / "referencias.py").read_text(encoding="utf-8")
        for phrase in (
            "REGLA CAMBIOS INVERSA",
            "PERSONA PRINCIPAL DE FONDO",
            "No sustituyas esta postura por la pose de BASE, una pose básica",
            "utiliza la postura completa de la persona principal de fondo.jpg",
            "CALZADO — REFERENCIA PRESENTE EN ESTA PARTE",
            "No lo omitas, sustituyas por el calzado de BASE",
            "PROHIBICIÓN DE LIBERTADES CREATIVAS",
            "COMPROBACIÓN FINAL",
        ):
            self.assertIn(phrase, references)

    def test_reference_priority_rules_change_with_attached_references(self):
        import sys
        sys.path.insert(0, str(ROOT))
        from cambiador.referencias import reference_priority_rules_es
        pose_and_shoes = reference_priority_rules_es([
            {"filename": "pose.jpg", "label": "POSE CORPORAL"},
            {"filename": "calzado.jpg", "label": "CALZADO"},
            {"filename": "fondo.jpg", "label": "FONDO"},
        ])
        self.assertIn("POSE — REFERENCIA PRESENTE EN ESTA PARTE", pose_and_shoes)
        self.assertIn("CALZADO — REFERENCIA PRESENTE EN ESTA PARTE", pose_and_shoes)
        self.assertIn("FONDO", pose_and_shoes)
        background_only = reference_priority_rules_es([
            {"filename": "fondo.jpg", "label": "FONDO"},
        ])
        self.assertIn("utiliza la postura completa de la persona principal de fondo.jpg", background_only)

    def test_google_preflight_matches_the_proven_1_80_split(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        prompts = PROMPTS
        self.assertIn("from collections import Counter", app)
        self.assertIn("Fotografías que faltan:", app)
        self.assertIn("Fotografías inesperadas o duplicadas:", app)
        self.assertIn('part_names[0].count("pose.jpg") != 1', app)
        self.assertIn('actual_counts["pose.jpg"] != 1', app)
        self.assertNotIn('allowed_counts["pose.jpg"] += len(parts) - 1', app)
        self.assertNotIn("for continuation_chunk in chunks[1:]", prompts)
        self.assertIn("priority_filenames.append(FILE_NAMES.get(\"pose\"))", prompts)

    def test_google_confirmation_shows_only_the_actual_composition_priority_block(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        start = app.index("def _confirm_google_attachments(")
        end = app.index("def _run_google_generation(", start)
        verification = app[start:end]
        self.assertIn("BLOQUE MAESTRO DE PRIORIDADES DE CAMBIADOR", verification)
        self.assertIn("ORIGEN Y PRIORIDAD DE CADA ELEMENTO", verification)
        self.assertIn('priority_text = prompt[start_at:block_end', verification)
        self.assertNotIn("Google recibirá las imágenes indicadas", verification)
        self.assertNotIn("Imágenes que recibirá Google", verification)

    def test_google_confirmation_shows_only_active_modifiers_and_checkboxes(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        start = app.index("def _confirm_google_attachments(")
        end = app.index("def _run_google_generation(", start)
        verification = app[start:end]
        self.assertIn("MODIFICADORES Y CASILLAS ACTIVADOS", verification)
        self.assertIn("CAMBIOS QUE QUIERO PROBAR SOBRE MI PROPIO CUERPO:", verification)
        self.assertIn("REGLA CAMBIOS INVERSA", verification)
        self.assertIn('"TEXTURA NATURAL DE PIEL:" not in line', verification)
        self.assertIn('"(casilla activada)" in clean_line', verification)
        self.assertIn('"ACTIVADO:" in clean_line', verification)
        self.assertIn('clean_line.startswith("- IMPORTAR ")', verification)
        self.assertIn('"AJUSTES SELECCIONADOS PARA LAS UÑAS DE LAS MANOS"', verification)
        self.assertIn('"COLOR DE PELO SELECCIONADO:"', verification)
        self.assertIn('"AJUSTES DE CABELLO:"', verification)
        self.assertIn('"EVITAR ESCOTE:"', verification)
        self.assertIn('"MODO CROP:"', verification)
        self.assertIn('"REDUCCIÓN DE FALDA / SHORTS:"', verification)

    def test_google_verifies_saved_package_before_sending(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        verify = app.index("Segunda barrera: comprobar el paquete físico completo")
        send = app.index('self._run_google_generation(parts, self.slots["base"].image, package_dir)', verify)
        self.assertIn('"Texto_1_Reglas_generales.txt"', app[verify:send])
        self.assertIn('"Complemento_Integridad_Visual.txt"', app[verify:send])
        self.assertIn('"mensaje.txt"', app[verify:send])
        self.assertIn("missing_files", app[verify:send])
        self.assertLess(verify, send)

    def test_second_phase_hair_reference_overrides_previous_hair(self):
        self.assertIn('part2_has_hair_reference = "peinado.jpg" in phase2_names', PROMPTS)
        self.assertIn("La referencia PEINADO de esta segunda parte manda sobre el cabello", PROMPTS)
        self.assertIn("sustituye el peinado anterior", PROMPTS)
        self.assertIn("Conserva exactamente el peinado correcto de la parte 1", PROMPTS)


if __name__ == "__main__":
    unittest.main()
