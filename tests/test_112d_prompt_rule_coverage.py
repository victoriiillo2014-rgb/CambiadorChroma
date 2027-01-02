import unittest
from pathlib import Path

from cambiador.prompts import PromptMixin
from cambiador.referencias import multi_phase_flow_instruction

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
GENERATOR2 = (ROOT / "cambiador" / "generador_2.py").read_text(encoding="utf-8")
PROMPTS += "\n" + GENERATOR2
APP = (ROOT / "app.py").read_text(encoding="utf-8")
VIEWS = (ROOT / "cambiador" / "vistas_imagen.py").read_text(encoding="utf-8")
BUILD_WORKFLOW = (ROOT / ".github" / "workflows" / "build-1-85-precision.yml").read_text(encoding="utf-8")
BUILD_WORKFLOW_187 = (ROOT / ".github" / "workflows" / "build-1-87c.yml").read_text(encoding="utf-8")
VERSION_SOURCE = (ROOT / "cambiador" / "version.py").read_text(encoding="utf-8")
VERSION_INFO = (ROOT / "version_info.txt").read_text(encoding="utf-8")


class PromptModeRuleCoverageTests(unittest.TestCase):
    def test_final_photo_wait_keeps_modal_60_second_countdown_and_save_choice(self):
        start = APP.index("    def _start_final_photo_wait(")
        end = APP.index("\n    def ", start + 10)
        wait_method = APP[start:end]
        self.assertIn('win = tk.Toplevel(self)', wait_method)
        self.assertIn('win.title("Cambiador · Espera de generación")', wait_method)
        self.assertIn('win.geometry("390x155")', wait_method)
        self.assertIn('win.resizable(False, False)', wait_method)
        self.assertIn('Esperando a que termines de generar la imagen…', wait_method)
        self.assertIn('state = {"seconds": 60}', wait_method)
        self.assertIn('timer_label.configure(text=f"{seconds:02d} s")', wait_method)
        self.assertIn('progress.configure(value=seconds)', wait_method)
        self.assertIn('Tiempo orientativo', wait_method)
        self.assertIn('win.after(1000, tick)', wait_method)
        self.assertIn('win.grab_set()', wait_method)
        self.assertIn('¿Quieres guardar el diseño generado?', wait_method)
        self.assertLess(wait_method.index('def show_question():'), wait_method.index('def show_personalization():'))
        self.assertLess(wait_method.index('def show_personalization():'), wait_method.index('self.save_current_design()'))

    def test_base_hair_fall_direction_and_shape_are_preserved_when_unchanged(self):
        self.assertIn("ORIGEN DEL CABELLO:", PROMPTS)
        self.assertIn("reproduce fiel y exactamente el cabello de la fotografía BASE", PROMPTS)
        self.assertIn("caída natural, dirección, orientación", PROMPTS)
        self.assertIn("No inventes, rediseñes, reorganices, espejes, voltees, inviertas", PROMPTS)

    def test_hair_reference_preserves_parting_side_and_fall_direction(self):
        rules = "\\n".join(PromptMixin.fidelity_lines_es(include_global_overrides=False))
        for phrase in (
            "posición de la raya",
            "el lado hacia el que se abre",
            "la dirección en que cae cada sección",
            "distribución y asimetría de los mechones",
            "por delante o por detrás de cada hombro",
            "no espejes, inviertas, centres la raya",
            "sin alterar la geometría, raya, dirección de caída",
        ):
            self.assertIn(phrase, rules)

    def test_first_generation_hair_reference_maps_each_visible_front_and_back_lock(self):
        start = PROMPTS.index('hair_detail = "REFERENCIA PEINADO')
        end = PROMPTS.index('\n        if hair_color ==', start)
        first_hair_instruction = PROMPTS[start:end]
        for phrase in (
            "MAPA OBLIGATORIO DE CAÍDA Y SUPERPOSICIÓN DESDE ESTA PRIMERA GENERACIÓN",
            "qué mechones pasan por delante de cada hombro",
            "cuáles quedan por detrás de los hombros",
            "qué mechones finos o cortos enmarcan cada sien y mejilla",
            "un mechón que pasa por delante no puede recolocarse detrás del hombro",
            "No fuerces que el cabello caiga por delante de ambos hombros ni por detrás",
            "La pose de BASE solo determina cómo adaptar la unión del cabello",
            "las guías aisladas de cabello son complementarias",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, first_hair_instruction)

    def test_hair_reference_keeps_exact_spatial_trajectory_of_tied_styles(self):
        rules = "\\n".join(PromptMixin.fidelity_lines_es())
        for phrase in (
            "TRAYECTORIA ESPACIAL DEL PEINADO",
            "punto exacto donde nace o se sujeta",
            "recorrido completo",
            "por delante o por detrás de cada hombro",
            "Izquierda y derecha corresponden siempre a la persona",
            "compara de nuevo la raíz, el recorrido",
        ):
            self.assertIn(phrase, rules)

    def test_pose_reference_is_checked_by_individual_anatomical_anchors(self):
        rules = "\\n".join(PromptMixin.fidelity_lines_es())
        for phrase in (
            "VERIFICACIÓN DE POSE POR PUNTOS ANATÓMICOS",
            "línea de hombros",
            "orientación de la pelvis",
            "orientación de las palmas y los dedos",
            "no deduzcas la pose a partir de ropa, peinado, accesorios o fondo",
        ):
            self.assertIn(phrase, rules)

    def test_initial_settings_include_persisted_default_mono_selectors(self):
        start = APP.index("    def open_initial_settings(")
        end = APP.index("\n    def clear_all(", start)
        settings = APP[start:end]
        self.assertIn('text="Tipo de mono predeterminado:"', settings)
        self.assertIn('text="Color de mono predeterminado:"', settings)
        self.assertIn('candidate["vestido_tipo_mono"] = mono_type_var.get()', settings)
        self.assertIn('candidate["vestido_color_chroma"] = mono_color_var.get()', settings)

    def test_header_uses_requested_branding_in_original_title_position(self):
        self.assertIn('title = ttk.Label(top, text="CAMBIADOR, by VickIA"', APP)

    def test_vickia_preparation_is_separate_and_normal_flow_has_no_vickia(self):
        start = APP.index("    def _copy_clothed_base_two_step(")
        end = APP.index("    def _copy_instructions_single(", start)
        method = APP[start:end]
        self.assertIn("INCORPORAR A LA PERSONA BASE EN EL PUESTO VACÍO", method)
        self.assertIn("VickIA desaparece del proceso", method)
        self.assertIn("NO adjuntes su resultado al flujo normal", method)
        normal_start = method.index("for index, (normal_prompt, order)")
        normal_end = method.index("\n        except Exception as e:", normal_start)
        normal_flow = method[normal_start:normal_end]
        self.assertNotIn("Escenario_preparacion.jpg", normal_flow)
        self.assertNotIn("VickIA", normal_flow)
        self.assertIn('phase_dir / "original.jpg"', normal_flow)

    def test_prompt_builder_uses_one_unified_detailed_source(self):
        start = PROMPTS.index("def build_prompt(self):")
        end = PROMPTS.index("def build_prompts_two_phase(", start)
        common_builder = PROMPTS[start:end]
        self.assertIn('self.prompt_style_var.set("Único")', common_builder)
        self.assertIn("prompt, order = self.build_prompt_detailed()", common_builder)
        self.assertNotIn('startswith("Breve")', common_builder)
        self.assertNotIn("CHANGE EXCLUSION RULE", common_builder)
        self.assertNotIn("REGLA DE EXCLUSIÓN CAMBIOS", common_builder)
        detailed_start = PROMPTS.index("def build_prompt_detailed(self):")
        self.assertIn("REGLA CAMBIOS INVERSA — PRIORIDAD OBLIGATORIA PARA TODOS LOS CONTROLES", PROMPTS[detailed_start:])

    def test_detailed_prompt_contains_inverse_rule_for_every_control(self):
        start = PROMPTS.index("def build_prompt_detailed(self):")
        detailed_prompt = PROMPTS[start:]
        self.assertIn("REGLA CAMBIOS INVERSA — PRIORIDAD OBLIGATORIA PARA TODOS LOS CONTROLES", detailed_prompt)
        self.assertIn("EXCLÚYELA DE LA FOTO BASE", detailed_prompt)
        self.assertIn("no examines, describas, memorices, compares", detailed_prompt)
        self.assertIn("La característica modificada nunca debe recuperarse de BASE", detailed_prompt)

    def test_multi_phase_builder_uses_dynamic_handoff_instruction(self):
        self.assertIn(
            "multi_phase_flow_instruction(part_number, len(chunks), language=language)",
            PROMPTS,
        )

    def test_background_reference_always_overrides_pose_background_and_scene_composition(self):
        self.assertNotIn("it controls BODY POSTURE ONLY", PROMPTS)
        self.assertNotIn("FONDO is authoritative for the complete scene", PROMPTS)
        self.assertIn("FONDO controla de forma exclusiva y prioritaria el escenario completo", PROMPTS)
        self.assertIn("POSE aporta únicamente la postura corporal", PROMPTS)
        self.assertNotIn("Never copy any part of pose.jpg's background", PROMPTS)
        self.assertIn("No copies ninguna parte del fondo de pose.jpg", PROMPTS)
        self.assertNotIn("POSE Y COMPOSICIÓN", PROMPTS)
        self.assertNotIn("pose.jpg aporta la postura, encuadre y composición", PROMPTS)

    def test_unified_prompt_contains_background_and_pose_fallbacks(self):
        start = PROMPTS.index("def build_prompt(self):")
        end = PROMPTS.index("def build_prompts_two_phase(", start)
        common_builder = PROMPTS[start:end]
        self.assertIn("AUTORIDAD DE POSTURA Y ESCENA", common_builder)
        self.assertIn("Si no hay POSE, puede utilizarse la postura de la persona principal de FONDO", common_builder)
        self.assertIn("FONDO define el escenario, los objetos, la iluminación", common_builder)
        self.assertIn("POSE no cambia esos elementos", common_builder)
        self.assertIn("conserva la postura de BASE", common_builder)


    def test_active_prompt_generation_uses_only_the_spanish_style_path(self):
        start = PROMPTS.index("def build_prompt(self):")
        end = PROMPTS.index("def build_prompts_two_phase(", start)
        builder = PROMPTS[start:end]
        self.assertNotIn("english = False", builder)
        self.assertNotIn("if english:", builder)
        self.assertNotIn("elif english:", builder)
        self.assertIn("prompt, order = self.build_prompt_detailed()", builder)
        detailed = PROMPTS[PROMPTS.index("def build_prompt_detailed(self):"):]
        nails = PROMPTS[PROMPTS.index("def build_prompt_nails(self):"):]
        self.assertIn("lines.append(self.image_style_prompt_line())", detailed)
        self.assertIn("lines.append(self.image_style_prompt_line())", nails)
        self.assertIn('if self.selected_image_style() == "Funko":', PROMPTS)
        self.assertIn("return self.image_style_line_en()", PROMPTS)
        self.assertNotIn("lines.append(self.image_style_line_en())", detailed)
        self.assertNotIn("lines.append(self.image_style_line_en())", nails)

    def test_generation_packages_attach_one_master_manual_without_embedding_it_in_message(self):
        self.assertIn("def write_general_visual_rules_files(self, target_dir, include_vickia=False):", PROMPTS)
        self.assertIn('"Manual_PERSONA.txt"', PROMPTS)
        self.assertNotIn('"Complemento_Integridad_Visual.txt"', APP)
        self.assertIn("self.write_general_visual_rules_files(phase_dir)", APP)
        self.assertIn("self.write_general_visual_rules_files(preparation_dir, include_vickia=is_vestido)", APP)
        self.assertIn("self.write_general_visual_rules_files(package_dir)", APP)
        self.assertIn('phase_dir / "Manual_PERSONA.txt"', APP)
        self.assertIn('package_dir / "Manual_PERSONA.txt"', APP)
        self.assertIn("LECTURA OBLIGATORIA DEL MANUAL MAESTRO PERSONA", PROMPTS)
        self.assertNotIn("INICIO ÍNTEGRO DE LOS DOCUMENTOS MAESTROS", PROMPTS)

    def test_persona_base_loading_has_no_type_question(self):
        self.assertNotIn("_ask_base_type", VIEWS)
        self.assertNotIn("def choose_normal_photo_mode(", APP)
        self.assertIn("def _apply_persona_base_mode(self, image):", VIEWS)
        self.assertIn('("base", "1. PERSONA")', (ROOT / "cambiador" / "constantes.py").read_text(encoding="utf-8"))
        self.assertIn("Copiar PERSONA — preparación", APP)
        self.assertIn("Copiar PERSONA — preparación chroma (", APP)
        self.assertIn("Copiar PERSONA — paso previo VickIA (", APP)
        self.assertNotIn("Copiar transformación con Vestidor", APP)
        self.assertNotIn("«Preparación chroma»", APP)

    def test_vickia_mode_is_asked_at_generation_and_no_skips_preparation(self):
        start = APP.index("    def copy_instructions(self):")
        end = APP.index("\n    def _copy_instructions_split(", start)
        generation = APP[start:end]
        self.assertIn('"Modo VickIA?"', generation)
        self.assertIn('if not getattr(self, "_skip_vickia_preparation", False):', generation)
        self.assertIn('return self._copy_clothed_base_two_step(references)', generation)
        generator = PROMPTS[PROMPTS.index("def build_prompt_detailed(self):"):]
        self.assertIn('if not getattr(self, "_skip_vickia_preparation", False):', generator)
        self.assertNotIn("MODO MONO — BASE SIN MONO CHROMA", PROMPTS)
        self.assertIn("DESCRIPCIÓN DE LA BASE INDICADA POR EL USUARIO", PROMPTS)
        self.assertNotIn("Sustituye únicamente la ropa correspondiente", PROMPTS)
        self.assertNotIn("Sustituye exclusivamente la prenda o las prendas de la BASE", PROMPTS)
        self.assertIn("MODO VICKIA / MODO NORMAL", BUILD_WORKFLOW)
        self.assertNotIn("BASE no lleva mono chroma", BUILD_WORKFLOW)
        self.assertNotIn("MODO MONO", BUILD_WORKFLOW)

    def test_nail_references_remain_a_normal_category_without_a_base_nails_mode(self):
        self.assertIn('("unas_manos", "unas_pies")', PROMPTS)
        self.assertIn('if self._is_persona_nail_only_request():', PROMPTS)
        self.assertNotIn('base_description.lower() == "solo uñas"', APP)
        self.assertNotIn('base_description.lower() == "solo uñas"', PROMPTS)
        self.assertNotIn('elif mode == "solo uñas":', PROMPTS)
        self.assertIn('UÑAS aporta uñas,', PROMPTS)
        self.assertIn('category_rule("UÑAS DE MANOS", "unas_manos"', PROMPTS)
        self.assertIn('category_rule("UÑAS DE PIES", "unas_pies"', PROMPTS)
        self.assertIn("def _is_persona_hair_only_request(self):", PROMPTS)
        self.assertIn("hair_mode = (", APP)
        self.assertIn("if not getattr(self, \"_skip_vickia_preparation\", False):", APP)
        self.assertIn("return self._copy_clothed_base_two_step(references)", APP)
        self.assertNotIn("and not hair_mode", APP)

    def test_all_attachment_checks_use_the_single_manual_and_enforce_ten_file_limit(self):
        self.assertIn("attached_files = len(order) + (3 if index == 0 else 2)", APP)
        self.assertIn("if len(files) > 10:", APP)
        self.assertIn("if len(files) != len(set(files)):", APP)


    def test_full_prompt_uses_one_global_exclusion_source(self):
        full_rules = PromptMixin.fidelity_lines_es()
        detailed_rules = PromptMixin.fidelity_lines_es(include_global_overrides=False)
        redundant_prefixes = (
            "CONSERVACIÓN DE LA POSE BASE —",
            "FIDELIDAD ABSOLUTA DEL FONDO:",
            "FIDELIDAD ABSOLUTA DE LA REFERENCIA FOTOGRÁFICA POSE:",
            "VERIFICACIÓN INDIVIDUAL DE CADA MODIFICADOR —",
        )
        for prefix in redundant_prefixes:
            with self.subTest(prefix=prefix):
                self.assertTrue(any(line.startswith(prefix) for line in full_rules))
                self.assertFalse(any(line.startswith(prefix) for line in detailed_rules))
        self.assertTrue(any(line.startswith("ORIGEN DEL CABELLO:") for line in detailed_rules))
        self.assertTrue(any(line.startswith("LATERALIDAD DE LA POSE:") for line in detailed_rules))
        self.assertTrue(any(line.startswith("EXCLUSIVIDAD ABSOLUTA DE CADA REFERENCIA:") for line in full_rules))
        self.assertTrue(any(line.startswith("EXCLUSIVIDAD ABSOLUTA DE CADA REFERENCIA:") for line in detailed_rules))
        start = PROMPTS.index("def build_prompt_detailed(self):")
        detailed_source = PROMPTS[start:]
        self.assertIn("lines.extend(self.fidelity_lines_es(include_global_overrides=False))", detailed_source)
        self.assertNotIn("secondary_inspiration_line_es()", detailed_source)
        self.assertNotIn("secondary_inspiration_line_en()", PROMPTS)

    def test_unselected_hand_and_foot_nails_are_preserved_from_base(self):
        rules = "\\n".join(PromptMixin.fidelity_lines_es(include_global_overrides=False))
        for phrase in (
            "CONSERVACIÓN DE UÑAS ORIGINALES DE BASE",
            "UÑAS DE MANOS no está seleccionada",
            "uñas originales de ambas manos",
            "UÑAS DE PIES",
            "uñas originales de la otra",
            "No las elimines, ocultes, simplifiques",
        ):
            self.assertIn(phrase, rules)
        self.assertIn("uñas originales de esa zona siguen presentes e intactas", PROMPTS)

    def test_hair_reference_cannot_change_base_face_or_body_anatomy(self):
        rules = "\\n".join(PromptMixin.fidelity_lines_es(include_global_overrides=False))
        for phrase in (
            "ANATOMÍA CORPORAL DE BASE — INALTERABLE SALVO CAMBIO EXPRESO",
            "longitudes, anchuras, articulaciones",
            "Una referencia POSE puede cambiar exclusivamente la postura y orientación",
        ):
            self.assertIn(phrase, rules)
        for phrase in (
            "contorno y forma de la cara",
            "proporciones y distancias entre los ojos",
            "pómulos, mandíbula, mentón y orejas",
            "Mantén la expresión de BASE salvo que el usuario haya seleccionado expresamente",
            "La referencia PEINADO aporta exclusivamente el cabello",
        ):
            self.assertIn(phrase, PROMPTS)

    def test_all_anatomy_and_physical_traits_are_exclusive_to_base(self):
        rules = "\\n".join(PromptMixin.fidelity_lines_es(include_global_overrides=False))
        for phrase in (
            "AUTORIDAD DE IDENTIDAD Y ANATOMÍA",
            "BASE aporta la identidad, la apariencia física y las proporciones",
            "POSE y la persona principal de FONDO pueden aportar únicamente la configuración espacial",
            "no definen cara, piel, complexión ni anatomía",
            "configuración espacial de la postura",
            "Los únicos cambios corporales adicionales son los modificadores seleccionados",
        ):
            self.assertIn(phrase, rules)

    def test_pose_reference_and_background_pose_fallback_copy_only_spatial_pose(self):
        rules = "\\n".join(PromptMixin.fidelity_lines_es(include_global_overrides=False))
        required = (
            "POSTURA Y APARIENCIA — FUENTES SEPARADAS",
            "POSE aporta la orientación del torso, articulaciones, extremidades",
            "Si no existe POSE, puede utilizarse únicamente la configuración espacial",
            "de la persona principal de FONDO",
            "Adapta esa postura a la anatomía e identidad de BASE",
            "No transfieras de esas personas facciones, expresión, mirada, piel",
        )
        for phrase in required:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, rules)
        start = PROMPTS.index("AUTORIDAD DE POSTURA Y ESCENA")
        end = PROMPTS.index("BLOQUEO DEL CABELLO ORIGINAL DE BASE", start)
        final_authority = PROMPTS[start:end]
        for phrase in (
            "POSE, cuando existe, define únicamente la configuración espacial de la postura",
            "Adapta la postura a la anatomía propia de BASE",
            "La identidad, el rostro, la expresión, la mirada, la piel y la anatomía proceden de BASE",
        ):
            self.assertIn(phrase, final_authority)

    def test_base_nails_are_kept_when_their_zone_was_not_explicitly_changed(self):
        rules = "\\n".join(PromptMixin.fidelity_lines_es(include_global_overrides=False))
        for phrase in (
            "CONSERVACIÓN REFORZADA DE UÑAS DE BASE — SI EXISTEN Y NO SE HA PEDIDO CAMBIARLAS",
            "si BASE muestra uñas en manos o pies",
            "conserva esas uñas originales de BASE",
            "aunque la postura cambie",
            "No las borres, ocultes, acortes, simplifiques",
            "sustituyas por uñas de POSE, FONDO u otra referencia",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, rules)
        self.assertIn("UÑAS DE BASE: si BASE muestra uñas", PROMPTS)



    def test_skin_chromatic_identity_is_global_and_pose_only_edits_do_not_darkens(self):
        rules = "\\n".join(PromptMixin.fidelity_lines_es(include_global_overrides=False))
        for phrase in (
            "CONSERVACIÓN CROMÁTICA DE LA PIEL — PRIORIDAD PERMANENTE EN TODAS LAS GENERACIONES",
            "cambiar pose, encuadre, fondo, iluminación, ropa",
            "oscurecimiento global",
            "nivel tonal medio reconocible",
            "no debe utilizarse para justificar que toda la piel quede más oscura",
            "Si la edición solo cambia pose, postura, encuadre o escena",
            "aunque sea pequeña",
        ):
            self.assertIn(phrase, rules)

    def test_base_skin_tone_is_extrapolated_across_all_visible_skin_without_lighting_tint(self):
        rules = "\\n".join(PromptMixin.fidelity_lines_es(include_global_overrides=False))
        required = (
            "REGLA GLOBAL DE CONSERVACIÓN CROMÁTICA DE LA PIEL",
            "la fotografía BASE original es la autoridad exclusiva del tono, subtono y nivel de pigmentación",
            "piel_base.jpg refuerza esa misma información cromática",
            "Extiende esa misma pigmentación a TODAS las zonas de piel",
            "SEPARACIÓN ENTRE PIGMENTACIÓN E ILUMINACIÓN",
            "no puede cambiar la pigmentación ni desplazar el tono medio de la piel",
            "comprueba especialmente que no haya una desviación global",
            "Ninguna referencia secundaria ni condición ambiental",
        )
        for phrase in required:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, rules)

    def test_background_expansion_keeps_base_lighting_without_importing_background_skin_tint(self):
        rules = "\\n".join(PromptMixin.fidelity_lines_es(include_global_overrides=False))
        for phrase in (
            "REGLA ESPECÍFICA DE FONDO Y CONTINUIDAD DE ILUMINACIÓN",
            "Si FONDO se utiliza para ampliar el encuadre de BASE dentro de la misma escena",
            "conserva la iluminación, la exposición y el balance de blancos neutros de BASE",
            "ni transfieras automáticamente su dominante cálida, oscura o coloreada",
            "sin importar su identidad ni su pigmentación",
            "Si FONDO representa expresamente otra escena",
            "conserva siempre el tono y subtono naturales de la piel de BASE",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, rules)

    def test_background_prompt_ignores_warm_anonymized_placeholder_and_preserves_base_light(self):
        for phrase in (
            "NO las transfieras automáticamente a la persona BASE",
            "misma escena o del mismo lugar",
            "conserva la iluminación, exposición y balance de blancos de BASE",
            "ni copies su dominante cálida, oscura o coloreada, ni su tipo o dirección de luz",
            "La zona difuminada o anonimizada que cubre a la persona original es un recurso técnico artificial",
            "ignora por completo su color, dominante, luminosidad y textura",
            "nunca la utilices como referencia cromática, de iluminación ni de piel",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, PROMPTS)

    def test_1_90_version_is_consistent_across_app_and_package_metadata(self):
        self.assertRegex(VERSION_SOURCE, r'APP_VERSION = "1\.90c"')
        self.assertIn('os.environ.setdefault("CAMBIADOR_APP_VERSION", "1.90c")', APP)
        self.assertIn("1.90c", VERSION_INFO)
        self.assertIn("prodvers=(1, 90, 3, 0)", VERSION_INFO)
        self.assertIn("cambiador-1.90", BUILD_WORKFLOW_187)
        self.assertIn("Cambiador 1.90", BUILD_WORKFLOW_187)
        self.assertNotIn("1.83f", BUILD_WORKFLOW_187)
        self.assertNotIn("(PRUEBA)", BUILD_WORKFLOW_187)


    def test_nail_specific_prompt_is_internal_and_not_a_base_photo_mode(self):
        start = PROMPTS.index("def build_prompt_nails(self):")
        end = PROMPTS.index("def build_prompt_detailed(self):", start)
        nail_source = PROMPTS[start:end]
        self.assertIn("ALCANCE DE LA EDICIÓN DE UÑAS", nail_source)
        self.assertIn("FUENTES INDEPENDIENTES", nail_source)
        self.assertIn("COMPROBACIÓN FINAL OBLIGATORIA DE ANATOMÍA Y UÑAS", nail_source)
        self.assertNotIn("MODO SOLO UÑAS", nail_source)
        detailed_source = PROMPTS[end:]
        self.assertNotIn('if self.base_is_normal and self.base_description.lower() == "solo uñas":', detailed_source)
        self.assertIn("if self._is_persona_nail_only_request():", PROMPTS)


    def test_generic_image_instruction_does_not_conflict_with_dynamic_phases(self):
        tool_instruction = PromptMixin.image_tool_line()
        phase_instruction = multi_phase_flow_instruction(1, 2)
        self.assertIn("UNA SOLA IMAGEN PARA ESTA FASE", tool_instruction)
        self.assertIn("referencias adjuntas que correspondan a esta fase", tool_instruction)
        self.assertNotIn("todas las referencias disponibles", tool_instruction.lower())
        self.assertNotIn("AISLAMIENTO ESTRICTO DE REFERENCIAS", tool_instruction)
        self.assertNotIn("No dividas el trabajo", tool_instruction)
        self.assertNotIn("no solicites una segunda generación", tool_instruction.lower())
        self.assertIn("FLUJO OBLIGATORIO DE DOS PARTES", phase_instruction.upper())
        self.assertIn("Pégame ahora la parte 2", phase_instruction)

    def test_scene_pose_and_chroma_authority_are_not_repeated_in_inverse_rule(self):
        start = PROMPTS.index("REGLA CAMBIOS INVERSA")
        end = PROMPTS.index("Repite esta comprobación", start)
        inverse_rule = PROMPTS[start:end]
        self.assertIn("EXCLÚYELA DE LA FOTO BASE", inverse_rule)
        self.assertIn("Una referencia solo aporta la característica de su propia categoría", inverse_rule)
        self.assertNotIn('"FONDO:', inverse_rule)
        self.assertNotIn('"POSE:', inverse_rule)
        self.assertNotIn('"MODO MONO:', inverse_rule)
        self.assertIn("AUTORIDAD DE POSTURA Y ESCENA", PROMPTS)
        self.assertIn("ELIMINACIÓN DEL CHROMA", PROMPTS)


    def test_vickia_hair_and_nail_references_are_shown_in_scene_tablet_without_early_application(self):
        start = APP.index("            # Mostrar en la tablet/libro únicamente las referencias propias del escenario.")
        end = APP.index("\n        else:\n            preparation_prompt =", start)
        presentation = APP[start:end]
        self.assertIn('if scene == "Peluquería":', presentation)
        self.assertIn('presentation_reference_names = {"peinado.jpg"}', presentation)
        self.assertIn('elif scene == "Uñas":', presentation)
        self.assertIn('{"uñas_manos.jpg", "uñas_pies.jpg"}', presentation)
        self.assertIn("Muestra esta fotografía exacta", presentation)
        self.assertIn("Muestra todas las fotografías seleccionadas", presentation)
        self.assertIn("NO apliques el peinado", presentation)
        self.assertIn("NO apliques los diseños", presentation)
        self.assertIn("preparation_order.extend(presentation_references)", presentation)
        self.assertIn('else:\n                presentation_reference_names = set()', presentation)


if __name__ == "__main__":
    unittest.main()
