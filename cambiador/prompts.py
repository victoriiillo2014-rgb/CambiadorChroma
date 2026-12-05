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
    def secondary_inspiration_line_en():
        """Permite inspiración secundaria de otras referencias, nunca de la BASE."""
        return (
            "SECONDARY INSPIRATION: when a visual category has no dedicated reference and no explicit "
            "app setting or written instruction, use suitable visible cues from the other attached non-BASE reference images "
            "as secondary inspiration for that missing category. Do not use the BASE as a style source. "
            "Never copy a reference person's identity, and never override a category that has its own "
            "dedicated reference, explicit user-selected setting or written instruction."
        )

    @staticmethod
    def secondary_inspiration_line_es():
        """Permite inspiración secundaria de otras referencias, nunca de la BASE."""
        return (
            "INSPIRACIÓN SECUNDARIA: cuando una categoría visual no tenga referencia propia ni un ajuste "
            "explícito en la aplicación ni una indicación escrita, utiliza como inspiración secundaria los rasgos adecuados que "
            "puedan observarse en las demás referencias adjuntas, nunca en la foto BASE. No copies la "
            "identidad de ninguna persona de referencia ni alteres una categoría que sí tenga referencia "
            "propia o una opción seleccionada expresamente."
        )

    @staticmethod
    def image_tool_line():
        """Ordena editar las imágenes adjuntas, no redactar otro prompt."""
        return ("ORDEN DIRECTA: REALIZA AHORA LA EDICIÓN DE TODAS LAS FOTOGRAFÍAS ADJUNTAS EN UNA SOLA GENERACIÓN Y DEVUELVE UNA ÚNICA IMAGEN FINAL. "
                "La fotografía BASE y TODAS las referencias disponibles deben analizarse y aplicarse conjuntamente en esta misma petición. "
                "Cada referencia tiene prioridad en la categoría asignada. Si otra categoría no tiene referencia propia ni instrucción, puede inspirarse secundariamente en las demás referencias no BASE, sin copiar identidades ni alterar la categoría asignada. "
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
        has_body_adjustments = bool(out)
        v = self.check_vars
        if v["sin_vello_facial"].get():
            out.append("- AFEITADO FACIAL COMPLETO: elimina por completo el vello de barba, bigote, perilla, mentón, mejillas, mandíbula y patillas. No basta con retirar el pelo visible: elimina también la sombra gris, azulada u oscura, los puntos de folículos y cualquier textura o tonalidad que sugiera barba recién afeitada. Deja únicamente esas zonas de crecimiento de vello facial limpias, suaves y uniformes, con tono de piel natural y aspecto delicadamente suavizado/feminizado, sin alterar la identidad, la forma ni la estructura del rostro. No suavices ni retoques el resto de la cara.")
        if v["sin_bulto"].get():
            out.append("- SILUETA: dejar lisa y plana la zona de la entrepierna bajo la ropa, sin bulto visible.")
        if v["sin_vello"].get():
            out.append("- VELLO CORPORAL: eliminar el vello visible de brazos, piernas y demás zonas de piel visibles, manteniendo un aspecto natural.")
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
            "Preserve realistic skin texture, natural facial asymmetry, believable anatomy, material behavior, reflections, shadows and camera perspective. Avoid plastic-looking skin, excessive retouching, artificial proportions, oversharpening and CGI appearance.",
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
        if v["sin_vello_facial"].get():
            out.append("- COMPLETE FACIAL SHAVE: completely remove facial hair from the beard area, moustache, goatee, chin, cheeks, jawline and sideburns. Do not merely remove visible hair: also eliminate grey, bluish or dark beard shadow, follicle dots and any texture or tone suggesting freshly shaved stubble. Leave only these facial-hair growth areas clean, smooth and even, with a natural skin tone and a delicately softened/feminized appearance, without changing the person’s identity, facial shape or structure. Do not smooth or retouch the rest of the face.")
        if v["sin_bulto"].get():
            out.append("- SILHOUETTE: make the groin area under the clothing look smooth and flat, with no visible bulge.")
        if v["sin_vello"].get():
            out.append("- BODY HAIR: remove visible hair from the arms, legs and other visible skin, leaving smooth natural-looking skin.")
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
        lines.append(
            f"MY OWN PHOTO — VIRTUAL CLOTHING TRY-ON: the BASE image ({base_filename}) shows me. I am using this app to try on the selected clothes virtually and preview how they look on me, as in a personal fitting room or fashion catalogue. Edit my own photograph for this clothing try-on; do not create a different person. "
            "Keep my recognizable identity, face and natural physical characteristics. The additional images are separate visual references, each used only for its assigned purpose."
        )
        if self.base_is_normal:
            old_clothes = "current clothes"
        else:
            old_clothes = "chroma suit"
        adj = self.adjustment_lines_en()
        tone = self.skin_tone_var.get()
        tone_changes = (tone in ("Más claro", "Más oscuro")
                        or (tone == "Personalizado" and self.skin_reference_image is not None))
        if tone_changes:
            lines.append("Preserve the person's identity and body proportions except for selected adjustments. Change skin tone only as explicitly selected.")
        else:
            lines.append("Preserve the person's identity, natural skin tone and body proportions except for explicitly selected adjustments.")
        lines.append("Only change what is listed below.")
        lines.append("BASE IDENTITY: preserve the same recognizable person, facial features, expression and natural anatomy. Use references only for the visual changes requested.")
        lines.append("ANATOMY PRIORITY: preserve the BASE person's natural anatomy, body shape and proportions unless a specific body change is explicitly selected in the app. Apply every selected anatomical adjustment accurately; never flatten, reduce, enlarge, masculinize or otherwise alter an unselected feature. Fit the clothing to the resulting anatomy, not the other way around.")
        lines.append("PHONE OBSTRUCTION: if a mobile phone in the BASE photo covers any part of the face, remove only the phone and naturally reconstruct the hidden facial area from the visible features. Preserve identity, proportions and expression. If it does not cover the face, leave it unchanged.")
        if adj:
            lines.append("SELECTED APP SETTINGS: apply every enabled option and body adjustment at its chosen intensity. These explicit settings take priority over conflicting proportions in references; preserve all unselected characteristics from the BASE photo.")
        lines.append("PHOTOGRAPHIC INTEGRATION: keep perspective, scale, lighting and shadows coherent so the result looks like one natural photograph.")
        if (self.slots["ropa"].image is not None or self.slots["parte_arriba"].image is not None
                or (self.slots["parte_abajo"].image is not None and not self.bare_legs_requested())):
            lines.append("GARMENT FIDELITY: reproduce the visible cut, fit, colors, material and construction of the selected clothing references. Keep unclear or hidden details simple rather than guessing.")
        if self.accessories or self.tattoos:
            lines.append("ACCESSORY FIDELITY: reproduce only the selected items, in their specified locations and realistic scale.")
        if self.slots["pose"].image is not None or self.pose_text.get().strip() or self.bare_legs_requested():
            lines.append("NATURAL PHYSICAL INTEGRATION: adapt the selected pose and clothing to the BASE person's real anatomy and balance.")
        if self.slots["peinado"].image is not None:
            lines.append("HAIR FIDELITY: follow the selected hair reference and settings without inventing unseen details. A color change must not alter hairstyle structure.")
        elif self.hair_description() or self.hair_color_var.get() not in ("Automático", AUTO):
            lines.append("HAIR SETTINGS: apply only the selected hair changes. Preserve the BASE hairstyle structure and all hair characteristics that were not selected for change.")

        # Ropa: no generar un conjunto genérico si ya hay referencias específicas
        # para las prendas superior/inferior.
        ctype = self.clothing_var.get() or "Otros"
        bits = [b for b in (
            f"length: {self._en(GARMENT_LENGTH_EN, self.garment_length_var.get())}" if self._en(GARMENT_LENGTH_EN, self.garment_length_var.get()) else "",
            f"sleeves: {self._en(SLEEVE_EN, self.sleeves_var.get())}" if self._en(SLEEVE_EN, self.sleeves_var.get()) else "",
        ) if b]
        has_upper = self.slots["parte_arriba"].image is not None
        has_lower = self.slots["parte_abajo"].image is not None
        text = None
        if self.bare_legs_requested() and has_upper:
            # La referencia superior y la composición del conjunto ya describen esta transformación.
            text = None
        elif self.slots["ropa"].image is not None:
            n = ref(FILE_NAMES["ropa"], NAMES["ropa"], self.slots["ropa"].image)
            text = f"- CLOTHING: use image {n} ({FILE_NAMES['ropa']}) for the complete outfit. Reproduce its visible garment types, cut, colors, fabric, texture and details, fitting them naturally to the BASE person's anatomy. Do not copy the reference person's identity or background."
            if ctype != "Otros":
                text += f" Garment type: {CLOTHING_EN.get(ctype, ctype)}."
            if bits:
                text += f" Selected garment details: {', '.join(bits)}."
        elif not has_upper and not has_lower:
            text = f"- CLOTHING: replace the {old_clothes} with {CLOTHING_EN.get(ctype, 'an appropriate outfit')}"
            text += f" ({', '.join(bits)})." if bits else "."
        if text:
            if self.avoid_cleavage_var.get():
                text += " Use a closed, modest neckline."
            lines.append(text)
        if has_upper:
            n = ref(FILE_NAMES["parte_arriba"], NAMES["parte_arriba"], self.slots["parte_arriba"].image)
            upper_type_label = "sports leotard (one-piece sports garment)" if self.upper_clothing_var.get() == "Body" else self.upper_clothing_var.get()
            upper_line = f"- UPPER-BODY CLOTHING: use image {n} ({FILE_NAMES['parte_arriba']}) only for the upper garment ({upper_type_label}). Reproduce its visible cut, neckline, sleeves or straps, length, fit, color, fabric, texture and details."
            if self.upper_clothing_var.get() == "Body":
                upper_line += " Describe it as a sports leotard when its visible design supports that classification. Reproduce its actual construction, cut and coverage faithfully; do not invent sports, swimwear, costume or cosplay features that are not visible."
            lines.append(upper_line)
        if has_upper and not has_lower and not self.bare_legs_requested():
            lines.append("- LOWER-BODY COVERAGE: keep the legs naturally covered with a simple, neutral lower garment that completes the selected upper garment. Use other attached references as secondary inspiration when available; do not invent elaborate details.")
        if self.bare_legs_requested():
            lines.append("- OUTFIT COMPOSITION: reproduce the sports leotard reference faithfully, preserving its visible design, color, fabric, cut, neckline, straps, fit, finishes and actual coverage. Do not relabel or reinterpret the garment as sportswear, swimwear, a costume or cosplay unless that is genuinely supported by its visible design. Preserve the person's original silhouette and proportions except for explicitly selected adjustments. Keep the overall composition natural and balanced. Do not invent changes to the garment. Preserve footwear and all other elements specified by their respective reference images.")
        elif has_lower:
            n = ref(FILE_NAMES["parte_abajo"], NAMES["parte_abajo"], self.slots["parte_abajo"].image)
            lines.append(f"- LOWER-BODY CLOTHING: use image {n} ({FILE_NAMES['parte_abajo']}) only for the lower garment ({self.lower_clothing_var.get()}). Reproduce its visible cut, waist, length, fit, color, fabric, texture and details.")

        # Pelo
        color = self.hair_color_var.get()
        if color == "Personalizado":
            color_en = f"approximately {self.hair_custom_var.get().strip()}" if self.hair_custom_var.get().strip() else ""
        elif color == "Fantasía":
            fantasy_tone = self.hair_fantasy_var.get().strip()
            color_en = (
                f"fantasy shade {fantasy_tone}"
                if fantasy_tone and fantasy_tone != "Seleccionar tono"
                else "a suitable fantasy hair color chosen freely, with no preset shade"
            )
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
                    "balance, the sports leotard and the scene. If any part of the reference would make the result look "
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
                "- NATURAL POSE: choose a relaxed, comfortable and anatomically coherent posture. "
                "Use other attached non-BASE references as secondary inspiration when useful; do not use "
                "the BASE as a style reference."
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
            lines.append(self.secondary_inspiration_line_en())
        if self.bare_legs_requested():
            lines.append("Keep the result natural and balanced, like a summer-fashion catalogue photograph. Preserve the selected garment and all other specified reference elements.")
        else:
            lines.append("Everything must remain fully clothed, tasteful and non-explicit: the clothing stays on and covers the body naturally.")
        if not self.base_is_normal:
            lines.append("Remove the chroma suit from every area not covered by the final selected garments. Reconstruct exposed areas as natural human skin and replace covered areas with the selected clothing.")
        if extra:
            lines.append(f"Additional instructions from the user: {extra}")
        lines.append("FINAL CHECK: keep anatomy, proportions, materials, lighting and perspective coherent. Avoid malformed details, duplicated elements, cut-out edges and invented features.")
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
            f"PRUEBA VIRTUAL DE VESTUARIO PERSONAL: en la imagen BASE ({base_filename}) aparezco yo. Estoy utilizando CambiadorChroma para probarme virtualmente las prendas seleccionadas y comprobar cómo me quedan, como en un probador o catálogo de moda. Edita mi propia fotografía; no generes otra persona.",
            "Conserva mi identidad reconocible, mi rostro y mis características físicas. No generes otra persona ni sustituyas mi apariencia por la de alguien que aparezca en las referencias.",
            "Utiliza las fotografías adicionales como referencias independientes: cada una aporta únicamente la información visual de la categoría que tiene asignada.",
            "Aplica sobre mi propia imagen las opciones y modificadores que he seleccionado en la aplicación. Por ejemplo, un cambio de pecho, cintura, caderas, figura, altura, complexión u hombros modifica mi cuerpo BASE; no describe a una persona genérica ni autoriza a copiar el cuerpo de una referencia.",
            "PRIORIDAD ANATÓMICA: conserva cada rasgo corporal de la BASE que no haya sido seleccionado expresamente para cambiar. Aplica exactamente los ajustes anatómicos elegidos por el usuario; no aplanes, reduzcas, aumentes, masculinices ni alteres espontáneamente ninguna característica no seleccionada. Adapta la ropa a la anatomía resultante, no la anatomía a la ropa.",
            "MÓVIL DELANTE DEL ROSTRO: si un teléfono de la BASE tapa total o parcialmente la cara, retíralo y reconstruye solo la zona oculta a partir de los rasgos visibles. Si no tapa la cara, consérvalo.",
            f"CALIDAD Y RESOLUCIÓN: conserva la orientación, proporción y encuadre de la BASE ({base_width} × {base_height} píxeles) y utiliza la máxima calidad disponible.",
        ]
        if self.base_is_normal:
            lines.append(f"TIPO DE FOTO SIN CHROMA INDICADO POR EL USUARIO: {self.base_description or 'persona con ropa normal'}.")
            if self.base_description.lower() == "uñas":
                lines.append("MODO MANO / UÑAS: la fotografía base muestra una mano. No conviertas la mano en mono chroma ni generes una persona de cuerpo entero. Conserva mano, dedos, anatomía, tono de piel, encuadre y pose originales. Edita únicamente las uñas siguiendo la referencia específica y las instrucciones de uñas; no cambies nada más de la imagen.")
            else:
                lines.append("PASO PREVIO OBLIGATORIO — CONVERTIR LA ROPA EN MONO CHROMA: sustituye las prendas de la persona por un mono enterizo verde chroma uniforme y mate. Conserva identidad, rostro, cabello, piel visible, anatomía, proporciones, postura, manos, pies, iluminación, encuadre y fondo. No conviertas la piel en verde. El mono es una base técnica temporal, no el vestuario final.")
                lines.append("PASO SIGUIENTE — APLICAR LOS CAMBIOS: sustituye el mono chroma por las prendas seleccionadas y reconstruye como piel natural las zonas que deban quedar descubiertas.")

        def add_ref(filename, label, image):
            number = len(order) + 2
            order.append({"filename": filename, "label": label, "image": image})
            lines.append(f"IMAGEN DE REFERENCIA {number}: {filename} — {label}.")
            return number

        if self.skin_tone_var.get() == "Personalizado" and self.skin_reference_image is not None:
            add_ref("tono_piel_referencia.jpg", "referencia exclusiva para el tono de piel", self.skin_reference_image)
            lines.append("TONO DE PIEL: utiliza la fotografía tono_piel_referencia.jpg exclusivamente como referencia cromática para el tono de piel. No copies su identidad, rostro, cuerpo, pose, ropa ni iluminación.")

        slot_ref = {}
        for key in ("fondo", "ropa", "parte_arriba", "parte_abajo", "peinado", "pose", "calzado", "unas_manos", "unas_pies"):
            # En modo BODY, evitar referencias genéricas que puedan contradecir
            # la prenda superior o introducir instrucciones anatómicas antiguas.
            if key == "ropa" and self.bare_legs_requested():
                continue
            if key == "parte_abajo" and self.bare_legs_requested():
                continue
            img = self.slots[key].image
            if img is not None:
                label = NAMES[key]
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
                # Sin fotografía cargada, incluir solo el ajuste escrito; nunca describir una referencia inexistente.
                lines.append(f"{title}: {desc}.")
            else:
                return

        clothing_type = self.clothing_var.get() or "Otros"
        clothing_detail = f"El tipo de prenda identificado en la referencia es {clothing_type}. Usa esta clasificación para entender la estructura general de la ropa: Vestido = una sola prenda tipo vestido; Conjunto = varias prendas coordinadas; Bikini = conjunto de dos piezas de baño; Bañador = una sola pieza de baño; Falda y top = falda más parte superior; Pantalón y top = pantalón más parte superior; Conjunto deportivo = ropa deportiva coordinada; Mono = prenda de una sola pieza tipo jumpsuit. Si es Otros, interpreta la ropa a partir de lo que realmente se ve. Esta etiqueta sirve para situar la referencia, pero NO debe sustituir ni inventar detalles: respeta fielmente el diseño, corte, color, tejido y demás características visibles en la foto. No cambies la categoría por otra."
        if self.avoid_cleavage_var.get():
            clothing_detail += " EVITAR ESCOTE: diseña la prenda sin escote pronunciado ni abertura que exponga el pecho; utiliza un corte cerrado o discreto, sin alterar el tamaño de pecho elegido."
        if self.bare_legs_requested() and self.slots["parte_arriba"].image is not None:
            clothing_detail += " La referencia de PARTE DE ARRIBA define un maillot deportivo de una sola pieza: conserva exactamente su corte, tejido, ajuste, opacidad y cobertura tal como se ven. Describe su categoría de forma fiel a su diseño visible; no la reclasifiques como ropa deportiva, baño, disfraz o cosplay si la imagen no lo respalda."
        else:
            clothing_detail += " Examina la referencia de ropa con atención y extrae solo la prenda: tipo, silueta, patrón de corte, escote, tirantes/mangas, largo, ajuste, colores, tejido, brillo, textura, estampado, costuras y adornos visibles. No copies a la persona, su cara, su cuerpo ni el fondo de esa referencia. Sustituye el mono chroma por la prenda o conjunto generado y ajústalo a la anatomía y pose reales de la BASE."
        clothing_desc = self.clothing_description()
        if clothing_desc:
            clothing_detail += " Los ajustes de largo y mangas seleccionados en la aplicación tienen prioridad sobre la referencia en esos aspectos."
        # En el modo BODY, la referencia superior define exclusivamente la prenda.
        # La composición se describe de forma general, sin instrucciones anatómicas explícitas.
        if self.bare_legs_requested() and self.slots["parte_arriba"].image is not None:
            lines.append(
                "PRENDA DE UNA SOLA PIEZA — REFERENCIA EXCLUSIVA: utiliza la fotografía de PARTE DE ARRIBA exclusivamente para reproducir esa prenda superior. "
                "Respeta fielmente su diseño visible: color, tejido, textura, escote, tirantes, mangas, corte, ajuste, opacidad, cobertura y acabados. "
                "Conserva su condición de prenda de vestir y su diseño original. Intégralo de forma natural sobre el cuerpo de la persona de la foto BASE."
            )
            lines.append(
                "COMPOSICIÓN DEL CONJUNTO: reproduce la prenda de referencia respetando fielmente su diseño, color, tejido, corte, escote, tirantes, acabados y cobertura real. No la describas con una categoría distinta de la que corresponda a su aspecto visible. "
                "Integra la prenda en la fotografía BASE como parte de un conjunto de moda de verano. "
                "Mantén la silueta y las proporciones originales de la persona. La composición debe mostrar la continuidad natural del cuerpo y las piernas, "
                "con una presentación equilibrada y propia de una fotografía de catálogo de moda. "
                "Respeta el diseño original de la prenda y no inventes modificaciones en ella. "
                "Conserva el calzado y los demás elementos indicados por sus respectivas fotografías de referencia."
            )
        elif self.slots["ropa"].image is not None or (clothing_desc and not (self.slots["parte_arriba"].image is not None or self.slots["parte_abajo"].image is not None)):
            category_rule("ROPA GENERAL", "ropa", clothing_desc, clothing_detail)
        upper_detail = (
            f"La prenda superior está clasificada como {'maillot deportivo de una sola pieza' if self.upper_clothing_var.get() == 'Body' else self.upper_clothing_var.get()}. "
            "La fotografía es la autoridad principal: identifica y reproduce exactamente la prenda que aparece, sin sustituirla por otra. Respeta su tipo y construcción real: si es crop top/crop, debe seguir siendo corto y dejar visible la misma zona de cintura/abdomen; si es un top de tirantes, conserva los tirantes y su anchura/posición; si es palabra de honor, manga corta, manga larga, asimétrica, maillot deportivo de una sola pieza, camiseta u otro diseño, conserva exactamente esa configuración. No añadas mangas, no quites tirantes, no conviertas una prenda corta en larga ni al revés, no cierres ni abras el escote y no cambies el largo, la cobertura o el ajuste. Copia fielmente también el corte, escote, mangas o tirantes, largo, ajuste, color, tejido, textura, estampado, costuras y adornos visibles. La etiqueta de tipo es solo orientativa y NUNCA debe imponerse sobre lo que se ve en la foto. "
            "Aplica únicamente a la parte superior del cuerpo. No copies la persona ni el fondo."
        )
        if self.upper_clothing_var.get() == "Body":
            upper_detail += " Describe esta prenda como un maillot deportivo cuando su diseño visible corresponda a esa categoría. Respeta exactamente su construcción, corte y cobertura; no inventes características deportivas, de baño, disfraz o cosplay que no aparezcan en la fotografía."
        lower_detail = (
            f"La prenda inferior está clasificada como {self.lower_clothing_var.get()}. "
            "Utiliza esta etiqueta solo para identificar el tipo; copia fielmente de la fotografía el corte, cintura, tiro, largo, ajuste, color, tejido, textura, estampado, costuras y adornos. "
            "Aplica únicamente a la parte inferior del cuerpo. No copies la persona ni el fondo."
        )
        if not self.bare_legs_requested():
            category_rule("PARTE DE ARRIBA", "parte_arriba", "", upper_detail)
            if self.slots["parte_arriba"].image is not None and self.slots["parte_abajo"].image is None:
                lines.append("PARTE INFERIOR: mantén las piernas cubiertas con una prenda inferior sencilla y neutra que complete la prenda superior. Utiliza otras referencias adjuntas como inspiración secundaria cuando resulte útil, sin inventar detalles elaborados.")
        if self.bare_legs_requested():
            # La continuidad corporal queda cubierta por COMPOSICIÓN DEL CONJUNTO;
            # no añadir instrucciones anatómicas específicas ni otra prenda inferior.
            pass
        else:
            category_rule("PARTE DE ABAJO", "parte_abajo", "", lower_detail)
        hair_color = self.hair_color_var.get()
        if hair_color == "Personalizado":
            hair_color = self.hair_custom_var.get().strip() or "un color personalizado que deberá concretarse"
        elif hair_color == "Fantasía":
            fantasy_tone = self.hair_fantasy_var.get().strip()
            hair_color = (
                fantasy_tone
                if fantasy_tone and fantasy_tone != "Seleccionar tono"
                else "un color fantasía adecuado, elegido libremente y sin tono preseleccionado"
            )
        hair_detail = "La referencia de PEINADO es un patrón visual ESTRICTO que debe reproducirse, no una inspiración libre. Conserva exactamente la disposición y dirección del cabello que aparecen en la imagen: lado concreto donde está la raya, recorrido y posición de la línea de la raya, hacia qué lado cae o se peina el cabello, dirección del flequillo y de los mechones delanteros, asimetría, silueta, reparto del volumen, longitud, capas, textura y ondas/rizos. Si el cabello largo cae o está peinado hacia la izquierda o la derecha en la referencia, debe caer hacia ESE MISMO LADO en el resultado. PROHIBIDO espejar, invertir, cambiar de lado, cambiar la raya, crear una raya centrada o reinterpretar libremente el peinado. No cambies la dirección del cabello para hacerlo más simétrico o estético. Replica la referencia con fidelidad y adapta solo lo imprescindible a la cabeza y perspectiva de la persona BASE. Extrae únicamente los rasgos capilares visibles; no copies la identidad, rostro ni fondo de la persona de referencia. No inventes mechones, capas, volumen, longitud, separaciones, cambios de raya ni detalles que no sean claramente visibles en la referencia; reproduce únicamente lo que realmente se ve. El color del cabello es independiente de su estructura: cambiar el color jamás debe cambiar corte, forma, longitud, volumen, capas, raya, dirección ni distribución del peinado."
        if hair_color == "Fantasía sin tono seleccionado":
            hair_detail += " Se ha seleccionado Fantasía, pero no un tono concreto. No inventes ni elijas un color: conserva el color de pelo de la BASE."
        elif hair_color != "Automático":
            hair_detail += f" COLOR DE PELO SELECCIONADO: {hair_color}. Si es un código hexadecimal, úsalo como referencia cromática aproximada. El color es independiente del peinado: modifica únicamente el color y conserva intactos corte, forma, longitud, volumen, capas, raya, dirección y distribución del cabello."
        hair_desc = self.hair_description()
        if hair_desc:
            hair_detail += " Los ajustes de flequillo, peinado y longitud seleccionados en la aplicación tienen prioridad sobre la referencia en esos aspectos."
        elif hair_color != "Automático":
            hair_desc = f"Color de pelo seleccionado: {hair_color}."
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
        for item in self.tattoos:
            n = add_ref(item["filename"], f'referencia de tatuaje · {item.get("location") or "ubicación sin indicar"}', item["image"])
            location = item.get("location", "").strip()
            if location:
                lines.append(f'TATUAJE: utiliza {item["filename"]} (imagen {n}) como referencia exacta del diseño y colócalo exclusivamente en {location}. Conserva el diseño, proporciones y orientación; intégralo de forma natural en la superficie de la piel, curvatura corporal, perspectiva e iluminación. Determina primero la POSE FINAL: si existe una foto de pose, utiliza esa pose; si no, toma inspiración de las demás referencias no BASE. Si no aportan orientación útil, elige una postura natural y coherente sin usar la BASE como referencia de estilo. Reconoce visualmente si el punto exacto seleccionado ({location}) queda visible en esa pose y encuadre. Coloca el tatuaje solo si esa zona está visible y descubierta; si queda oculta por ropa/pelo, orientada hacia otro lado, fuera del encuadre o no se distingue, omítelo. Nunca lo traslades a otra parte del cuerpo, lo dupliques ni alteres una pose elegida solo para mostrarlo.')
            else:
                lines.append(f'TATUAJE: {item["filename"]} (imagen {n}) es una referencia de diseño pendiente de ubicación. No inventes su colocación.')

        category_rule(
            "FONDO", "fondo", self.background_text.get(),
            "Analiza la foto de fondo y extrae únicamente el escenario: ubicación/interior, paredes, suelo, muebles, objetos, distribución, paleta de color, perspectiva, punto de vista de cámara y tipo/dirección de luz. Si también hay texto, combínalo. Integra a la persona ajustando escala, perspectiva, iluminación, sombras y reflejos. No copies a las personas que aparezcan en la referencia."
        )
        category_rule(
            "POSE CORPORAL", "pose", self.pose_text.get(),
            (
                "REFERENCIA AUTORITATIVA DE POSE Y COMPOSICIÓN: si se adjunta una fotografía de POSE, reproduce lo más fielmente posible tanto la postura corporal como la composición de esa imagen. Respeta la posición de la persona dentro del encuadre, su escala y distancia aparente a cámara, orientación, inclinación, ubicación relativa (izquierda/derecha/centro y altura en el cuadro), encuadre, recorte visible y relación espacial con el entorno. Reproduce con precisión la posición y orientación del torso, hombros, caderas, brazos, manos, piernas, pies y cabeza, así como la distribución del peso. No reinterpretes, simplifiques, aproximes ni cambies libremente la pose o la composición por razones estéticas. "
                "INTEGRACIÓN EN EL FONDO: coloca a la persona en el fondo seleccionado manteniendo, en la medida más fiel posible, la misma composición y ubicación que muestra la referencia de POSE. La referencia de FONDO aporta exclusivamente el escenario y sus elementos; la referencia de POSE aporta la postura, encuadre y composición de la persona. Si la foto de POSE contiene otro fondo, no lo copies: traslada su composición al escenario seleccionado y ajusta de forma coherente perspectiva, escala, iluminación y sombras. "
                "Adapta solo lo imprescindible para que la pose sea físicamente viable y anatómicamente creíble, sin alterar innecesariamente su disposición. No copies la identidad, rostro, complexión, ropa ni el fondo original de la persona de referencia."
                if self.bare_legs_requested() else
                "REFERENCIA AUTORITATIVA DE POSE Y COMPOSICIÓN: utiliza la foto de POSE como referencia visual estricta y reproduce lo más fielmente posible tanto la postura corporal como la composición de esa imagen. Respeta la posición de la persona dentro del encuadre, su escala y distancia aparente a cámara, orientación, inclinación, ubicación relativa (izquierda/derecha/centro y altura en el cuadro), encuadre, recorte visible y relación espacial con el entorno. Reproduce fielmente la posición y orientación del torso, distribución del peso, inclinación de hombros y caderas, brazos/manos, piernas, pies y cabeza. No reinterpretes, simplifiques, aproximes ni sustituyas la pose o composición. "
                "INTEGRACIÓN EN EL FONDO: coloca a la persona en el fondo seleccionado manteniendo, en la medida más fiel posible, la misma composición y ubicación que muestra la referencia de POSE. La referencia de FONDO aporta exclusivamente el escenario; la referencia de POSE aporta la postura, encuadre y composición de la persona. Si la foto de POSE contiene otro fondo, no lo copies: traslada su composición al escenario seleccionado y ajusta coherentemente perspectiva, escala, iluminación y sombras. "
                "Adapta solo lo imprescindible a la anatomía real de la persona BASE y a la viabilidad física, sin alterar innecesariamente la pose. No copies la identidad, rostro, complexión, ropa ni el fondo original de la persona de referencia."
            )
        )

        if self.bare_legs_requested() and self.slots["pose"].image is None:
            lines.append(
                "POSE NATURAL: adopta una postura relajada y anatómicamente cómoda. Si hay otras referencias "
                "adjuntas, utilízalas como inspiración secundaria para la postura; no uses la BASE como modelo "
                "de estilo ni fuerces una posición artificial."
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

        lines.append("FIDELIDAD: conserva la identidad y anatomía de la BASE. Modifica únicamente las características corporales y visuales seleccionadas.")
        if adj:
            lines.append("CAMBIOS QUE QUIERO PROBAR SOBRE MI PROPIO CUERPO: aplica sobre la persona de la foto BASE cada uno de los siguientes ajustes seleccionados. Son modificaciones de mi propia apariencia, no instrucciones para crear otra persona:")
            lines.extend(adj)
            intensity_text = {
                "Sutil": "sutil",
                "Moderada": "moderada",
                "Marcada": "marcada",
            }.get(self.intensity_var.get(), "moderada")
            lines.append(f"Aplica los cambios seleccionados con intensidad {intensity_text}, manteniendo una anatomía natural.")
        if not self.base_is_normal:
            lines.append("ELIMINACIÓN DEL CHROMA: retira el mono chroma de todas las zonas no cubiertas por las prendas finales. Reconstruye como piel humana natural las zonas descubiertas y como ropa las zonas cubiertas.")
        lines.append("REALISMO FOTOGRÁFICO: integra anatomía, materiales, iluminación, sombras y perspectiva para que el resultado parezca una sola fotografía natural.")
        if self.slots["ropa"].image is not None or self.slots["parte_arriba"].image is not None or self.slots["parte_abajo"].image is not None:
            lines.append("FIDELIDAD DE PRENDAS: respeta los colores, cortes, materiales y detalles visibles de las referencias de ropa seleccionadas.")
        if self.slots["peinado"].image is not None:
            lines.append("FIDELIDAD DEL CABELLO: conserva los detalles visibles de la referencia y aplica solo los cambios capilares seleccionados, sin inventar rasgos no visibles.")
        elif self.hair_description() or self.hair_color_var.get() not in ("Automático", AUTO):
            lines.append("AJUSTES DE CABELLO: aplica únicamente los cambios capilares seleccionados y conserva la estructura y los rasgos del cabello BASE que no se hayan pedido modificar.")
        if self.bare_legs_requested():
            lines.append("RESULTADO FINAL: conserva una presentación natural y equilibrada. Respeta el diseño, la construcción y la cobertura visibles del maillot deportivo, junto con los elementos definidos por sus referencias independientes.")
        if order:
            lines.append(self.secondary_inspiration_line_es())
        extra = self.extra.get("1.0", "end").strip()
        if extra:
            lines.append(f"INSTRUCCIONES ADICIONALES DEL USUARIO (también deben cumplirse): {extra}")
        lines.append(self.output_format_line())
        lines.append(f"GENERACIÓN ÚNICA: utiliza {base_filename} y las referencias adjuntas para aplicar todos los cambios seleccionados en una sola edición. Devuelve una única fotografía final fotorrealista.\nEJECUCIÓN Y ENTREGA: edita ahora los archivos adjuntos y devuelve la imagen final. Si faltan archivos, pide que se adjunten; no finjas haberlos recibido. Respeta el formato seleccionado ({self.output_format_var.get()}) y utiliza la máxima calidad disponible.")
        return "\n".join(lines), order

    # ------------------------------------------------------------------
    # MODO GRATUITO: PAQUETE DE FOTOS + MENSAJE

