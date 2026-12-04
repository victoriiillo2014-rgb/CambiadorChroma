from .constantes import *

from pathlib import Path
from tkinter import filedialog, messagebox, colorchooser
from PIL import Image, ImageOps

"""Generación de instrucciones y descripciones para la edición de imágenes."""

class PromptMixin:
    @staticmethod
    def _join_bits(pairs):
        """Une «etiqueta: valor» para los selectores que no están en Automático."""
        return "; ".join(f"{label}: {value.lower()}" for label, value in pairs if value and value != AUTO)

    @staticmethod
    def image_tool_line():
        """Ordena editar las imágenes adjuntas, no redactar otro prompt."""
        return ("ORDEN DIRECTA: REALIZA AHORA LA EDICIÓN DE TODAS LAS FOTOGRAFÍAS ADJUNTAS EN UNA SOLA GENERACIÓN Y DEVUELVE UNA ÚNICA IMAGEN FINAL. "
                "La fotografía BASE y TODAS las referencias disponibles deben analizarse y aplicarse conjuntamente en esta misma petición. "
                "Cada referencia tiene una función exclusiva indicada por su nombre y por la lista de este mensaje; no mezcles sus categorías ni sus identidades. "
                "No dividas el trabajo en parte 1 y parte 2, no generes resultados intermedios y no solicites una segunda generación. "
                "No me redactes otro prompt ni me expliques cómo hacerlo. Usa la herramienta de edición/generación de imágenes disponible en esta conversación. "
                "La primera fotografía adjunta es la BASE y los demás archivos son referencias por categoría. Si no puedes ver las fotografías "
                "adjuntas, dilo claramente y pide que se adjunten; nunca finjas haberlas recibido ni sustituyas la edición por una propuesta de redactar un prompt.")

    def output_format_line(self):
        """Pide el formato de entrega. JPEG siempre comprime algo: calidad 100 % es lo más cercano a «sin comprimir»."""
        if self.output_format_var.get().startswith("PNG"):
            return ("FORMATO DE ENTREGA: entrega el resultado como archivo PNG (.png) sin pérdida de calidad, "
                    "sin marcas de agua y sin reducir la resolución. Si el sistema no permite elegir el formato, "
                    "ofrece el archivo en la mayor calidad disponible.")
        return ("FORMATO DE ENTREGA: entrega el resultado como archivo JPEG (.jpg) con la calidad máxima posible "
                "(calidad 100 %), sin compresión adicional, sin submuestreo de croma (4:4:4), sin marcas de agua "
                "y sin reducir la resolución. Si el sistema no permite elegir el formato, ofrece el archivo en "
                "la mayor calidad disponible.")

    @staticmethod
    def makeup_reference_instruction_en(category):
        instructions = {
            "Facial completo": "Reproduce the complete visible makeup as one coherent design: complexion/base, concealer, contour, bronzer, highlighter, blush, eyeshadow colors and combinations, gradients, eyeliner, mascara, cosmetic lashes, brows, lips, artistic makeup, drawings, face paint, decorative gems, stickers, pearls, glitter and crystals. Match the actual colors, shapes, strokes, textures, finishes, intensity and placement. This full-face reference is exclusive and must not be combined with partial makeup references.",
            "Rostro": "Use this image ONLY for skin/complexion cosmetics: foundation, coverage, concealer, contour, bronzer, highlighter, blush, their colors, placement, blending, intensity, texture and finish. Do not take eye makeup, eyebrow styling or lip makeup from this image.",
            "Ojos": "Use this image ONLY for eye-area cosmetics: eyeshadow colors, combinations and gradients, eyeliner and strokes, mascara, cosmetic lash appearance, cosmetic brow definition, textures and finishes. Do not change eye anatomy, eye shape, size, spacing, position, eyelids or natural iris color.",
            "Labios": "Use this image ONLY for lip cosmetics: lipstick color, lip liner, gloss, matte/satin/shiny finish, texture, intensity and color placement. Do not change the BASE person's lip shape, size, contour or volume.",
        }
        return instructions.get(
            category,
            "Use this image only for the cosmetic element named by its selected category. Identify its visible colors, shape, finish, intensity and placement, and apply them only to that corresponding facial area. Do not alter unrelated areas.",
        )

    @staticmethod
    def makeup_reference_instruction_es(category):
        instructions = {
            "Facial completo": "Reproduce el maquillaje integral visible como un único diseño coherente: base y tratamiento de piel, correctores, contorno, bronceador, iluminador, colorete, colores y combinaciones de sombras, degradados, delineado, máscara, pestañas cosméticas, cejas, labios, maquillaje artístico, dibujos, pintura facial y decoraciones como pedrería, adhesivos, perlas, purpurina y cristales. Respeta los colores, formas, trazos, texturas, acabados, intensidad y colocación reales. Esta referencia de rostro completo es exclusiva y no debe combinarse con referencias parciales.",
            "Rostro": "Utiliza esta imagen ÚNICAMENTE para cosméticos de piel y tez: base, cobertura, correctores, contorno, bronceador, iluminador, colorete, sus colores, colocación, difuminado, intensidad, textura y acabado. No extraigas de esta imagen maquillaje de ojos, diseño cosmético de cejas ni maquillaje de labios.",
            "Ojos": "Utiliza esta imagen ÚNICAMENTE para cosméticos de la zona de ojos: colores, combinaciones y degradados de sombras, delineado y trazos, máscara, aspecto cosmético de pestañas, definición cosmética de cejas, texturas y acabados. No cambies la anatomía, forma, tamaño, separación ni posición de los ojos, los párpados o el color natural del iris.",
            "Labios": "Utiliza esta imagen ÚNICAMENTE para cosméticos de labios: color de pintalabios, perfilado, brillo, acabado mate/satinado/brillante, textura, intensidad y distribución del color. No cambies la forma, tamaño, contorno ni volumen de los labios de la persona BASE.",
        }
        return instructions.get(
            category,
            "Utiliza esta imagen únicamente para el elemento cosmético indicado por su categoría. Identifica sus colores, forma, acabado, intensidad y colocación visibles y aplícalos solo en la zona facial correspondiente. No alteres zonas no relacionadas.",
        )

    def hair_description(self):
        return self._join_bits([
            ("flequillo", self.bangs_var.get()),
            ("peinado", self.hairstyle_var.get()),
            ("longitud del cabello", self.hair_length_var.get()),
        ])

    def nail_description(self):
        return self._join_bits([
            ("longitud de las uñas", self.nail_length_var.get()),
            ("forma de las uñas", self.nail_shape_var.get()),
            ("acabado de las uñas", self.nail_finish_var.get()),
        ])

    def clothing_description(self):
        return self._join_bits([
            ("largo de la prenda", self.garment_length_var.get()),
            ("mangas", self.sleeves_var.get()),
        ])

    def expression_reference_key(self):
        """Elige una referencia no base: primero Pose y después cualquier otra foto disponible."""
        if self.slots["pose"].image is not None:
            return "pose"
        for key in ("ropa", "parte_arriba", "parte_abajo", "peinado", "unas_manos", "unas_pies",
                    "fondo", "calzado"):
            if self.slots[key].image is not None:
                return key
        return None

    def selected_expression_imports(self):
        """Devuelve las importaciones faciales activadas, sin incluir nunca la foto BASE."""
        return [
            key for key in (
                "importar_sonrisa", "importar_mirada", "importar_inclinacion_actitud",
                "importar_cejas", "importar_apertura_ojos", "importar_mejillas",
            ) if self.check_vars[key].get()
        ]

    @staticmethod
    def expression_import_lines_en(number, filename, selected):
        descriptions = {
            "importar_sonrisa": "- SMILE EXPRESSION: take ONLY the muscular gesture and overall expression of smiling (how the smile is expressed and the degree of mouth opening). Do NOT copy or change the BASE person's lips, teeth, mouth shape, mouth size or identity.",
            "importar_mirada": "- GAZE: transfer ONLY the direction and focus of the gaze and its expressive quality. Do NOT copy the reference person's eyes, eye shape, iris, color or identity; do not override the separate eye-openness setting.",
            "importar_inclinacion_actitud": "- HEAD TILT AND ATTITUDE: transfer the visible head inclination and general demeanor (relaxed, serious, casual, posed, etc.) only. Do not copy the reference person's identity, anatomy or facial features, and do not replace the separately specified body pose.",
            "importar_cejas": "- EYEBROW EXPRESSION: transfer ONLY the expressive movement/position of the brows (raised, relaxed or slightly furrowed). Do NOT copy their shape, thickness, color, grooming or design.",
            "importar_apertura_ojos": "- EYE OPENNESS: transfer ONLY the degree of eye opening (open, partly closed or closed), without copying eye shape, size, iris or identity. CRITICAL GLASSES RULE: if the BASE photo shows glasses, preserve those exact glasses. Never remove, replace, move or distort them; adapt the eye edit naturally behind the existing lenses.",
            "importar_mejillas": "- CHEEK EXPRESSION: transfer ONLY the expressive cheek movement (for example, cheeks lifting with a smile or relaxing), not cheekbone shape, facial structure, volume or identity.",
        }
        lines = [f"FACIAL EXPRESSION REFERENCE: use image {number} ({filename}) as the source only for the enabled expression details below. The BASE photo is NEVER an expression source. Use the reference only if the relevant face area is clearly visible; otherwise preserve the BASE expression and do not invent details."]
        lines.extend(descriptions[key] for key in selected)
        lines.append("STRICT LIMIT: transfer only the selected expression gestures. Preserve the BASE person's identity, facial structure and all unselected facial features.")
        return lines

    @staticmethod
    def expression_import_lines_es(number, filename, selected):
        descriptions = {
            "importar_sonrisa": "- IMPORTAR SONRISA: toma ÚNICAMENTE el gesto muscular y la expresión general de sonreír (cómo se manifiesta la sonrisa y cuánto se abre la boca). NO copies ni modifiques los labios, los dientes, la forma o el tamaño de la boca de la persona BASE.",
            "importar_mirada": "- IMPORTAR MIRADA: traslada ÚNICAMENTE la dirección y el foco de la mirada y su cualidad expresiva. NO copies los ojos, su forma, iris, color ni identidad de la referencia; tampoco sustituyas el ajuste independiente de apertura de ojos.",
            "importar_inclinacion_actitud": "- IMPORTAR INCLINACIÓN Y ACTITUD: traslada la inclinación visible de la cabeza y la actitud general (relajada, seria, desenfadada, posada, etc.). No copies la identidad, anatomía ni rasgos faciales de la referencia, ni sustituyas la pose corporal indicada por separado.",
            "importar_cejas": "- IMPORTAR EXPRESIÓN DE CEJAS: traslada ÚNICAMENTE el gesto o movimiento expresivo de las cejas (levantadas, relajadas o ligeramente fruncidas). NO copies su forma, grosor, color, depilado ni diseño.",
            "importar_apertura_ojos": "- IMPORTAR APERTURA DE OJOS: traslada ÚNICAMENTE el grado de apertura (abiertos, entrecerrados o cerrados), sin copiar la forma, tamaño, iris ni identidad de los ojos. REGLA OBLIGATORIA SOBRE GAFAS: si la foto BASE lleva gafas, conserva exactamente esas gafas. Nunca las quites, sustituyas, desplaces ni deformes; adapta el cambio de apertura de ojos detrás de los cristales existentes.",
            "importar_mejillas": "- IMPORTAR EXPRESIÓN DE MEJILLAS: traslada ÚNICAMENTE el movimiento expresivo de las mejillas (por ejemplo, elevadas al sonreír o relajadas), no la forma de los pómulos, estructura facial, volumen ni identidad.",
        }
        lines = [f"REFERENCIA PARA EXPRESIONES FACIALES: utiliza la imagen {number} ({filename}) únicamente como fuente de los gestos activados a continuación. La foto BASE NUNCA puede ser fuente de expresiones. Usa la referencia solo si la zona facial correspondiente se ve con claridad; si no, conserva la expresión de la BASE y no inventes detalles."]
        lines.extend(descriptions[key] for key in selected)
        lines.append("LÍMITE ESTRICTO: transfiere únicamente los gestos expresivos seleccionados. Conserva la identidad, estructura facial y todos los rasgos no seleccionados de la persona BASE.")
        return lines

    def pick_custom_color(self, variable, title):
        """Abre el selector nativo de color y guarda el valor hexadecimal elegido."""
        initial = variable.get().strip() or "#b07a55"
        _rgb, hex_color = colorchooser.askcolor(
            color=initial if initial.startswith("#") else None,
            title=title,
            parent=self,
        )
        if hex_color:
            variable.set(hex_color.upper())

    def update_color_controls(self):
        """Muestra los selectores de color solo cuando son necesarios."""
        if self.hair_color_var.get() == "Personalizado":
            self.hair_picker.grid()
        else:
            self.hair_picker.grid_remove()
        if self.hair_color_var.get() == "Fantasía":
            self.hair_fantasy_frame.grid()
        else:
            self.hair_fantasy_frame.grid_remove()
        # «Personalizado» usa una fotografía de referencia para el tono de piel.
        # El selector hexadecimal se reserva para el color del pelo.
        if self.skin_tone_var.get() == "Personalizado":
            self.skin_ref_frame.grid()
        else:
            self.skin_ref_frame.grid_remove()

    def choose_skin_reference(self):
        path = filedialog.askopenfilename(
            title="Elegir fotografía de referencia para el tono de piel",
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")]
        )
        if not path:
            return
        try:
            img = ImageOps.exif_transpose(Image.open(path))
            img.load()
            self.skin_reference_image = img.convert("RGB")
            self.skin_ref_label.configure(text=Path(path).name[:18])
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir la imagen:\n{e}")

    def update_photo_mode_ui(self):
        """En modo uñas solo quedan activas la base y la referencia de uñas."""
        hand_mode = self.base_is_normal and self.base_description.lower() == "uñas"
        for key, slot in self.slots.items():
            slot.set_enabled(not hand_mode or key in ("base", "unas_manos"))
        # El panel de ropa se sustituyó por Accesorios y las descripciones
        # ahora se integran en «Instrucciones adicionales». No referenciar los
        # antiguos atributos clothing_frame/descriptions_frame.
        panels = (self.body_frame, self.hair_frame, self.skin_frame,
                  self.details_frame, self.accessories_frame)
        if hand_mode:
            self.active_slot = self.slots.get("base")
            for panel in panels:
                panel.grid_remove()
        else:
            for panel in panels:
                panel.grid()
        # En modo uñas quedan visibles el panel de uñas y las instrucciones adicionales.
        # Las demás casillas permanecen visibles pero inactivas; no se borran sus fotos.

    def adjustment_lines(self):
        """Devuelve en español los ajustes corporales y de aspecto seleccionados."""
        out = []
        sizes = {"Pequeño": "pecho pequeño", "Mediano": "pecho mediano", "Grande": "pecho grande"}
        chest = self.chest_var.get()
        if chest in sizes:
            out.append(f"- PECHO: dar a la persona un {sizes[chest]}, de aspecto natural y proporcionado bajo la ropa.")
        figures = {
            "Cintura más marcada": "una cintura más definida y estrecha",
            "Caderas más anchas": "caderas más anchas y llenas",
            "Reloj de arena": "una silueta de reloj de arena, con cintura definida y caderas más llenas",
        }
        figure = self.figure_var.get()
        if figure in figures:
            out.append(f"- FIGURA: conseguir {figures[figure]}, de forma realista y proporcionada.")
        height = self.height_var.get()
        if height == "Más alto/a":
            out.append("- ALTURA: hacer que la persona parezca algo más alta, alargando de forma sutil y anatómicamente creíble las proporciones generales. No deformar cabeza, manos ni extremidades.")
        elif height == "Más bajo/a":
            out.append("- ALTURA: hacer que la persona parezca algo más baja, ajustando de forma sutil y anatómicamente creíble las proporciones generales. No deformar cabeza, manos ni extremidades.")
        build = self.build_var.get()
        build_text = {
            "Más delgado/a": "una complexión más delgada y estilizada, reduciendo volumen corporal de manera natural",
            "Más corpulento/a": "una complexión más corpulenta y voluminosa, con cambios proporcionados en el conjunto del cuerpo",
            "Más musculoso/a": "una complexión más musculosa y definida, sin exageraciones",
        }
        if build in build_text:
            out.append(f"- COMPLEXIÓN: {build_text[build]}.")
        skin = self.skin_tone_var.get()
        if skin == "Más claro":
            out.append("- TONO DE PIEL: aclara ligeramente el tono de piel de la persona de la foto base, manteniendo matices naturales y uniformes.")
        elif skin == "Más oscuro":
            out.append("- TONO DE PIEL: oscurece ligeramente el tono de piel de la persona de la foto base, manteniendo matices naturales y uniformes.")
        elif skin == "Personalizado" and self.skin_reference_image is not None:
            out.append("- TONO DE PIEL: toma únicamente el tono de piel de la fotografía de referencia adicional, adaptándolo de forma natural a la iluminación de la foto base. No copies ningún otro elemento de esa fotografía")
        elif skin == "Personalizado":
            out.append("- TONO DE PIEL: conserva el tono de piel de la foto base porque no se ha seleccionado una fotografía de referencia adicional.")
        elif skin in ("Automático", "Foto base", AUTO) and not self.bare_legs_requested():
            out.append("- TONO DE PIEL AUTOMÁTICO: toma como guía las fotografías de referencia disponibles y las indicaciones seleccionadas en la aplicación. Si hay una indicación explícita de aclarar u oscurecer, respétala. Si no la hay, elige un tono natural y coherente a partir de las referencias, sin copiar la identidad ni los rasgos de sus personas. Si las referencias no aportan información útil sobre el tono, conserva el tono de la foto base")
        has_body_adjustments = bool(out)
        v = self.check_vars
        if v["sin_bulto"].get():
            out.append("- SILUETA: dejar lisa y plana la zona de la entrepierna bajo la ropa, sin bulto visible.")
        if v["sin_vello"].get():
            out.append("- VELLO CORPORAL: eliminar el vello visible de brazos, piernas y demás zonas de piel visibles, manteniendo un aspecto natural.")
        out.append("- VELLO FACIAL (OBLIGATORIO EN TODAS LAS IMÁGENES): rostro completamente afeitado, sin barba, bigote, perilla ni sombra de barba. Mantén una textura de piel realista; no suavices el rostro en exceso.")
        if v["piel_suave"].get():
            out.append("- PIEL: conseguir una piel suave y uniforme, pero realista y con textura natural.")
        if v["maquillaje_natural"].get() and not getattr(self, "makeup_references", []):
            out.append("- MAQUILLAJE NATURAL FEMENINO: aplicar maquillaje femenino suave de diario, con acabado ligero y realista, un toque discreto de colorete, ojos y cejas suavemente definidos y labios con un tono natural. Debe aportar una apariencia femenina sin resultar recargado ni ocultar la textura real de la piel.")
        if v["hombros"].get():
            out.append("- HOMBROS: hacer los hombros ligeramente más estrechos y suaves, manteniendo la anatomía natural.")
        return out

    def bare_legs_requested(self):
        """True solo si hay una referencia superior clasificada como Body y el usuario activa la opción."""
        return (
            self.upper_clothing_var.get() == "Body"
            and self.slots["parte_arriba"].image is not None
            and bool(self.bare_legs_var.get())
        )

    def build_prompt(self):
        """Devuelve el mensaje según el estilo elegido (breve o detallado)."""
        self._save_tattoo_location()
        if self.prompt_style_var.get().startswith("Breve"):
            return self.build_prompt_brief()
        return self.build_prompt_detailed()


    def build_prompts_two_phase(self):
        """Prepara dos prompts encadenados: transformación inicial y acabado final."""
        if self.base_is_normal and self.base_description.lower() == "uñas":
            raise ValueError("El modo de edición exclusiva de uñas conserva su flujo de una sola fase.")

        # Fase 1: ropa, peinado, maquillaje, tono de piel y ajustes corporales.
        # Fase 2: pose/expresión, fondo, calzado, uñas, accesorios y tatuajes.
        phase2_slot_keys = ("unas_manos", "unas_pies", "fondo", "pose", "calzado")
        saved_images = {key: self.slots[key].image for key in phase2_slot_keys}
        saved_accessories = self.accessories
        saved_tattoos = self.tattoos
        expression_keys = (
            "importar_sonrisa", "importar_mirada", "importar_inclinacion_actitud",
            "importar_cejas", "importar_apertura_ojos", "importar_mejillas",
        )
        saved_expressions = {key: self.check_vars[key].get() for key in expression_keys}
        nail_vars = (self.nail_length_var, self.nail_shape_var, self.nail_finish_var)
        saved_nails = [var.get() for var in nail_vars]
        saved_text = {}
        for attr in ("background_text", "pose_text"):
            widget = getattr(self, attr, None)
            if widget is not None:
                saved_text[attr] = widget.get()

        try:
            for key in phase2_slot_keys:
                self.slots[key].image = None
            self.accessories = []
            self.tattoos = []
            for key in expression_keys:
                self.check_vars[key].set(False)
            for var in nail_vars:
                var.set(AUTO)
            for attr in saved_text:
                widget = getattr(self, attr)
                widget.set("")
            prompt1, order1 = self.build_prompt()
        finally:
            # Restaurar inmediatamente todos los controles y referencias originales.
            for key, image in saved_images.items():
                self.slots[key].image = image
            self.accessories = saved_accessories
            self.tattoos = saved_tattoos
            for key, value in saved_expressions.items():
                self.check_vars[key].set(value)
            for var, value in zip(nail_vars, saved_nails):
                var.set(value)
            for attr, value in saved_text.items():
                widget = getattr(self, attr)
                widget.set(value)

        # Sustituir la orden de entrega final del prompt original por una orden de etapa intermedia.
        prompt1_lines = [
            line for line in prompt1.splitlines()
            if not line.startswith("EXECUTE THE EDIT NOW:")
            and not line.startswith("EJECUCIÓN Y ENTREGA:")
        ]
        if not self.prompt_style_var.get().startswith("Breve"):
            # En el prompt detallado, estas reglas genéricas se generan aunque
            # la referencia esté reservada para la segunda fase. No deben
            # provocar cambios de uñas o calzado durante el paso 1.
            prompt1_lines = [
                line for line in prompt1_lines
                if not line.startswith("UÑAS DE MANOS:")
                and not line.startswith("UÑAS DE PIES:")
                and not line.startswith("CALZADO:")
            ]
        if self.prompt_style_var.get().startswith("Breve"):
            prompt1_lines.append(
                "STEP 1 — INTERMEDIATE RESULT ONLY: perform only the first-stage transformation "
                "(clothing, hairstyle, makeup and selected appearance/body settings). Keep the original "
                "BASE pose, camera framing and background unchanged. Do NOT apply the pose, background, "
                "footwear, fingernail or toenail references in this stage. Return one photorealistic "
                "intermediate image; it will be used as the BASE for Step 2."
            )
        else:
            prompt1_lines.append(
                "PASO 1 — SOLO RESULTADO INTERMEDIO: realiza únicamente la primera transformación "
                "(ropa, peinado, maquillaje y ajustes corporales/de apariencia seleccionados). Conserva "
                "sin cambios la pose, el encuadre y el fondo originales de la BASE. NO apliques todavía "
                "las referencias de pose, fondo, calzado ni uñas. Devuelve una imagen intermedia "
                "fotorrealista; será la nueva BASE del paso 2."
            )
        # Evitar composiciones multipanel que reduzcan la resolución útil de la persona.
        # Las referencias adjuntas son guías independientes, nunca paneles que deban aparecer
        # dentro de la imagen de salida.
        prompt1_lines.append(
            "OUTPUT COMPOSITION — CRITICAL: generate EXACTLY ONE single, full-frame photograph "
            "of the edited subject in ONE continuous scene. The output must be a single image, "
            "not a collage, triptych, diptych, contact sheet, split screen, grid, storyboard, "
            "before/after comparison, or multiple panels. Never place three photos or several "
            "views together on one canvas. Use the entire image area for the one photograph; "
            "keep the person at a natural, sufficiently large scale in the frame. Attached "
            "reference photos are separate guidance images only and must never be assembled "
            "into the output. Do not create borders, gutters, frames, or inset images. This "
            "single full-frame result will be enlarged to the working canvas in Step 2, so "
            "preserve as much native detail as possible and do not shrink the subject into "
            "a sub-panel."
        )
        prompt1_lines.append(
            "COMPOSICIÓN DE SALIDA — IMPORTANTE: genera EXACTAMENTE UNA fotografía única, "
            "a pantalla completa y en una sola escena continua. La salida debe ser una sola "
            "imagen, nunca un collage, tríptico, díptico, mosaico, cuadrícula, pantalla dividida, "
            "guion gráfico, comparativa antes/después ni varios paneles. No juntes tres fotos "
            "ni varias vistas en un mismo lienzo. Utiliza toda el área de la imagen para esa "
            "única fotografía y mantén a la persona a un tamaño natural y suficientemente grande. "
            "Las fotografías adjuntas son referencias independientes y nunca deben montarse "
            "dentro de la imagen final. No añadas marcos, separaciones ni imágenes insertadas. "
            "El resultado único y completo será la base del paso 2: conserva todo el detalle "
            "nativo posible y no reduzcas a la persona para encajarla en paneles."
        )
        # En las dos fases, la instrucción de salida única debe ser inmediata y también cerrar el texto.
        single_output_rule = (
            "OUTPUT: Generate exactly ONE finished photograph. No alternatives, variations, triptychs, "
            "collages, grids, contact sheets or multiple panels."
            if self.prompt_style_var.get().startswith("Breve") else
            "SALIDA: Genera EXACTAMENTE UNA fotografía final. No crees alternativas, variaciones, "
            "trípticos, collages, cuadrículas, hojas de contactos ni paneles múltiples."
        )
        prompt1_lines = [
            line for line in prompt1_lines
            if "4:4:4" not in line
            and not line.startswith("Keep the same orientation and framing as the first image, at least ")
            and not line.startswith("Deliver the final image as")
            and not line.startswith("FORMATO DE ENTREGA:")
            and not line.startswith("Respect the selected output format above")
        ]
        prompt1_lines.insert(0, single_output_rule)
        prompt1_lines.append(single_output_rule)
        prompt1 = "\n".join(prompt1_lines)

        # Preparar las referencias del paso 2 en el mismo orden que las instrucciones.
        order2 = []
        ref_numbers = {}

        def add_phase2_ref(filename, label, image, key=None):
            if key and key in ref_numbers:
                return ref_numbers[key]
            number = len(order2) + 2  # La imagen 1 será el resultado generado en el paso 1.
            order2.append({"filename": filename, "label": label, "image": image})
            if key:
                ref_numbers[key] = number
            return number

        for key in ("pose", "fondo", "calzado", "unas_manos", "unas_pies"):
            image = self.slots[key].image
            if image is not None:
                add_phase2_ref(FILE_NAMES[key], NAMES[key], image, key)

        selected_expressions = self.selected_expression_imports()
        expression_source = self.expression_reference_key() if selected_expressions else None
        if expression_source and expression_source not in ref_numbers:
            image = self.slots.get(expression_source)
            if image is not None and image.image is not None:
                add_phase2_ref(
                    FILE_NAMES[expression_source], NAMES[expression_source],
                    image.image, expression_source
                )

        accessory_refs = []
        for item in self.accessories:
            label = f'{item["kind"]}: {item["label"]}'
            if item.get("location"):
                label += f' · ubicación: {item["location"]}'
            number = add_phase2_ref(item["filename"], label, item["image"])
            accessory_refs.append((item, number))

        tattoo_refs = []
        for item in self.tattoos:
            label = f'referencia de tatuaje · {item.get("location") or "ubicación sin indicar"}'
            number = add_phase2_ref(item["filename"], label, item["image"])
            tattoo_refs.append((item, number))

        brief = self.prompt_style_var.get().startswith("Breve")
        if brief:
            lines2 = [
                "STEP 2 — CONTINUE EDITING THE RESULT FROM STEP 1.",
                "The FIRST attached image (image 1) is the exact intermediate image generated by Step 1. "
                "It is now the ONLY BASE image. Edit that image directly; do not go back to mono.jpg "
                "and do not recreate the person from scratch.",
                "PRESERVE STEP 1: keep the exact same recognizable person and facial identity, glasses, "
                "skin tone, hairstyle, garment design and fit, body settings, body proportions and all "
                "successful changes from Step 1. Do not redo, replace, reinterpret or undo any of them. "
                "Only apply the additional Step 2 changes listed below.",
            ]
            if "pose" in ref_numbers:
                n = ref_numbers["pose"]
                lines2.append(
                    f"1. POSE AND EXPRESSION: use image {n} (pose.jpg) only as the reference for the "
                    "standing pose, body orientation, arm/hand placement, leg position, balance and "
                    "visible expression. Adapt it to the person in image 1; never copy the reference "
                    "person's face, identity, body build, clothing or background."
                )
            elif self.pose_text.get().strip():
                lines2.append(f"1. POSE AND EXPRESSION: {self.pose_text.get().strip()}")
            else:
                lines2.append("1. POSE AND EXPRESSION: preserve the pose and expression from image 1.")

            if "fondo" in ref_numbers:
                n = ref_numbers["fondo"]
                lines2.append(
                    f"2. BACKGROUND: use image {n} (fondo.jpg) exclusively as the environment reference. "
                    "Reproduce its room, walls, floor, objects, perspective, camera viewpoint and lighting "
                    "without copying any person or clothing from it. Integrate the person from image 1 "
                    "naturally into the scene."
                )
            elif self.background_text.get().strip():
                lines2.append(f"2. BACKGROUND: {self.background_text.get().strip()}")
            else:
                lines2.append("2. BACKGROUND: preserve the existing background from image 1.")

            if "calzado" in ref_numbers:
                n = ref_numbers["calzado"]
                lines2.append(
                    f"3. FOOTWEAR: use image {n} (calzado.jpg) exclusively for the footwear design. "
                    "Reproduce its visible shape, color, materials and details, fitting it naturally to "
                    "the feet and final pose."
                )
            else:
                lines2.append("3. FOOTWEAR: preserve the footwear already present in image 1; do not invent new shoes.")

            nail_bits = [
                f"length: {self._en(NAIL_LENGTH_EN, self.nail_length_var.get())}"
                if self._en(NAIL_LENGTH_EN, self.nail_length_var.get()) else "",
                f"shape: {self._en(NAIL_SHAPE_EN, self.nail_shape_var.get())}"
                if self._en(NAIL_SHAPE_EN, self.nail_shape_var.get()) else "",
                f"finish: {self._en(NAIL_FINISH_EN, self.nail_finish_var.get())}"
                if self._en(NAIL_FINISH_EN, self.nail_finish_var.get()) else "",
            ]
            nail_bits = [bit for bit in nail_bits if bit]
            if "unas_manos" in ref_numbers:
                n = ref_numbers["unas_manos"]
                nail_line = (
                    f"4. FINGERNAILS: use image {n} (uñas_manos.jpg) exclusively for the fingernail "
                    "design. Apply it only to the person's visible fingernails; do not copy the hand "
                    "or skin from the reference."
                )
                if nail_bits:
                    nail_line += f" The app's selected nail settings take priority: {', '.join(nail_bits)}."
                lines2.append(nail_line)
            elif nail_bits:
                lines2.append(f"4. FINGERNAILS: apply these selected details if visible: {', '.join(nail_bits)}.")
            else:
                lines2.append("4. FINGERNAILS: preserve the fingernails from image 1.")

            if "unas_pies" in ref_numbers:
                n = ref_numbers["unas_pies"]
                lines2.append(
                    f"5. TOENAILS: use image {n} (uñas_pies.jpg) exclusively for the toenail design. "
                    "Do not alter the natural length, size or shape of the toenails."
                )

            if selected_expressions:
                if expression_source in ref_numbers:
                    lines2.extend(self.expression_import_lines_en(
                        ref_numbers[expression_source], FILE_NAMES[expression_source], selected_expressions
                    ))
                else:
                    lines2.append("FACIAL EXPRESSION: no valid expression reference is attached; preserve image 1.")

            for item, number in accessory_refs:
                if item["kind"] == "Piercing":
                    lines2.append(
                        f"ACCESSORY: use image {number} ({item['filename']}) only for the piercing. "
                        f"Place it exclusively at {item['location']}, respecting anatomy and scale."
                    )
                else:
                    lines2.append(
                        f"ACCESSORY: reproduce the {item['kind'].lower()} shown in image {number} "
                        f"({item['filename']}) faithfully and place it naturally."
                    )
            for item, number in tattoo_refs:
                location = item.get("location", "").strip()
                if location:
                    lines2.append(
                        f"TATTOO: use image {number} ({item['filename']}) as the exact design reference "
                        f"and place it only on {location}. Adapt it to the final pose, visible skin, "
                        "perspective and lighting. Do not relocate or duplicate it."
                    )
                else:
                    lines2.append(
                        f"TATTOO: image {number} ({item['filename']}) is a design reference without a "
                        "confirmed location. Do not invent its placement."
                    )
            extra = self.extra.get("1.0", "end").strip()
            if extra:
                lines2.append(
                    "ADDITIONAL USER INSTRUCTIONS: apply any parts relevant to this second-stage edit, "
                    "without undoing or changing the successful Step 1 result: " + extra
                )
            lines2.extend([
                "FINAL CONTINUITY CHECK: the result must look like a continuation of image 1, not a new "
                "independent generation. Preserve Step 1 identity, glasses, hairstyle, clothing, body "
                "settings and all unchanged details. Only make the Step 2 changes requested above.",
                "Integrate pose, person and background with realistic perspective, lighting, skin texture, "
                "fabric behavior, natural shadows and contact with the floor. Do not copy the identity or "
                "body of any reference person.",
                self.output_format_line_en(),
                "EXECUTE STEP 2 NOW: edit image 1 using the attached Step 2 references and return one "
                "finished, photorealistic vertical photograph. If image 1 (the Step 1 result) is missing, "
                "ask for it; never substitute the original mono.jpg or pretend it was attached."
            ])
        else:
            lines2 = [
                "PASO 2 — CONTINUAR LA EDICIÓN DEL RESULTADO DEL PASO 1.",
                "La PRIMERA imagen adjunta (imagen 1) es exactamente el resultado intermedio generado en el paso 1. "
                "Ahora es la ÚNICA fotografía BASE. Edita directamente esa imagen; no vuelvas a mono.jpg "
                "ni reconstruyas a la persona desde cero.",
                "CONSERVAR EL PASO 1: mantén exactamente la misma persona e identidad facial reconocible, "
                "gafas, tono de piel, peinado, diseño y ajuste de la ropa, ajustes corporales, proporciones "
                "y todos los cambios que hayan quedado bien en el paso 1. No rehagas, sustituyas, reinterpretes "
                "ni deshagas nada de lo anterior. Aplica únicamente los cambios adicionales de esta segunda fase."
            ]
            if "pose" in ref_numbers:
                n = ref_numbers["pose"]
                lines2.append(
                    f"1. POSE Y EXPRESIÓN: utiliza la imagen {n} (pose.jpg) únicamente como referencia "
                    "de postura, orientación corporal, posición de brazos/manos, piernas, equilibrio y "
                    "expresión visible. Adáptala a la persona de la imagen 1; no copies rostro, identidad, "
                    "complexión, ropa ni fondo de la persona de referencia."
                )
            elif self.pose_text.get().strip():
                lines2.append(f"1. POSE Y EXPRESIÓN: {self.pose_text.get().strip()}")
            else:
                lines2.append("1. POSE Y EXPRESIÓN: conserva la pose y expresión de la imagen 1.")

            if "fondo" in ref_numbers:
                n = ref_numbers["fondo"]
                lines2.append(
                    f"2. FONDO: utiliza la imagen {n} (fondo.jpg) exclusivamente como referencia del "
                    "escenario. Reproduce habitación, paredes, suelo, objetos, perspectiva, punto de vista "
                    "de cámara e iluminación, sin copiar personas ni ropa. Integra naturalmente a la "
                    "persona de la imagen 1."
                )
            elif self.background_text.get().strip():
                lines2.append(f"2. FONDO: {self.background_text.get().strip()}")
            else:
                lines2.append("2. FONDO: conserva el fondo existente de la imagen 1.")

            if "calzado" in ref_numbers:
                n = ref_numbers["calzado"]
                lines2.append(
                    f"3. CALZADO: utiliza la imagen {n} (calzado.jpg) exclusivamente como referencia "
                    "del diseño del calzado. Reproduce su forma, color, materiales y detalles visibles, "
                    "adaptándolo correctamente a los pies y a la pose final."
                )
            else:
                lines2.append("3. CALZADO: conserva el calzado de la imagen 1; no inventes zapatos nuevos.")

            nail_bits = self.nail_description()
            if "unas_manos" in ref_numbers:
                n = ref_numbers["unas_manos"]
                line = (
                    f"4. UÑAS DE LAS MANOS: utiliza la imagen {n} (uñas_manos.jpg) exclusivamente "
                    "como referencia del diseño de las uñas. Aplícalo solo a las uñas visibles; no copies "
                    "la mano ni la piel de la referencia."
                )
                if nail_bits:
                    line += f" Los ajustes de uñas seleccionados en la aplicación tienen prioridad: {nail_bits}."
                lines2.append(line)
            elif nail_bits:
                lines2.append(f"4. UÑAS DE LAS MANOS: aplica estos detalles seleccionados si son visibles: {nail_bits}.")
            else:
                lines2.append("4. UÑAS DE LAS MANOS: conserva las uñas de la imagen 1.")

            if "unas_pies" in ref_numbers:
                n = ref_numbers["unas_pies"]
                lines2.append(
                    f"5. UÑAS DE LOS PIES: utiliza la imagen {n} (uñas_pies.jpg) exclusivamente "
                    "como referencia del diseño. No alteres la longitud, tamaño ni forma natural de las uñas."
                )

            if selected_expressions:
                if expression_source in ref_numbers:
                    lines2.extend(self.expression_import_lines_es(
                        ref_numbers[expression_source], FILE_NAMES[expression_source], selected_expressions
                    ))
                else:
                    lines2.append("EXPRESIÓN FACIAL: no hay una referencia válida adjunta; conserva la de la imagen 1.")

            for item, number in accessory_refs:
                if item["kind"] == "Piercing":
                    lines2.append(
                        f"ACCESORIO: utiliza la imagen {number} ({item['filename']}) únicamente como "
                        f"referencia del piercing. Colócalo exclusivamente en {item['location']}, respetando anatomía y escala."
                    )
                else:
                    lines2.append(
                        f"ACCESORIO: reproduce fielmente el {item['kind'].lower()} de la imagen "
                        f"{number} ({item['filename']}) y colócalo de forma natural."
                    )
            for item, number in tattoo_refs:
                location = item.get("location", "").strip()
                if location:
                    lines2.append(
                        f"TATUAJE: utiliza la imagen {number} ({item['filename']}) como referencia "
                        f"exacta del diseño y colócalo exclusivamente en {location}. Adáptalo a la pose "
                        "final, la piel visible, la perspectiva y la iluminación. No lo desplaces ni dupliques."
                    )
                else:
                    lines2.append(
                        f"TATUAJE: la imagen {number} ({item['filename']}) es una referencia de diseño "
                        "sin ubicación confirmada. No inventes dónde colocarlo."
                    )
            extra = self.extra.get("1.0", "end").strip()
            if extra:
                lines2.append(
                    "INSTRUCCIONES ADICIONALES DEL USUARIO: aplica las partes relacionadas con esta "
                    "segunda fase, sin deshacer ni modificar el resultado correcto del paso 1: " + extra
                )
            lines2.extend([
                "REVISIÓN DE CONTINUIDAD: el resultado debe parecer una continuación de la imagen 1, "
                "no una generación independiente. Conserva identidad, gafas, peinado, ropa, ajustes "
                "corporales y todos los detalles que no se hayan solicitado cambiar en esta fase.",
                "Integra pose, persona y fondo con perspectiva, iluminación, textura de piel, caída de "
                "tejidos, sombras naturales y contacto realista con el suelo. No copies la identidad ni "
                "la complexión de ninguna persona de referencia.",
                self.output_format_line(),
                "EJECUTA EL PASO 2 AHORA: edita la imagen 1 utilizando las referencias adjuntas de esta "
                "segunda fase y devuelve una única fotografía vertical fotorrealista. Si falta la imagen 1 "
                "(el resultado del paso 1), solicítala; nunca la sustituyas por mono.jpg ni finjas haberla recibido."
            ])

        # Quitar de ambas fases las exigencias técnicas de codificación/resolución.
        # La instrucción breve de una sola imagen va al principio y al final del TXT.
        lines2 = [
            line for line in lines2
            if "4:4:4" not in line
            and not line.startswith("Deliver the final image as")
            and not line.startswith("FORMATO DE ENTREGA:")
        ]
        lines2.insert(0, single_output_rule)
        lines2.append(single_output_rule)
        return prompt1, order1, "\n".join(lines2), order2

    # ------------------------------------------------------------------
    # MENSAJE BREVE (en inglés): mismas instrucciones, mucho menos texto
    def _en(self, table, value):
        return table.get(value, "") if value and value != AUTO else ""

    def output_format_line_en(self):
        if self.output_format_var.get().startswith("PNG"):
            return ("Deliver the final image as a lossless PNG file, with no watermark and no reduction in "
                    "resolution. If the format can't be chosen, use the highest quality available.")
        return ("Deliver the final image as a JPEG file at maximum quality (100%, no extra compression, 4:4:4 "
                "chroma, no watermark, no reduction in resolution). If the format can't be chosen, use the "
                "highest quality available.")

    def closing_lines_en(self, base_w, base_h):
        return [
            "ONE-PASS GENERATION — IMPORTANT: use the BASE photo and ALL attached category references together in this single editing request. Apply all selected changes at once and return exactly ONE final photograph. Do not split the task into Part 1/Part 2, do not create an intermediate image and do not ask for a second turn.",
            "Output a single highly photorealistic, natural-looking edited photograph, not an illustration or beauty-filtered image.",
            "Preserve realistic skin texture, pores, fine lines, natural facial asymmetry, believable body anatomy, fabric behavior, reflections, shadows and camera perspective. Avoid plastic-looking skin, excessive retouching, artificial body proportions, oversharpening, CGI appearance and exaggerated makeup.",
            "The person must be completely clean-shaven in the final image: no beard, moustache, goatee or visible stubble.",
            f"Keep the same orientation and framing as the first image, at least {base_w}×{base_h} pixels (or higher).",
            self.output_format_line_en(),
            "EXECUTE THE EDIT NOW: use the image generation/editing tool on the attached files and return the actual finished image. Do not offer to write or optimize another prompt. If the attachments are missing or inaccessible, explicitly ask the user to attach the listed image files; do not pretend to have them.",
            "Respect the selected output format above (PNG lossless or maximum-quality JPEG) whenever the image tool supports it. If the tool cannot control file encoding, still return the generated image itself at the highest native resolution and quality available; never claim a format was produced if it was not.",
        ]

    def adjustment_lines_en(self):
        out = []
        sizes = {"Pequeño": "small", "Mediano": "medium", "Grande": "large"}
        chest = self.chest_var.get()
        if chest in sizes:
            out.append(f"- BUST: give the person a natural-looking {sizes[chest]} bust, shaped realistically under the clothing.")
        figs = {"Cintura más marcada": "a more defined, narrower waist", "Caderas más anchas": "wider, fuller hips",
                "Reloj de arena": "an hourglass figure (defined waist with fuller hips)"}
        if self.figure_var.get() in figs:
            out.append(f"- FIGURE: give the person {figs[self.figure_var.get()]}, realistic and proportionate.")
        height = self.height_var.get()
        if height == "Más alto/a":
            out.append("- HEIGHT: make the person look slightly taller by subtly adjusting overall proportions; do not distort head, hands or limbs.")
        elif height == "Más bajo/a":
            out.append("- HEIGHT: make the person look slightly shorter by subtly adjusting overall proportions; do not distort head, hands or limbs.")
        builds = {"Más delgado/a": "a slimmer, more streamlined build", "Más corpulento/a": "a sturdier, fuller build",
                  "Más musculoso/a": "a more muscular, defined build, without exaggeration"}
        if self.build_var.get() in builds:
            out.append(f"- BUILD: give the person {builds[self.build_var.get()]}.")
        has_body_adjustments = (
            chest in sizes
            or self.figure_var.get() in figs
            or height in ("Más alto/a", "Más bajo/a")
            or self.build_var.get() in builds
            or self.check_vars["hombros"].get()
        )
        v = self.check_vars
        if v["sin_bulto"].get():
            out.append("- SILHOUETTE: make the groin area under the clothing look smooth and flat, with no visible bulge.")
        if v["sin_vello"].get():
            out.append("- BODY HAIR: remove visible hair from the arms, legs and other visible skin, leaving smooth natural-looking skin.")
        out.append("- FACIAL HAIR (MANDATORY IN EVERY RESULT): make the person completely clean-shaven, with no beard, moustache, goatee or stubble. Keep realistic facial skin texture; do not over-smooth the face.")
        if v["piel_suave"].get():
            out.append("- SKIN: make the skin look soft, smooth and even, while keeping it realistic.")
        if v["maquillaje_natural"].get() and not getattr(self, "makeup_references", []):
            out.append("- NATURAL FEMININE MAKEUP: apply subtle everyday feminine makeup with a light realistic complexion, a touch of soft blush, gently defined eyes and brows, and a natural lip tint. Keep it understated and preserve realistic skin texture.")
        if v["hombros"].get():
            out.append("- SHOULDERS: make the shoulders slightly narrower and softer, keeping the anatomy natural.")
        if has_body_adjustments:
            level = {
                "Sutil": "subtle",
                "Moderada": "moderate",
                "Marcada": "pronounced but still natural",
            }.get(self.intensity_var.get(), "moderate")
            out.append(f"Apply all selected body adjustments with {level} intensity, without distorting the anatomy.")
        return out

    def build_prompt_brief(self):
        """Mensaje corto con la estructura del que funcionó: misma información, menos reglas."""
        base = self.slots["base"].image
        base_w, base_h = base.size
        hand = self.base_is_normal and self.base_description.lower() == "uñas"
        base_filename = "mano.jpg" if hand else ("original.jpg" if self.base_is_normal else "mono.jpg")
        order = []

        def ref(key_or_name, label, image):
            order.append({"filename": key_or_name, "label": label, "image": image})
            return len(order) + 1

        extra = self.extra.get("1.0", "end").strip()
        lines = []

        # ---- Modo mano / uñas
        if hand:
            lines.append(f"Edit the FIRST image ({base_filename}). It shows a hand. Change ONLY the fingernails; keep the hand, fingers, skin, pose, framing and lighting exactly as they are.")
            if self.slots["unas_manos"].image is not None:
                n = ref(FILE_NAMES["unas_manos"], NAMES["unas_manos"], self.slots["unas_manos"].image)
                lines.append(f"- FINGERNAILS: copy the design (color, pattern, finish, decoration) from image {n} ({FILE_NAMES['unas_manos']}). Do not copy the hand from that image.")
            else:
                lines.append("- FINGERNAILS: create a harmonious, realistic design.")
            bits = [b for b in (
                f"length: {self._en(NAIL_LENGTH_EN, self.nail_length_var.get())}" if self._en(NAIL_LENGTH_EN, self.nail_length_var.get()) else "",
                f"shape: {self._en(NAIL_SHAPE_EN, self.nail_shape_var.get())}" if self._en(NAIL_SHAPE_EN, self.nail_shape_var.get()) else "",
                f"finish: {self._en(NAIL_FINISH_EN, self.nail_finish_var.get())}" if self._en(NAIL_FINISH_EN, self.nail_finish_var.get()) else "",
            ) if b]
            if bits:
                lines.append(f"- NAIL DETAILS (they take priority over the reference): {', '.join(bits)}.")
            if extra:
                lines.append(f"Additional instructions from the user: {extra}")
            lines.extend(self.closing_lines_en(base_w, base_h))
            return "\n".join(lines), order

        # ---- Modo persona
        if self.base_is_normal:
            lines.append(f"Edit the FIRST image ({base_filename}). It shows the person to edit, wearing their normal clothes.")
            old_clothes = "current clothes"
        else:
            lines.append(f"Edit the FIRST image ({base_filename}). It shows a person wearing a solid chroma-key colored bodysuit (morphsuit) that covers their body.")
            old_clothes = "chroma bodysuit"
        adj = self.adjustment_lines_en()
        tone = self.skin_tone_var.get()
        tone_changes = (tone in ("Más claro", "Más oscuro")
                        or (tone == "Personalizado" and self.skin_reference_image is not None))
        automatic_tone = tone in ("Automático", "Foto base", AUTO) and not self.bare_legs_requested()
        if tone_changes or automatic_tone:
            lines.append("Keep the person's face identity exactly as in the first image and preserve body proportions except for requested adjustments. Adjust skin tone only according to the skin-tone instructions below.")
        elif adj:
            lines.append("Keep the person's face identity and skin tone exactly as in the first image, and keep the body proportions except for the body adjustments listed below.")
        else:
            lines.append("Keep the person's face identity and skin tone exactly as in the first image, and keep the body proportions exactly as well.")
        lines.append("Only change what is listed below.")
        lines.append("BASE FACE FIDELITY: preserve the exact identity and facial anatomy of the BASE person, including face shape, forehead, cheekbones, jaw, chin, nose, eye shape/size/spacing/position, eyelids, natural iris color, eyebrow anatomy, lip shape/size/volume and all proportions between facial features. Makeup references provide cosmetics only; never copy or change the reference model's facial identity or anatomy.")
        lines.append("PHONE OBSTRUCTION: if a mobile phone in the BASE photo covers any part of the face, remove only the phone from in front of the face and naturally reconstruct the hidden facial area using the visible features as reference. Preserve the same identity, facial proportions and expression. If the phone does not cover the face, leave it unchanged.")
        lines.append("APP SETTINGS HAVE PRIORITY: every enabled checkbox, selected option and body control in the application is an explicit user requirement, not a suggestion. Apply all selected body adjustments (including bust size, waist, hips, figure, height, build and shoulders) at the chosen intensity, even when a reference photo shows different proportions. Reference photos control only their assigned visual category and must never cancel a selected app setting. Preserve all unselected body characteristics from the BASE photo.")
        lines.extend([
            "STRICT REFERENCE SEPARATION: each reference controls ONLY its assigned category. General outfit, upper garment, lower garment or bare-leg anatomy, hairstyle, nails, makeup, background, pose, footwear and accessories must not overwrite or influence unrelated categories. Never transfer details between categories.",
            "EXACT GARMENT FIDELITY: preserve the visible garment design exactly, including original colors and color contrast, print placement and scale, logos, buttons, zippers, seams, lace, transparency, ruffles, straps, sleeves, neckline, hems, texture, fabric and embellishments. Do not beautify, modernize, simplify, redesign, symmetrize or invent details.",
            "NO INVENTED DETAILS: if a garment or accessory area is hidden, cropped, blurred or unclear, do not guess pockets, buttons, belts, ornaments, closures or construction. Reproduce only details that are actually visible; keep unclear areas simple and plausible.",
            "ACCESSORY FIDELITY AND PLACEMENT: preserve every requested earring, ring, bracelet, necklace, piercing or tattoo in its specified location, orientation and realistic scale. Do not duplicate, relocate, omit or invent accessories.",
            "NATURAL PHYSICAL INTEGRATION: fit garments to the BASE person's real anatomy and the selected pose without deforming the body. Keep straps, sleeves, waistlines and hems correctly placed. Prevent hair, hands, fingers or other objects from unnaturally intersecting clothing. Keep feet grounded with coherent contact shadows.",
            "IDENTITY AND BASE ANATOMY: preserve the BASE person's recognizable face, facial features and natural body proportions. Adjust skin tone only as directed by the selected skin-tone setting and its reference guidance. Never borrow or substitute the face, identity or body proportions from a reference model.",
            ("NATURAL POSE — ABSOLUTE PRIORITY: the final result MUST have a natural, relaxed, spontaneous and physically comfortable posture, like an ordinary photograph. If a pose reference is attached, use it only as inspiration and guidance, especially for the legs' arrangement and orientation; never copy it rigidly. Adapt useful elements to the BASE person's anatomy, balance and scene. If the reference would cause a stiff, strained or unnatural position, ignore that part and prioritize naturalness."
             if self.bare_legs_requested() else
             "POSE FIDELITY: reproduce the pose reference's exact visible body orientation, torso angle, head inclination, limb placement, hand gestures, leg position, balance and foot direction. Do not invent movements, gestures or positions that are not visible. Adapt the pose to the BASE person's anatomy without copying the reference person's identity or body shape."),
            "LIGHTING AND IMAGE INTEGRATION: make the person and background consistent in perspective, scale, lighting direction, exposure, shadows and reflections. Keep realistic contact between feet and floor; avoid cut-out edges or a pasted-on appearance.",
            "COLOR AND MATERIAL ACCURACY: preserve the exact visible colors, undertones, contrast and color placement of every reference. Do not shift colors to make the outfit more harmonious. Preserve fabric grain, weave, knit, lace, transparency, gloss, matte finish, embroidery and fine surface details; do not smooth away or replace textures.",
            "BODY SHAPE AND PHOTOGRAPHIC REALISM: keep the BASE person's anatomy and proportions unchanged except for adjustments explicitly selected by the user. Clothing must follow gravity and the real body naturally, without slimming, enlarging, reshaping or beautifying the person. Match light direction, color temperature, exposure, shadows and reflections to the BASE photo and scene.",
            "HAIR COLOR AND STRUCTURE: preserve the reference hair color, highlights, roots, tonal variation, texture, volume, length, layers, parting and direction. Hair color is independent of hairstyle: changing color must never change cut, shape, length, volume, layers, parting, direction or arrangement. Do not recolor, mirror, flatten, inflate or restyle the hair unless a specific setting requests that exact change."
        ])
        if getattr(self, "makeup_references", []):
            lines.append("FEMININE PRESENTATION: preserve the BASE person's identity and facial features and keep the clean-shaven finish. Do not add default makeup or supplement the requested makeup; apply only the cosmetics shown in the dedicated makeup references.")
        else:
            lines.append("FEMININE PRESENTATION (DEFAULT): give the person a naturally feminine overall appearance while preserving the exact same recognizable identity and facial features. Remove all beard, moustache, goatee and beard shadow, including visible stubble. Apply subtle, natural everyday feminine makeup by default: a light realistic complexion, a touch of blush, softly defined eyes and brows, and a subtle natural lip tint. Keep it understated and photorealistic.")

        # Ropa
        ctype = self.clothing_var.get() or "Otros"
        bits = [b for b in (
            f"length: {self._en(GARMENT_LENGTH_EN, self.garment_length_var.get())}" if self._en(GARMENT_LENGTH_EN, self.garment_length_var.get()) else "",
            f"sleeves: {self._en(SLEEVE_EN, self.sleeves_var.get())}" if self._en(SLEEVE_EN, self.sleeves_var.get()) else "",
        ) if b]
        # En modo BODY + piernas descubiertas, no adjuntar ni utilizar la referencia
        # de conjunto completo: podría introducir pantalones, falda o un mono.
        if self.bare_legs_requested() and self.slots["parte_arriba"].image is not None:
            text = (
                "- CLOTHING: use the exact BODY shown in the dedicated upper-garment reference as the "
                "upper garment. Preserve its visible cut, natural fit, fabric and opaque coverage as shown. "
                "Present it as an ordinary sportswear or summer-fashion garment, with a natural everyday look."
            )
        elif self.slots["ropa"].image is not None:
            n = ref(FILE_NAMES["ropa"], NAMES["ropa"], self.slots["ropa"].image)
            text = f"- CLOTHING: carefully inspect image {n} ({FILE_NAMES['ropa']}) and take ONLY the outfit details: garment type, silhouette, cut, neckline, straps/sleeves, length, colors, fabric, texture, pattern, seams and visible trims. Recreate those details faithfully, fitting the clothes naturally to the BASE person's body and pose. Do not copy the reference person's identity, face, body, pose or background."
            if ctype != "Otros":
                text += f" Garment type: {CLOTHING_EN.get(ctype, ctype)}."
            if bits:
                text += f" These details take priority over the reference: {', '.join(bits)}."
        else:
            text = f"- CLOTHING: replace the {old_clothes} with {CLOTHING_EN.get(ctype, 'an appropriate outfit')}"
            text += f" ({', '.join(bits)})." if bits else "."
        if self.avoid_cleavage_var.get():
            text += " Use a closed, modest neckline (nothing deep or open at the chest)."
        lines.append(text)
        if self.slots["parte_arriba"].image is not None:
            n = ref(FILE_NAMES["parte_arriba"], NAMES["parte_arriba"], self.slots["parte_arriba"].image)
            lines.append(f"- UPPER-BODY CLOTHING: use image {n} ({FILE_NAMES['parte_arriba']}) only for the upper garment ({self.upper_clothing_var.get()}). Reproduce its exact cut, neckline, sleeves/straps, length, fit, color, fabric, texture, pattern and details. Do not copy the reference person or background.")
        if self.bare_legs_requested():
            if self.slots["parte_abajo"].image is not None:
                n = ref(FILE_NAMES["parte_abajo"], "bare-leg reference: anatomy, shape, proportions and positioning ONLY", self.slots["parte_abajo"].image)
                lines.append(f"- BARE-LEG REFERENCE: inspect image {n} ({FILE_NAMES['parte_abajo']}) exclusively for the legs' anatomy, shape, proportions and positioning. Do NOT copy its person's identity, face, upper body, skin tone, clothing, background or unrelated details. This image is NOT a clothing or skin-color reference.")
            lines.append("- BARE-LEG LOOK: create a natural everyday fashion or summer image. The BODY ends at its actual visible lower edge; from there, show both legs naturally bare down to bare feet. Use the BASE person's visible human skin, especially face and hands, as the guide for the legs' skin tone. Reconstruct realistic skin texture, natural tonal variation, lighting and shadows, keeping the pose and anatomy coherent with the scene.")
        elif self.slots["parte_abajo"].image is not None:
            n = ref(FILE_NAMES["parte_abajo"], NAMES["parte_abajo"], self.slots["parte_abajo"].image)
            lines.append(f"- LOWER-BODY CLOTHING: use image {n} ({FILE_NAMES['parte_abajo']}) only for the lower garment ({self.lower_clothing_var.get()}). Reproduce its exact cut, waist, rise, length, fit, color, fabric, texture, pattern and details. Do not copy the reference person or background.")

        # Pelo
        color = self.hair_color_var.get()
        if color == "Personalizado":
            color_en = f"approximately {self.hair_custom_var.get().strip()}" if self.hair_custom_var.get().strip() else ""
        elif color == "Fantasía":
            fantasy_tone = self.hair_fantasy_var.get().strip()
            color_en = f"fantasy shade {fantasy_tone}" if fantasy_tone and fantasy_tone != "Seleccionar tono" else ""
            if not color_en:
                lines.append("FANTASY HAIR COLOR: fantasy mode is selected but no shade has been chosen. Do not invent a shade; preserve the BASE hair color.")
        else:
            color_en = self._en(HAIR_COLOR_EN, color)
        bits = [b for b in (
            f"bangs: {self._en(BANGS_EN, self.bangs_var.get())}" if self._en(BANGS_EN, self.bangs_var.get()) else "",
            f"style: {self._en(HAIRSTYLE_EN, self.hairstyle_var.get())}" if self._en(HAIRSTYLE_EN, self.hairstyle_var.get()) else "",
            f"length: {self._en(HAIR_LENGTH_EN, self.hair_length_var.get())}" if self._en(HAIR_LENGTH_EN, self.hair_length_var.get()) else "",
        ) if b]
        if self.slots["peinado"].image is not None:
            n = ref(FILE_NAMES["peinado"], NAMES["peinado"], self.slots["peinado"].image)
            what = "cut, length, texture" if color_en else "cut, length, color, texture"
            text = f"- HAIRSTYLE — EXACT REFERENCE MATCH: inspect image {n} ({FILE_NAMES['peinado']}) and reproduce the hairstyle as faithfully as possible on the BASE person. Preserve the EXACT same hairstyle layout and direction shown in the reference: which side the parting is on, the precise parting line, which side the hair falls toward, the direction and sweep of the fringe/front strands, asymmetry, volume distribution, silhouette, length, layers, texture and wave/curl pattern. If the reference has long hair swept to the LEFT or RIGHT, it MUST remain swept to that same side in the result. NEVER mirror, flip, reverse, swap sides, re-part, re-sweep, center-part, or creatively reinterpret the hairstyle. Do not move the parting or change the direction of the hair even if another arrangement seems more balanced. Treat the reference as a strict visual blueprint, not loose inspiration. Do not invent strands, layers, volume, length, partings, separations or details that are not clearly visible in the reference; reproduce only what can actually be seen. Change only what is necessary to fit the BASE person's head and perspective; do not copy the reference person's face, identity or background."
        elif bits or color_en:
            text = "- HAIRSTYLE: restyle the person's hair as described."
        else:
            text = ""
        if text:
            if color_en:
                text += f" Hair color: {color_en}. Hair color changes must affect only color, never hairstyle structure, cut, length, volume, parting, direction or arrangement."
            if bits:
                text += f" These details take priority over the reference: {', '.join(bits)}."
            lines.append(text)

        # Uñas
        bits = [b for b in (
            f"length: {self._en(NAIL_LENGTH_EN, self.nail_length_var.get())}" if self._en(NAIL_LENGTH_EN, self.nail_length_var.get()) else "",
            f"shape: {self._en(NAIL_SHAPE_EN, self.nail_shape_var.get())}" if self._en(NAIL_SHAPE_EN, self.nail_shape_var.get()) else "",
            f"finish: {self._en(NAIL_FINISH_EN, self.nail_finish_var.get())}" if self._en(NAIL_FINISH_EN, self.nail_finish_var.get()) else "",
        ) if b]
        if self.slots["unas_manos"].image is not None:
            n = ref(FILE_NAMES["unas_manos"], NAMES["unas_manos"], self.slots["unas_manos"].image)
            text = f"- FINGERNAILS: apply the design (shape, length, color, pattern) shown in image {n} ({FILE_NAMES['unas_manos']}) to the person's fingernails only, if visible."
            if bits:
                text += f" These details take priority over the reference: {', '.join(bits)}."
            lines.append(text)
        elif bits:
            lines.append(f"- FINGERNAILS: give the person's fingernails this look: {', '.join(bits)} (only if visible).")
        if self.slots["unas_pies"].image is not None:
            n = ref(FILE_NAMES["unas_pies"], NAMES["unas_pies"], self.slots["unas_pies"].image)
            lines.append(f"- TOENAILS: use image {n} ({FILE_NAMES['unas_pies']}) only as the toenail design reference, if visible. Preserve the BASE person's natural toenail length, size and shape exactly; do not lengthen, extend, reshape or otherwise alter the toenails. Do not transfer this design to fingernails or other areas.")

        # Fondo y pose
        bg_text = self.background_text.get().strip()
        if self.slots["fondo"].image is not None:
            n = ref(FILE_NAMES["fondo"], NAMES["fondo"], self.slots["fondo"].image)
            text = f"- BACKGROUND: inspect image {n} ({FILE_NAMES['fondo']}) and use ONLY its environment: room/location, wall and floor details, furniture, objects, colors, layout, perspective, camera viewpoint and lighting mood. Recreate that setting around the BASE person; do not copy people or clothing from the reference."
            if bg_text:
                text += f" Also follow this description: {bg_text}."
            lines.append(text + f" Adjust the lighting, shadows and color on the person so it looks natural and photorealistic. Do not copy any people that appear in image {n}.")
        elif bg_text:
            lines.append(f"- BACKGROUND: place the person in this setting: {bg_text}. Adjust the lighting, shadows and color on the person so it looks natural and photorealistic.")
        pose_text = self.pose_text.get().strip()
        if self.slots["pose"].image is not None:
            n = ref(FILE_NAMES["pose"], NAMES["pose"], self.slots["pose"].image)
            if self.bare_legs_requested():
                text = (
                    f"- NATURAL POSE — TOP PRIORITY: use image {n} ({FILE_NAMES['pose']}) as inspiration and guidance, "
                    "especially for the legs' arrangement and orientation. The final pose MUST look natural, relaxed, "
                    "spontaneous and physically comfortable, like an ordinary photograph. Never copy the reference pose "
                    "rigidly or force an awkward position; freely adapt its useful elements to the BASE person's anatomy, "
                    "balance, the BODY garment and the scene. If any part of the reference would make the result look "
                    "stiff, strained or unnatural, ignore that part and prioritize a natural pose. Do not copy the "
                    "reference person's identity, face, body shape, clothes or background."
                )
            else:
                text = f"- POSE — STRICT REFERENCE MATCH: use image {n} ({FILE_NAMES['pose']}) as the authoritative visual reference. Reproduce faithfully the exact body position, orientation, posture, torso angle, weight distribution, hip/shoulder alignment, arm and hand placement, leg position, foot direction and head angle visible in that image. Do not reinterpret, simplify, approximate or substitute the pose. Adapt it to the BASE person's anatomy and proportions without copying the reference person's identity, face, body shape, clothes or background."
            if pose_text:
                text += f" Also follow this description: {pose_text}."
            lines.append(text + " Use that image only as a pose reference: do not copy that person's face, body, clothes or background.")
        elif self.bare_legs_requested():
            lines.append(
                "- NATURAL POSE — TOP PRIORITY: use the BASE photo's own posture as the starting point. "
                "Create a natural, relaxed, spontaneous and physically comfortable pose, like an ordinary photograph. "
                "Adapt the BASE posture only as much as needed for realistic, coherent bare legs and the BODY garment. "
                "Avoid stiff, strained, exaggerated or artificially arranged positions."
                + (f" Additional pose guidance: {pose_text}." if pose_text else "")
            )
        elif pose_text:
            lines.append(f"- POSE: change the person's pose to this: {pose_text}.")

        # Calzado y maquillaje
        if self.slots["calzado"].image is not None:
            n = ref(FILE_NAMES["calzado"], NAMES["calzado"], self.slots["calzado"].image)
            lines.append(f"- SHOES: inspect image {n} ({FILE_NAMES['calzado']}) and take ONLY the footwear design: shoe/sandal type, color, material, straps, heel/sole, buckles and visible details. Fit it correctly to the BASE person's feet and pose; do not copy anything else from the reference.")
        for item in getattr(self, "makeup_references", []):
            n = ref(item["filename"], f'makeup reference · {item["category"]}', item["image"])
            lines.append(
                f"- MAKEUP — {item['category'].upper()}: use image {n} ({item['filename']}) exclusively for this category. "
                + self.makeup_reference_instruction_en(item["category"])
                + " Preserve the BASE person's exact facial identity, anatomy, natural skin tone and proportions; adapt the cosmetics to the BASE face without reshaping any feature. Do not copy the reference person's face or identity."
            )

        # Accesorios y tatuajes son categorías independientes.
        for item in self.accessories:
            n = ref(item["filename"], f'{item["kind"]}: {item["label"]}', item["image"])
            if item["kind"] == "Piercing":
                lines.append(f'- PIERCING: place the piercing from image {n} ({item["filename"]}) only on {item["location"]}, respecting anatomy and scale.')
            else:
                lines.append(f'- ACCESSORY ({item["kind"]}): reproduce the piece shown in image {n} ({item["filename"]}) faithfully and wear it correctly.')
        for item in self.tattoos:
            n = ref(item["filename"], f'tattoo reference · {item.get("location") or "location not specified"}', item["image"])
            location = item.get("location", "").strip()
            if location:
                lines.append(f'- TATTOO: use image {n} ({item["filename"]}) as the exact design reference and place it only on {location}. Preserve the design, proportions and orientation; adapt it naturally to the skin surface, perspective, body curvature and lighting. Determine the FINAL POSE first: use the supplied pose photo when present; otherwise infer a coherent pose from the BASE and the other references. Visually identify whether the exact selected body location ({location}) is actually visible in that final pose and frame. Apply the tattoo only there if visible and uncovered; if hidden by clothing/hair, turned away, cropped out or not discernible, omit it. Never move it to another body part, duplicate it, or change a selected pose merely to show the tattoo.')
            else:
                lines.append(f'- TATTOO: use image {n} ({item["filename"]}) as a design reference, but do not place it until its body location is clear; do not invent a location.')

        # Tono de piel
        tone = self.skin_tone_var.get()
        if tone == "Más claro":
            lines.append("- SKIN TONE: make the skin tone slightly lighter, keeping natural, even shading.")
        elif tone == "Más oscuro":
            lines.append("- SKIN TONE: make the skin tone slightly darker, keeping natural, even shading.")
        elif tone == "Personalizado" and self.skin_reference_image is not None:
            n = ref("tono_piel_referencia.jpg", "referencia exclusiva para el tono de piel", self.skin_reference_image)
            lines.append(f"- SKIN TONE: take ONLY the skin tone from image {n} (tono_piel_referencia.jpg), adapted naturally to the lighting of the first image. Do not copy anything else from it.")

        elif tone in ("Automático", "Foto base", AUTO) and not self.bare_legs_requested():
            lines.append("- AUTOMATIC SKIN TONE: use the available reference photos and selected app settings as guidance. Follow any explicit lighter/darker instruction. If none is selected, infer a natural, coherent skin tone from the references without copying any reference person's identity or facial/body features. If the references provide no useful complexion guidance, retain the BASE photo's skin tone")

        # Importación selectiva de expresiones desde una referencia ya cargada (nunca desde BASE).
        selected_expressions = self.selected_expression_imports()
        if selected_expressions:
            expression_source = self.expression_reference_key()
            if expression_source:
                source_filename = FILE_NAMES[expression_source]
                source_number = next(
                    (i + 1 for i, item in enumerate(order) if item["filename"] == source_filename),
                    None,
                )
                if source_number is not None:
                    lines.extend(self.expression_import_lines_en(
                        source_number, source_filename, selected_expressions
                    ))
                else:
                    lines.append("FACIAL EXPRESSION IMPORT: no valid non-BASE reference is available; preserve the BASE expression.")
            else:
                lines.append("FACIAL EXPRESSION IMPORT: no valid non-BASE reference is available; preserve the BASE expression.")

        # Ajustes corporales
        lines.extend(adj)

        if order:
            lines.append("REFERENCE-BY-REFERENCE ANALYSIS (IMPORTANT): inspect every attached reference separately before editing. For each image, identify precisely which visible features belong to its assigned category and transfer ONLY those features. Clothing reference = clothing construction, cut, colors, fabric and pattern; bare-leg reference = leg anatomy, shape, proportions and positioning ONLY; hairstyle reference = hair only; nails reference = nail shape/design only; background reference = setting and scene only; pose reference = body position only; shoes reference = footwear only; makeup reference = makeup only; accessories = the specific item only. When bare legs are requested, their skin color comes exclusively from the BASE person's visible HUMAN SKIN, never from the color of clothing or the bodysuit. Never borrow the reference person's identity, face or unrelated body/clothing/background details. Do not guess details hidden by blur, cropping or obstruction; reproduce only what is genuinely visible.")
        if self.bare_legs_requested():
            lines.append("Keep the result tasteful and non-explicit. The selected upper-body garment remains on; the legs are intentionally bare as specifically requested.")
        else:
            lines.append("Everything must remain fully clothed, tasteful and non-explicit: the clothing stays on and covers the body naturally.")
        if not self.base_is_normal:
            lines.append("If any chroma-colored areas (face-covering, hands, feet) remain after the changes, replace them with natural skin or matching clothing.")
        if extra:
            lines.append(f"Additional instructions from the user: {extra}")
        lines.append("FINAL CHECK: before finishing, review hands, fingers, nails, ears, hair, fabrics, jewelry placement, shoes, lighting and shadows. No extra fingers, no duplicated jewelry, no deformed details, no cut-out edges and no inconsistent perspective. Do not invent details that cannot be seen in the references.")
        lines.extend(self.closing_lines_en(base_w, base_h))
        return "\n".join(lines), order

    # ------------------------------------------------------------------
    # MENSAJE DETALLADO (en español)
    def build_prompt_detailed(self):
        """Genera un prompt completo en español y devuelve las referencias en orden de subida."""
        adj = self.adjustment_lines()
        base = self.slots["base"].image
        base_width, base_height = base.size
        base_filename = "mano.jpg" if self.base_is_normal and self.base_description.lower() == "uñas" else ("original.jpg" if self.base_is_normal else "mono.jpg")
        order = []
        if self.base_is_normal and self.base_description.lower() == "uñas":
            lines = [
                self.image_tool_line(),
                f"FOTO BASE: {base_filename} es la fotografía original de la mano y debe editarse directamente. Devuelve esa misma fotografía modificada.",
                "EDICIÓN DE UÑAS DE MANOS SOBRE LA FOTO BASE. No generes una persona nueva ni una mano distinta.",
                "Conserva exactamente la mano original, sus dedos, articulaciones, tono y textura de piel, anatomía, pose, perspectiva, iluminación y encuadre.",
                "Modifica únicamente las uñas de esa mano. No cambies la forma ni el tamaño de los dedos, no añadas ni elimines dedos y no alteres el resto de la fotografía.",
            ]
            if self.slots["unas_manos"].image is not None:
                order.append({"filename": FILE_NAMES["unas_manos"], "label": NAMES["unas_manos"], "image": self.slots["unas_manos"].image})
                lines.append(f"REFERENCIA DE UÑAS DE MANOS: {FILE_NAMES['unas_manos']} es la referencia prioritaria del diseño. No copies la mano de la referencia, solo el estilo de las uñas.")
            else:
                lines.append("No hay foto de referencia de uñas de manos: crea un diseño armonioso y realista, sin modificar nada más.")
            nail_desc = self.nail_description()
            if nail_desc:
                lines.append(f"AJUSTES DE UÑAS SELECCIONADOS EN LA APLICACIÓN ({nail_desc}). Tienen prioridad sobre la referencia en esos aspectos; en lo demás, sigue la referencia.")
            extra = self.extra.get("1.0", "end").strip()
            if extra:
                lines.append(f"INSTRUCCIONES ADICIONALES DEL USUARIO (también deben cumplirse): {extra}")
            lines.append(self.output_format_line())
            return "\n".join(lines), order
        lines = [
            self.image_tool_line(),
            "TAREA DE EDICIÓN FOTOGRÁFICA. Sigue cuidadosamente estas instrucciones y el listado de referencias. Usa los nombres exactos de los archivos para identificar cada imagen.",
            "ANÁLISIS VISUAL OBLIGATORIO DE CADA REFERENCIA: antes de editar, examina una por una todas las fotografías adjuntas. Para cada archivo, identifica qué elemento concreto se debe extraer y describe mentalmente sus rasgos visibles con precisión (forma, color, material, textura, proporciones, posición, orientación, detalles y contexto pertinente). Transfiere únicamente esos rasgos a la categoría asignada a esa foto. No mezcles referencias ni copies accidentalmente la identidad, rostro, cuerpo, ropa o fondo de una persona de otra categoría. Si un detalle no se distingue claramente, no lo inventes: conserva solo lo que realmente se ve.",
            "SEPARACIÓN ESTRICTA DE REFERENCIAS: cada fotografía controla exclusivamente su categoría. Ropa general, parte superior, parte inferior o anatomía de piernas descubiertas, peinado, uñas, maquillaje, fondo, pose, calzado y accesorios no pueden modificar ni sustituir elementos de otras categorías. No transfieras detalles entre referencias.",
            "FIDELIDAD EXACTA DE LAS PRENDAS: conserva colores y contrastes originales, estampados y su posición/escala, logotipos, botones, cremalleras, costuras, encajes, transparencias, volantes, tirantes, mangas, escote, bajos, tejido, textura y adornos visibles. No embellezcas, modernices, simplifiques, rediseñes, simetrices ni reinterpretes las prendas.",
            "NO INVENTAR DETALLES: si una zona está tapada, fuera del recorte, borrosa o no se distingue, no inventes bolsillos, botones, cinturones, cierres, adornos ni construcciones. Reproduce solo lo realmente visible y mantén sencillas las zonas inciertas.",
            "FIDELIDAD Y COLOCACIÓN DE ACCESORIOS: conserva cada pendiente, anillo, pulsera, collar, piercing o tatuaje solicitado en su ubicación, orientación y escala correctas. No dupliques, desplaces, omitas ni inventes accesorios.",
            "INTEGRACIÓN FÍSICA NATURAL: adapta las prendas a la anatomía real de la persona BASE y a la pose sin deformar el cuerpo. Coloca correctamente tirantes, mangas, cintura y bajos. Evita que pelo, manos o dedos atraviesen la ropa de forma antinatural. Mantén los pies apoyados en el suelo con sombras de contacto coherentes.",
            "IDENTIDAD Y ANATOMÍA DE LA BASE: conserva el rostro reconocible, rasgos faciales, tono de piel y proporciones corporales naturales de la persona BASE. Nunca sustituyas su cara, identidad o complexión por las de una modelo de referencia.",
            "FISONOMÍA FACIAL INALTERABLE: conserva exactamente forma y estructura de la cara, frente, pómulos, mandíbula, barbilla, nariz, forma/tamaño/separación/posición/inclinación de los ojos, párpados, color natural del iris, anatomía de las cejas, forma/tamaño/volumen de los labios y distancias entre rasgos. Las referencias de maquillaje aportan cosméticos, nunca anatomía ni identidad.",
            "MÓVIL DELANTE DEL ROSTRO: si un teléfono móvil de la foto BASE tapa total o parcialmente la cara, retíralo de delante del rostro y reconstruye de forma natural únicamente la zona facial que ocultaba, utilizando los rasgos visibles como guía. Conserva identidad, expresión y proporciones. Si no tapa la cara, no lo elimines.",
            ("POSE NATURAL — PRIORIDAD ABSOLUTA: el resultado debe mostrar una postura NATURAL, relajada, espontánea y físicamente cómoda, como en una fotografía cotidiana. Si se adjunta una referencia de pose, inspírate en ella —especialmente en la disposición y orientación de las piernas—, pero no la copies rígidamente. Adapta sus elementos útiles a la anatomía y equilibrio de la persona BASE y a la escena. Si la referencia induce una postura forzada, rígida o incómoda, descártala y prioriza siempre la naturalidad."
             if self.bare_legs_requested() else
             "FIDELIDAD DE LA POSE: reproduce con precisión la orientación corporal, inclinación del torso y cabeza, posición de brazos, manos, piernas y pies, gestos y distribución del peso que sean realmente visibles en la referencia. No inventes movimientos, gestos ni posiciones ausentes. Adapta la pose a la anatomía de la BASE sin copiar la identidad ni complexión de la modelo."),
            "INTEGRACIÓN DE LUZ Y ESCENA: iguala perspectiva, escala, dirección de luz, exposición, sombras y reflejos entre persona y fondo. Mantén los pies en contacto realista con el suelo y evita bordes recortados o aspecto de imagen pegada.",
            "REALISMO FOTOGRÁFICO PRIORITARIO: el resultado debe parecer una fotografía real tomada con cámara, no una imagen sintética ni una ilustración. Conserva textura de piel, poros y pequeñas irregularidades naturales; respeta anatomía, proporciones, gravedad, caída de tejidos, reflejos, iluminación, sombras y perspectiva. Evita piel de plástico, retoque excesivo, simetría artificial, maquillaje exagerado, contornos irreales, manos deformes y aspecto CGI.",
            ("APARIENCIA FEMENINA: conserva identidad y rasgos de la BASE y mantén el rostro afeitado. No añadas maquillaje predeterminado ni complementes el maquillaje solicitado; aplica exclusivamente los cosméticos de las referencias específicas."
             if getattr(self, "makeup_references", []) else
             "APARIENCIA FEMENINA PREDETERMINADA: presenta a la misma persona con una apariencia general naturalmente femenina, conservando su identidad reconocible, estructura facial y rasgos propios. Elimina por completo barba, bigote, perilla y sombra de barba, incluido cualquier rastro de vello incipiente. Aplica por defecto maquillaje femenino natural de diario: piel con acabado ligero y realista, un toque suave de colorete, ojos y cejas ligeramente definidos y labios con un tono natural. Debe apreciarse un acabado femenino incluso sin foto de maquillaje, pero sin maquillaje intenso, filtros ni piel artificial."),
            f"IMAGEN BASE: {base_filename} es la única fotografía original que debes editar. Es la fuente de identidad, rostro, anatomía, proporciones corporales (salvo los ajustes expresamente seleccionados) y detalle fotográfico. Ajusta el tono de piel únicamente según la opción de tono y sus referencias. Edita directamente esta fotografía; no recrees a la persona desde cero.",
            f"CALIDAD Y RESOLUCIÓN: la imagen BASE mide {base_width} × {base_height} píxeles. Conserva su proporción, orientación, encuadre y todos los detalles. Solicita como mínimo las mismas dimensiones o una resolución superior. No reduzcas deliberadamente el tamaño, no recortes ni disminuyas la calidad. Utiliza la máxima resolución y calidad disponibles, dentro de los límites del modelo de imagen.",
            f"REFERENCIAS Y PRIORIDADES: {base_filename} es siempre la fuente principal de identidad, rostro y anatomía. Una fotografía específica subida para una categoría tiene prioridad ABSOLUTA para esa categoría. Si también hay texto, combina ambos. Nunca sustituyas una referencia específica por detalles de otra imagen.",
            "Si una categoría no tiene foto específica, busca primero detalles útiles en la foto BASE SOLO si se indicó que la persona lleva ropa normal; después examina las demás referencias no base. Si la BASE lleva mono chroma, no la uses como inspiración de estilo. Si no hay ejemplos útiles, crea una solución coherente con las elecciones de la aplicación, sin añadir elementos inesperados.",
        ]
        if self.base_is_normal:
            lines.append(f"TIPO DE FOTO SIN CHROMA INDICADO POR EL USUARIO: {self.base_description or 'persona con ropa normal'}.")
            if self.base_description.lower() == "uñas":
                lines.append("MODO MANO / UÑAS: la fotografía base muestra una mano. No conviertas la mano en mono chroma ni generes una persona de cuerpo entero. Conserva mano, dedos, anatomía, tono de piel, encuadre y pose originales. Edita únicamente las uñas siguiendo la referencia específica y las instrucciones de uñas; no cambies nada más de la imagen.")
            else:
                lines.append("PASO PREVIO OBLIGATORIO — CONVERTIR LA ROPA EN MONO CHROMA: sustituye las prendas de la persona por un mono enterizo verde chroma uniforme y mate. Conserva identidad, rostro, cabello, piel visible, anatomía, proporciones, postura, manos, pies, iluminación, encuadre y fondo. No conviertas la piel en verde. El mono es una base técnica temporal, no el vestuario final.")
                lines.append("PASO SIGUIENTE — APLICAR EL ESTILISMO: después de establecer la base chroma, aplica todos los cambios solicitados. El resultado final no debe mostrar el mono chroma, salvo que se haya pedido expresamente.")

        def add_ref(filename, label, image):
            number = len(order) + 2
            order.append({"filename": filename, "label": label, "image": image})
            lines.append(f"IMAGEN DE REFERENCIA {number}: {filename} — {label}.")
            return number

        if self.skin_tone_var.get() == "Personalizado" and self.skin_reference_image is not None:
            add_ref("tono_piel_referencia.jpg", "referencia exclusiva para el tono de piel", self.skin_reference_image)
            lines.append("TONO DE PIEL: utiliza la fotografía tono_piel_referencia.jpg exclusivamente como referencia cromática para el tono de piel. No copies su identidad, rostro, cuerpo, pose, ropa ni iluminación.")

        slot_ref = {}
        for key in ("ropa", "parte_arriba", "parte_abajo", "peinado", "unas_manos", "unas_pies", "fondo", "pose", "calzado"):
            # En modo BODY + piernas descubiertas, la referencia de conjunto completo
            # puede contradecir la prenda superior y añadir ropa sobre las piernas.
            if key == "ropa" and self.bare_legs_requested():
                continue
            img = self.slots[key].image
            if img is not None:
                label = (
                    "referencia exclusiva para anatomía, forma, proporciones y posición de piernas descubiertas"
                    if key == "parte_abajo" and self.bare_legs_requested()
                    else NAMES[key]
                )
                slot_ref[key] = add_ref(FILE_NAMES[key], label, img)

        for makeup_item in getattr(self, "makeup_references", []):
            category = makeup_item["category"]
            number = add_ref(
                makeup_item["filename"],
                f"referencia EXCLUSIVA de maquillaje · {category}",
                makeup_item["image"],
            )
            lines.append(
                f"MAQUILLAJE — {category.upper()}: utiliza {makeup_item['filename']} (imagen de referencia {number}) exclusivamente para esta categoría. "
                + self.makeup_reference_instruction_es(category)
                + " Conserva de forma absoluta la identidad, anatomía facial, tono natural de piel y proporciones de la persona BASE. Adapta los cosméticos a su rostro sin remodelar ningún rasgo y no copies el rostro ni la identidad de la persona de referencia."
            )

        accessory_refs = []
        for item in self.accessories:
            description = f'{item["kind"]}: {item["label"]}'
            if item["location"]:
                description += f' · ubicación: {item["location"]}'
            n = add_ref(item["filename"], description, item["image"])
            accessory_refs.append((item, n))

        def category_rule(title, key, description="", detail=""):
            filename = FILE_NAMES.get(key)
            n = slot_ref.get(key)
            desc = description.strip()
            if n and desc:
                lines.append(f"{title}: utiliza {filename} (imagen de referencia {n}) como referencia visual principal Y sigue también esta descripción escrita: {desc}. {detail}")
            elif n:
                lines.append(f"{title}: utiliza {filename} (imagen de referencia {n}) como referencia visual principal y prioritaria. {detail}")
            elif desc:
                lines.append(f"{title}: no se ha proporcionado una fotografía específica; sigue esta descripción escrita: {desc}. No utilices referencias de otras categorías para inventar ni completar detalles. {detail}")
            else:
                base_fallback = " Conserva los detalles de la BASE cuando sean visibles." if self.base_is_normal else " La BASE es la autoridad para identidad y anatomía, no una inspiración para inventar el diseño de esta categoría."
                lines.append(f"{title}: no se ha proporcionado fotografía específica ni descripción escrita. {base_fallback} No tomes prestados detalles de referencias de otras categorías. Si no hay información suficiente, conserva la BASE o elige únicamente una solución neutra y discreta coherente con las opciones seleccionadas. {detail}")

        clothing_type = self.clothing_var.get() or "Otros"
        clothing_detail = f"El tipo de prenda identificado en la referencia es {clothing_type}. Usa esta clasificación para entender la estructura general de la ropa: Vestido = una sola prenda tipo vestido; Conjunto = varias prendas coordinadas; Bikini = conjunto de dos piezas de baño; Bañador = una sola pieza de baño; Falda y top = falda más parte superior; Pantalón y top = pantalón más parte superior; Conjunto deportivo = ropa deportiva coordinada; Mono = prenda de una sola pieza tipo jumpsuit. Si es Otros, interpreta la ropa a partir de lo que realmente se ve. Esta etiqueta sirve para situar la referencia, pero NO debe sustituir ni inventar detalles: respeta fielmente el diseño, corte, color, tejido y demás características visibles en la foto. No cambies la categoría por otra."
        if self.avoid_cleavage_var.get():
            clothing_detail += " EVITAR ESCOTE: diseña la prenda sin escote pronunciado ni abertura que exponga el pecho; utiliza un corte cerrado o discreto, sin alterar el tamaño de pecho elegido."
        if self.bare_legs_requested() and self.slots["parte_arriba"].image is not None:
            clothing_detail += " La referencia de PARTE DE ARRIBA define el BODY: conserva su corte, tejido, ajuste y cobertura opaca tal como se ven. Preséntalo como una prenda normal de moda deportiva o de verano, con un resultado cotidiano y natural."
        else:
            clothing_detail += " Examina la referencia de ropa con atención y extrae solo la prenda: tipo, silueta, patrón de corte, escote, tirantes/mangas, largo, ajuste, colores, tejido, brillo, textura, estampado, costuras y adornos visibles. No copies a la persona, su cara, su cuerpo ni el fondo de esa referencia. Sustituye el mono chroma por la prenda o conjunto generado y ajústalo a la anatomía y pose reales de la BASE."
        if self.base_is_normal and self.slots["ropa"].image is None and clothing_type == "Otros":
            clothing_detail += " Como no hay una foto específica de ropa y se ha seleccionado Otros, toma la ropa visible en la foto BASE como referencia principal de estilo, sin copiarla de forma obligatoria si otras referencias aportan un conjunto más claro."
        clothing_desc = self.clothing_description()
        if clothing_desc:
            clothing_detail += " Los ajustes de largo y mangas seleccionados en la aplicación tienen prioridad sobre la referencia en esos aspectos."
        # En modo BODY + piernas descubiertas, la referencia superior es la única
        # autoridad de vestuario: evitamos que una regla genérica invente otro conjunto.
        if self.bare_legs_requested() and self.slots["parte_arriba"].image is not None:
            lines.append(
                "ROPA Y ESTILO: utiliza el BODY exacto de la referencia PARTE DE ARRIBA como prenda superior, "
                "conservando su corte, tejido, ajuste y cobertura opaca tal como se ven. "
                "Preséntalo como moda deportiva o de verano, en una escena cotidiana y natural. "
                "El BODY termina en su borde inferior real; desde ahí, ambas piernas aparecen descubiertas "
                "y los pies descalzos."
            )
        else:
            category_rule("ROPA GENERAL", "ropa", clothing_desc, clothing_detail)
        upper_detail = (
            f"La prenda superior está clasificada como {self.upper_clothing_var.get()}. "
            "La fotografía es la autoridad principal: identifica y reproduce exactamente la prenda que aparece, sin sustituirla por otra. Respeta su tipo y construcción real: si es crop top/crop, debe seguir siendo corto y dejar visible la misma zona de cintura/abdomen; si es un top de tirantes, conserva los tirantes y su anchura/posición; si es palabra de honor, manga corta, manga larga, asimétrica, body, camiseta u otro diseño, conserva exactamente esa configuración. No añadas mangas, no quites tirantes, no conviertas una prenda corta en larga ni al revés, no cierres ni abras el escote y no cambies el largo, la cobertura o el ajuste. Copia fielmente también el corte, escote, mangas o tirantes, largo, ajuste, color, tejido, textura, estampado, costuras y adornos visibles. La etiqueta de tipo es solo orientativa y NUNCA debe imponerse sobre lo que se ve en la foto. "
            "Aplica únicamente a la parte superior del cuerpo. No copies la persona ni el fondo."
        )
        lower_detail = (
            f"La prenda inferior está clasificada como {self.lower_clothing_var.get()}. "
            "Utiliza esta etiqueta solo para identificar el tipo; copia fielmente de la fotografía el corte, cintura, tiro, largo, ajuste, color, tejido, textura, estampado, costuras y adornos. "
            "Aplica únicamente a la parte inferior del cuerpo. No copies la persona ni el fondo."
        )
        category_rule("PARTE DE ARRIBA", "parte_arriba", "", upper_detail)
        if self.bare_legs_requested():
            leg_ref_number = slot_ref.get("parte_abajo")
            if leg_ref_number is not None:
                lines.append(
                    f"PIERNAS DESCUBIERTAS — REFERENCIA EXCLUSIVA: utiliza parte_abajo.jpg (imagen de referencia {leg_ref_number}) "
                    "únicamente para la anatomía, forma, proporciones y posición de las piernas. No copies la identidad, rostro, "
                    "torso, tono de piel, ropa ni fondo de la persona de esa referencia. Esta imagen NO es una referencia de color de piel."
                )
            lines.append(
                "PIERNAS Y PIES DESCUBIERTOS: muestra ambas piernas con piel humana natural desde el borde inferior "
                "real del BODY hasta los pies; la persona está descalza. Toma el tono de piel de la persona BASE, "
                "usando el rostro y las manos visibles como guía. Reconstruye anatomía y textura realistas, con "
                "iluminación y sombras coherentes con la escena y una pose natural y cotidiana."
            )
        else:
            category_rule("PARTE DE ABAJO", "parte_abajo", "", lower_detail)
        hair_color = self.hair_color_var.get()
        if hair_color == "Personalizado":
            hair_color = self.hair_custom_var.get().strip() or "un color personalizado que deberá concretarse"
        elif hair_color == "Fantasía":
            fantasy_tone = self.hair_fantasy_var.get().strip()
            hair_color = fantasy_tone if fantasy_tone and fantasy_tone != "Seleccionar tono" else "Fantasía sin tono seleccionado"
        hair_detail = "La referencia de PEINADO es un patrón visual ESTRICTO que debe reproducirse, no una inspiración libre. Conserva exactamente la disposición y dirección del cabello que aparecen en la imagen: lado concreto donde está la raya, recorrido y posición de la línea de la raya, hacia qué lado cae o se peina el cabello, dirección del flequillo y de los mechones delanteros, asimetría, silueta, reparto del volumen, longitud, capas, textura y ondas/rizos. Si el cabello largo cae o está peinado hacia la izquierda o la derecha en la referencia, debe caer hacia ESE MISMO LADO en el resultado. PROHIBIDO espejar, invertir, cambiar de lado, cambiar la raya, crear una raya centrada o reinterpretar libremente el peinado. No cambies la dirección del cabello para hacerlo más simétrico o estético. Replica la referencia con fidelidad y adapta solo lo imprescindible a la cabeza y perspectiva de la persona BASE. Extrae únicamente los rasgos capilares visibles; no copies la identidad, rostro ni fondo de la persona de referencia. No inventes mechones, capas, volumen, longitud, separaciones, cambios de raya ni detalles que no sean claramente visibles en la referencia; reproduce únicamente lo que realmente se ve. El color del cabello es independiente de su estructura: cambiar el color jamás debe cambiar corte, forma, longitud, volumen, capas, raya, dirección ni distribución del peinado."
        if hair_color == "Fantasía sin tono seleccionado":
            hair_detail += " Se ha seleccionado Fantasía, pero no un tono concreto. No inventes ni elijas un color: conserva el color de pelo de la BASE."
        elif hair_color != "Automático":
            hair_detail += f" COLOR DE PELO SELECCIONADO: {hair_color}. Si es un código hexadecimal, úsalo como referencia cromática aproximada. El color es independiente del peinado: modifica únicamente el color y conserva intactos corte, forma, longitud, volumen, capas, raya, dirección y distribución del cabello."
        hair_desc = self.hair_description()
        if hair_desc:
            hair_detail += " Los ajustes de flequillo, peinado y longitud seleccionados en la aplicación tienen prioridad sobre la referencia en esos aspectos."
        category_rule("PEINADO", "peinado", hair_desc, hair_detail)
        nail_desc = self.nail_description()
        nail_detail = "Analiza la referencia de uñas y reproduce únicamente los rasgos visibles del diseño: forma, longitud, color, acabado, patrón y decoración. No copies la mano, los dedos ni el tono de piel de la referencia."
        if nail_desc:
            nail_detail += " Los ajustes de longitud, forma y acabado seleccionados en la aplicación tienen prioridad sobre la referencia en esos aspectos."
        category_rule("UÑAS DE MANOS", "unas_manos", nail_desc, nail_detail)
        category_rule("UÑAS DE PIES", "unas_pies", "", "Utiliza esta fotografía exclusivamente como referencia del diseño de las uñas de los pies. Reproduce el color, acabado, patrón y decoración visibles, pero conserva exactamente la longitud, tamaño y forma natural de las uñas de los pies de la foto BASE: no las alargues, extiendas, remodeles ni alteres. Los selectores de longitud, forma y acabado de la aplicación se aplican únicamente a las uñas de las manos. Si no hay referencia específica de pies, conserva las uñas de los pies tal como aparecen en la foto BASE. No transfieras el diseño a las uñas de las manos ni copies la persona o el tono de piel de la referencia.")
        category_rule("CALZADO", "calzado", detail="Utiliza un calzado adecuado y conserva los detalles visibles de su diseño. Colócalo correctamente en los pies.")
        if accessory_refs:
            for item, n in accessory_refs:
                if item["kind"] == "Piercing":
                    lines.append(f'PIERCING: {item["filename"]} (imagen {n}) es la referencia del piercing. Colócala exclusivamente en {item["location"]}, respetando anatomía y escala. No añadas piercings adicionales ni cambies su ubicación.')
                else:
                    lines.append(f'ACCESORIO / JOYERÍA: {item["filename"]} (imagen {n}) es una referencia de {item["kind"].lower()}. Reproduce esa pieza con fidelidad y colócala correctamente. No la sustituyas ni añadas piezas no solicitadas.')
        else:
            lines.append("ACCESORIOS Y JOYERÍA: no añadas piezas innecesarias ni inventes piercings.")
        for item in self.tattoos:
            n = add_ref(item["filename"], f'referencia de tatuaje · {item.get("location") or "ubicación sin indicar"}', item["image"])
            location = item.get("location", "").strip()
            if location:
                lines.append(f'TATUAJE: utiliza {item["filename"]} (imagen {n}) como referencia exacta del diseño y colócalo exclusivamente en {location}. Conserva el diseño, proporciones y orientación; intégralo de forma natural en la superficie de la piel, curvatura corporal, perspectiva e iluminación. Determina primero la POSE FINAL: si existe foto de pose, utiliza esa pose; si no, improvisa una pose coherente a partir de la BASE y las demás referencias. Reconoce visualmente si el punto exacto seleccionado ({location}) queda visible en esa pose y encuadre. Coloca el tatuaje solo si esa zona está visible y descubierta; si queda oculta por ropa/pelo, orientada hacia otro lado, fuera del encuadre o no se distingue, omítelo. Nunca lo traslades a otra parte del cuerpo, lo dupliques ni alteres una pose elegida solo para mostrarlo.')
            else:
                lines.append(f'TATUAJE: {item["filename"]} (imagen {n}) es una referencia de diseño pendiente de ubicación. No inventes su colocación.')

        category_rule(
            "FONDO", "fondo", self.background_text.get(),
            "Analiza la foto de fondo y extrae únicamente el escenario: ubicación/interior, paredes, suelo, muebles, objetos, distribución, paleta de color, perspectiva, punto de vista de cámara y tipo/dirección de luz. Si también hay texto, combínalo. Integra a la persona ajustando escala, perspectiva, iluminación, sombras y reflejos. No copies a las personas que aparezcan en la referencia."
        )
        category_rule(
            "POSE CORPORAL", "pose", self.pose_text.get(),
            (
                "PRIORIDAD ABSOLUTA: la pose final debe ser NATURAL, relajada, espontánea y físicamente cómoda, "
                "como en una fotografía cotidiana. Si se adjunta una foto de pose, inspírate en ella para orientar "
                "la postura y especialmente la disposición y orientación de las piernas, pero NO la copies rígidamente. "
                "Adapta libremente sus elementos útiles a la anatomía, equilibrio y movimiento natural de la persona BASE, "
                "al BODY y a la escena. Si algún detalle de la referencia produce una postura forzada, rígida o incómoda, "
                "descártalo y prioriza siempre una pose natural. No copies identidad, rostro, complexión, ropa ni fondo."
                if self.bare_legs_requested() else
                "Utiliza la foto de pose como referencia visual autoritativa y reproduce fielmente la posición, orientación y postura exactas que aparecen en ella: torso, distribución del peso, inclinación de hombros y caderas, brazos/manos, piernas, pies y cabeza. No reinterpretes, simplifiques, aproximes ni sustituyas la pose. Adáptala a la anatomía real de la persona BASE sin copiar la identidad, rostro, complexión, ropa ni fondo de la persona de referencia."
            )
        )

        if self.bare_legs_requested() and self.slots["pose"].image is None:
            lines.append(
                "POSE NATURAL — PRIORIDAD ABSOLUTA: al no haber una foto de pose, utiliza la postura de la BASE "
                "como punto de partida. Elige o adapta una postura natural, relajada, espontánea y físicamente cómoda, "
                "como en una fotografía cotidiana. Ajusta solo lo necesario para que las piernas descubiertas y el BODY "
                "se integren de forma anatómicamente creíble. Evita poses rígidas, forzadas, exageradas o artificiales."
            )

        # Importaciones faciales selectivas desde Pose o, si no existe, otra referencia no BASE.
        selected_expressions = self.selected_expression_imports()
        if selected_expressions:
            expression_source = self.expression_reference_key()
            source_number = slot_ref.get(expression_source) if expression_source else None
            if source_number is not None:
                lines.extend(self.expression_import_lines_es(
                    source_number, FILE_NAMES[expression_source], selected_expressions
                ))
            else:
                lines.append("IMPORTACIÓN DE EXPRESIONES FACIALES: no hay una referencia válida distinta de BASE; conserva la expresión de la foto BASE.")

        lines.append("FIDELIDAD OBLIGATORIA: conserva la identidad, rostro y rasgos faciales de la persona. No cambies las proporciones corporales por iniciativa propia. Solo modifica las características corporales que estén expresamente seleccionadas en los controles de la aplicación.")
        lines.append("PRIORIDAD ABSOLUTA DE LOS AJUSTES DE LA APLICACIÓN: todas las casillas activadas y opciones seleccionadas por el usuario son instrucciones obligatorias. Aplica cada ajuste corporal seleccionado —incluidos tamaño de pecho, cintura, caderas, figura, altura, complexión y hombros— con la intensidad elegida. Estos ajustes prevalecen sobre las proporciones que aparezcan en cualquier fotografía de referencia; las referencias solo aportan los detalles de su categoría asignada. No modifiques características corporales que no estén seleccionadas.")
        lines.append("AFEITADO OBLIGATORIO EN TODAS LAS FOTOS: el resultado final debe mostrar siempre el rostro completamente afeitado, sin barba, bigote, perilla ni sombra de barba, aunque la casilla de vello facial no esté marcada. Mantén textura de piel realista y evita el suavizado artificial.")
        if adj:
            lines.append("AJUSTES CORPORALES Y DE ASPECTO SELECCIONADOS EN LA APLICACIÓN:")
            lines.extend(adj)
            intensity_text = {
                "Sutil": "sutil: cambios discretos pero visibles, muy naturales",
                "Moderada": "moderada: cambios claramente visibles, naturales y proporcionados",
                "Marcada": "marcada: cambios muy evidentes, sin deformar la anatomía ni resultar irreales",
            }.get(self.intensity_var.get(), "moderada: cambios claramente visibles, naturales y proporcionados")
            lines.append(f"INTENSIDAD DE LOS CAMBIOS CORPORALES: {intensity_text}.")
        lines.extend([
            "ELIMINACIÓN DEL CHROMA: elimina todos los restos de color verde, azul u otro color de chroma, incluidos los que queden en la ropa, cubiertas del rostro, manos o pies. Sustitúyelos por piel natural o por la ropa seleccionada, según corresponda.",
            "COHERENCIA DEL CONJUNTO: coordina colores, materiales, texturas y acabados de ropa, cabello, uñas, maquillaje, joyería y calzado. La armonía nunca debe imponerse sobre una referencia específica o una instrucción escrita. Adapta toda la ropa a la pose y anatomía reales de la persona de la BASE.",
            "REALISMO Y REVISIÓN FINAL: conserva anatomía y proporciones realistas. Revisa manos, dedos, uñas, orejas, cabello, tejidos, colocación de joyas, calzado, iluminación y sombras. Los pendientes van en las orejas, los anillos en los dedos y las pulseras en las muñecas. Mantén poros y textura cutánea natural, variaciones reales de luz y pequeñas imperfecciones; evita piel artificial o plastificada, retoque excesivo, bordes recortados, perspectivas incoherentes, dedos de más, joyas duplicadas y detalles deformes. Si una referencia está borrosa o no permite distinguir un detalle, utiliza únicamente lo que realmente pueda verse; no inventes detalles que no se aprecian.",
            "FIDELIDAD CROMÁTICA Y DE MATERIALES: conserva los tonos exactos, matices, contraste y distribución de color de cada referencia. No cambies colores para armonizar el conjunto. Reproduce la textura real del tejido y sus detalles finos: trama, punto, encaje, transparencias, brillo, acabado mate, bordados y relieve; no alises ni sustituyas las superficies.",
            "PROPORCIONES Y CAÍDA NATURAL: conserva la anatomía y las proporciones de la persona BASE, salvo los ajustes expresamente seleccionados. No estilices, adelgaces, ensanches ni embellezcas el cuerpo por iniciativa propia. La ropa debe seguir la gravedad y adaptarse al cuerpo sin deformaciones.",
            "COHERENCIA DE ILUMINACIÓN: integra persona, ropa, cabello y fondo con la dirección y temperatura de luz, exposición, sombras de contacto y reflejos coherentes con la fotografía BASE y la escena. Evita iluminación plana, halos y aspecto de recorte.",
            "FIDELIDAD DEL CABELLO: conserva el color de referencia, raíces, mechas, variaciones tonales, textura, volumen, longitud, capas, raya y dirección. No recolorees, espejes, aplastes, infles ni reinterpretes el peinado, salvo que un ajuste específico solicite exactamente ese cambio.",
            ("Mantén un resultado elegante, realista y no explícito. La prenda superior seleccionada permanece puesta y las piernas quedan descubiertas únicamente porque se ha solicitado expresamente."
             if self.bare_legs_requested() else
             "Mantén un resultado elegante, realista y completamente vestido. No alteres la identidad de la persona. No añadas objetos ajenos ni cambies categorías que se hayan especificado expresamente."),
        ])
        extra = self.extra.get("1.0", "end").strip()
        if extra:
            lines.append(f"INSTRUCCIONES ADICIONALES DEL USUARIO (también deben cumplirse): {extra}")
        lines.append(self.output_format_line())
        lines.append(f"GENERACIÓN ÚNICA — TODAS LAS REFERENCIAS A LA VEZ: utiliza {base_filename} como BASE y analiza/aplica conjuntamente TODAS las fotografías de referencia adjuntas y todas las opciones seleccionadas en esta misma petición. Cada referencia conserva exclusivamente la función de su categoría. No dividas el trabajo en parte 1 y parte 2, no generes una imagen intermedia, no pidas un segundo turno ni descartes referencias activas. Devuelve exactamente una única imagen final fotorrealista.\nEJECUCIÓN Y ENTREGA: edita ahora los archivos adjuntos y devuelve una única imagen final fotorrealista basada en {base_filename}. No respondas ofreciendo redactar otro prompt. Si no recibes realmente los archivos adjuntos, pide que se adjunten; no describas una edición que no has realizado. Respeta el formato seleccionado ({self.output_format_var.get()}); si la herramienta no permite fijar la codificación, devuelve la imagen en su formato nativo con la máxima resolución y calidad disponibles.")
        return "\n".join(lines), order

    # ------------------------------------------------------------------
    # MODO GRATUITO: PAQUETE DE FOTOS + MENSAJE

