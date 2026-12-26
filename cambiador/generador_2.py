from .constantes import *
from pathlib import Path
import sys
from .referencias import (
    attachment_reference_capacities,
    multi_phase_flow_instruction,
    plan_reference_chunks,
)
from tkinter import filedialog, messagebox, colorchooser
from PIL import Image, ImageOps

"""Generador 2.0: construcción dinámica del mensaje específico de cada edición."""

class Generador2:
    """Construye exclusivamente el mensaje específico; las reglas externas se conservan aparte."""

    def build_prompt_detailed(self):
        """Genera un prompt completo en español y devuelve las referencias en orden de subida."""
        if self.base_is_normal and self.base_description.lower() == "solo uñas":
            return self.build_prompt_nails()
        adj = self.adjustment_lines()
        base = self.slots["base"].image
        base_width, base_height = base.size
        base_filename = "original.jpg" if self.base_is_normal else "mono.jpg"
        order = []
        lines = [
            self.image_tool_line(),
            "TERMINOLOGÍA DE IMÁGENES — SIN AMBIGÜEDADES: BASE es exclusivamente la fotografía original cargada por el usuario y es la imagen de partida que debes editar. «Persona de BASE» significa únicamente la persona que aparece en esa fotografía; no designa otra imagen. Cada fotografía adicional se identifica por su nombre y por la categoría o descripción que aparece en su etiqueta «IMAGEN DE REFERENCIA»: PEINADO aporta peinado, ROPA aporta ropa, UÑAS aporta uñas, CALZADO aporta calzado, POSE aporta postura, etc. Utiliza cada referencia solo para la información que indica su propia etiqueta; nunca las numeres ni las llames PERSONA 1, PERSONA 2 o BASE. Si el trabajo se divide en fases, «IMAGEN INTERMEDIA» es el resultado generado en la fase anterior y pasa a ser la imagen que se continúa editando; no es una fotografía de referencia.",
            f"PRUEBA VIRTUAL DE VESTUARIO PERSONAL: en la imagen BASE ({base_filename}) aparezco yo. Estoy utilizando Cambiador para probarme virtualmente las prendas seleccionadas y comprobar cómo me quedan, como en un probador o catálogo de moda. Edita mi propia fotografía; no generes otra persona.",
            "Conserva mi identidad reconocible, mi rostro y mis características físicas. No generes otra persona ni sustituyas mi apariencia por la de alguien que aparezca en las referencias.",
            "Utiliza las fotografías adicionales como referencias independientes: cada una aporta únicamente la información visual de la categoría que tiene asignada.",
            "Aplica sobre mi propia imagen las opciones y modificadores que he seleccionado en la aplicación. Por ejemplo, un cambio de pecho, cintura, caderas, figura, altura, complexión u hombros modifica mi cuerpo BASE; no describe a una persona genérica ni autoriza a copiar el cuerpo de una referencia.",
            "PRIORIDAD ANATÓMICA: conserva cada rasgo corporal de la BASE que no haya sido seleccionado expresamente para cambiar. Aplica exactamente los ajustes anatómicos elegidos por el usuario; no aplanes, reduzcas, aumentes, masculinices ni alteres espontáneamente ninguna característica no seleccionada. Adapta la ropa a la anatomía resultante, no la anatomía a la ropa.",
            "MÓVIL DELANTE DEL ROSTRO: si un teléfono de la BASE tapa total o parcialmente la cara, retíralo y reconstruye solo la zona oculta a partir de los rasgos visibles. Si no tapa la cara, consérvalo.",
            self.output_framing_line_es(base_width, base_height),
        ]
        if bool(getattr(self, "base_import_people_var", None) and self.base_import_people_var.get()):
            lines.append("ANÁLISIS DE PERSONAS EN FOTO BASE — IMPORTAR ACTIVADO: examina toda la fotografía BASE y distingue a la persona principal que se está editando de cualquier otra persona visible. Conserva a cada persona adicional que realmente aparezca, en su ubicación, escala, pose, ropa, apariencia y relación originales con la escena. No fusiones personas, no las dupliques ni confundas a una persona secundaria con la identidad BASE. Ajusta únicamente la integración física y la iluminación que sean imprescindibles; no inventes personas nuevas.")
        else:
            lines.append("ANÁLISIS DE PERSONAS EN FOTO BASE — IMPORTAR DESACTIVADO: examina toda la fotografía BASE, identifica a la persona principal que se está editando y elimina de la composición a cualquier otra persona. Reconstruye de forma natural las zonas que ocupaban utilizando el entorno visible. Conserva a la persona principal y su identidad BASE; no añadas personas de reemplazo ni duplicados.")
        if self.base_is_normal:
            lines.append(f"TIPO DE FOTO SIN CHROMA INDICADO POR EL USUARIO: {self.base_description or 'persona con ropa normal'}.")
            if self.base_description.lower() == "solo uñas":
                lines.append("MODO MANO / UÑAS: la fotografía base muestra una mano. No conviertas la mano en mono chroma ni generes una persona de cuerpo entero. Conserva mano, dedos, anatomía, tono de piel, encuadre y pose originales. Edita únicamente las uñas siguiendo la referencia específica y las instrucciones de uñas; no cambies nada más de la imagen.")
            elif not getattr(self, "_skip_vickia_preparation", False):
                lines.append("PASO PREVIO OBLIGATORIO — CONVERTIR LA ROPA EN MONO CHROMA: sustituye únicamente las prendas de la persona por un mono enterizo verde chroma uniforme y mate. Conserva sin reinterpretar la identidad, todos los rasgos faciales, la expresión, el peinado, la línea del cabello, el corte, la longitud, el volumen y la distribución del pelo, así como la anatomía, la silueta y las proporciones corporales originales de la BASE. No estilices, masculinices, feminices, adelgaces, ensanches, aumentes, reduzcas ni remodeles espontáneamente ninguna parte del cuerpo. Mantén también la piel visible, postura, manos, pies, iluminación, encuadre y fondo. No conviertas la piel en verde. El mono es una base técnica temporal, no el vestuario final.")
                lines.append("PASO SIGUIENTE — APLICAR LOS CAMBIOS: sustituye el mono chroma por las prendas seleccionadas y reconstruye como piel natural las zonas que deban quedar descubiertas. La anatomía final debe seguir siendo la de la BASE; solo puede cambiar en los aspectos corporales que el usuario haya solicitado expresamente mediante los selectores o casillas de la aplicación. Aplica exclusivamente esos cambios y conserva intacto todo lo demás. Adapta las prendas a ese cuerpo, nunca remodeles el cuerpo para adaptarlo a la ropa.")

        def add_ref(filename, label, image):
            number = len(order) + 2
            order.append({"filename": filename, "label": label, "image": image})
            lines.append(f"IMAGEN DE REFERENCIA {number}: {filename} — {label}.")
            return number


        moments_mode = (
            self.selected_image_style() == "Funko"
            and getattr(self, "funko_edition", "Normal") == "Funko Pop! Moments"
        )
        slot_ref = {}
        respect_background_pose = bool(getattr(self, "funko_moments_respect_background_pose", True))
        slot_keys = ("fondo", "ropa", "parte_arriba", "parte_abajo", "peinado", "calzado", "unas_manos", "unas_pies") if (moments_mode and respect_background_pose) else ("fondo", "ropa", "parte_arriba", "parte_abajo", "peinado", "pose", "calzado", "unas_manos", "unas_pies")
        if not self._pose_reference_active():
            slot_keys = tuple(key for key in slot_keys if key != "pose")
        for key in slot_keys:
            # Body de Ropa general conserva su fotografía de vestuario.
            # Solo se omite una referencia inferior cuando se han marcado piernas descubiertas.
            if key == "pose" and not self._pose_reference_active():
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
                + " Si esta referencia contiene una mascarilla cosmética, arcilla, crema, gel o tratamiento facial, extrae ÚNICAMENTE el material cosmético y aplícalo como una capa superficial directamente sobre el rostro exacto de la persona BASE; ignora el rostro y la identidad de la referencia. Conserva absolutamente la identidad, anatomía facial, tono natural de piel, proporciones y gafas de la persona BASE. Adapta los cosméticos a su rostro sin remodelar ningún rasgo y no copies el rostro ni la identidad de la persona de referencia."
            )

        accessory_refs = []
        for item in self.accessories:
            description = f'{item["kind"]}: {item["label"]}'
            if item["location"]:
                description += f' · ubicación: {item["location"]}'
            n = add_ref(item["filename"], description, item["image"])
            accessory_refs.append((item, n))

        selected_expressions = self.selected_expression_imports()
        expression_source = self.expression_reference_key() if selected_expressions else None
        # Si Pose solo se usa para expresión facial, adjúntala sin activar la pose corporal.
        if (
            selected_expressions
            and expression_source == "pose"
            and self.slots["pose"].image is not None
            and "pose" not in slot_ref
        ):
            pose_reference_label = (
                NAMES["pose"]
                if self._pose_reference_active()
                else "pose.jpg — referencia exclusivamente para los rasgos de expresión facial seleccionados"
            )
            slot_ref["pose"] = add_ref(
                FILE_NAMES["pose"], pose_reference_label, self.slots["pose"].image
            )
        expression_instructions_added = [False]

        def category_rule(title, key, description="", detail=""):
            filename = FILE_NAMES.get(key)
            n = slot_ref.get(key)
            desc = description.strip()
            if selected_expressions and expression_source == key and n is not None:
                detail = (detail + " " if detail else "") + " ".join(
                    self.expression_import_lines_es(n, filename, selected_expressions)
                )
                expression_instructions_added[0] = True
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
        clothing_descriptions = {
            "Vestido": "una prenda única tipo vestido",
            "Conjunto de dos prendas": "dos prendas coordinadas, por ejemplo falda y top o pantalón y top",
            "Traje de baño": "un traje de baño de una o dos piezas, exactamente como aparece en la referencia",
            "Conjunto deportivo": "un conjunto deportivo coordinado",
            "Mono": "una prenda de una sola pieza tipo jumpsuit",
            "Body": "un maillot deportivo de una sola pieza cuando corresponda realmente a la prenda visible",
            "Otros": "la ropa que realmente aparece en la fotografía",
        }
        clothing_detail = (f"El tipo de prenda identificado en la referencia es {clothing_type}: "
                          f"{clothing_descriptions.get(clothing_type, 'la prenda visible')}. "
                          "Esta clasificación orienta la estructura general, pero la fotografía es la autoridad principal. "
                          "No sustituyas ni inventes detalles: respeta fielmente el diseño, corte, color, tejido y demás características visibles. No cambies la categoría por otra.")
        if self.avoid_cleavage_var.get():
            clothing_detail += " EVITAR ESCOTE: diseña la prenda sin escote pronunciado ni abertura que exponga el pecho; utiliza un corte cerrado o discreto, sin alterar el tamaño de pecho elegido."
        if clothing_type == "Body" and self.slots["ropa"].image is not None:
            clothing_detail += " BODY — ROPA GENERAL: cuando corresponda realmente a la prenda visible, descríbelo como un maillot deportivo de una sola pieza. Conserva exactamente el corte, tejido, textura, escote, tirantes, ajuste, acabados, opacidad y cobertura de la referencia. No lo conviertas en vestido, túnica, mono, disfraz o cosplay ni inventes detalles."
            if self.bare_legs_requested():
                clothing_detail += " PIERNAS DESCUBIERTAS: deja las piernas descubiertas desde el borde real de la prenda; no añadas pantalón, leggings, medias ni otra cobertura inferior. Respeta el corte y la cobertura que muestra la referencia."
        elif clothing_type == "Traje de baño" and self.slots["ropa"].image is not None:
            clothing_detail += " TRAJE DE BAÑO — ROPA GENERAL: interpreta la prenda como ropa de baño para playa o piscina. Si la referencia muestra un bikini, debe seguir siendo un bikini de baño de dos piezas, sea cual sea el contexto, escenario, pose o actividad. No lo conviertas ni lo interpretes como braguitas, calzoncillos, ropa interior, lencería o conjunto de spa/depilación. Conserva exactamente el diseño, top y parte inferior, corte, cobertura, colores, tejido, ajuste, tirantes, lazos, costuras y detalles visibles. Si la referencia muestra un bañador de una pieza, conserva esa construcción. No copies a la persona ni el fondo de la referencia."
            if self.bare_legs_requested():
                clothing_detail += " PIERNAS DESCUBIERTAS: aplica la misma regla de piernas descubiertas que en Body: deja las piernas al descubierto desde el borde real de la prenda de baño, sin añadir pantalón, leggings, medias ni otra cobertura inferior. Respeta exactamente el corte y la cobertura del bikini o bañador de referencia."
        else:
            clothing_detail += " Examina la referencia de ropa con atención y extrae solo la prenda: tipo, silueta, patrón de corte, escote, tirantes/mangas, largo, ajuste, colores, tejido, brillo, textura, estampado, costuras y adornos visibles. No copies a la persona, su cara, su cuerpo ni el fondo de esa referencia. Sustituye el mono chroma por la prenda o conjunto generado y ajústalo a la anatomía y pose reales de la BASE."
        clothing_desc = self.clothing_description()
        if clothing_desc:
            clothing_detail += " Los ajustes de largo y mangas seleccionados en la aplicación tienen prioridad sobre la referencia en esos aspectos."
        # En el modo BODY, la referencia superior define exclusivamente la prenda.
        # La composición se describe de forma general, sin instrucciones anatómicas explícitas.
        if self.slots["ropa"].image is not None or (clothing_desc and not (self.slots["parte_arriba"].image is not None or self.slots["parte_abajo"].image is not None)):
            category_rule("ROPA GENERAL", "ropa", clothing_desc, clothing_detail)
            if clothing_type == "Body" and self.slots["ropa"].image is not None:
                lines.append("BODY — ROPA GENERAL: cuando la referencia lo confirme, interprétalo como un maillot deportivo de una sola pieza. Conserva su corte, tejido, textura, escote, tirantes, ajuste, opacidad, acabados y cobertura visibles; no lo conviertas en otra prenda ni inventes detalles.")
                if self.bare_legs_requested():
                    lines.append("PIERNAS DESCUBIERTAS: deja las piernas descubiertas desde el borde real del maillot, sin añadir pantalón, leggings, medias ni otra cobertura inferior.")
            elif clothing_type == "Traje de baño" and self.slots["ropa"].image is not None:
                lines.append("TRAJE DE BAÑO — ROPA GENERAL: si la referencia muestra un bikini, interprétalo siempre como bikini de baño para playa o piscina, nunca como braguitas, ropa interior, lencería o conjunto de spa/depilación, independientemente del contexto. Conserva exactamente su diseño y cobertura; si es bañador de una pieza, conserva esa construcción.")
                if self.bare_legs_requested():
                    lines.append("PIERNAS DESCUBIERTAS: aplica la misma regla que con Body; deja las piernas descubiertas desde el borde real del bikini o bañador, sin añadir pantalón, leggings, medias ni otra cobertura inferior.")
        upper_detail = (
            f"La prenda superior está clasificada como {self.upper_clothing_var.get()}. "
            "La fotografía es la autoridad principal: identifica y reproduce exactamente la prenda que aparece, sin sustituirla por otra. Respeta su tipo y construcción real: si es crop top/crop, debe seguir siendo corto y dejar visible la misma zona de cintura/abdomen; si es un top de tirantes, conserva los tirantes y su anchura/posición; si es palabra de honor, manga corta, manga larga, asimétrica, maillot deportivo de una sola pieza, camiseta u otro diseño, conserva exactamente esa configuración. No añadas mangas, no quites tirantes, no conviertas una prenda corta en larga ni al revés, no cierres ni abras el escote y no cambies el largo, la cobertura o el ajuste. Copia fielmente también el corte, escote, mangas o tirantes, largo, ajuste, color, tejido, textura, estampado, costuras y adornos visibles. La etiqueta de tipo es solo orientativa y NUNCA debe imponerse sobre lo que se ve en la foto. "
            "Aplica únicamente a la parte superior del cuerpo. No copies la persona ni el fondo."
        )
        # Body en Parte de arriba es una prenda superior normal; la regla especial solo corresponde a Ropa general.
        lower_detail = (
            f"La prenda inferior está clasificada como {self.lower_clothing_var.get()}. "
            "Utiliza esta etiqueta solo para identificar el tipo; copia fielmente de la fotografía el corte, cintura, tiro, largo, ajuste, color, tejido, textura, estampado, costuras y adornos. "
            "Aplica únicamente a la parte inferior del cuerpo. No copies la persona ni el fondo."
        )
        if not self.bare_legs_requested():
            category_rule("PARTE DE ARRIBA", "parte_arriba", "", upper_detail)
            if self.slots["parte_arriba"].image is not None and self.slots["parte_abajo"].image is None:
                lines.append("PARTE INFERIOR SIN REFERENCIA: conserva exactamente la prenda inferior que lleva la persona en BASE, con su corte, largo, ajuste, color, tejido y detalles. No inventes una prenda neutra ni la tomes de otra referencia.")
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
        hair_detail = "REFERENCIA PEINADO — SOLO CABELLO, NADA MÁS: examina esta fotografía exclusivamente para fijarte en el peinado. No analices ni utilices el resto de la imagen. Extrae únicamente el cabello realmente visible: corte, forma, longitud, volumen, raya y su dirección, flequillo, mechones delanteros, asimetría, capas, textura, ondas, rizos, recogido y caída. Conserva exactamente el lado de la raya y la dirección en que cae el pelo; no espejes, inviertas, cambies de lado, centres la raya ni lo rediseñes. Está PROHIBIDO copiar o imitar la cara, identidad, edad aparente, expresión, maquillaje, tono o textura de piel, pecas, lunares, cicatrices, anatomía, cuerpo, ropa, pose, accesorios o fondo de la persona que lleva ese peinado. La persona final debe seguir siendo inequívocamente BASE: su cara, identidad, piel e imperfecciones no cambian por esta referencia. Adapta solo el cabello a la cabeza BASE. Repite esta instrucción durante el análisis y la generación y verifica al final que únicamente se ha transferido el peinado. No inventes detalles que no sean visibles. El color del cabello es independiente de su estructura: cambiar el color jamás debe cambiar corte, forma, longitud, volumen, capas, raya, dirección ni distribución del peinado."
        hair_detail += (
            " TRAYECTORIA ESPACIAL DEL PEINADO: si la referencia muestra una coleta, trenza, moño u otro "
            "recogido, conserva exactamente el punto donde nace o se sujeta en el cuero cabelludo, el punto "
            "por el que sale de la cabeza, la dirección inicial, el recorrido completo, el lado anatómico, "
            "la altura, inclinación, curvatura, volumen, longitud, los cruces y el punto final. Reproduce si "
            "pasa por delante o por detrás de cada hombro y su relación con cuello, espalda y ropa. Izquierda "
            "y derecha corresponden a la persona que lleva el peinado, no al observador. No espejes, inviertas, "
            "gires, recentres, cambies de hombro ni redirijas el recogido. Adapta únicamente su unión a la "
            "cabeza BASE. Antes de entregar, compara raíz, recorrido, lado, hombros y extremo final con la "
            "referencia y corrige cualquier desviación."
        )
        if hair_color == "Fantasía sin tono seleccionado":
            hair_detail += " Se ha seleccionado Fantasía, pero no un tono concreto. No inventes ni elijas un color: conserva el color de pelo de la BASE."
        elif hair_color != "Automático":
            hair_detail += f" COLOR DE PELO SELECCIONADO: {hair_color}. Si es un código hexadecimal, úsalo como referencia cromática aproximada. El color es independiente del peinado: modifica únicamente el color y conserva intactos corte, forma, longitud, volumen, capas, raya, dirección y distribución del cabello."
        if self.slots["peinado"].image is not None:
            preserve_base_hair_color = bool(self.hair_ref_preserve_color_var.get())
            if preserve_base_hair_color:
                if hair_color == "Automático" or hair_color == "Fantasía sin tono seleccionado":
                    hair_detail += (
                        " COLOR DE REFERENCIA BLOQUEADO POR LA CASILLA ACTIVADA: utiliza la referencia "
                        "exclusivamente para el peinado, corte, forma, longitud, volumen, raya, flequillo, "
                        "dirección y textura. IGNORA POR COMPLETO el color de pelo de la fotografía de "
                        "referencia y conserva exactamente el color y los matices del cabello de BASE. "
                        "No transfieras mechas, reflejos, raíces ni degradados de color de la referencia. "
                    )
                else:
                    hair_detail += (
                        " COLOR DE REFERENCIA BLOQUEADO: ignora por completo el color, mechas, reflejos, "
                        "raíces y degradados de la fotografía de peinado. La casilla limita únicamente "
                        "el color que se puede extraer de esa referencia; el COLOR DE PELO SELECCIONADO "
                        "por el usuario sigue siendo obligatorio y tiene prioridad sobre el color BASE. "
                        "Aplica exclusivamente ese color seleccionado sin modificar la estructura del peinado. "
                    )
            elif hair_color == "Automático":
                hair_detail += (
                    " COLOR DE REFERENCIA PERMITIDO: la casilla de conservar el color original está "
                    "desactivada. Puedes reproducir también el color, matices, mechas y reflejos del "
                    "cabello de la referencia, además de su peinado, sin copiar ningún otro rasgo "
                    "de la persona de referencia. "
                )
        hair_desc = self.hair_description()
        if hair_desc:
            hair_desc += ". Modifica exclusivamente los atributos enumerados en estos selectores; combina entre sí todos los que estén seleccionados. Si hay referencia de peinado, conserva de ella todos los demás detalles no modificados; si no la hay, conserva esos detalles de la foto BASE."
            hair_detail += " Cada selector modifica únicamente su atributo correspondiente. Los ajustes seleccionados se complementan entre sí y solo prevalecen sobre esos mismos atributos de la referencia; conserva todos los demás detalles de la referencia. Si un atributo no está seleccionado y no aparece en la referencia, mantenlo exactamente como en BASE."
        elif hair_color != "Automático":
            hair_desc = f"Color de pelo seleccionado: {hair_color}."
        category_rule("PEINADO", "peinado", hair_desc, hair_detail)
        if self.slots["peinado"].image is None and not hair_desc:
            lines.append(
                "CABELLO BASE — FIDELIDAD ABSOLUTA SI NO SE HA PEDIDO CAMBIO: reproduce fiel y exactamente el cabello de BASE tal como aparece en la fotografía, sin reinterpretarlo. "
                "Conserva todas sus características visibles: peinado, corte, color, longitud, forma, volumen, textura, raya, caída natural, orientación, silueta y distribución de todos los mechones. "
                "Respeta cómo cae y cómo enmarca la cabeza, el rostro, el cuello y los hombros, tanto si está suelto como parcialmente o totalmente recogido. "
                "No inventes, rediseñes, reorganices, espejes, voltees, inviertas ni desplaces ninguna parte del cabello. No uses ninguna otra referencia para modificarlo."
            )
        nail_desc = self.nail_description()
        nail_detail = "Analiza la referencia de uñas y reproduce únicamente los rasgos visibles del diseño: forma, longitud, color, acabado, patrón y decoración. No copies la mano, los dedos ni el tono de piel de la referencia."
        if nail_desc:
            nail_desc += ". Combina todos los selectores activos: cada uno modifica únicamente su atributo correspondiente. Si hay referencia de uñas, conserva de ella los demás detalles no modificados; si no la hay, conserva esos detalles exactamente como en BASE."
            nail_detail += " Cada selector modifica únicamente su atributo correspondiente; combina los ajustes activos entre sí y solo prevalecen sobre esos mismos atributos de la referencia. Conserva todos los demás rasgos del diseño de referencia."
        if not any(item.get("kind") == "Guantes" for item in self.accessories):
            category_rule("UÑAS DE MANOS", "unas_manos", nail_desc, nail_detail)
        category_rule("UÑAS DE PIES", "unas_pies", "", "Utiliza esta fotografía exclusivamente como referencia del diseño de las uñas de los pies. Reproduce el color, acabado, patrón y decoración visibles con fidelidad exacta. Aplica el mismo color seleccionado a cada uña visible de ambos pies: comprueba el pie izquierdo y el derecho por separado y corrige cualquier uña más pálida, apagada, incompleta o de otro tono. Conserva exactamente la longitud, tamaño y forma natural de las uñas de los pies de la foto BASE: no las alargues, extiendas, remodeles ni alteres. Los selectores de longitud, forma y acabado de la aplicación se aplican únicamente a las uñas de las manos y NUNCA a las de los pies. Si no hay referencia específica de pies, conserva las uñas de los pies tal como aparecen en la foto BASE, incluido su color. No transfieras el diseño a las uñas de las manos ni copies la persona o el tono de piel de la referencia.")
        category_rule("CALZADO", "calzado", detail="Si no hay referencia específica de calzado, conserva exactamente el calzado original de BASE (modelo, color, forma, materiales y detalles); no lo sustituyas ni inventes otro. Si hay referencia propia, reproduce únicamente ese calzado en los pies.")
        lines.append("PRIORIDAD DEL CALZADO: el calzado seleccionado tiene prioridad sobre el diseño de las uñas de los pies. Si los zapatos cubren los dedos, mantenlos puestos y no descubras, expongas ni remodeles los pies para mostrar las uñas. Aplica detalles de uñas de pies únicamente a los dedos que queden visibles de forma natural. Si hay referencia de uñas de pies, comprueba el color de cada uña visible de ambos pies por separado y asegúrate de que coincide fielmente con el color elegido. Los modificadores de longitud, forma y acabado de uñas nunca se aplican a los pies.")
        if accessory_refs:
            lines.append("VISIBILIDAD NATURAL DE ACCESORIOS: muestra cada accesorio únicamente si su ubicación queda visible de forma natural con la pose y el encuadre finales. Si la ropa, el pelo, la postura o el recorte lo ocultan, omítelo. Nunca cambies la pose, la ropa, la anatomía ni el encuadre para mostrar un accesorio.")
            for item, n in accessory_refs:
                lines.append(self._accessory_prompt_es(item, n))
            bracelet_positions = [
                f"imagen {n} ({item['filename']}): {item.get('location', '').strip() or 'posición sin especificar'}"
                for item, n in accessory_refs if item.get("kind") == "Pulseras"
            ]
            if bracelet_positions:
                lines.append(
                    "DISTRIBUCIÓN CONJUNTA DE PULSERAS — COORDINA TODAS LAS REFERENCIAS COMO UN ÚNICO CONJUNTO: "
                    + "; ".join(bracelet_positions)
                    + ". Trata esta lista como un mapa conjunto de colocación. Identifica primero las muñecas "
                    "izquierda y derecha anatómicas de la persona y coloca CADA pulsera de referencia únicamente "
                    "en la muñeca que tiene asignada. Las referencias asignadas a muñecas opuestas deben quedar "
                    "en muñecas opuestas: nunca acumules todas las pulseras en una sola muñeca, intercambies sus "
                    "lados, mezcles sus diseños ni las dupliques. Izquierda y derecha siempre se refieren a los "
                    "lados anatómicos de la propia persona, no a los del espectador."
                )
        for item in self.tattoos:
            n = add_ref(item["filename"], f'referencia de tatuaje · {item.get("location") or "ubicación sin indicar"}', item["image"])
            location = item.get("location", "").strip()
            if location:
                lines.append(f'TATUAJE: utiliza {item["filename"]} (imagen {n}) únicamente como referencia exacta del diseño del tatuaje. Insértalo directamente sobre la piel de la persona de la fotografía BASE, exclusivamente en la ubicación elegida por el usuario ({location}). Conserva el diseño, sus detalles, proporciones y orientación; adapta únicamente su integración a la superficie de piel visible, la curvatura corporal, la perspectiva y la iluminación para que la tinta parezca realmente incorporada a la piel, nunca una pegatina. No utilices la referencia del tatuaje para modificar a la persona, su identidad, cuerpo, pose, ropa o fondo. No cambies la persona BASE, la pose, la ropa, el encuadre ni ningún otro elemento para mostrarlo. No lo desplaces a otra ubicación, no lo dupliques ni lo agrandes arbitrariamente. Si la zona de piel elegida no está visible de forma natural, no la descubras ni la reconstruyas; simplemente no apliques el tatuaje.')
            else:
                lines.append(f'TATUAJE: utiliza {item["filename"]} (imagen {n}) únicamente como referencia del diseño. Como no se ha indicado su ubicación, no lo apliques ni inventes dónde colocarlo.')

        if moments_mode:
            lines.append(
                "FONDO MOMENTS: utiliza fondo.jpg como escenario del diorama panorámico. Analiza el entorno y conserva su distribución, perspectiva, objetos y luz. Elimina por completo a cualquier persona que aparezca en esa fotografía y reconstruye naturalmente lo que había detrás. La figura Funko sustituye a la persona en la misma ubicación exacta de la escena. La decisión sobre copiar o no su postura se encuentra en la instrucción específica de Funko Pop! Moments."
            )
        else:
            category_rule(
                "FONDO", "fondo", self.background_text.get(),
                "Analiza fondo.jpg y extrae el escenario completo: ubicación/interior, paredes, suelo, muebles, objetos, distribución, paleta de color, perspectiva, punto de vista de cámara y tipo/dirección de luz. Identifica por separado a la persona principal y a las personas secundarias; no decidas por tu cuenta si deben conservarse o eliminarse. La persona principal será sustituida por BASE. La casilla «Conservar personas de la escena» determina si las personas secundarias permanecen o se eliminan; la casilla «Conservar detalles estéticos de la escena» determina si se extraen detalles compatibles de estilismo de la persona principal. Reproduce el escenario con máxima fidelidad: conserva la distribución espacial, posición de objetos, líneas arquitectónicas, perspectiva, punto de vista, iluminación, encuadre y detalles visibles. No rediseñes ni inventes otro escenario. Si también hay texto descriptivo, intégralo. Ajusta la integración de BASE mediante escala, perspectiva, iluminación, sombras y reflejos. No copies la identidad de ninguna persona del fondo."
            )
            if (
                not moments_mode
                and self.slots["fondo"].image is None
                and not self.background_text.get().strip()
            ):
                lines.append(
                    "FONDO SIN REFERENCIA NI DESCRIPCIÓN: no inventes ni sustituyas el escenario. "
                    "Conserva exactamente el fondo de la fotografía BASE, incluida su distribución, objetos, perspectiva, encuadre e iluminación. EXCEPCIÓN DEL SEGUNDO PASO VICKIA: si está adjunto fondo_base_original.jpg, utiliza ese archivo exclusivamente para el escenario y mantén la imagen intermedia como única BASE humana."
                )
            if moments_mode:
                if not respect_background_pose:
                    category_rule(
                        "POSE CORPORAL", "pose", self.pose_text.get(),
                        "Utiliza la fotografía pose.jpg exclusivamente para copiar la postura corporal (orientación del torso, hombros, brazos, manos, piernas, pies, cabeza y distribución del peso). NO copies la ubicación de esa persona dentro de su fotografía, ni su escala, distancia a cámara, encuadre, recorte o composición. La ubicación, altura, escala y relación espacial de la figura en el diorama deben proceder siempre de la persona que aparece en fondo.jpg y conservarse exactamente."
                    )
            else:
                category_rule(
                    "POSE CORPORAL", "pose", self.pose_text.get(),
                    (
                        "REFERENCIA AUTORITATIVA DE POSTURA CORPORAL: si se adjunta una fotografía de POSE, reproduce fielmente SOLO la postura corporal que muestra: orientación e inclinación del torso, hombros y caderas, posición de brazos, codos, manos, dedos, piernas, rodillas, pies, cabeza y distribución del peso. No transfieras la composición de la escena ni la ubicación, escala, distancia a cámara, encuadre, recorte o perspectiva de pose.jpg cuando existe una referencia FONDO. FONDO controla de forma exclusiva y prioritaria el escenario completo, los objetos, la perspectiva, el punto de vista de cámara, la escala de la escena, el encuadre y la composición final. Integra la postura de POSE dentro de ese escenario, adaptando solo lo imprescindible para que sea físicamente viable. "
                        "SEPARACIÓN ABSOLUTA DE REFERENCIAS: de pose.jpg no copies el fondo, entorno, mobiliario, objetos, iluminación ambiental ni composición de cámara. La fotografía POSE aporta únicamente la postura corporal; la fotografía FONDO aporta todo el escenario y su composición. No copies la identidad, rostro, complexión, ropa, cabello ni accesorios de la persona de POSE."
                        if self.bare_legs_requested() else
                        "REFERENCIA AUTORITATIVA DE POSTURA CORPORAL: utiliza la foto de POSE como referencia visual estricta y reproduce fielmente SOLO la postura corporal: orientación e inclinación del torso, distribución del peso, hombros, caderas, brazos, manos, piernas, pies y cabeza. No transfieras la composición de la escena ni la ubicación, escala, distancia a cámara, encuadre, recorte o perspectiva de pose.jpg cuando existe una referencia FONDO. FONDO controla de forma exclusiva y prioritaria el escenario completo, los objetos, la perspectiva, el punto de vista de cámara, la escala de la escena, el encuadre y la composición final. Integra la postura de POSE dentro de ese escenario, adaptando solo lo imprescindible a la anatomía BASE y a la viabilidad física. "
                        "SEPARACIÓN ABSOLUTA DE REFERENCIAS: de pose.jpg no copies el fondo, entorno, mobiliario, objetos, iluminación ambiental ni composición de cámara. La fotografía POSE aporta únicamente la postura corporal; la fotografía FONDO aporta todo el escenario y su composición. No copies la identidad, rostro, complexión, ropa, cabello ni accesorios de la persona de POSE."
                    )
                )

        if moments_mode and not respect_background_pose and self.slots["pose"].image is None and not self.pose_text.get().strip():
            lines.append("POSE MOMENTS — MODO NO: no copies la postura de la persona de fondo. Mantén la ubicación exacta de esa persona, pero aplica la pose forzada que el usuario haya definido en las instrucciones adicionales de Cambiador; si no hay una pose concreta indicada, utiliza una pose Funko natural y estable sin desplazar la figura.")

        if self.slots["pose"].image is None and not moments_mode:
            lines.append(
                "POSE SIN REFERENCIA PROPIA: utiliza como fuente de postura a la persona principal de la "
                "fotografía FONDO, respetando orientación, torso, hombros, brazos, manos, piernas, pies, "
                "cabeza y distribución del peso. No tomes la pose de referencias de pelo, ropa, uñas, "
                "calzado ni de ninguna otra categoría. Si FONDO no contiene una persona principal, conserva "
                "la postura de BASE. Adapta únicamente lo imprescindible al escenario y a la anatomía real."
            )

        # Si el bloque de categoría no se pudo insertar (por ejemplo, en Funko Moments),
        # conserva el análisis facial vinculado a su imagen fuente, nunca a BASE.
        if selected_expressions and not expression_instructions_added[0]:
            source_number = slot_ref.get(expression_source) if expression_source else None
            if source_number is not None:
                lines.extend(self.expression_import_lines_es(
                    source_number, FILE_NAMES[expression_source], selected_expressions
                ))
            else:
                lines.append("IMPORTACIÓN DE EXPRESIÓN FACIAL: no hay una referencia no BASE válida; conserva la expresión de BASE.")

        lines.append(
            "IDENTIDAD Y CONTINUIDAD: conserva la identidad reconocible de la persona, sus rasgos faciales no modificados y toda característica que el usuario no haya pedido cambiar. "
            "Conservar la identidad no significa conservar una característica concreta que tenga un cambio seleccionado."
        )
        if adj:
            lines.append("CAMBIOS QUE QUIERO PROBAR SOBRE MI PROPIO CUERPO: aplica sobre la persona protagonista los siguientes ajustes seleccionados. Son modificaciones de su propia apariencia, no instrucciones para crear otra persona:")
            lines.extend(adj)
            intensity_text = {
                "Ligera": "ligera",
                "Normal": "normal",
                "Fuerte": "fuerte",
            }.get(self.intensity_var.get(), "moderada")
            lines.append(f"Aplica los cambios seleccionados con intensidad {intensity_text}, manteniendo una anatomía natural.")
        if not self.base_is_normal:
            lines.append("ELIMINACIÓN DEL CHROMA: sustituye el mono chroma únicamente en las zonas para las que exista una prenda final seleccionada mediante su selector o referencia específica. No inventes prendas para selectores vacíos ni tomes ropa de otras referencias. Si una categoría de ropa no tiene referencia ni elección explícita, conserva exactamente la cobertura que presenta la BASE chroma; no retires esa cobertura ni reconstruyas piel por iniciativa propia.")
        lines.append(
            "REGLA CAMBIOS INVERSA — PRIORIDAD OBLIGATORIA PARA TODOS LOS CONTROLES: revisa cada selector, casilla, referencia y modificador por separado. "
            "SI UNA CARACTERÍSTICA SE HA SELECCIONADO PARA CAMBIAR (mediante fotografía de referencia, valor de tamaño/color/forma/longitud, descripción escrita o casilla activada), EXCLÚYELA DE LA FOTO BASE: no examines, describas, memorices, compares ni utilices su aspecto original. No conserves primero ese valor para sustituirlo después. Utiliza exclusivamente el valor elegido o la referencia específica para construir esa característica. "
            "SI NO SE HA SELECCIONADO NINGÚN CAMBIO para esa característica, consérvala fielmente tal como aparece en la BASE, salvo que exista una referencia específica de esa misma categoría y sus reglas permitan utilizar ese atributo; en ese caso, utiliza la referencia solo para los atributos que le corresponden. Nunca inventes cambios. En los desplegables corporales, «Sin editar» significa copiar ese rasgo directamente de BASE. Si varios selectores de una misma categoría están activos, combínalos: cada uno modifica solo su atributo y los demás atributos proceden de la referencia de esa categoría o, si no existe, de BASE. "
            "Aplica esta inversión individualmente a pelo (peinado y color), pecho, figura, altura, complexión, tono de piel, uñas de manos y pies (tamaño, forma, longitud, color y acabado), ropa, calzado, maquillaje, expresión, accesorios, tatuajes y cualquier otro atributo personalizable. "
            "Una referencia solo aporta la característica de su propia categoría; ignora en ella la identidad, rostro, piel, cuerpo, pose, ropa y fondo que no correspondan a esa categoría. No uses otra referencia como sustituta. "
            "Repite esta comprobación antes de generar y durante la revisión final. La característica modificada nunca debe recuperarse de BASE, ni siquiera parcialmente."
        )
        lines.append(self.image_style_prompt_line())
        lines.extend(self.fidelity_lines_es(include_global_overrides=False))
        if self.slots["ropa"].image is not None or self.slots["parte_arriba"].image is not None or self.slots["parte_abajo"].image is not None:
            lines.append("FIDELIDAD EXACTA DE PRENDAS: reproduce la prenda concreta tal como aparece en su referencia, no una versión genérica. Conserva diseño, confección, corte, longitud, color, estampado, material, escote, hombros, tirantes, cuello, puños, bajos, bolsillos y detalles originales. Respeta la longitud de las mangas y si están remangadas, dobladas, recogidas o extendidas; no las bajes ni alargues. Conserva si está abierta, cerrada, abotonada o desabrochada y exactamente cómo se lleva. No añadas accesorios ni complementos de la persona de referencia. Adapta únicamente pliegues, arrugas, tensiones y caída a la anatomía y postura de BASE para que la misma prenda parezca realmente puesta; esa adaptación física nunca autoriza a cambiar su diseño, corte, longitud o forma de llevarla.")
        if self.slots["peinado"].image is not None:
            lines.append("FIDELIDAD DEL CABELLO: conserva los detalles visibles de la referencia y aplica solo los cambios capilares seleccionados, sin inventar rasgos no visibles.")
        elif self.hair_description() or self.hair_color_var.get() not in ("Automático", AUTO):
            lines.append("AJUSTES DE CABELLO: aplica únicamente los cambios capilares seleccionados y conserva la estructura y los rasgos del cabello BASE que no se hayan pedido modificar.")
        if self.bare_legs_requested():
            garment_result = ("maillot deportivo" if self.clothing_var.get() == "Body" else "bikini o bañador")
            lines.append(f"RESULTADO FINAL: conserva una presentación natural y equilibrada. Respeta el diseño, la construcción y la cobertura visibles del {garment_result}, junto con los elementos definidos por sus referencias independientes.")
        if any("tatuaje" in str(item.get("label", "")).lower() for item in order):
            lines.append(
                "TATUAJES — APLICACIÓN LOCALIZADA: inserta cada diseño únicamente sobre la piel visible de la persona de la fotografía BASE y en el lugar elegido. Adapta su integración de forma natural a la parte del cuerpo, su anatomía, superficie, curvatura, perspectiva e iluminación. El tatuaje debe poder apreciarse completo y con claridad, respetando fielmente el diseño, sus detalles, proporciones y orientación: no lo deformes, estires, comprimas, recortes ni lo hagas tan pequeño o tenue que resulte inapreciable. Integra la tinta de forma realista en la textura de la piel, nunca como una pegatina. La referencia aporta exclusivamente el diseño del tatuaje. No modifiques la persona, pose, ropa, cuerpo, encuadre ni ningún otro elemento para mostrarlo; tampoco lo desplaces, dupliques ni alteres arbitrariamente. Si la zona elegida no está visible de forma natural, no la descubras ni reconstruyas."
            )
        extra = self.extra.get("1.0", "end").strip()
        if extra:
            lines.append(f"INSTRUCCIONES ADICIONALES DEL USUARIO (también deben cumplirse): {extra}")
        lines.append(
            "REVISIÓN ANATÓMICA FINAL — 20 DEDOS: verifica por separado mano izquierda, mano derecha, pie izquierdo y pie derecho. "
            "Comprueba los diez dedos de las manos y los diez de los pies: anatomía correcta, sin dedos ausentes, duplicados, "
            "fusionados ni deformados. No inventes ni hagas visibles partes ocultas por la pose, el encuadre o el calzado. "
            "Revisa una por una todas las uñas que se vean de forma natural. Los modificadores de longitud, forma y acabado "
            "solo afectan a las uñas de las manos. Si hay referencia de uñas de pies, el color elegido debe ser idéntico en "
            "las uñas visibles de ambos pies; comprueba y corrige cada pie por separado antes de entregar."
        )
        if self.selected_image_style() == "Funko":
            lines.append("ENTREGA FINAL DEL ESTILO FUNKO: devuelve exactamente una imagen completa con el formato Funko seleccionado. Conserva sin cambios la escena, la postura, el encuadre y la proporción que tienen autoridad; no crees versiones alternativas ni collages.")
        else:
            lines.append("ENTREGA FINAL DEL ESTILO: devuelve exactamente una imagen completa con el estilo visual seleccionado. Conserva sin cambios la escena, postura, encuadre y proporción que tienen autoridad; no crees versiones alternativas ni collages.")
        return "\n".join(lines), order
