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

"""Generación de instrucciones y descripciones para la edición de imágenes."""

class PromptMixin:
    @staticmethod
    def _clean_prompt_text(prompt):
        """Quita párrafos idénticos repetidos y espacios sobrantes sin reescribir reglas."""
        normalized = str(prompt or "").replace("\r\n", "\n").strip()
        paragraphs = []
        seen = set()
        for block in normalized.split("\n\n"):
            block = "\n".join(line.rstrip() for line in block.splitlines()).strip()
            if not block:
                continue
            key = " ".join(block.split()).casefold()
            if key in seen:
                continue
            seen.add(key)
            paragraphs.append(block)
        return "\n\n".join(paragraphs)

    @staticmethod
    def _integrity_rules_directory():
        """Localiza los TXT internos tanto en desarrollo como en el portable Windows."""
        bundle_root = Path(getattr(
            sys, "_MEIPASS", Path(__file__).resolve().parent.parent
        ))
        bundled_directory = bundle_root / "cambiador"
        if bundled_directory.is_dir():
            return bundled_directory
        return Path(__file__).resolve().parent

    def general_visual_rules_text(self, include_vickia=False):
        """Carga el manual general; añade el refuerzo VickIA solo en su paso específico."""
        rules_directory = self._integrity_rules_directory()
        main_path = rules_directory / "texto_1_integridad_visual.txt"
        complement_path = rules_directory / "complemento_integridad_visual.txt"
        if not main_path.is_file():
            raise FileNotFoundError(f"No se encuentra el Texto 1 principal: {main_path}")
        if not complement_path.is_file():
            raise FileNotFoundError(f"No se encuentra el complemento de integridad visual: {complement_path}")

        main_content = main_path.read_text(encoding="utf-8")
        complement_content = complement_path.read_text(encoding="utf-8")
        if not include_vickia:
            main_content = main_content.replace(
                "Las instrucciones exclusivas de VickIA permanecen en su apartado específico y solo se aplican cuando corresponda: "
                "no se duplican aquí ni se convierten en reglas generales para otros modos.",
                "",
            )
            vickia_marker = "7. REFUERZO ESPECÍFICO PARA VICKIA —"
            pose_marker = "POSE es la autoridad para la postura corporal completa"
            vickia_start = main_content.find(vickia_marker)
            if vickia_start >= 0:
                pose_start = main_content.find(pose_marker, vickia_start)
                if pose_start < 0:
                    raise ValueError("No se pudo separar el refuerzo exclusivo de VickIA del manual general.")
                main_content = main_content[:vickia_start] + "7. " + main_content[pose_start:]
        required_main_markers = (
            "# TEXTO 1 — INTEGRIDAD VISUAL, COHERENCIA FÍSICA Y CALIDAD DE DETALLE",
            "## 34. Autoridad del orden de generación de la rama G",
            "## 1. Anatomía humana y extremidades",
            "## 11. Espejos, reflejos y superficies reflectantes",
        )
        required_complement_markers = (
            "COMPLEMENTO DE INTEGRIDAD VISUAL — OCHO CAPAS DE INSPECCIÓN",
            "CAPA 8. AUDITORÍA FINAL Y DETECCIÓN DE ANOMALÍAS",
            "104. AUDITORÍA DEL OBSERVADOR ESCÉPTICO Y CONTENCIÓN DE LA EDICIÓN",
        )
        missing_main = [marker for marker in required_main_markers if marker not in main_content]
        missing_complement = [
            marker for marker in required_complement_markers
            if marker not in complement_content
        ]
        if missing_main or missing_complement:
            details = []
            if missing_main:
                details.append("Texto 1: " + "; ".join(missing_main))
            if missing_complement:
                details.append("Complemento: " + "; ".join(missing_complement))
            raise ValueError(
                "Los documentos de integridad visual están incompletos o no corresponden "
                "a la rama G. Faltan estos apartados: " + " | ".join(details)
            )
        return self._clean_prompt_text(
            main_content
            + "\n\n---\n\nANEXO DE AUDITORÍA — SOLO PARA LA REVISIÓN POSTERIOR A LA GENERACIÓN\n"
            + "Los criterios siguientes sirven para detectar defectos reales después de producir la imagen. No amplían el encargo, no autorizan cambios nuevos y no sustituyen las restricciones operativas.\n\n"
            + complement_content
        )

    def write_general_visual_rules_files(self, target_dir, include_vickia=False):
        """Escribe por separado los dos documentos generales que se adjuntan en PERSONA."""
        content = self.general_visual_rules_text(include_vickia=include_vickia)
        marker = "\n\n---\n\nANEXO DE AUDITORÍA — SOLO PARA LA REVISIÓN POSTERIOR A LA GENERACIÓN\n"
        if marker not in content:
            raise ValueError("No se pudo separar el Texto 1 del Complemento de Integridad Visual.")
        main_text, complement_tail = content.split(marker, 1)
        main_path = Path(target_dir) / "Texto_1_Reglas_generales.txt"
        complement_path = Path(target_dir) / "Complemento_Integridad_Visual.txt"
        main_path.write_text(main_text.strip() + "\n", encoding="utf-8")
        complement_path.write_text(
            "ANEXO DE AUDITORÍA — SOLO PARA LA REVISIÓN POSTERIOR A LA GENERACIÓN\n"
            + complement_tail.strip() + "\n",
            encoding="utf-8",
        )
        return (main_path, complement_path)

    def add_general_visual_rules_instruction(self, prompt):
        """Indica que el manual maestro se adjunta como archivo independiente."""
        self.general_visual_rules_text()  # valida los dos textos fuente antes de preparar el envío
        marker = "LECTURA OBLIGATORIA DE LOS DOS DOCUMENTOS PERSONA"
        if marker in prompt:
            return prompt
        instruction = (
            marker + ": lee íntegramente los dos archivos adjuntos Texto_1_Reglas_generales.txt y "
            "Complemento_Integridad_Visual.txt antes de generar. El primero contiene las reglas operativas "
            "de fidelidad; el segundo es una auditoría para revisar el resultado después de generarlo, "
            "no una lista de cambios adicionales ni una autorización "
            "para retocar zonas no seleccionadas. El mensaje de esta petición determina la BASE, las referencias, "
            "las modificaciones y el número real de generaciones. Sigue solo las instrucciones de fase que aparezcan "
            "expresamente en ese mensaje. Todas las instrucciones deben estar redactadas exclusivamente en castellano, "
            "salvo palabras literales que deban aparecer impresas en el diseño. Evita duplicar reglas y no añadas "
            "cambios que el usuario no haya seleccionado. Conserva lo que ya sea correcto."
        )
        return instruction + "\n\nINSTRUCCIONES CONCRETAS DE ESTA GENERACIÓN:\n\n" + str(prompt or "").strip()

    @staticmethod
    def hairstyle_identity_lock_line():
        """Bloque común de identidad para PEINADO en modo normal y composición VickIA."""
        return (
            "BLOQUEO ABSOLUTO DE IDENTIDAD BASE CUANDO SE CAMBIA EL PEINADO — PRIORIDAD MÁXIMA Y NO NEGOCIABLE: "
            "la persona que debe aparecer al final es exactamente la persona de la fotografía BASE, no la modelo de PEINADO ni una mezcla de ambas. "
            "Reconstruye y conserva desde BASE el rostro completo y reconocible: forma y proporciones del cráneo y la cara, frente, sienes, pómulos, mandíbula, mentón, distancia y forma de los ojos, párpados, cejas, nariz, labios, boca, sonrisa, orejas, expresión, mirada, edad aparente, asimetrías, marcas particulares y textura, tono y subtono originales de la piel. "
            "No basta con conservar una cara genéricamente parecida: debe seguir siendo identificable como la misma persona de BASE. "
            "La referencia PEINADO tiene autoridad exclusiva sobre el cabello: corte, forma, raya, nacimiento solo en lo que sea necesario para adaptar el nuevo peinado, flequillo, mechones, dirección, caída, longitud, volumen, textura, ondas y rizos. "
            "SUSTITUCIÓN REAL DEL DISEÑO CAPILAR — NO CONSERVAR POR INERCIA EL PEINADO BASE: la referencia PEINADO reemplaza el cabello anterior de BASE en todos los atributos que muestra, incluida de forma obligatoria la longitud total y la silueta. No promedies ambas longitudes, no mantengas el largo de BASE como solución intermedia y no limites el cambio a recolocar mechones. Antes de generar, identifica en PEINADO el punto de nacimiento, el contorno exterior, las capas y el extremo inferior de cada sección visible. Determina dónde termina el cabello respecto a referencias anatómicas visibles —mandíbula, cuello, hombros, clavículas, pecho, espalda o cintura— y reproduce esa misma longitud relativa en la persona BASE. Si PEINADO muestra un corte corto y BASE tiene el pelo largo, elimina el excedente hasta reproducir el corte de PEINADO; si PEINADO muestra pelo más largo que BASE, añade la longitud necesaria hasta alcanzar el extremo mostrado. No inventes una longitud distinta ni la adaptes por preferencia estética. La silueta exterior, el volumen, las capas, los mechones delanteros y traseros y la distribución por ambos lados deben corresponder a PEINADO, no a BASE. La adaptación a la cabeza BASE solo puede cambiar la escala y la unión anatómica imprescindibles; nunca puede cambiar el corte, la longitud, la dirección o la caída elegidos. Si la referencia no permite ver un extremo, no inventes la parte oculta, pero conserva fielmente toda la longitud y geometría que sí se ve. "
            "Toma de BASE la cabeza, el rostro, la piel y la identidad; toma de PEINADO únicamente el diseño capilar. No transfieras de PEINADO ningún rasgo facial, forma de cabeza, frente, cejas, ojos, nariz, labios, expresión, edad, maquillaje, piel, tono/subtono, cuerpo ni iluminación propia de su modelo. "
            "Adapta el cabello seleccionado a la cabeza real de BASE, a su perspectiva, escala, orientación y línea facial; no adaptes ni remodeles la cara BASE para que se parezca a la modelo del peinado. Si existe POSE, esta determina el giro e inclinación de la cabeza; PEINADO determina la raya, la distribución y la trayectoria de cada mechón en relación con el cuero cabelludo. Traslada el diseño capilar al sistema de orientación de la cabeza marcada por POSE: conserva qué lado de la cabeza ocupa cada sección y cómo cae respecto a la persona, sin espejar, invertir, recentrar la raya ni cambiar el hombro por el que cae. No gires la cabeza para acomodarla al cabello ni uses la orientación de la modelo PEINADO para sustituir la de POSE. "
            "La preparación aislada del cabello es una referencia de atributo, no una persona alternativa. El fondo gris de esa preparación no forma parte del resultado. "
            "Esta separación se aplica durante el análisis, la preparación, todas las fases intermedias y la composición final, tanto en el modo normal sin VickIA como en cualquier composición VickIA. "
            "En VickIA, conserva la escena y la figura VickIA; inserta a la persona real de BASE en el papel correspondiente, manteniendo íntegra su identidad facial. "
            "Si hay conflicto entre cualquier referencia, la iluminación de escena o una instrucción secundaria y la identidad facial de BASE, prevalece BASE. No embellezcas, rejuvenezcas, estilices ni regeneres la cara."
        )

    def image_style_enabled(self):
        style_var = getattr(self, "image_style_var", None)
        style = style_var.get() if style_var is not None else "Fotorealista"
        return style != "Fotorealista"

    def selected_image_style(self):
        style_var = getattr(self, "image_style_var", None)
        return style_var.get() if style_var is not None else "Fotorealista"

    def prompt_language(self):
        """Todas las instrucciones de generación se redactan exclusivamente en castellano."""
        return "es"

    def image_style_line_en(self):
        """Genera en castellano las instrucciones específicas del estilo Funko."""
        if self.selected_image_style() != "Funko":
            return ""
        name = (getattr(self, "funko_name", "") or "NOMBRE DEL PERSONAJE").upper()
        category = (getattr(self, "funko_type", "") or "MODA").upper()
        category_map = {"FASHION": "MODA", "MUSIC": "MÚSICA", "VIDEO GAMES": "VIDEOJUEGOS", "SPORTS": "DEPORTES", "MOVIES": "CINE", "TV SERIES": "SERIES", "OTHER": "OTROS", "COLLECTOR": "COLECCIONISTA", "COLLECTION": "COLECCIÓN"}
        category = category_map.get(category, category)
        series = getattr(self, "funko_series", "") or "Cambiador de Vic"
        number = getattr(self, "funko_number", "") or "número de colección"
        edition = getattr(self, "funko_edition", "Normal")
        units = max(1, int(getattr(self, "funko_units", 1000) or 1000))
        if edition == "Funko Pop! Moments":
            respect_pose = bool(getattr(self, "funko_moments_respect_background_pose", True)) and not self._pose_reference_active()
            pose = (
                "Reproduce la postura corporal completa de la persona principal de FONDO, incluidos torso, hombros, brazos, manos, piernas, pies, dirección de la cabeza y distribución del peso. No copies su identidad, rostro, anatomía, complexión ni ropa. "
                if respect_pose else
                "No copies la postura de la persona del fondo. Sigue la referencia activa de POSE o la postura indicada en las instrucciones de Cambiador. Si ninguna define una postura, utiliza una postura Funko natural y estable sin mover la figura de su ubicación exacta. "
            )
            return (
                "ESTILO FUNKO POP! MOMENTS: representa a la persona de BASE como una única figura Funko Pop reconocible, con cabeza cuadrada de gran tamaño, ojos negros sencillos tipo botón, proporciones estilizadas y acabado de vinilo moldeado y liso. Colócala dentro de una única caja comercial auténtica de cartón Funko Pop! Moments, cerrada, con una sola ventana frontal transparente integrada en el cartón. No añadas vitrina exterior, carcasa adicional, funda ni envoltorio. Utiliza la fotografía FONDO real como escenario de diorama dentro de la caja y conserva su entorno, arquitectura, mobiliario, objetos, distribución espacial, perspectiva, iluminación y colores. No lo sustituyas por una habitación genérica, mesa de madera, estudio desenfocado ni escenario inventado. Si FONDO contiene una persona principal, sustitúyela únicamente por la figura Funko y reconstruye solo las zonas que ocultaba. Mantén la figura en su ubicación exacta, con la misma altura, escala y relación espacial respecto a los objetos cercanos. No añadas otras personas. "
                + pose +
                "Conserva el punto de vista de cámara, recorte, encuadre, orientación y proporción originales de FONDO. La caja y el diorama deben adaptarse a la composición existente sin desplazar la escena. Utiliza BASE para la identidad y cada referencia activa únicamente para los detalles de su categoría: rostro, cabello, ropa, calzado, uñas y accesorios. El exterior de la caja solo puede utilizar un diseño discreto basado en colores ya presentes en FONDO y en la apariencia seleccionada. No añadas adornos ajenos. Incluye únicamente estos textos impresos: MOMENTS debajo del logotipo POP! en la esquina superior izquierda; la serie en el centro superior: " + series + " (conserva exactamente su escritura, mayúsculas, espacios y puntuación); el número en la esquina superior derecha: " + number + "; el nombre del personaje en el panel frontal inferior: " + name + "; VINYL FIGURE debajo; y AGE 14+ con una advertencia discreta en la esquina inferior derecha. La categoría es MOMENTS. No impongas un tamaño fijo de caja, mesa, habitación, ángulo de cámara ni proporción. Devuelve exactamente una imagen completa."
            )
        edition_text = {
            "Normal": "",
            "Chase": ' Añade una pegatina circular amarilla y roja con el texto "LIMITED EDITION CHASE" en la zona inferior derecha de la ventana, sin tapar la figura.',
            "Glow in the Dark": ' Añade una pegatina verde y negra con el texto "GLOWS IN THE DARK!" en la zona inferior derecha. Da a la figura un acabado fosforescente sutil, sin añadir resplandor externo a la escena.',
            "Flocked": ' Añade una pegatina marrón y dorada con el texto "FLOCKED" en la zona inferior derecha. Aplica una textura aterciopelada fina solo al cabello o tejidos pertinentes; mantén mate y lisa la piel de vinilo.',
            "Metallic": ' Añade una pegatina plateada y azul con el texto "METALLIC" en la zona inferior derecha. Aplica pintura metálica solo a la ropa, cabello o accesorios seleccionados; mantén mate la piel de vinilo.',
            "Diamond Collection": ' Añade una pegatina azul y blanca con el texto "DIAMOND COLLECTION" en la zona inferior derecha. Utiliza purpurina fina solo en ropa, calzado y accesorios.',
            "Special Edition": ' Añade una pegatina roja y plateada con el texto "SPECIAL EDITION" en la zona inferior derecha.',
            "Limited Edition Numbered": f' Añade una pegatina metálica negra y dorada con el texto "LIMITED EDITION - {units} PCS" en la zona inferior derecha.'
        }.get(edition, "")
        return (
            "ESTILO EXCLUSIVO DE FIGURA DE VINILO FUNKO POP: representa a la persona de BASE como una única figura coleccionable Funko Pop, con cabeza cuadrada de gran tamaño, ojos negros tipo botón, proporciones estilizadas y superficies de vinilo moldeado. Colócala dentro de una única caja Funko de cartón cerrada, con una sola ventana frontal transparente integrada. No añadas carcasa exterior, vitrina acrílica, funda ni envoltorio. Mantén la caja alrededor del sujeto en su ubicación y escala actuales. Conserva el fondo, punto de vista, recorte, encuadre, orientación y proporción existentes. No introduzcas mesa, estudio, desenfoque ni escenario sustituto. Utiliza BASE para la identidad y cada referencia activa solo para los detalles de su categoría. Reproduce fielmente cabello, ropa, calzado, uñas, accesorios y colores seleccionados. Incluye únicamente estos textos impresos: la categoría " + category + " debajo del logotipo POP!; la serie en el centro superior: " + series + " (conserva exactamente mayúsculas, escritura, espacios y puntuación); el número en la esquina superior derecha: " + number + "; FIGURE COLLECTION encima de la franja del nombre; el nombre del personaje en el panel frontal inferior: " + name + "; VINYL FIGURE debajo; y AGE 14+ con una advertencia discreta en la esquina inferior derecha. El nombre del personaje y la categoría deben escribirse en mayúsculas. Utiliza la serie exactamente como se ha indicado; el valor predeterminado es Cambiador de Vic. "
            + edition_text +
            " No añadas otras etiquetas, objetos, personas ni elementos decorativos. No impongas un tamaño fijo de caja, ángulo, fondo, recorte ni proporción del lienzo. Devuelve exactamente una imagen completa."
        )

    def image_style_line_es(self):
        """Alias de compatibilidad para el bloque Funko, redactado en castellano."""
        return self.image_style_line_en()

    def image_style_prompt_line(self):
        """Devuelve el bloque del estilo seleccionado, siempre en castellano."""
        if self.selected_image_style() == "Funko":
            return self.image_style_line_en()

        style = self.selected_image_style()
        scope = (
            "REGLA GLOBAL DEL ESTILO VISUAL — PRIORIDAD MÁXIMA: el estilo seleccionado cambia únicamente "
            "el medio de representación y el acabado visual característico. No autoriza decisiones "
            "creativas sobre el contenido. No inventes, añadas, elimines, sustituyas, embellezcas, "
            "simplifiques, reorganices ni reinterpretes personas, ropa, accesorios, objetos, decoraciones, "
            "arquitectura o detalles del fondo. La imagen 1 / BASE sigue siendo la fuente de identidad. "
            "Cada referencia numerada conserva exclusivamente la función de su categoría; no tomes "
            "características incidentales de otra fotografía. Si existe FONDO, controla en exclusiva la "
            "escena, el entorno, los objetos, el punto de vista de cámara, el encuadre, la perspectiva y "
            "la proporción. POSE controla únicamente la postura corporal cuando se haya aportado; en su "
            "ausencia, respeta la autoridad de postura ya definida por Cambiador. Conserva la orientación "
            "izquierda/derecha, ubicación, escala, recorte y composición originales. No impongas otro "
            "ángulo de cámara, recorte, orientación del lienzo, proporción, escenario, plataforma, "
            "mobiliario, base o fondo. No mezcles estilos. Devuelve una sola imagen.\n\n"
        )

        if style == "Fotorealista":
            return scope + (
                "ESTILO DE FOTOGRAFÍA FOTORREALISTA: produce una fotografía creíble, no CGI, render 3D, "
                "ilustración ni imagen con filtro de belleza. Conserva la captura fotográfica de BASE: poros, "
                "textura fina, micrograno real y grano de sensor original si están presentes, pequeñas irregularidades, sombras suaves, "
                "contraste, exposición, balance de blancos, perspectiva de lente y profundidad de campo. "
                "Adapta la iluminación de la persona a la escena sin borrar la textura ni imponer un acabado "
                "de catálogo, estudio o retoque de belleza. Mantén las sombras y reflejos coherentes con las "
                "fotografías de origen. Representa el cabello mediante mechones y fibras naturales, y conserva "
                "la textura física de tejidos, materiales, calzado, accesorios y superficies. Integra manos, "
                "dedos, pies y uñas con anatomía y aspecto fotográfico natural. Evita piel plástica, suavizado "
                "uniforme, simetría artificial, exceso de enfoque, brillo sintético y bordes recortados. "
                "No añadas grano decorativo ni desenfoque artificial."
            )
        if style == "Anime":
            return scope + (
                "ESTILO DE ILUSTRACIÓN ANIME: transforma la representación de toda la misma imagen en una "
                "ilustración anime coherente, con líneas propias del anime, sombreado cel controlado, "
                "zonas de color ilustradas limpias y materiales cuidadosamente definidos. Conserva sin "
                "cambios la identidad, rasgos faciales reconocibles, expresión, anatomía, proporciones, "
                "posiciones de manos y pies, postura, ropa, diseño de prendas, peinado, colores, accesorios, "
                "maquillaje, uñas y todos los detalles de la escena. Estiliza únicamente su representación; "
                "no rediseñes el contenido. No embellezcas el rostro, agrandes ni remodeles los ojos, "
                "cambies proporciones corporales, simplifiques prendas ni introduzcas elementos, efectos, "
                "símbolos o decoraciones anime que no se hayan solicitado."
            )
        if style == "Pixar":
            return scope + (
                "ESTILO DE ANIMACIÓN 3D DE LARGOMETRAJE: representa la misma escena completa como una "
                "imagen de animación 3D de alta calidad, con volúmenes modelados suavemente, materiales "
                "táctiles, mechones de cabello bien definidos, ojos expresivos pero fieles a la identidad "
                "y luz cinematográfica coherente. Conserva exactamente la persona, estructura facial "
                "reconocible, expresión, anatomía, proporciones, manos, pies, postura, orientación "
                "izquierda/derecha, ropa, cabello, colores, accesorios, gafas, maquillaje, uñas, objetos "
                "y fondo. No simplifiques ningún detalle definido por las referencias. FIDELIDAD DEL "
                "CALZADO: conserva cada característica visible del zapato en su referencia asignada: "
                "silueta, bloques de color, cordones, ojales, costuras, paneles, cierres, forma de suela, "
                "texturas, marcas y pequeños adornos. No omitas, difumines, simplifiques ni inventes "
                "detalles del calzado. La salida debe ser una escena completa y continua, nunca collage, "
                "tríptico, díptico, mosaico, montaje, recuadro ni imagen multipanel."
            )
        if style == "Pixel Art":
            return scope + (
                "ESTILO PIXEL ART: reconstruye la imagen completa como auténtico pixel art 2D de baja "
                "resolución, de videojuego retro, como si cada forma se hubiera construido píxel a píxel "
                "para un juego clásico de 16 bits y ampliado mediante vecino más cercano. Debe estar "
                "formado por bloques cuadrados de píxeles grandes y diferenciados, agrupaciones de píxeles "
                "deliberadas, siluetas escalonadas, contornos dentados, paleta limitada, áreas de color "
                "de bordes duros y tramado intencionado. La cuadrícula gruesa debe apreciarse claramente "
                "a tamaño normal. No apliques un filtro pixelado superficial sobre una ilustración suave "
                "de alta resolución. Debe parecer pixel art auténtico, no anime, manga, cel shading, arte "
                "vectorial, pintura digital suave, render 3D ni fotografía filtrada. Traduce a grupos de "
                "píxeles la misma identidad, expresión, anatomía, postura, ropa, cabello, colores, "
                "accesorios, objetos, distribución del fondo, punto de vista, recorte y todos los detalles "
                "definidos por las referencias. No omitas, inventes, desplaces ni rediseñes contenido."
            )
        if style == "LEGO":
            return scope + (
                "ESTILO DE MINIFIGURA LEGO: transforma a la persona en una minifigura LEGO articulada y "
                "reconocible, con cabeza cilíndrica característica, cabello de plástico moldeado cuando "
                "corresponda, rasgos faciales impresos, torso trapezoidal, brazos articulados, manos tipo "
                "pinza y piernas rectangulares articuladas. Adapta fielmente a la geometría LEGO la ropa, "
                "el calzado, el cabello y los accesorios seleccionados, incluidos sus detalles impresos "
                "o moldeados. Conserva la postura real, posición de extremidades, orientación "
                "izquierda/derecha, ubicación y escala de la figura, escena de fondo, objetos, punto de "
                "vista de cámara, recorte, encuadre, iluminación y proporción definidos por las referencias. "
                "No obligues a la figura a estar de pie, no añadas una base de montaje, no sustituyas el "
                "fondo por ladrillos de plástico ni crees un escenario de estudio macro salvo que esos "
                "elementos aparezcan en las referencias o se hayan solicitado expresamente. No añadas "
                "accesorios, logotipos ni textos LEGO que no formen parte del contenido seleccionado."
            )
        if style == "GTA":
            return scope + (
                "ESTILO DE ILUSTRACIÓN PROMOCIONAL INSPIRADA EN GTA: representa la misma escena mediante "
                "formas ilustradas semirrealistas, contornos definidos y limpios, bloques de color con "
                "cel shading controlado, contraste marcado pero coherente, luces deliberadas y paleta "
                "vibrante. Conserva exactamente los rasgos de identidad, estructura facial, anatomía, "
                "proporciones, manos, pies, postura, orientación izquierda/derecha, ropa, peinado, colores, "
                "accesorios, gafas, maquillaje, uñas, objetos, fondo, punto de vista, recorte, encuadre y "
                "cada detalle específico de las referencias. Cambia únicamente el tratamiento ilustrado. "
                "No añadas personajes de videojuegos, armas, vehículos, escenarios, logotipos, títulos, "
                "marcas de agua, elementos de interfaz, barras de carga ni textos como LOADING o Grand "
                "Theft Auto. La ilustración final no debe contener logotipos ni letras añadidas."
            )
        return scope + (
            "ESTILO VISUAL: aplica únicamente el estilo seleccionado expresamente en Cambiador. No "
            "deduzcas ni mezcles otro estilo y no alteres ningún contenido definido por las fuentes."
        )


    @staticmethod
    def fidelity_lines_es(include_global_overrides=True):
        lines = [
            "ANCLAJE DE IDENTIDAD FACIAL Y TEXTURA: BASE determina la identidad, la geometría facial, los ojos, la nariz, los labios, la mandíbula, la expresión y las gafas. Conserva también su tono y subtono natural de piel, pecas, lunares, manchas, cicatrices, arrugas, líneas de expresión, poros, textura, irregularidades y asimetrías. Cuando cambie la inclinación o perspectiva de la cabeza, compara primero proporción nasal, distancia entre los ojos, forma de cejas, lunares y pecas, contorno de labios y estructura de mejillas y mandíbula; adapta después la orientación a la escena sin cambiar esos rasgos. La expresión y la mirada siguen siendo las de BASE salvo que el usuario haya seleccionado expresamente importarlas. El maquillaje y las mascarillas son capas superficiales adaptadas al rostro BASE, no fuentes de identidad. Conserva las gafas de BASE cuando existan.",
            "REGLA GLOBAL DE CONSERVACIÓN CROMÁTICA DE LA PIEL — PRIORIDAD PERMANENTE EN TODAS LAS GENERACIONES: la fotografía BASE original es la autoridad exclusiva del tono, subtono y nivel de pigmentación de la persona. La máscara auxiliar piel_base.jpg refuerza esa misma información cromática y debe examinarse directamente, pero nunca sustituye a BASE ni aporta una pigmentación distinta. Esta regla se aplica a cualquier tipo de edición y a cualquier combinación de referencias: cambiar pose, encuadre, fondo, iluminación, ropa, calzado, peinado, accesorios o cualquier otro atributo NO autoriza a reinterpretar, regenerar, oscurecer, aclarar, broncear ni cambiar el subtono de la piel. Conserva en la piel visible de BASE su identidad cromática y su nivel tonal medio reconocible; no apliques como efecto secundario un oscurecimiento global, una reducción de luminosidad media, un aumento de calidez ni un cambio de saturación de toda la piel. Examina directamente rostro, cuello, escote y brazos de BASE, reforzados por piel_base.jpg, y conserva su matiz, subtono y pigmentación reales, sin sustituirlos por una descripción genérica. Extiende esa misma pigmentación a TODAS las zonas de piel que aparezcan en el resultado, incluidas piernas, muslos, espalda, hombros, abdomen, manos y pies, también cuando no sean visibles en BASE. En las zonas nuevas extrapola la pigmentación de BASE de forma coherente, sin inventar bronceados ni diferencias de tono. SEPARACIÓN ENTRE PIGMENTACIÓN E ILUMINACIÓN: la luz puede producir variaciones locales y físicamente coherentes de luminosidad, sombras, luces altas y reflejos, pero no puede cambiar la pigmentación ni desplazar el tono medio de la piel. Una sombra puede verse más oscura por la iluminación real, pero no debe utilizarse para justificar que toda la piel quede más oscura; una luz cálida o fría puede afectar la luz reflejada, pero no convertir la piel en amarilla, naranja, roja, azulada o gris. No blanquees la piel con luces intensas. Conserva textura, poros, volumen y sombras naturales; no igualar todas las zonas a un color plano ni eliminar la iluminación real. Si la edición solo cambia pose, postura, encuadre o escena, modifica únicamente esos elementos y conserva la apariencia cromática de la piel de BASE sin recalcularla. Antes de finalizar, compara las zonas de piel equivalentes con BASE y piel_base.jpg: comprueba especialmente que no haya una desviación global, aunque sea pequeña, hacia un tono más oscuro, claro, cálido o frío. Si detectas una desviación cromática artificial, corrige únicamente la piel y solo lo necesario para recuperar la pigmentación original, sin alterar cabello, ropa, fondo, anatomía ni otros elementos. Ninguna referencia secundaria ni condición ambiental puede aportar, mezclar, promediar o sustituir el color propio de la piel de BASE. El tono solo puede cambiar si el usuario solicita expresamente ese cambio mediante un ajuste o instrucción inequívoca; en cualquier otro caso, conservarlo es obligatorio en todas las generaciones.",
            "REGLA ESPECÍFICA DE FONDO Y CONTINUIDAD DE ILUMINACIÓN: FONDO aporta el escenario, los objetos, la arquitectura y el entorno reconocible. Si existe POSE, la postura de pose.jpg es inalterable y FONDO debe adaptarse a ella. Ante cualquier incompatibilidad entre la postura y un escalón, mueble, suelo, apoyo, perspectiva o ángulo de cámara, modifica o reconstruye el elemento del escenario y ajusta la perspectiva local necesaria para integrar el cuerpo; nunca cambies la pose para encajarla en el fondo. Conserva la profundidad de las flexiones, la orientación de pies y manos y todos los apoyos. La persona de FONDO no aporta postura cuando POSE existe. Sin POSE, se mantiene la alternativa habitual de postura de la persona principal de FONDO. FONDO nunca aporta identidad ni pigmentación. Conserva la iluminación de BASE cuando sea la misma escena; si FONDO representa expresamente otra escena, adapta la luz ambiental sin alterar el tono ni el subtono naturales de la piel de BASE.",
            "ANATOMÍA DE MANOS Y PIES: cuando sean visibles, cada mano y cada pie deben tener exactamente cinco dedos, colocados de forma natural, claramente separados y con proporciones y articulaciones correctas. No añadas, omitas, fusiones, dupliques ni deformes dedos.",
            "ANATOMÍA CORPORAL DE BASE — INALTERABLE SALVO CAMBIO EXPRESO: conserva la anatomía real de BASE y sus proporciones exactas: forma y volumen de la cabeza y el cuello, anchura y estructura de hombros, torso, pecho, cintura, abdomen, caderas, pelvis, brazos, antebrazos, muñecas, manos, dedos, muslos, rodillas, pantorrillas y pies. Respeta longitudes, anchuras, articulaciones, volumen corporal, complexión, asimetrías naturales y relación entre todas las partes. No estilices, afines, adelgaces, ensanches, alargues, acortes, aumentes, reduzcas, rejuvenezcas, envejezcas ni remodeles ninguna zona por estética, por el peinado, por la ropa o por una referencia ajena. Una referencia POSE puede cambiar exclusivamente la postura y orientación, nunca la anatomía ni las proporciones. En particular, conserva la anchura y el volumen reales de caderas y muslos: no los afines ni reduzcas por influencia de la modelo del espejo, peinado, ropa o cualquier referencia secundaria. Solo se modifican los atributos corporales que el usuario haya seleccionado expresamente en Cambiador; todo lo demás permanece idéntico a BASE.",
            "AUTORIDAD DE IDENTIDAD Y ANATOMÍA: BASE aporta la identidad, la apariencia física y las proporciones de la persona editada. POSE y la persona principal de FONDO pueden aportar únicamente la configuración espacial, con la prioridad exclusiva de POSE cuando esa referencia exista. Si existe POSE, únicamente POSE aporta la configuración espacial de la postura; FONDO nunca aporta postura ni gestos en ese caso y se limita al escenario. Solo en ausencia de POSE puede utilizarse la postura de la persona principal de FONDO. POSE y FONDO no definen cara, piel, complexión ni anatomía. PEINADO, ROPA, CALZADO, UÑAS, MAQUILLAJE, TATUAJES y ACCESORIOS se limitan a su categoría. Los únicos cambios corporales adicionales son los modificadores seleccionados en Cambiador. Ante un rasgo ambiguo o una referencia incidental, conserva el rasgo propio de BASE.",
            "POSTURA Y APARIENCIA — FUENTES SEPARADAS: POSE aporta la orientación del torso, articulaciones, extremidades, distribución del peso y orientación espacial de la cabeza. Si no existe POSE, puede utilizarse únicamente la configuración espacial de la persona principal de FONDO. Adapta esa postura a la anatomía e identidad de BASE. No transfieras de esas personas facciones, expresión, mirada, piel, complexión, cabello, ropa ni accesorios. FONDO mantiene su función de escenario; BASE conserva la identidad y los rasgos físicos.",
            "CONSERVACIÓN REFORZADA DE UÑAS DE BASE — SI EXISTEN Y NO SE HA PEDIDO CAMBIARLAS: si BASE muestra uñas en manos o pies y el usuario no ha solicitado expresamente modificar esa zona concreta, conserva esas uñas originales de BASE. Deben seguir presentes y mantener su aspecto visible original: cantidad, ubicación, longitud, forma, tamaño, color, acabado, curvatura, nacimiento y relación con cada dedo. No las borres, ocultes, acortes, simplifiques, sustituyas por uñas de POSE, FONDO u otra referencia, ni inventes uñas distintas. La regla se aplica aunque la postura cambie: adapta la colocación de las manos y los pies sin perder las uñas propias de BASE. Si se modifica expresamente solo UÑAS DE MANOS, conserva las uñas originales de los pies; si se modifica solo UÑAS DE PIES, conserva las originales de las manos. No fuerces la visibilidad de uñas que BASE no muestra por estar naturalmente ocultas por el encuadre, la postura o el calzado.",
            "CONSERVACIÓN DE UÑAS ORIGINALES DE BASE — CATEGORÍAS NO SELECCIONADAS: si UÑAS DE MANOS no está seleccionada y no existe referencia ni modificador específico para las manos, conserva en el resultado las uñas originales de ambas manos tal como aparecen en BASE: deben seguir presentes, visibles cuando BASE las muestra y fieles en longitud, forma, tamaño, color, acabado, curvatura, nacimiento y relación con cada dedo. No las elimines, ocultes, simplifiques, acortes, sustituyas ni inventes otras. Aplica exactamente la misma regla a UÑAS DE PIES cuando esa categoría no esté seleccionada y no tenga referencia ni modificador. Si solo se selecciona una de las dos categorías, modifica exclusivamente esa zona y conserva intactas las uñas originales de la otra. No fuerces la visibilidad de uñas que queden naturalmente ocultas por la pose, el encuadre o el calzado.",
            "ORIGEN DEL CABELLO: si no se proporciona una referencia específica de pelo y no se ha seleccionado ningún cambio capilar, reproduce fiel y exactamente el cabello de la fotografía BASE, tal como aparece en ella. Conserva todas sus características visibles sin reinterpretarlas: peinado, corte, color, longitud, forma, volumen, textura, raya, caída natural, dirección, orientación, silueta, ubicación y distribución de todos los mechones y secciones, tanto si el pelo está suelto como parcialmente recogido o totalmente recogido. Respeta cómo descansa y enmarca la cabeza, el rostro, el cuello y los hombros, incluidas sus irregularidades naturales y la forma exacta en que cae. No inventes, rediseñes, reorganices, espejes, voltees, inviertas ni desplaces ninguna parte del cabello o del peinado. No tomes el pelo de ninguna otra fotografía de referencia. Si existe una referencia específica de PEINADO, esa fotografía aporta EXCLUSIVAMENTE el cabello: extrae solo corte, forma, longitud, volumen, raya, flequillo, dirección, textura y recogido visibles. IGNORA TODO LO DEMÁS de esa fotografía: cara, identidad, edad, expresión, maquillaje, tono y textura de piel, anatomía, cuerpo, ropa, pose, accesorios y fondo. No copies ni mezcles ningún rasgo de la persona que lleva el peinado. Adapta únicamente el cabello a la cabeza BASE y comprueba que la cara y la identidad BASE permanecen intactas.",
            "TRAYECTORIA ESPACIAL DEL PEINADO — REFERENCIA OBLIGATORIA: cuando PEINADO muestre una coleta, trenza, moño, coletas dobles u otro recogido, reproduce su geometría visible con precisión. Identifica el punto exacto donde nace o se sujeta el recogido sobre el cuero cabelludo; el punto por el que sale de la cabeza; la dirección inicial y el recorrido completo; el lado anatómico por el que pasa; su altura, inclinación, curvatura, volumen y longitud; si cae por delante o por detrás de cada hombro; los cruces y solapamientos con cuello, espalda y ropa; y el punto donde termina. Conserva la dirección bidimensional que muestra la fotografía y su relación con la orientación de la cabeza. Izquierda y derecha corresponden siempre a la persona que lleva el peinado, no al observador. No espejes, inviertas, gires, recentres, cambies de hombro, endereces ni redirijas la coleta o la trenza para hacerla más estética. Adapta únicamente la unión del cabello a la cabeza BASE; no alteres la trayectoria, la silueta ni la caída de la referencia. Antes de entregar, compara de nuevo la raíz, el recorrido, el lado, los hombros y el extremo final con la fotografía PEINADO y corrige cualquier desviación.",
            "VERIFICACIÓN EXCLUSIVA DE POSE — utiliza únicamente la fotografía pose.jpg como referencia visual de toda la postura corporal. Comprueba orientación e inclinación del torso, hombros, pelvis, brazos, codos, muñecas, manos, dedos, piernas, caderas, rodillas, tobillos, pies, apoyos y distribución del peso. En posturas en cuclillas, conserva exactamente la profundidad de flexión de caderas y rodillas, la inclinación del torso, la separación y orientación de las piernas, la planta y dirección de cada pie y todos los puntos de apoyo. No conviertas la postura en sentada, arrodillada ni de pie. No inventes variantes ni recuperes la postura de BASE. No se adjunta ni se necesita ningún esqueleto o mapa auxiliar: pose.jpg es la única referencia de postura y no aporta identidad, rostro, tono de piel, anatomía, ropa, cabello, accesorios ni escenario.",
            "LATERALIDAD DE LA POSE: nunca espejes ni voltees horizontalmente una referencia de pose. Conserva los lados anatómicos izquierdo y derecho de la persona y la asignación y posición exactas de cada extremidad levantada, extendida, flexionada, adelantada o doblada. Si se solicita cambiar una sola extremidad, modifica únicamente esa extremidad y conserva el resto de la pose.",
            "CONSERVACIÓN DE LA POSE BASE — SOLO COMO OPCIÓN PREDETERMINADA: conserva exactamente la postura de BASE únicamente cuando no exista una referencia POSE propia y FONDO no contenga ninguna persona principal pertinente. Si se proporciona POSE, esa referencia controla por completo la postura corporal. Si no hay POSE pero FONDO contiene a la persona principal seleccionada, utiliza su postura para BASE sin copiar identidad, rostro, anatomía, ropa ni piel. Nunca tomes la postura de referencias de pelo, ropa, uñas, calzado ni de ninguna otra categoría. Conserva fielmente la colocación de las extremidades, puntos de apoyo y distribución del peso; no inventes gestos ni recoloces extremidades por motivos estéticos. BASE sigue siendo la única fuente de identidad y anatomía.",
            "FIDELIDAD ABSOLUTA DEL FONDO: cuando se proporcione una referencia de FONDO, reproduce esa escena y ese fondo con la máxima fidelidad. Conserva el entorno, objetos, posición de los objetos, arquitectura, colores, perspectiva, punto de vista de cámara, iluminación, encuadre y detalles visibles. No sustituyas, reinterpretes, rediseñes, simplifiques, inventes ni cambies el fondo por otro.",
            "FIDELIDAD ABSOLUTA DE LA REFERENCIA FOTOGRÁFICA POSE: si se ha subido POSE, pose.jpg queda activa automáticamente y es la única autoridad visual de la postura corporal completa. No se adjunta ni se consulta pose_esqueleto.jpg ni ningún mapa auxiliar. POSE determina torso, hombros, pelvis, brazos, manos, piernas, rodillas, tobillos, pies, flexiones, orientación y apoyos. Si también existe FONDO, no adaptes el cuerpo a los muebles, escalones, suelo ni perspectiva de esa fotografía: adapta FONDO a la postura exacta de POSE. Cuando exista un conflicto de perspectiva o de cámara, ajusta el escenario, la geometría local del suelo, los objetos y los puntos de contacto para integrar la postura sin modificarla. Conserva la pose completa, especialmente la profundidad de las cuclillas, flexión de rodillas y tobillos, dirección de los pies y apoyos. FONDO conserva su identidad de escenario, pero puede necesitar ajustes espaciales para alojar la pose. No copies ninguna parte del fondo de pose.jpg ni de POSE la cara, identidad, edad, piel, anatomía, proporciones, ropa, cabello o accesorios. BASE sigue siendo la única persona. Sin fotografía POSE, utiliza la alternativa habitual de FONDO si contiene una persona pertinente; de lo contrario, conserva la postura de BASE.",
            "EXCLUSIVIDAD ABSOLUTA DE CADA REFERENCIA: cada fotografía aporta únicamente la característica de la categoría para la que se seleccionó. ROPA aporta solo la prenda o prendas visibles: excluye bolsos, carteras, mochilas, collares, gargantillas, pendientes, pulseras, anillos, relojes, cinturones, gafas y cualquier otro complemento o rasgo incidental de la persona fotografiada. PARTE DE ARRIBA y PARTE DE ABAJO aportan exclusivamente la prenda de su zona. PEINADO aporta únicamente el cabello visible, sin adornos capilares ni rasgos de quien lo lleva. POSE aporta únicamente la postura corporal completa, sin identidad, rostro, anatomía, cuerpo, piel, cabello, ropa, accesorios ni fondo. FONDO aporta el escenario y los elementos de la escena, nunca la identidad, rostro, expresión, piel, anatomía, ropa, cabello ni accesorios de la persona que aparezca en él. EXCEPCIÓN ÚNICA DE POSTURA: si no existe una referencia POSE, puede utilizarse exclusivamente la configuración espacial y postura corporal de la persona principal de FONDO; si POSE existe, FONDO no aporta postura ni gestos. CALZADO, UÑAS, MAQUILLAJE, TATUAJES y ACCESORIOS aportan solo el atributo concreto seleccionado. No transfieras características entre categorías ni incorpores elementos incidentales. Si un detalle no se distingue o no está autorizado, no lo inventes.",
            "VERIFICACIÓN INDIVIDUAL DE CADA MODIFICADOR — OBLIGATORIA: revisa por separado cada control seleccionado y compara el resultado generado con su valor exacto, no solo con el nombre de la categoría. Comprueba los ajustes corporales (pecho, figura, altura, complexión e intensidad), tono de piel, color/estilo/flequillo/longitud del cabello, cada atributo de uñas (longitud, forma y acabado, en la zona correcta de manos o pies), tipo/longitud/mangas de prendas, calzado, maquillaje, complementos y sus posiciones seleccionadas, tatuajes, controles de expresión y todas las casillas activadas. Confirma que cada valor elegido se vea aplicado únicamente en su característica, que esa característica haya quedado excluida de BASE como fuente y que el resto permanezca fiel a BASE. Si falta un modificador, es demasiado débil, se mezcla con el original o aparece en una zona equivocada, corrige únicamente ese defecto y vuelve a comprobarlo antes de entregar la imagen.",
            "FUSIÓN DE COMPLEMENTO / PEINADO / MAQUILLAJE: cuando se seleccionen a la vez un complemento de cabeza, una referencia de peinado y maquillaje o mascarilla facial, intégralos como tres capas separadas y no conflictivas sobre la persona BASE. El rostro BASE permanece como ancla de identidad; el maquillaje es una capa superficial; el cabello sigue únicamente su referencia capilar; el complemento se extrae únicamente de su propia referencia. Resuelve los solapamientos de forma natural sin fusionar el complemento con una mascarilla facial ni tomar el rostro de otra persona.",
            "PRENDA SUPERIOR — CROP SIN REDISEÑAR ESCOTE NI HOMBROS: cuando exista una referencia de prenda superior, conserva exactamente su escote original, corte de hombros, construcción de mangas, tirantes y cobertura. Si está activado el MODO CROP, acorta ÚNICAMENTE el bajo de la prenda para que termine por encima de la cintura. Nunca elimines mangas o tirantes, descubras hombros que estaban cubiertos ni conviertas la prenda en palabra de honor, bandeau o camiseta de tirantes para imitar la referencia de pose. La referencia de ropa controla el diseño de la prenda; la referencia de pose controla únicamente la postura.",
            "PRENDA INFERIOR — LA FALDA ES UNA PIEZA ÚNICA Y CONTINUA: cuando la referencia inferior sea una falda, consérvala como la misma falda continua de una sola pieza. Nunca añadas costura central, división de entrepierna, panel separado, shorts ni pantalones, aunque la referencia de pose muestre piernas flexionadas, separadas o levantadas. Cualquier reducción solicitada de longitud puede afectar ÚNICAMENTE al bajo; conserva la construcción de la falda, cintura, tejido y silueta continua. La pose debe adaptarse sin rediseñar la falda.",
            "MAQUILLAJE / MASCARILLA COSMÉTICA FACIAL COMPLETA — COBERTURA TOTAL Y UNIFORME: cuando exista una referencia de maquillaje, capa cosmética, crema, arcilla, gel o mascarilla facial completa, aplica el material cosmético seleccionado de forma completa, uniforme y homogénea por TODA la superficie visible del rostro: frente, zona de los ojos, nariz, ambas mejillas, labios, barbilla y mandíbula. No dejes media cara sin tratar, zonas a parches, marcas discontinuas ni una aplicación incompleta. Una mano, brocha o gesto de aplicación de la referencia de pose nunca debe hacer que el resultado conserve el cosmético a medio aplicar. Conserva la identidad, anatomía facial y gafas de la persona BASE; solo el material cosmético superficial procede de la referencia de maquillaje.",
            "REFERENCIA DE PEINADO — EXTRACCIÓN EXCLUSIVA Y FIDELIDAD ESTRICTA: cuando se proporcione peinado.jpg, examina esa fotografía únicamente para extraer el cabello: corte, forma, longitud, volumen, raya, flequillo, dirección, textura, ondas, rizos, capas, mechones y recogido que sean realmente visibles. Reproduce con precisión la posición de la raya, el lado hacia el que se abre, su orientación y el punto donde nace; la dirección en que cae cada sección; la distribución y asimetría de los mechones; la forma del flequillo y de los mechones delanteros; las capas, ondas y rizos; el volumen y la silueta; y cómo el cabello cae alrededor de la cara, las orejas, el cuello y los hombros, incluido si pasa por delante o por detrás de cada hombro. Mantén la misma orientación izquierda/derecha que muestra la referencia: no espejes, inviertas, centres la raya, cambies la caída de lado, reorganices mechones ni simplifiques el peinado. Si algún detalle no es visible, no lo inventes. IGNORA TODO EL RESTO DE LA FOTOGRAFÍA. Está prohibido copiar, mezclar, imitar o transferir la cara, identidad, edad aparente, expresión, maquillaje, tono o textura de piel, anatomía, cuerpo, ropa, pose, accesorios o fondo de la persona que lleva el peinado. La cara, identidad, tono de piel, imperfecciones y anatomía siguen siendo exclusivamente los de BASE. Adapta únicamente la unión y colocación del cabello a la cabeza y perspectiva de BASE, sin alterar la geometría, raya, dirección de caída ni distribución que muestra la referencia. Repite esta separación al analizar y al generar, y comprueba al final cada uno de esos detalles comparándolos con la fotografía PEINADO.",
        ]
        if not include_global_overrides:
            redundant_prefixes = (
                "CONSERVACIÓN DE LA POSE BASE —",
                "FIDELIDAD ABSOLUTA DEL FONDO:",
                "FIDELIDAD ABSOLUTA DE LA REFERENCIA FOTOGRÁFICA POSE:",
                "FIDELIDAD DE CATEGORÍAS:",
                "VERIFICACIÓN INDIVIDUAL DE CADA MODIFICADOR —",
            )
            lines = [line for line in lines if not line.startswith(redundant_prefixes)]
        return lines

    @staticmethod
    def _join_bits(pairs):
        """Une «etiqueta: valor» para los selectores que no están en Automático."""
        return "; ".join(f"{label}: {value.lower()}" for label, value in pairs if value and value != AUTO)

    @staticmethod
    def image_tool_line():
        """Ordena editar la petición actual sin imponer reglas que contradigan el flujo por fases."""
        return ("ORDEN DIRECTA: realiza ahora la edición correspondiente a ESTA PETICIÓN y devuelve UNA SOLA IMAGEN PARA ESTA FASE. "
                "Analiza la fotografía BASE y únicamente las referencias adjuntas que correspondan a esta fase, respetando el orden, la numeración y la autoridad dinámica descritos en el prompt. "
                "ENTREGA: devuelve exactamente UNA imagen independiente para la fase actual, con una única escena continua a pantalla completa. No entregues collage, tríptico, díptico, hoja de contactos, montaje, paneles múltiples, imágenes insertadas ni varias versiones juntas. No combines fases diferentes en una misma imagen. "
                "No redactes otro prompt ni expliques cómo hacerlo. Usa la herramienta de edición/generación de imágenes disponible en esta conversación. "
                "La primera fotografía adjunta es la BASE de esta fase y los demás archivos de imagen son referencias por categoría. Si no puedes ver las fotografías adjuntas, dilo claramente y pide que se adjunten; nunca finjas haberlas recibido ni sustituyas la edición por una propuesta de redactar un prompt.")


    @staticmethod
    def makeup_reference_instruction_es(category):
        instructions = {
            "Facial completo": "Reproduce el maquillaje integral visible como un único diseño coherente: base y tratamiento de piel, correctores, contorno, bronceador, iluminador, colorete, colores y combinaciones de sombras, degradados, delineado, máscara, pestañas cosméticas, cejas, labios, maquillaje artístico, dibujos, pintura facial y decoraciones como pedrería, adhesivos, perlas, purpurina y cristales. Respeta los colores, formas, trazos, texturas, acabados, intensidad y colocación reales. Esta referencia de rostro completo es exclusiva y no debe combinarse con referencias parciales. Si muestra una mascarilla cosmética, arcilla, crema o gel, aplica ÚNICAMENTE ese material cosmético visible como una capa superficial directamente sobre el rostro exacto de la persona BASE; no es una referencia de identidad ni de forma facial. No copies los ojos, nariz, labios, mandíbula, identidad de piel ni gafas de la persona de referencia.",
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
        length = self.nail_length_var.get()
        if length in NAIL_LENGTH_MM:
            mm = NAIL_LENGTH_MM[length]
            length = (
                f"{length} (nivel {NAIL_LENGTH_LEVELS[length]}, "
                f"exactamente {mm} mm de borde libre medidos desde la punta del dedo; medida obligatoria, "
                "no la acortes ni alargues por criterio estético. Aplica esta longitud a todas las uñas visibles "
                "de ambas manos, no solo a las que estén libres o en primer plano. Si la postura o la manipulación "
                "de un objeto dificulta mantenerla, adapta de forma natural el agarre o la posición y orientación "
                "del objeto; no reduzcas la longitud elegida ni deformes la mano. La longitud debe resultar claramente "
                "visible en la fotografía y corresponder a la medida elegida, no a una aproximación visual. "
                "La medida se obtiene exclusivamente del selector de longitud de Cambiador; no deduzcas tamaños "
                "a partir de fotografías no adjuntas ni de patrones visuales supuestos. "
                "Adapta la anchura, curvatura, grosor y dirección de cada uña a la anatomía real de su dedo de BASE)"
            )
        return self._join_bits([
            ("longitud de las uñas", length),
            ("forma de las uñas", self.nail_shape_var.get()),
            ("acabado de las uñas", self.nail_finish_var.get()),
        ])


    def nail_skin_source_lines(self):
        """Instrucciones en castellano para importar el tono desde la fuente elegida cuando la solicitud solo afecta a las uñas."""
        variable = getattr(self, "nail_skin_source_var", None)
        source = variable.get() if variable is not None else "Foto base"
        if source == "Fotos modelo":
            return [
                "ORIGEN DEL TONO DE PIEL — FOTOS MODELO: esta opción solo autoriza importar el tono cuando el usuario la ha seleccionado expresamente. Si hay una única fotografía de modelo claramente identificable como fuente, toma exclusivamente de ella el tono y subtono cromáticos; no copies su identidad, manos, anatomía, proporciones, dedos, uñas, pose ni textura. Si hay varias fotografías con tonos distintos y el usuario no ha señalado cuál es la fuente, NO elijas una al azar, no combines tonos y conserva íntegramente el tono y subtono de BASE. Si la piel de la fuente no es claramente visible, conserva BASE. La iluminación puede modificar sombras y exposición, nunca el tono o subtono propio de BASE."
            ]
        return [
            "ORIGEN DEL TONO DE PIEL — FOTO BASE: conserva exactamente el tono de piel original de la persona BASE en las manos y los pies visibles. No lo aclares, oscurezcas, neutralices ni reinterpretes. Mantén su textura y variaciones tonales naturales."
        ]

    def nail_size_review_line(self):
        """Repite en castellano la comprobación exacta de milímetros elegidos para las uñas de las manos."""
        nail_variable = getattr(self, "nail_length_var", None)
        nail_option = nail_variable.get() if nail_variable is not None else AUTO
        nail_mm = NAIL_LENGTH_MM.get(nail_option)
        if nail_mm is None:
            return ""
        return (
            f"TAMAÑO DE UÑAS — MEDIDA SELECCIONADA: la opción elegida es {nail_option}; "
            f"cada uña visible de ambas manos debe corresponder a {nail_mm} mm de borde libre medidos desde la punta del dedo. "
            "La medida procede solo del selector; no uses una referencia de escala que no esté adjunta ni deduzcas una forma no seleccionada. "
            "Conserva esa longitud en todas las uñas visibles, aunque una mano esté sujetando o manipulando cualquier objeto. "
            "Si el agarre dificulta representarla, adapta primero la postura de la mano o la posición y orientación del objeto; "
            "no acortes las uñas, no deformes los dedos ni sacrifiques el contacto físico; mantén el contacto y la función del agarre. "
            "La forma se rige por el selector elegido. Si la referencia contiene varios colores o diseños, conserva la correspondencia, viveza y definición de cada uno en todas las uñas visibles de ambas manos; no apagues ni uniformes los colores. Mantén cada uña unida a su dedo, con nacimiento bajo la cutícula, laterales "
            "continuos, grosor coherente, borde libre sólido, reflejos y sombras naturales y perspectiva consistente."
        )

    def final_generation_review_line(self):
        """Revisión obligatoria en castellano del resultado generado antes de entregar cada parte."""
        nail_size_check = self.nail_size_review_line()
        return (
            "REVISIÓN FINAL OBLIGATORIA DESPUÉS DE ESTA GENERACIÓN: examina la imagen real frente a CAMBIOS, la autoridad "
            "de la BASE original, cada modificador seleccionado y las instrucciones de esta fase. "
            + (" " + nail_size_check if nail_size_check else "")
            + " Compara cada control con su valor exacto, incluidos intensidad corporal, tono de piel, cabello, "
            "longitud/forma/acabado de uñas, prendas, calzado, maquillaje, complementos y posiciones, tatuajes, "
            "expresión y casillas activadas. Verifica por separado que cada cambio se haya aplicado en la zona correcta, "
            "que no se haya recuperado de BASE la característica modificada y que los rasgos BASE no seleccionados sigan "
            "intactos. Si UÑAS DE MANOS o UÑAS DE PIES no se han seleccionado, verifica expresamente que las uñas originales de esa zona siguen presentes e intactas. Comprueba también que ninguna referencia haya influido en anatomía ajena a su categoría ni se haya "
            "adelantado ningún cambio posterior. Revisa anatomía, manos, dedos, uñas, pies, contactos físicos, objetos, "
            "materiales, confección, perspectiva, iluminación, sombras, reflejos y realismo fotográfico. Corrige cada "
            "incumplimiento real antes de entregar esta fase, conservando lo que ya esté correcto y las imperfecciones "
            "fotográficas legítimas. Devuelve únicamente la imagen terminada de esta fase."
        )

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
    def expression_import_lines_es(number, filename, selected):
        descriptions = {
            "importar_sonrisa": "- IMPORTAR SONRISA: toma ÚNICAMENTE el gesto muscular y la expresión general de sonreír (cómo se manifiesta la sonrisa y cuánto se abre la boca). NO copies ni modifiques los labios, los dientes, la forma o el tamaño de la boca de la persona BASE.",
            "importar_mirada": "- IMPORTAR MIRADA: traslada ÚNICAMENTE la dirección y el foco de la mirada y su cualidad expresiva. NO copies los ojos, su forma, iris, color ni identidad de la referencia; tampoco sustituyas el ajuste independiente de apertura de ojos.",
            "importar_inclinacion_actitud": "- REFUERZO DE POSE — INCLINACIÓN Y ACTITUD: utiliza la fotografía POSE para reforzar la postura completa, no solo la cabeza. Comprueba y reproduce la inclinación de la cabeza, orientación del torso, alineación de hombros, brazos, manos, piernas, pies, distribución del peso y actitud general. Esta instrucción refuerza la pose corporal completa que ya indica POSE; no debe limitarla, neutralizarla ni contradecirla. No copies la identidad, rostro, forma corporal ni anatomía de la persona de referencia.",
            "importar_cejas": "- IMPORTAR EXPRESIÓN DE CEJAS: traslada ÚNICAMENTE el gesto o movimiento expresivo de las cejas (levantadas, relajadas o ligeramente fruncidas). NO copies su forma, grosor, color, depilado ni diseño.",
            "importar_apertura_ojos": "- IMPORTAR APERTURA DE OJOS: traslada ÚNICAMENTE el grado de apertura (abiertos, entrecerrados o cerrados), sin copiar la forma, tamaño, iris ni identidad de los ojos. REGLA OBLIGATORIA SOBRE GAFAS: si la foto BASE lleva gafas, conserva exactamente esas gafas. Nunca las quites, sustituyas, desplaces ni deformes; adapta el cambio de apertura de ojos detrás de los cristales existentes.",
            "importar_mejillas": "- IMPORTAR EXPRESIÓN DE MEJILLAS: traslada ÚNICAMENTE el movimiento expresivo de las mejillas (por ejemplo, elevadas al sonreír o relajadas), no la forma de los pómulos, estructura facial, volumen ni identidad.",
        }
        if "importar_inclinacion_actitud" in selected:
            lines = [f"ANÁLISIS DE REFUERZO DE POSE — ANTES DE EDITAR: examina la imagen {number} ({filename}) y evalúa la postura completa visible: inclinación de cabeza, orientación del torso, hombros, brazos, manos, piernas, pies, distribución del peso y actitud general. Utilízala para reforzar la referencia de POSE corporal completa, sin copiar identidad ni anatomía. Evalúa los demás gestos faciales seleccionados solo si se ven con claridad; no inventes detalles ocultos."]
        else:
            lines = [f"ANÁLISIS DE LA FOTOGRAFÍA PARA EXPRESIONES FACIALES — ANTES DE EDITAR: examina la imagen {number} ({filename}) y localiza el rostro visible. Evalúa la inclinación de la cabeza, la visibilidad facial, la iluminación y si cada gesto activado puede identificarse realmente. Extrae de esta fotografía únicamente los gestos seleccionados que se detallan a continuación; no deduzcas rasgos ocultos o poco claros. La foto BASE NUNCA puede ser fuente de expresiones. Si la zona facial correspondiente no se ve con claridad, conserva la expresión de BASE y no inventes detalles."]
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
        """Actualiza las muestras de color y muestra solo los selectores necesarios."""
        basic_colors = {
            AUTO: "#b8b8b8", "Negro": "#211d1c", "Castaño oscuro": "#4b2e20",
            "Castaño claro": "#8b5a2b", "Rubio": "#d6b25e",
            "Rubio platino": "#f1e7b5", "Pelirrojo": "#b5522a",
            "Gris/plateado": "#aeb4bc", "Fantasía": "#9b59b6",
        }
        fantasy_colors = {
            "Rosa pastel": "#f4b6c8", "Rosa chicle": "#f45b9a", "Rosa neón": "#ff1493",
            "Fucsia": "#ff00a8", "Magenta": "#d000a8", "Lila": "#c8a2c8",
            "Lavanda": "#b7a4e0", "Violeta": "#8f00ff", "Morado": "#6a0dad",
            "Azul pastel": "#a7d8f0", "Azul cielo": "#4da6ff", "Azul eléctrico": "#1769ff",
            "Azul turquesa": "#00bcd4", "Turquesa": "#40e0d0", "Verde menta": "#98ffcc",
            "Verde pastel": "#b7e4c7", "Verde neón": "#39ff14", "Verde esmeralda": "#50c878",
            "Amarillo": "#ffe600", "Naranja": "#ff8c00", "Coral": "#ff7f50",
            "Rojo intenso": "#d00000", "Blanco": "#f5f5f5", "Gris plata": "#c0c0c0",
            "Plateado": "#bfc7d5", "Dorado": "#d4af37", "Arcoíris": "#a78bfa",
            "Combinación de varios tonos": "#c084fc",
        }
        color_choice = self.hair_color_var.get()
        swatch = basic_colors.get(color_choice, "#b8b8b8")
        if color_choice == "Personalizado":
            custom = str(self.hair_custom_var.get() or "")
            if len(custom) == 7 and custom.startswith("#"):
                try:
                    int(custom[1:], 16)
                    swatch = custom
                except ValueError:
                    pass
        self.hair_color_swatch.configure(background=swatch, text="")
        fantasy = self.hair_fantasy_var.get()
        fantasy_swatch = fantasy_colors.get(fantasy, "#b8b8b8")
        self.hair_fantasy_swatch.configure(
            background=fantasy_swatch,
            text="🌈" if fantasy == "Arcoíris" else ("✦" if fantasy == "Combinación de varios tonos" else ""),
        )

        if self.hair_color_var.get() == "Personalizado":
            self.hair_picker.grid()
        else:
            self.hair_picker.grid_remove()
        if self.hair_color_var.get() == "Fantasía":
            self.hair_fantasy_frame.grid()
        else:
            self.hair_fantasy_frame.grid_remove()
        # El tono de piel se elige exclusivamente mediante los nueve tonos predefinidos.
        # Se conserva oculto el antiguo control de foto para compatibilidad interna.
        self.skin_ref_frame.grid_remove()

    def choose_skin_reference(self):
        path = self.choose_image_path(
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
        """Aplica las restricciones de Chroma, Con ropa y Solo peinado."""
        mode = self.base_description.lower() if self.base_is_normal else "chroma"
        if mode == "solo peinado":
            allowed_slots = {"base", "peinado"}
            self.active_slot = self.slots.get("peinado")
        else:
            allowed_slots = set(self.slots)

        for key, slot in self.slots.items():
            slot.set_enabled(key in allowed_slots)

        # Los guantes cubren las uñas de las manos: no se permite cargar
        # una referencia de uñas mientras haya una referencia de guantes.
        if any(item.get("kind") == "Guantes" for item in getattr(self, "accessories", [])):
            self.slots["unas_manos"].set_enabled(False)

        full_mode = mode in ("chroma", "con ropa")
        import_frame = getattr(self, "nail_skin_import_frame", None)
        if import_frame is not None:
            import_frame.grid_remove()
        if hasattr(self.hair_frame, "winfo_children"):
            for child in self.hair_frame.winfo_children():
                if child is not import_frame:
                    try:
                        child.grid()
                    except Exception:
                        pass
        if hasattr(self.hair_frame, "configure"):
            self.hair_frame.configure(text="Pelo")

        panels = (self.body_frame, self.hair_frame, self.skin_frame,
                  self.details_frame, self.accessories_frame, self.extra_frame)
        for panel in panels:
            panel.grid_remove()
        self.nails_frame.grid_remove()

        if full_mode:
            for panel in panels:
                panel.grid()
            self.nails_frame.grid()
        elif mode == "solo peinado":
            self.hair_frame.grid()

        if hasattr(self, "bare_legs_choice_frame"):
            self.bare_legs_choice_frame.grid_remove()
        self.update_bare_legs_option()
        if hasattr(self, "update_crop_mode_ui"):
            self.update_crop_mode_ui()

    def adjustment_lines(self):
        """Devuelve en español los ajustes corporales y de aspecto seleccionados."""
        out = []
        sizes = {
            "Reducidos": "un volumen mamario discreto, por debajo de la media para la complexión y estructura torácica de esta persona",
            "En la media": "un volumen mamario medio y natural, proporcionado a la complexión y estructura torácica de esta persona",
            "Por encima de la media": "un volumen mamario más lleno, por encima de la media para la complexión y estructura torácica de esta persona",
            # Compatibilidad con diseños guardados que usaban las opciones antiguas.
            "Pequeño": "un volumen mamario discreto, por debajo de la media para la complexión y estructura torácica de esta persona",
            "Mediano": "un volumen mamario medio y natural, proporcionado a la complexión y estructura torácica de esta persona",
            "Grande": "un volumen mamario más lleno, por encima de la media para la complexión y estructura torácica de esta persona",
        }
        chest = self.chest_var.get()
        if chest in sizes:
            out.append(f"- PECHO: ajusta únicamente el volumen mamario a {sizes[chest]}. No asignes ni deduzcas una talla de copa; mantén una anatomía realista y una integración natural bajo la ropa.")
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
        skin_description = SKIN_TONE_PROMPT_DESCRIPTIONS.get(skin)
        if skin_description:
            out.append(
                f"- TONO DE PIEL: ajusta toda la piel visible de la persona de la foto BASE "
                f"al tono «{skin}» ({skin_description}). Aplica el color de forma uniforme y "
                "anatómicamente coherente, conservando variaciones naturales por iluminación, "
                "sombras, volumen, textura, poros y matices propios de la piel. No cambies "
                "identidad, rasgos, anatomía ni textura; no aclares ni oscurezcas más allá "
                "del tono exacto seleccionado."
            )
        has_body_adjustments = bool(out)
        v = self.check_vars
        if v["sin_vello_facial"].get():
            out.append("- AFEITADO FACIAL COMPLETO: elimina por completo el vello facial de la zona de la barba, bigote, perilla, mentón, mejillas, línea de la mandíbula y patillas. No te limites a eliminar el pelo visible: elimina también la sombra gris, azulada u oscura de la barba, los puntos de los folículos y cualquier textura o tonalidad que sugiera una barba incipiente recién afeitada. Deja únicamente estas zonas de crecimiento de vello facial limpias, suaves y uniformes, con un tono de piel natural y un aspecto delicadamente suavizado y feminizado, sin cambiar la identidad, la forma ni la estructura del rostro. INSPECCIÓN FINAL OBLIGATORIA: revisa por separado labio superior, barbilla, mejillas, línea mandibular y ambas patillas. No debe quedar ningún pelo residual, sombra gris, azulada u oscura, punto de folículo ni marca causada por el vello o sus folículos. Corrige cualquier resto antes de entregar. No suavices ni retoques el resto de la cara.")
        if v["sin_bulto"].get():
            out.append("- SILUETA: dejar lisa y plana la zona de la entrepierna bajo la ropa, sin bulto visible.")
        if v["sin_vello"].get():
            out.append("- ELIMINACIÓN INTEGRAL DEL VELLO CORPORAL VISIBLE: recorre toda la persona de BASE de cabeza a pies y elimina por completo el vello corporal de TODAS las zonas de piel que queden expuestas en el resultado, sin omitir ninguna: axilas, hombros, pecho, abdomen, espalda, brazos, antebrazos, muñecas, manos, dedos, muslos, rodillas, pantorrillas, tobillos, empeines y dedos de los pies, además de cualquier otra zona de piel visible. Comprueba una por una TODAS las zonas al terminar: no debe quedar ningún pelo residual, vello fino, punto oscuro de folículo ni sombra de vello. Corrige cualquier resto antes de entregar la imagen. Mantén intactas la anatomía, las proporciones, el tono y la textura natural de la piel; no borres poros ni imperfecciones. No elimines el cabello de la cabeza, cejas o pestañas, ni el vello facial, salvo que también esté activado Afeitado facial.")
        if v["piel_suave"].get():
            out.append("- PIEL: después de eliminar el vello corporal (si está seleccionado), aplica un suavizado ligero y selectivo de la superficie, sin borrar la textura realista ni la estructura natural de la piel. Conserva los pliegues anatómicos que correspondan a la postura (especialmente en rodillas, codos y articulaciones), las venas sutiles, las pequeñas irregularidades y las variaciones naturales de tono. No conviertas piernas, brazos ni abdomen en superficies uniformes de aspecto artificial o de render.")
        else:
            out.append("- TEXTURA NATURAL DE PIEL: si no se ha seleccionado suavizar piel, conserva la textura natural de la BASE: poros, pequeñas imperfecciones, variaciones reales y brillo natural. No apliques filtro de belleza, suavizado automático ni efecto de piel plástica")
        if v["maquillaje_natural"].get() and not getattr(self, "makeup_references", []):
            out.append("- MAQUILLAJE NATURAL FEMENINO: aplica un maquillaje femenino sutil de diario, con un acabado de tez ligero y realista, un toque de colorete suave, ojos y cejas suavemente definidos y labios con un tono natural. Mantenlo discreto y conserva la textura realista de la piel.")
        lower_garment = getattr(self, "lower_clothing_var", None)
        lower_garment = lower_garment.get() if lower_garment is not None else ""
        if v.get("reducir_falda_shorts") and v["reducir_falda_shorts"].get() and lower_garment in ("Falda", "Shorts", "Pantalón corto"):
            out.append("- REDUCCIÓN DE FALDA / SHORTS: acorta ligeramente únicamente el bajo de la falda o los shorts seleccionados, manteniendo el diseño, tejido, cintura, ajuste y proporciones naturales. Si la prenda es una falda, debe seguir siendo una única pieza continua: nunca añadas costura central, división de entrepierna, panel abierto, shorts ni pantalones, aunque la pose tenga las piernas flexionadas, separadas o elevadas. No lo apliques a pantalones largos ni a otras prendas.")
        crop_var = getattr(self, "crop_mode_var", None)
        if crop_var is not None and crop_var.get() and getattr(self, "upper_clothing_var", None) is not None and self.upper_clothing_var.get() in ("Camiseta", "Top", "Sudadera"):
            out.append("- MODO CROP: convierte únicamente el bajo de la camiseta, top o sudadera seleccionada en una versión corta que termine por encima de la cintura, con un borde de prenda creíble. Acorta solo el bajo: conserva exactamente el escote, hombros, mangas, tirantes, anchura y posición de los tirantes y toda la cobertura superior de la referencia. NUNCA elimines mangas o tirantes ni conviertas la prenda en palabra de honor, bandeau o top sin mangas para imitar la pose. Si el ombligo de BASE está visible, conserva exactamente su aspecto y ubicación; si tiene piercing, intégralo en el mismo lugar. No inventes un piercing si no existe en BASE o no se ha solicitado.")
        return out

    def bare_legs_requested(self):
        """True para Body o traje de baño en Ropa general con la opción activada."""
        return (
            self.clothing_var.get() in ("Body", "Traje de baño")
            and self.slots["ropa"].image is not None
            and bool(self.bare_legs_var.get())
        )



    @staticmethod
    def _accessory_prompt_es(item, number):
        kind = item.get("kind", "")
        filename = item["filename"]
        location = item.get("location", "").strip()
        if kind == "Gafas":
            return (
                f"ACCESORIO — GAFAS, SUSTITUCIÓN OBLIGATORIA: utiliza la imagen {number} ({filename}) como única referencia exacta de las gafas. "
                "Si la foto BASE ya lleva gafas, retira completamente las originales y sustitúyelas por las de esta referencia; "
                "si no lleva gafas, añádelas. No conserves las originales, no combines ambos diseños, no superpongas otro par, "
                "no dupliques monturas ni dejes restos. Las gafas de referencia deben ser las ÚNICAS gafas del resultado. "
                "Esta instrucción específica tiene prioridad sobre cualquier regla general que indique conservar las gafas de la BASE. "
                "Mantén la identidad de la persona y adapta las gafas de forma natural."
            )
        if kind == "Reloj":
            wrist = "la muñeca izquierda de la persona (su propio lado izquierdo, no el del espectador)" if location == "Izquierda" else "la muñeca derecha de la persona (su propio lado derecho, no el del espectador)"
            return (
                f"ACCESORIO — RELOJ, SUSTITUCIÓN ÚNICA: utiliza la imagen {number} ({filename}) como única referencia del reloj. "
                f"Colócalo exclusivamente en {wrist}, independientemente de en qué muñeca aparezca un reloj en la BASE. "
                "Si la BASE ya lleva cualquier reloj, retíralo por completo y sustitúyelo por el de esta referencia en la muñeca elegida. "
                "No conserves el reloj original, no añadas otro, no lo dupliques ni superpongas relojes. "
                "El resultado debe contener únicamente este reloj de referencia y ningún otro."
            )
        if kind == "Pulseras":
            placement = {
                "Izquierda": "solo en la muñeca izquierda de la persona",
                "Derecha": "solo en la muñeca derecha de la persona",
                "Ambas": "en ambas muñecas, izquierda y derecha",
            }.get(location, "en la posición de muñeca elegida para esta referencia")
            both = " Reproduce esta misma pulsera en las dos muñecas." if location == "Ambas" else ""
            return (
                f"PULSERA: utiliza la imagen {number} ({filename}) como referencia exacta e independiente de esta pulsera. "
                f"Colócala {placement}; izquierda y derecha se refieren a los lados de la propia persona, no a los del espectador. "
                f"No la cambies de posición, no mezcles su diseño con otra referencia ni sustituyas otra pulsera.{both}"
            )
        if kind == "Tobilleras":
            placement = {
                "Izquierda": "solo en el tobillo izquierdo de la persona",
                "Derecha": "solo en el tobillo derecho de la persona",
                "Ambas": "en ambos tobillos, izquierdo y derecho",
            }.get(location, "en la posición de tobillo elegida para esta referencia")
            both = " Reproduce esta misma tobillera en los dos tobillos." if location == "Ambas" else ""
            return (
                f"TOBILLERA: utiliza la imagen {number} ({filename}) como referencia exacta e independiente de esta tobillera. "
                f"Colócala {placement}; izquierda y derecha se refieren a los lados de la propia persona, no a los del espectador. "
                f"No la cambies de posición, no mezcles su diseño con otra referencia ni sustituyas otra tobillera.{both}"
            )
        if kind == "Piercing":
            return f"PIERCING: utiliza la imagen {number} ({filename}) como referencia del piercing y colócalo exclusivamente en {location}, respetando el lado seleccionado, la anatomía y una escala realista."
        if kind == "Complementos de cabeza":
            label = str(item.get("label", "")).lower()
            if "diadema" in label or "headband" in label:
                return (
                    f"COMPLEMENTO DE CABEZA — EXTRACCIÓN AISLADA: utiliza la imagen {number} ({filename}) y extrae ÚNICAMENTE "
                    "la diadema seleccionada (la diadema blanca de toalla cuando ese sea el elemento elegido). Ignora por completo "
                    "el rostro, la piel, la identidad facial y la mascarilla de gel transparente de la referencia; la mascarilla "
                    "transparente NO es el complemento y no debe aplicarse. No copies la cara ni el cabello de esa fotografía. "
                    "Coloca la diadema de forma natural sobre la cabeza BASE, conservando el rostro, forma de cabeza, línea del "
                    "cabello y peinado originales."
                )
            return (
                f"COMPLEMENTO DE CABEZA — EXTRACCIÓN AISLADA: utiliza la imagen {number} ({filename}) para extraer ÚNICAMENTE "
                "el complemento de cabeza real seleccionado (por ejemplo, la diadema blanca de toalla cuando ese sea el elemento "
                "solicitado). Ignora por completo el rostro, la piel, la identidad facial y cualquier mascarilla facial o capa "
                "cosmética ajena al complemento. Si aparece una mascarilla de gel transparente, NO es el complemento: no la copies, "
                "no la apliques y no la confundas con el elemento solicitado. No copies el cabello ni los rasgos faciales de la persona "
                "de referencia. Coloca solo el complemento de forma natural sobre la cabeza BASE, conservando el rostro, forma de "
                "cabeza, línea del cabello y peinado originales."
            )
        if kind == "Complementos de pelo":
            return f"COMPLEMENTO DE PELO: reproduce fielmente la imagen {number} ({filename}) en la zona correspondiente del cabello. Conserva intactos el corte, la raya, la longitud, la dirección y el volumen del peinado de la BASE; añade únicamente el complemento."
        if kind == "Bolsos y riñoneras":
            return f"BOLSO / RIÑONERA: reproduce fielmente la imagen {number} ({filename}). Conserva sin cambios la pose original de la BASE, la posición de brazos y manos, la anatomía y la ropa. Adapta únicamente la colocación de la correa y del bolso para ajustarlos naturalmente a la pose existente; nunca cambies la pose para mostrar el bolso."
        if kind in ("Calcetines", "Medias"):
            return f"{kind.upper()}: reproduce fielmente la imagen {number} ({filename}) solo en las zonas que queden visibles de forma natural. Omite la prenda si queda oculta o resulta innecesaria bajo botas altas o una prenda larga; nunca modifiques el calzado, la ropa, la pose ni la anatomía para mostrarla."
        if kind == "Guantes":
            return f"GUANTES: reproduce fielmente la imagen {number} ({filename}). Respeta si la referencia muestra un solo guante o un par: no inventes el segundo si solo aparece uno y no omitas ninguno si aparece el par. Ajústalos naturalmente a las manos de la BASE sin cambiar su anatomía ni su pose."
        return f"ACCESORIO / JOYERÍA ({kind}): utiliza la imagen {number} ({filename}) como referencia de esta pieza. Reprodúcela fielmente y colócala correctamente, sin sustituirla ni añadir piezas no solicitadas. Muéstrala solo si su ubicación queda visible de forma natural; si la pose, la ropa o el encuadre la ocultan, omítela en lugar de modificar la pose, la ropa o la anatomía."

    def _pose_reference_active(self):
        """Una fotografía subida en POSE queda activa automáticamente."""
        slots = getattr(self, "slots", {}) or {}
        slot = slots.get("pose") if hasattr(slots, "get") else None
        return bool(slot and slot.image is not None)

    def _scene_option(self, name):
        variable = getattr(self, name, None)
        return bool(variable.get()) if variable is not None else False


    def output_framing_line_es(self, base_w, base_h):
        import math
        background = self.slots["fondo"].image
        frame_w, frame_h = background.size if background is not None else (base_w, base_h)
        divisor = math.gcd(int(frame_w), int(frame_h))
        ratio = f"{int(frame_w) // divisor}:{int(frame_h) // divisor}"
        if background is not None:
            return (
                "Respeta el encuadre, la distancia de cámara y la proporción de fondo.jpg "
                f"({ratio}). Conserva toda su composición; no fuerces el recorte ni la orientación de BASE. "
                "Utiliza la mayor resolución nativa que permita la plataforma; no se exige una cantidad exacta de píxeles."
            )
        return (
            f"Conserva el encuadre y la proporción de BASE ({ratio}). "
            "Utiliza la mayor resolución nativa que permita la plataforma; no se exige una cantidad exacta de píxeles "
            "ni una dimensión fija de salida. No deformes ni recortes la composición."
        )

    def scene_integration_prompt(self):
        """Genera un único bloque de escena, sin instrucciones incompatibles."""
        if self.slots["fondo"].image is None:
            return ""
        use_pose = self._pose_reference_active()
        keep_people = self._scene_option("scene_keep_people_var")
        keep_aesthetic = self._scene_option("scene_keep_aesthetic_var")
        parts = [
            "ANÁLISIS DE LA FOTOGRAFÍA DE FONDO — ANTES DE EDITAR: examina primero fondo.jpg. Identifica a la persona principal que será sustituida por la persona BASE y distingue de ella a todas las demás personas como personas secundarias. Observa la ubicación, escala y relación espacial de cada una con los objetos cercanos. Solo analiza la postura de la persona de FONDO si no existe una referencia POSE activa. Analiza también el entorno completo, el punto de vista de cámara, la perspectiva, el encuadre y la proporción. La foto BASE es la única fuente de identidad y aspecto físico de la persona que sustituye a la principal. Las dos casillas de integración de escena determinan cómo se tratarán las personas secundarias y los detalles estéticos; sigue exactamente su estado."
        ]
        parts.append(
            "ANCLAJE DE IDENTIDAD EN FONDO: compara los rasgos estables de BASE —proporción nasal, distancia entre los ojos, forma de cejas, lunares y pecas, contorno de labios y estructura de mejillas y mandíbula— y conserva esa geometría. Si existe POSE, respeta también la orientación de cabeza que muestra pose.jpg y adapta el escenario a esa orientación; no gires ni remodeles la cabeza para acomodarla a FONDO. Solo cuando no exista POSE adapta la orientación de la persona a la perspectiva de fondo.jpg. La persona fotografiada en FONDO aporta únicamente escena y ubicación cuando POSE está activa; nunca aporta postura en ese caso. Sus facciones, sonrisa, pómulos y mandíbula no se trasladan a BASE. La expresión solo cambia si se ha seleccionado una importación facial concreta."
        )
        if use_pose:
            parts.append("MODO POSE + FONDO: pose.jpg determina de forma prioritaria e inalterable la postura corporal completa, incluidos torso, brazos, manos, piernas, flexiones de rodillas y tobillos, orientación de los pies y puntos de apoyo. FONDO debe adaptarse a esa postura, no al revés. Si la perspectiva, el ángulo de cámara, el suelo, un escalón, un mueble o cualquier obstáculo no encaja con la pose, ajusta o reconstruye la geometría local del escenario, el suelo, los apoyos y los objetos necesarios para alojar fielmente la postura. Resuelve la integración espacial y la perspectiva sin cambiar la flexión, orientación ni apoyos del cuerpo para acomodarlos al fondo. Conserva el escenario reconocible y sus elementos compatibles. No copies el fondo independiente de pose.jpg.")
        else:
            parts.append("POSE INTEGRADA EN LA ESCENA: no se ha subido ninguna fotografía en el apartado POSE. Por tanto, utiliza fondo.jpg para reproducir la postura corporal exacta de la persona principal, sus puntos de contacto, orientación y posición dentro de la escena. La persona BASE ocupa esa misma posición y postura integrada. No inventes otra postura.")
        if keep_people:
            parts.append("PERSONAS SECUNDARIAS — CONSERVAR (casilla activada): conserva a todas las personas de fondo.jpg excepto a la persona principal, que será sustituida por BASE. Mantén la posición, escala, postura, vestuario y aspecto reconocible de cada persona secundaria. Adapta sus gestos, acciones, manos o herramientas únicamente cuando sea necesario para integrarlas de forma físicamente creíble. No transfieras su identidad ni su rostro a BASE.")
        else:
            parts.append("PERSONAS SECUNDARIAS — ELIMINAR (casilla desactivada): sustituye a la persona principal por BASE y elimina a todas las demás personas de fondo.jpg. Reconstruye naturalmente las zonas del entorno que quedaban ocultas. Elimina únicamente a las personas procedentes de fondo.jpg y no dejes rastros de ellas. Las personas secundarias importadas expresamente desde la Foto base se rigen por el control independiente de personas de BASE.")
        if self._scene_option("base_import_people_var"):
            parts.append("PERSONAS ADICIONALES DE FOTO BASE — IMPORTAR ACTIVADO: examina mono.jpg/original.jpg por separado de fondo.jpg. Incorpora a la escena final a cada persona adicional que realmente aparezca en la Foto base, como una persona distinta, conservando su apariencia, ubicación y relación con la persona BASE en la medida que permita la nueva escena. La persona principal de BASE sigue siendo la identidad que se edita. No fusiones ni dupliques personas, ni tomes rostros de fondo.jpg. Este control de importación de BASE es independiente de la casilla de personas secundarias originales de fondo.jpg.")
        else:
            parts.append("PERSONAS ADICIONALES DE FOTO BASE — IMPORTAR DESACTIVADO: no incorpores a la escena final a las personas secundarias de mono.jpg/original.jpg. Utiliza BASE únicamente como fuente de identidad y rasgos físicos seleccionados de la persona principal; la casilla independiente de personas de fondo.jpg solo se aplica a las personas que ya estaban en la foto de escena")
        if keep_aesthetic:
            parts.append("DETALLES ESTÉTICOS DE LA ESCENA — CONSERVAR (casilla activada): conserva únicamente detalles superficiales compatibles y realmente útiles, como complementos visibles o estilismo externo que no esté cubierto por una referencia seleccionada. Esta casilla no modifica ni aporta identidad, forma facial, nariz, ojos, cejas, labios, pómulos, mandíbula, sonrisa, mirada, edad, tono o textura de piel ni anatomía. Las referencias y controles de ropa tienen prioridad sobre la ropa de la persona de FONDO. No transfieras la identidad, rostro, cuerpo ni anatomía de la persona original, ni su apariencia global.")
        else:
            parts.append("DETALLES ESTÉTICOS DE LA ESCENA — NO TRANSFERIR (casilla desactivada): No transfieras de fondo.jpg el diseño de ropa, los complementos personales, el estilismo ni la apariencia de la persona principal original a BASE; no extraigas ni traslades esos elementos. Utiliza únicamente la identidad BASE y las referencias seleccionadas por el usuario. Conserva intactos el escenario y sus objetos.")
        parts.append("Integra a la persona BASE con escala, contacto físico, iluminación, sombras, reflejos y perspectiva correctos")
        return "\n\n" + " ".join(parts)

    def _is_persona_nail_only_request(self):
        """Reconoce una petición limitada a uñas sin pedir un segundo tipo de fotografía."""
        if not getattr(self, "slots", None) or self.slots.get("base") is None:
            return False
        nail_reference = any(
            self.slots.get(key) is not None and self.slots[key].image is not None
            for key in ("unas_manos", "unas_pies")
        )
        nail_adjustment = bool(self.nail_description())
        if not (nail_reference or nail_adjustment):
            return False
        if any(
            slot.image is not None
            for key, slot in self.slots.items()
            if key not in ("base", "unas_manos", "unas_pies")
        ):
            return False
        if getattr(self, "accessories", []) or getattr(self, "tattoos", []):
            return False
        if getattr(self, "makeup_references", []):
            return False
        if getattr(self, "skin_reference_image", None) is not None:
            return False
        extra = getattr(self, "extra", None)
        if extra is not None and extra.get("1.0", "end").strip():
            return False
        if any(variable.get() for variable in getattr(self, "check_vars", {}).values()):
            return False
        defaults = {
            "chest_var": ("Sin cambios", "Sin editar", ""),
            "figure_var": ("Sin cambios", "Sin editar", ""),
            "height_var": ("Sin cambios", "Sin editar", ""),
            "build_var": ("Sin cambios", "Sin editar", ""),
            "clothing_var": ("Otros",),
            "upper_clothing_var": (UPPER_CLOTHING_TYPES[0],),
            "lower_clothing_var": (LOWER_CLOTHING_TYPES[0],),
            "garment_length_var": (AUTO,),
            "sleeves_var": (AUTO,),
            "skin_tone_var": ("Automático", "Auto", ""),
            "hair_color_var": ("Automático", "Auto", ""),
            "bangs_var": ("Automático", "Auto", ""),
            "hairstyle_var": ("Automático", "Auto", ""),
            "hair_length_var": ("Automático", "Auto", ""),
        }
        for name, allowed in defaults.items():
            variable = getattr(self, name, None)
            if variable is not None and variable.get() not in allowed:
                return False
        for name in ("hair_custom_var", "hair_fantasy_var", "skin_custom_var"):
            variable = getattr(self, name, None)
            if variable is not None and variable.get().strip():
                return False
        for name in ("avoid_cleavage_var", "bare_legs_var"):
            variable = getattr(self, name, None)
            if variable is not None and variable.get():
                return False
        return True

    def _is_persona_hair_only_request(self):
        """Reconoce una edición exclusiva de pelo para omitir la preparación de ropa."""
        if not getattr(self, "slots", None) or self.slots.get("base") is None:
            return False
        hair_slot = self.slots.get("peinado")
        hair_reference = bool(hair_slot and hair_slot.image is not None)
        hair_defaults = {
            "hair_color_var": ("Automático", "Auto", ""),
            "bangs_var": ("Automático", "Auto", ""),
            "hairstyle_var": ("Automático", "Auto", ""),
            "hair_length_var": ("Automático", "Auto", ""),
        }
        hair_adjustment = any(
            getattr(self, name, None) is not None
            and getattr(self, name).get() not in allowed
            for name, allowed in hair_defaults.items()
        )
        for name in ("hair_custom_var", "hair_fantasy_var"):
            variable = getattr(self, name, None)
            hair_adjustment = hair_adjustment or bool(variable and variable.get().strip())
        if not (hair_reference or hair_adjustment):
            return False
        if any(
            slot.image is not None
            for key, slot in self.slots.items()
            if key not in ("base", "peinado")
        ):
            return False
        if self.slots.get("unas_manos") and self.slots["unas_manos"].image is not None:
            return False
        if self.slots.get("unas_pies") and self.slots["unas_pies"].image is not None:
            return False
        if self.nail_description():
            return False
        if getattr(self, "accessories", []) or getattr(self, "tattoos", []):
            return False
        if getattr(self, "makeup_references", []):
            return False
        if getattr(self, "skin_reference_image", None) is not None:
            return False
        extra = getattr(self, "extra", None)
        if extra is not None and extra.get("1.0", "end").strip():
            return False
        if any(variable.get() for variable in getattr(self, "check_vars", {}).values()):
            return False
        defaults = {
            "chest_var": ("Sin cambios", "Sin editar", ""),
            "figure_var": ("Sin cambios", "Sin editar", ""),
            "height_var": ("Sin cambios", "Sin editar", ""),
            "build_var": ("Sin cambios", "Sin editar", ""),
            "clothing_var": ("Otros",),
            "upper_clothing_var": (UPPER_CLOTHING_TYPES[0],),
            "lower_clothing_var": (LOWER_CLOTHING_TYPES[0],),
            "garment_length_var": (AUTO,),
            "sleeves_var": (AUTO,),
            "skin_tone_var": ("Automático", "Auto", ""),
        }
        for name, allowed in defaults.items():
            variable = getattr(self, name, None)
            if variable is not None and variable.get() not in allowed:
                return False
        variable = getattr(self, "skin_custom_var", None)
        if variable is not None and variable.get().strip():
            return False
        for name in ("avoid_cleavage_var", "bare_legs_var"):
            variable = getattr(self, name, None)
            if variable is not None and variable.get():
                return False
        return True

    def build_prompt(self):
        """Devuelve el mensaje con reglas comunes y mapa verificable de referencias."""
        self._save_tattoo_location()
        if self._is_persona_nail_only_request():
            prompt, order = self.build_prompt_nails()
            prompt = self.add_general_visual_rules_instruction(prompt)
            return self._clean_prompt_text(prompt), order
        # Existe un único generador y una única fuente de instrucciones en castellano.
        # Se conserva la variable solo para compatibilidad con configuraciones antiguas.
        if getattr(self, "prompt_style_var", None) is not None:
            self.prompt_style_var.set("Único")
        prompt, order = self.build_prompt_detailed()

        # Las reglas comunes se redactan siempre en castellano. Las instrucciones
        # propias de los estilos visuales mantienen su idioma acordado.

        # Autoridad final de postura y fidelidad del cabello. Este bloque se añade
        # únicamente a los prompts de composición (Mono y composición final VickIA);
        # la preparación previa del vestidor se construye por separado.
        prompt += (
            "\n\nAUTORIDAD DE POSTURA Y ESCENA: POSE, cuando existe, define únicamente la configuración espacial de la postura. "
            "Si no hay POSE, puede utilizarse la postura de la persona principal de FONDO; si tampoco existe, conserva la postura de BASE. "
            "Adapta la postura a la anatomía propia de BASE. La identidad, el rostro, la expresión, la mirada, la piel y la anatomía proceden de BASE. "
            "FONDO define el escenario, los objetos, la iluminación, el punto de vista de cámara y el encuadre; POSE no cambia esos elementos. "
            "No espejes la postura. UÑAS DE BASE: si BASE muestra uñas y esa zona no se ha seleccionado para modificar, conserva su aspecto original; si solo se modifica una zona, la otra permanece intacta.\n\n"
            "BLOQUEO DEL CABELLO ORIGINAL DE BASE EN EL MONTAJE FINAL — salvo que se haya seleccionado "
            "una referencia específica de PEINADO o un cambio capilar explícito, conserva exactamente "
            "el cabello original de BASE: peinado, corte, color, longitud, raya, nacimiento, volumen, "
            "textura, dirección, orientación, caída natural, silueta y cada sección suelta o recogida. "
            "No lo rediseñes, reorganices, espejes, voltees, inviertas ni desplaces. Ninguna otra referencia "
            "puede influir en el cabello."
        )

        # Inicializar antes del primer uso: build_prompt puede llegar aquí
        # antes del bloque posterior que calcula el resto de referencias.
        has_hair_reference = self.slots["peinado"].image is not None
        if has_hair_reference:
            prompt += "\n\n" + self.hairstyle_identity_lock_line()

        # Análisis previo obligatorio: razonar sobre la configuración completa antes de ejecutar.
        prompt += (
            "\n\nANÁLISIS PREVIO DE CONFIGURACIÓN — OBLIGATORIO: antes de editar, examina conjuntamente "
            "todas las referencias adjuntas, las opciones activadas y las instrucciones del usuario. Identifica "
            "qué referencias están activas, la función exclusiva de cada una y qué detalles son autoridad de "
            "cada fuente. Resuelve expresamente los solapamientos y contradicciones según las prioridades "
            "definidas por la aplicación; ninguna referencia debe sobrescribir detalles que pertenecen a otra "
            "categoría. Separa identidad, expresión facial, inclinación de cabeza, postura corporal, ropa, "
            "calzado, uñas, fondo y composición. Interpreta cada opción desmarcada como una prohibición de "
            "modificar ese rasgo cuando las instrucciones indiquen que debe conservarse. Aplica el plan de "
            "forma coherente a toda la imagen y a cada persona; no te limites a repetir las opciones como una lista."
        )
        # En modo Vestido, cada atributo tiene una única fuente de autoridad.
        if str(self.clothing_var.get()).strip().lower() == "vestido":
            continuity_note = ""
            if bool(getattr(self, "_prompt_continuation_base", False)):
                continuity_note = (
                    "RESULTADO PREVIO: IMAGEN 1 es el resultado real de la preparación o parte anterior. "
                    "Conserva sus aciertos de identidad, escena y postura; aplica únicamente los cambios "
                    "de las categorías incluidas en esta petición, sin reiniciar la composición."
                )
            prompt += (
                "\n\nMODO VESTIDO — MAPA DE AUTORIDAD DE REFERENCIAS: "
                "IMAGEN 1 (BASE de esta petición) determina la identidad, rostro, piel, cabello, anatomía "
                "y proporciones corporales. FONDO aporta el escenario, muebles, objetos y entorno reconocible. "
                "Si existe una fotografía POSE, utiliza la persona de FONDO únicamente como ancla de ubicación "
                "y escala; POSE determina la postura corporal y FONDO debe adaptarse a ella. Si la perspectiva, "
                "el suelo, un escalón o un mueble entra en conflicto, ajusta el escenario localmente sin cambiar "
                "la pose. Si no existe POSE y FONDO contiene una persona principal utilizable, su postura se adapta "
                "a la anatomía de BASE. Si FONDO no contiene una persona principal utilizable, conserva "
                "la postura de BASE. VESTIDO determina el diseño y construcción del vestido; la referencia "
                "de calzado determina los zapatos. Cada referencia conserva su función específica. "
                + continuity_note
            )
        has_head_accessory = any(item.get("kind") == "Complementos de cabeza" for item in self.accessories)
        has_facial_makeup = bool(self.makeup_references)
        if has_head_accessory and has_hair_reference and has_facial_makeup:
            prompt += (
                "\n\nFUSIÓN CONJUNTA DE COMPLEMENTO DE CABEZA + PEINADO + MAQUILLAJE FACIAL — PRIORIDAD: "
                "La foto BASE es la única fuente de identidad y estructura facial. Aplica el maquillaje o la "
                "mascarilla facial como una capa cosmética/superficial fina directamente sobre el rostro BASE; "
                "no sustituyas, transformes, reconstruyas ni mezcles el rostro de la referencia de maquillaje. "
                "Utiliza la referencia de peinado únicamente para el diseño y la dirección del cabello. Extrae "
                "ÚNICAMENTE el complemento de cabeza seleccionado de su referencia; ignora el rostro, la piel "
                "y cualquier mascarilla facial ajena al complemento (incluida la mascarilla de gel transparente). "
                "Integra complemento, peinado y maquillaje con el rostro BASE en un único resultado coherente: "
                "contacto natural, bordes, escala, perspectiva, iluminación, sombras y transiciones de color "
                "correctas; sin bordes de pegado, complemento flotante, confusión entre mascarillas, mezcla de "
                "identidades ni remodelado facial. Conserva las gafas de la BASE integradas de forma natural "
                "sobre/alrededor de la capa cosmética cuando existan."
            )

        # Jerarquía única: FONDO define escena y encuadre; una fotografía POSE
        # cargada se activa automáticamente y controla la postura corporal.
        has_background = self.slots["fondo"].image is not None
        pose_active = self._pose_reference_active()
        if has_background:
            conflict_markers = (
                "BASE POSE PRESERVATION", "CONSERVACIÓN DE LA POSE BASE",
                "BACKGROUND REFERENCE LOCK", "FIDELIDAD ABSOLUTA DEL FONDO",
                "POSE REFERENCE LOCK", "FIDELIDAD ABSOLUTA DE LA POSE",
            )
            prompt = "\n".join(
                line for line in prompt.splitlines()
                if not any(marker in line for marker in conflict_markers)
            )
            prompt += self.scene_integration_prompt()
            selected_person = getattr(self, "background_person_selection", None)
            if selected_person:
                x1, y1, x2, y2 = (float(value) for value in selected_person)
                region = (
                    f"left={x1 * 100:.1f}%, top={y1 * 100:.1f}%, "
                    f"right={x2 * 100:.1f}%, bottom={y2 * 100:.1f}%"
                )
                person_count = int(getattr(self, "background_person_count", 0) or 0)
                prompt += (
                    "\n\nFONDO — PERSONA PRINCIPAL SELECCIONADA: "
                    f"fondo.jpg contiene {person_count} personas; el rectángulo {region} localiza a la persona que debe sustituirse por BASE. "
                    "El rectángulo solo identifica su ubicación: conserva fondo.jpg como escena completa, sin recortarla. "
                    "BASE determina la identidad, el rostro y la anatomía de la persona sustituida. La ropa final se rige por las referencias y controles de ropa seleccionados. "
                    "La opción de personas secundarias se aplica únicamente a las demás personas situadas fuera del rectángulo."
                )
        elif pose_active:
            prompt += "\n\nREFERENCIA DE POSE: transfiere la postura corporal y los gestos de pose.jpg, conservando la identidad de la persona BASE y el conjunto seleccionado."

        # Reglas comunes de resolución: aplican al prompt breve y al detallado.
        prompt += (
            "\n\nRESOLUCIÓN DE SALIDA: utiliza la mayor resolución nativa que permita la herramienta y conserva el encuadre y la proporción indicados. "
            "No exijas dimensiones exactas en píxeles que la plataforma no permita controlar. Evita miniaturas, reducción innecesaria, suavizado y pérdida de textura."
        )
        if self.tattoos:
            prompt += (
                "\n\nTATUAJES — APLICACIÓN LOCALIZADA: utiliza cada fotografía de tatuaje exclusivamente como referencia de su diseño e insértalo directamente sobre la piel visible de la persona de BASE, solo en el lugar elegido por el usuario. Adapta su integración de forma natural a la parte del cuerpo, su anatomía, superficie, curvatura, perspectiva e iluminación. El tatuaje debe poder apreciarse completo y con claridad, respetando fielmente el diseño, sus detalles, proporciones y orientación: no lo deformes, estires, comprimas, recortes ni lo hagas tan pequeño o tenue que resulte inapreciable. Integra la tinta de forma realista en la textura de la piel, nunca como una pegatina. La referencia aporta exclusivamente el diseño del tatuaje. No cambies la persona, pose, ropa, cuerpo, encuadre ni ningún otro elemento de BASE para mostrarlo; tampoco lo desplaces, dupliques ni alteres arbitrariamente. Si la zona elegida no está visible de forma natural, no la descubras ni reconstruyas y no apliques el tatuaje."
            )

        from .referencias import image_index_manifest
        base_filename = "original.jpg" if self.base_is_normal else "mono.jpg"
        prompt += "\n\n" + image_index_manifest(base_filename, order, language=self.prompt_language(), continuation_base=bool(getattr(self, "_prompt_continuation_base", False)))
        prompt += "\n\n" + self.final_generation_review_line()
        prompt = self.add_general_visual_rules_instruction(prompt)
        return self._clean_prompt_text(prompt), order
    def build_prompts_two_phase(self, full_order=None):
        """Divide las referencias en dos partes consecutivas, respetando el orden real del prompt."""
        if full_order is None:
            _full_prompt, full_order = self.build_prompt()
        total = len(full_order)
        if total <= 7:
            raise ValueError(
                "Hay 8 archivos o menos contando BASE, Texto 1 y las instrucciones; debe utilizarse el flujo normal."
            )
        if total > 16:
            raise ValueError(
                f"Hay {total + 1} imágenes contando la foto BASE. Dos partes admiten como máximo "
                "9 imágenes por paso (1 BASE + 8 referencias); elimina al menos "
                f"{total - 16} referencias."
            )

        accessory_kinds = {
            "Complementos de cabeza", "Complementos de pelo", "Gafas", "Pendientes",
            "Piercing", "Collares", "Pulseras", "Reloj", "Anillos",
            "Bolsos y riñoneras", "Guantes", "Calcetines", "Medias", "Tobilleras",
        }

        def reference_group_key(item):
            label = str(item.get("label", ""))
            prefix = label.split(":", 1)[0].strip()
            if prefix in accessory_kinds:
                return f"accesorio:{prefix}"
            if label.startswith("referencia EXCLUSIVA de maquillaje"):
                return label
            if label.startswith("referencia de tatuaje"):
                return "tatuaje"
            return item["filename"]

        # Mantiene juntas las referencias consecutivas de una misma categoría
        # siempre que ambas partes sigan respetando el máximo de nueve.
        # La BASE cuenta como una de las 9 imágenes de cada paso:
        # Parte 1: mono/original + hasta 8 referencias.
        # Parte 2: resultado generado en Parte 1 + hasta 8 referencias.
        min_cut = max(1, total - 8)
        max_cut = min(7, total - 1)
        if min_cut > max_cut:
            raise ValueError(
                "No se pueden repartir las referencias en dos pasos de máximo 9 imágenes "
                "incluida la foto BASE."
            )
        cut = min(
            range(min_cut, max_cut + 1),
            key=lambda index: (
                reference_group_key(full_order[index - 1]) == reference_group_key(full_order[index]),
                abs(index - 8),
            ),
        )
        phase1_names = {item["filename"] for item in full_order[:cut]}
        phase2_names = {item["filename"] for item in full_order[cut:]}
        all_names = {item["filename"] for item in full_order}

        saved_slot_images = {key: slot.image for key, slot in self.slots.items()}
        saved_makeup = self.makeup_references
        saved_accessories = self.accessories
        saved_tattoos = self.tattoos
        saved_skin_reference = self.skin_reference_image

        variable_names = (
            "chest_var", "figure_var", "height_var", "build_var", "intensity_var",
            "hair_color_var", "hair_custom_var", "hair_fantasy_var", "bangs_var",
            "hairstyle_var", "hair_length_var", "skin_tone_var", "skin_custom_var",
            "nail_skin_source_var", "nail_length_var", "nail_shape_var", "nail_finish_var", "clothing_var",
            "upper_clothing_var", "lower_clothing_var", "bare_legs_var",
            "garment_length_var", "sleeves_var", "avoid_cleavage_var",
        )
        saved_vars = {name: getattr(self, name).get() for name in variable_names if hasattr(self, name)}
        saved_checks = {key: var.get() for key, var in self.check_vars.items()}
        saved_text = {
            "background_text": self.background_text.get(),
            "pose_text": self.pose_text.get(),
        }

        expression_keys = (
            "importar_sonrisa", "importar_mirada", "importar_inclinacion_actitud",
            "importar_cejas", "importar_apertura_ojos", "importar_mejillas",
        )
        expression_source = self.expression_reference_key() if self.selected_expression_imports() else None
        expression_filename = FILE_NAMES.get(expression_source) if expression_source else None
        makeup_names = {item["filename"] for item in saved_makeup}

        def group_is_kept(filenames, keep_names, phase_number):
            has_original_reference = any(name in all_names for name in filenames)
            has_reference_here = any(name in keep_names for name in filenames)
            if phase_number == 1:
                return has_reference_here or not has_original_reference
            return has_reference_here

        def reset_var(name, value):
            getattr(self, name).set(value)

        def prepare_phase(keep_names, phase_number):
            for key, slot in self.slots.items():
                filename = FILE_NAMES.get(key)
                if filename and key != "base":
                    slot.image = saved_slot_images[key] if filename in keep_names else None

            self.makeup_references = [item for item in saved_makeup if item["filename"] in keep_names]
            self.accessories = [item for item in saved_accessories if item["filename"] in keep_names]
            self.tattoos = [item for item in saved_tattoos if item["filename"] in keep_names]
            self.skin_reference_image = (
                saved_skin_reference if "tono_piel_referencia.jpg" in keep_names else None
            )

            # Los ajustes escritos se aplican en la primera parte, salvo cuando
            # su fotografía de referencia pertenece a la segunda.
            if not group_is_kept(("ropa.jpg",), keep_names, phase_number):
                reset_var("clothing_var", "Otros")
            if not group_is_kept(("parte_arriba.jpg",), keep_names, phase_number):
                reset_var("upper_clothing_var", UPPER_CLOTHING_TYPES[0])
            if not group_is_kept(("parte_abajo.jpg",), keep_names, phase_number):
                reset_var("lower_clothing_var", LOWER_CLOTHING_TYPES[0])
            clothing_refs = ("ropa.jpg", "parte_arriba.jpg", "parte_abajo.jpg")
            if not group_is_kept(clothing_refs, keep_names, phase_number):
                reset_var("bare_legs_var", False)
                reset_var("garment_length_var", AUTO)
                reset_var("sleeves_var", AUTO)
                reset_var("avoid_cleavage_var", False)

            if not group_is_kept(("peinado.jpg",), keep_names, phase_number):
                reset_var("hair_color_var", AUTO)
                reset_var("hair_custom_var", "")
                reset_var("hair_fantasy_var", "Seleccionar tono")
                reset_var("bangs_var", AUTO)
                reset_var("hairstyle_var", AUTO)
                reset_var("hair_length_var", AUTO)

            if not group_is_kept(("tono_piel_referencia.jpg",), keep_names, phase_number):
                reset_var("skin_tone_var", SKIN_OPTIONS[0])
                reset_var("skin_custom_var", "")

            nail_refs = ("uñas_manos.jpg", "uñas_pies.jpg")
            if not group_is_kept(nail_refs, keep_names, phase_number):
                reset_var("nail_length_var", AUTO)
                reset_var("nail_shape_var", AUTO)
                reset_var("nail_finish_var", AUTO)

            if not group_is_kept(("pose.jpg",), keep_names, phase_number):
                self.pose_text.set("")
            if not group_is_kept(("fondo.jpg",), keep_names, phase_number):
                self.background_text.set("")

            # Los cambios corporales generales se realizan en la primera parte.
            if phase_number == 2:
                reset_var("chest_var", CHEST_OPTIONS[0])
                reset_var("figure_var", FIGURE_OPTIONS[0])
                reset_var("height_var", HEIGHT_OPTIONS[0])
                reset_var("build_var", BUILD_OPTIONS[0])
                reset_var("intensity_var", INTENSITY_OPTIONS[1])
                for key in ("sin_bulto", "maquillaje_natural", "sin_vello", "reducir_falda_shorts", "sin_vello_facial", "piel_suave"):
                    if key in self.check_vars:
                        self.check_vars[key].set(False)
            elif makeup_names and not any(item["filename"] in keep_names for item in saved_makeup):
                self.check_vars["maquillaje_natural"].set(False)

            # Las importaciones de expresión viajan siempre con su fotografía fuente.
            if expression_filename is not None and expression_filename not in keep_names:
                for key in expression_keys:
                    self.check_vars[key].set(False)
            elif phase_number == 2 and expression_filename is None:
                for key in expression_keys:
                    self.check_vars[key].set(False)

        def build_phase(keep_names, phase_number):
            prepare_phase(keep_names, phase_number)
            sentinel = object()
            previous_context = getattr(self, "_prompt_continuation_base", sentinel)
            self._prompt_continuation_base = phase_number > 1
            try:
                prompt, order = self.build_prompt()
            finally:
                if previous_context is sentinel:
                    delattr(self, "_prompt_continuation_base")
                else:
                    self._prompt_continuation_base = previous_context
            expected = [item["filename"] for item in full_order
                        if item["filename"] in keep_names]
            actual = [item["filename"] for item in order]
            if actual != expected:
                raise RuntimeError(
                    f"El orden de referencias de la parte {phase_number} no coincide con el prompt original. "
                    f"Esperado: {expected}; obtenido: {actual}"
                )
            return prompt, order

        try:
            prompt1, order1 = build_phase(phase1_names, 1)
            prompt2, order2 = build_phase(phase2_names, 2)
        finally:
            for key, image in saved_slot_images.items():
                self.slots[key].image = image
            self.makeup_references = saved_makeup
            self.accessories = saved_accessories
            self.tattoos = saved_tattoos
            self.skin_reference_image = saved_skin_reference
            for name, value in saved_vars.items():
                getattr(self, name).set(value)
            for key, value in saved_checks.items():
                self.check_vars[key].set(value)
            self.background_text.set(saved_text["background_text"])
            self.pose_text.set(saved_text["pose_text"])

        prompt1_lines = [
            line for line in prompt1.splitlines()
            if not line.startswith("ORDEN DIRECTA:")
            and not line.startswith("GENERACIÓN ÚNICA:")
            and not line.startswith("EJECUCIÓN Y ENTREGA:")
            and not line.startswith("REVISIÓN FINAL OBLIGATORIA DESPUÉS DE ESTA GENERACIÓN:")
            and not line.startswith("SECONDARY INSPIRATION:")
            and not line.startswith("INSPIRACIÓN SECUNDARIA:")
            and not (
                "pose.jpg" in all_names and "pose.jpg" not in phase1_names
                and line.startswith("POSE NATURAL:")
            )
        ]
        prompt1_lines.append(
            "PASO 1 — RESULTADO INTERMEDIO: aplica únicamente los cambios y las fotografías de referencia "
            "incluidos en esta primera parte. Devuelve una sola imagen completa y fotorrealista. Esa imagen "
            "será la única FOTO BASE de la parte 2; no intentes aplicar cambios cuyas referencias se han "
            "reservado para la segunda parte."
        )
        prompt1_lines.append(self.final_generation_review_line())
        prompt2_lines = [
            line for line in prompt2.splitlines()
            if not line.startswith("ORDEN DIRECTA:")
            and not line.startswith("GENERACIÓN ÚNICA:")
            and not line.startswith("EJECUCIÓN Y ENTREGA:")
            and not line.startswith("REVISIÓN FINAL OBLIGATORIA DESPUÉS DE ESTA GENERACIÓN:")
            and not line.startswith("SECONDARY INSPIRATION:")
            and not line.startswith("INSPIRACIÓN SECUNDARIA:")
            and not (
                "pose.jpg" not in phase2_names
                and line.startswith("POSE NATURAL:")
            )
            and not line.startswith("FOTO BASE:")
        ]
        prompt2_lines = [
            line.replace("mono.jpg", "imagen 1 (resultado generado en la parte 1)")
                .replace("original.jpg", "imagen 1 (resultado generado en la parte 1)")
            for line in prompt2_lines
        ]
        prompt2_lines.insert(0,
            "TEXTO 3 — CONTINUACIÓN DEL MISMO ENCARGO. REVISIÓN PREVIA OBLIGATORIA DE LA IMAGEN ANTERIOR: "
            "examina la imagen generada en la parte 1, identifica qué está correcto y debe conservarse y corrige "
            "solo incoherencias reales. PASO 2 — CONTINUAR SOBRE EL RESULTADO REAL DE LA PARTE 1. Utiliza ese "
            "resultado como IMAGEN 1. Si sigues en la misma conversación, identifica la imagen final de la parte 1; "
            "si has cambiado de conversación, adjúntala como primera imagen de este envío. Si no está disponible, "
            "solicítala. Las imágenes adicionales adjuntas son únicamente las referencias de esta parte. No "
            "sustituyas el resultado por original.jpg, mono.jpg, una copia con sufijo _2 ni una miniatura. "
            "Conserva la identidad, rostro, proporciones y cambios correctos de la primera parte; aplica solo "
            "las modificaciones adicionales de esta parte. No reproduzcas marcas de agua ni controles de interfaz "
            "que solo pertenezcan a una vista previa. "
            "Las instrucciones específicas de sustitución de accesorios de esta parte tienen prioridad "
            "sobre la conservación del accesorio original correspondiente."
        )
        prompt2_lines.append(
            "EJECUTA LA PARTE 2 AHORA: edita la imagen 1 (resultado de la parte 1) utilizando únicamente "
            "las referencias adjuntas de esta segunda parte. Conserva todos los cambios correctos de la parte 1 "
            "y devuelve únicamente UNA imagen final independiente, con una sola escena continua a pantalla completa; no hagas collage, tríptico, díptico, hoja de contactos, montaje ni paneles con varias fotos. Si falta la imagen 1, solicítala; nunca la sustituyas por "
            "la fotografía original."
        )
        prompt2_lines.append(self.final_generation_review_line())

        return "\n".join(prompt1_lines), order1, "\n".join(prompt2_lines), order2


    def build_prompts_multi_phase(
        self,
        full_order=None,
        max_attachments=10,
        first_fixed_attachments=4,
        continuation_fixed_attachments=2,
        first_reserved_attachments=0,
        continuation_reserved_attachments=0,
        initial_image_is_continuation=False,
    ):
        """Divide referencias contando BASE, TXT y fotos adicionales repetidas en cada envío."""
        def build_prompt_with_context(continuation):
            sentinel = object()
            previous_context = getattr(self, "_prompt_continuation_base", sentinel)
            self._prompt_continuation_base = bool(continuation)
            try:
                return self.build_prompt()
            finally:
                if previous_context is sentinel:
                    delattr(self, "_prompt_continuation_base")
                else:
                    self._prompt_continuation_base = previous_context

        if full_order is None:
            _full_prompt, full_order = build_prompt_with_context(initial_image_is_continuation)
        first_part_capacity, continuation_capacity = attachment_reference_capacities(
            max_attachments=max_attachments,
            first_fixed_attachments=first_fixed_attachments,
            continuation_fixed_attachments=continuation_fixed_attachments,
            first_reserved_attachments=first_reserved_attachments,
            continuation_reserved_attachments=continuation_reserved_attachments,
        )
        # Tres fases funcionales fijas: PERSONA, VESTUARIO y DETALLES.
        # Las referencias técnicas de identidad/pose/fondo/peinado pertenecen
        # siempre a PERSONA; nunca se reparten por capacidad entre fases.
        persona_tokens = (
            "pose", "fondo", "peinado", "piel_base",
            "expresion", "expresión", "mirada", "sonrisa",
            "cejas", "ojos", "mejillas", "inclinacion", "inclinación",
        )
        vestuario_tokens = (
            "ropa", "parte_arriba", "parte_abajo", "calzado", "zapato",
            "footwear", "vestuario", "uñas", "unas_", "nail",
            "tono_piel", "complementos de pelo", "complementos_pelo",
            "accesorio_cabello", "accesorios_cabello",
        )

        def phase_for(item):
            filename = str(item.get("filename", "")).casefold()
            label = str(item.get("label", "")).casefold()
            combined = filename + " " + label
            if any(token in combined for token in persona_tokens):
                return 0
            if any(token in combined for token in vestuario_tokens):
                return 1
            # Accesorios, tatuajes, maquillaje y otros extras pertenecen a DETALLES;
            # UÑAS y complementos de pelo ya se han clasificado en VESTUARIO.
            return 2

        phase_names = ("PERSONA", "VESTUARIO", "DETALLES")
        grouped = [[], [], []]
        for item in full_order:
            grouped[phase_for(item)].append(item)

        # Prioridad de reparto si una fase debe dividirse por el límite de adjuntos;
        # el orden final de cada bloque se conserva según el manifiesto original.
        # PERSONA: piel BASE, PEINADO, rejilla, POSE y FONDO.
        persona_priority = {
            "piel_base.jpg": 0,
            "peinado.jpg": 1,
            "peinado_rostro_rejilla.jpg": 2,
            "pose.jpg": 3,
            "fondo.jpg": 4,
        }
        grouped[0].sort(
            key=lambda item: persona_priority.get(str(item.get("filename", "")).casefold(), 5)
        )

        # VESTUARIO Y UÑAS: modificadores de piel, ROPA, CALZADO,
        # uñas de manos, uñas de pies y complementos de pelo.
        def vestuario_priority(item):
            filename = str(item.get("filename", "")).casefold()
            label = str(item.get("label", "")).casefold()
            value = filename + " " + label
            if "tono_piel" in value:
                return 0
            if any(token in value for token in ("ropa", "parte_arriba", "parte_abajo", "vestuario")):
                return 1
            if any(token in value for token in ("calzado", "zapato", "footwear")):
                return 2
            if any(token in value for token in ("uñas_manos", "unas_manos")):
                return 3
            if any(token in value for token in ("uñas_pies", "unas_pies")):
                return 4
            if any(token in value for token in ("complementos de pelo", "complementos_pelo", "accesorio_cabello")):
                return 5
            return 6
        grouped[1].sort(key=vestuario_priority)

        # DETALLES VARIOS: ACCESORIOS, MAQUILLAJE, TATUAJES y otros extras.
        def detalles_priority(item):
            value = (str(item.get("filename", "")) + " " + str(item.get("label", ""))).casefold()
            if any(token in value for token in ("accesorio", "complemento", "gafas", "collar", "pulsera", "anillo", "bolso")):
                return 0
            if any(token in value for token in ("maquillaje", "makeup")):
                return 1
            if any(token in value for token in ("tatuaje", "tattoo")):
                return 2
            return 3
        grouped[2].sort(key=detalles_priority)

        # Los modificadores corporales, de ropa y de uñas pertenecen a VESTUARIO,
        # aunque no haya una fotografía de referencia para esos ajustes.
        phase2_defaults = {
            "chest_var": (CHEST_OPTIONS[0],),
            "figure_var": (FIGURE_OPTIONS[0],),
            "height_var": (HEIGHT_OPTIONS[0],),
            "build_var": (BUILD_OPTIONS[0],),
            "skin_tone_var": (SKIN_OPTIONS[0],),
            "clothing_var": ("Otros",),
            "upper_clothing_var": (UPPER_CLOTHING_TYPES[0],),
            "lower_clothing_var": (LOWER_CLOTHING_TYPES[0],),
            "garment_length_var": (AUTO,),
            "sleeves_var": (AUTO,),
        }
        phase2_modifiers_selected = any(
            hasattr(self, name) and getattr(self, name).get() not in defaults
            for name, defaults in phase2_defaults.items()
        )
        phase2_modifiers_selected = phase2_modifiers_selected or bool(
            self.nail_description()
            or getattr(self, "bare_legs_var", None) and self.bare_legs_var.get()
            or getattr(self, "avoid_cleavage_var", None) and self.avoid_cleavage_var.get()
            or getattr(self, "crop_mode_var", None) and self.crop_mode_var.get()
            or any(
                self.check_vars.get(key) is not None and self.check_vars[key].get()
                for key in ("sin_bulto", "sin_vello", "sin_vello_facial", "piel_suave", "reducir_falda_shorts")
            )
        )
        extra_widget = getattr(self, "extra", None)
        phase3_modifiers_selected = bool(
            (self.check_vars.get("maquillaje_natural") is not None
             and self.check_vars["maquillaje_natural"].get())
            or (extra_widget is not None and extra_widget.get("1.0", "end").strip())
        )
        # PERSONA siempre inicia la cadena. Si hay DETALLES, se conserva también
        # VESTUARIO como segunda fase para que las tres partes mantengan su orden.
        active_phases = [("PERSONA", grouped[0])]
        if grouped[1] or grouped[2] or phase2_modifiers_selected or phase3_modifiers_selected:
            active_phases.append(("VESTUARIO", grouped[1]))
        if grouped[2] or phase3_modifiers_selected:
            active_phases.append(("DETALLES", grouped[2]))

        # Construir los bloques de adjuntos por fase, sin mezclar referencias
        # entre PERSONA, VESTUARIO y DETALLES. Cada bloque posterior cuenta
        # también los archivos fijos/reservados de una continuación.
        chunks = []
        chunk_phase_names = []
        for phase_name, phase_references in active_phases:
            is_first_chunk = not chunks
            phase_chunks, _first_capacity, _continuation_capacity = plan_reference_chunks(
                phase_references,
                max_attachments=max_attachments,
                first_fixed_attachments=(
                    first_fixed_attachments if is_first_chunk
                    else continuation_fixed_attachments
                ),
                continuation_fixed_attachments=continuation_fixed_attachments,
                first_reserved_attachments=(
                    first_reserved_attachments if is_first_chunk
                    else continuation_reserved_attachments
                ),
                continuation_reserved_attachments=continuation_reserved_attachments,
                priority_filenames=(
                    tuple(persona_priority.keys()) if phase_name == "PERSONA" else ()
                ),
            )
            chunks.extend(phase_chunks)
            chunk_phase_names.extend([phase_name] * len(phase_chunks))

        all_names = {item["filename"] for item in full_order}
        saved_slot_images = {key: slot.image for key, slot in self.slots.items()}
        saved_makeup = self.makeup_references
        saved_accessories = self.accessories
        saved_tattoos = self.tattoos
        saved_skin_reference = self.skin_reference_image

        variable_names = (
            "chest_var", "figure_var", "height_var", "build_var", "intensity_var",
            "hair_color_var", "hair_custom_var", "hair_fantasy_var", "bangs_var",
            "hairstyle_var", "hair_length_var", "skin_tone_var", "skin_custom_var",
            "nail_skin_source_var", "nail_length_var", "nail_shape_var", "nail_finish_var", "clothing_var",
            "upper_clothing_var", "lower_clothing_var", "bare_legs_var",
            "garment_length_var", "sleeves_var", "avoid_cleavage_var",
        )
        saved_vars = {name: getattr(self, name).get() for name in variable_names if hasattr(self, name)}
        saved_checks = {key: var.get() for key, var in self.check_vars.items()}
        saved_text = {
            "background_text": self.background_text.get(),
            "pose_text": self.pose_text.get(),
        }
        expression_keys = (
            "importar_sonrisa", "importar_mirada", "importar_inclinacion_actitud",
            "importar_cejas", "importar_apertura_ojos", "importar_mejillas",
        )
        expression_source = self.expression_reference_key() if self.selected_expression_imports() else None
        expression_filename = FILE_NAMES.get(expression_source) if expression_source else None

        def prepare_part(keep_names, part_number):
            for key, slot in self.slots.items():
                filename = FILE_NAMES.get(key)
                if filename and key != "base":
                    slot.image = saved_slot_images[key] if filename in keep_names else None
            self.makeup_references = [item for item in saved_makeup if item["filename"] in keep_names]
            self.accessories = [item for item in saved_accessories if item["filename"] in keep_names]
            self.tattoos = [item for item in saved_tattoos if item["filename"] in keep_names]
            self.skin_reference_image = saved_skin_reference if "tono_piel_referencia.jpg" in keep_names else None

            if part_number != 2:
                self.clothing_var.set("Otros")
                self.upper_clothing_var.set(UPPER_CLOTHING_TYPES[0])
                self.lower_clothing_var.set(LOWER_CLOTHING_TYPES[0])
                self.bare_legs_var.set(False)
                self.garment_length_var.set(AUTO)
                self.sleeves_var.set(AUTO)
                self.avoid_cleavage_var.set(False)

            if (
                ("peinado.jpg" in all_names and "peinado.jpg" not in keep_names)
                or (part_number > 1 and "peinado.jpg" not in all_names)
            ):
                self.hair_color_var.set(AUTO)
                self.hair_custom_var.set("")
                self.hair_fantasy_var.set("Seleccionar tono")
                self.bangs_var.set(AUTO)
                self.hairstyle_var.set(AUTO)
                self.hair_length_var.set(AUTO)
            if part_number != 2:
                self.skin_tone_var.set(SKIN_OPTIONS[0])
                self.skin_custom_var.set("")
                self.nail_length_var.set(AUTO)
                self.nail_shape_var.set(AUTO)
                self.nail_finish_var.set(AUTO)
            if part_number != 1:
                self.pose_text.set("")
                self.background_text.set("")

            # Los modificadores corporales y de uñas se aplican en VESTUARIO.
            if part_number != 2:
                self.chest_var.set(CHEST_OPTIONS[0])
                self.figure_var.set(FIGURE_OPTIONS[0])
                self.height_var.set(HEIGHT_OPTIONS[0])
                self.build_var.set(BUILD_OPTIONS[0])
                self.intensity_var.set(INTENSITY_OPTIONS[1])
                for key in ("sin_bulto", "sin_vello", "reducir_falda_shorts", "sin_vello_facial", "piel_suave"):
                    if key in self.check_vars:
                        self.check_vars[key].set(False)
            if part_number != 3 and "maquillaje_natural" in self.check_vars:
                self.check_vars["maquillaje_natural"].set(False)

            if expression_filename is not None and expression_filename not in keep_names:
                for key in expression_keys:
                    self.check_vars[key].set(False)
            elif part_number > 1 and expression_filename is None:
                for key in expression_keys:
                    self.check_vars[key].set(False)

        def build_part(chunk, part_number):
            keep_names = {item["filename"] for item in chunk}
            prepare_part(keep_names, part_number)
            prompt, order = build_prompt_with_context(initial_image_is_continuation or part_number > 1)
            if part_number > 1 and "INSTRUCCIONES CONCRETAS DE ESTA GENERACIÓN:" in prompt:
                # El manual se adjunta únicamente en PERSONA. Las continuaciones
                # no deben pedir un archivo que deliberadamente no se adjunta.
                prompt = prompt.split("INSTRUCCIONES CONCRETAS DE ESTA GENERACIÓN:", 1)[1].lstrip()
            expected = [item["filename"] for item in full_order if item["filename"] in keep_names]

            # Las referencias técnicas que sí se adjuntan se recuperan solo
            # desde la fase a la que pertenecen; PEINADO y su rejilla quedan en PERSONA.
            generated_reference_names = {
                "piel_base.jpg",
                "peinado_continuacion.jpg",
                "peinado_rostro_rejilla.jpg",
            }
            order_by_name = {item["filename"]: item for item in order}
            for item in chunk:
                filename = item.get("filename")
                if filename in generated_reference_names and filename not in order_by_name:
                    order_by_name[filename] = item
            order = [
                order_by_name[filename]
                for filename in expected
                if filename in order_by_name
            ]

            actual = [item["filename"] for item in order]
            if actual != expected:
                raise RuntimeError(
                    f"El orden de referencias de la parte {part_number} no coincide con el prompt original. "
                    f"Esperado: {expected}; obtenido: {actual}"
                )
            return prompt, order, keep_names

        parts = []
        try:
            for part_number, chunk in enumerate(chunks, start=1):
                prompt, order, keep_names = build_part(chunk, part_number)
                lines = [
                    line for line in prompt.splitlines()
                    if not line.startswith("ORDEN DIRECTA:")
                    and not line.startswith("GENERACIÓN ÚNICA:")
                    and not line.startswith("EJECUCIÓN Y ENTREGA:")
                    and not line.startswith("REVISIÓN FINAL OBLIGATORIA DESPUÉS DE ESTA GENERACIÓN:")
                    and not line.startswith("SECONDARY INSPIRATION:")
                    and not line.startswith("INSPIRACIÓN SECUNDARIA:")
                ]
                phase_name = chunk_phase_names[part_number - 1]
                chunk_names = " ".join(
                    str(item.get("filename", "")) + " " + str(item.get("label", ""))
                    for item in chunk
                ).casefold()
                if phase_name == "PERSONA":
                    phase_categories = ["BASE"]
                    if "piel_base.jpg" in chunk_names:
                        phase_categories.append("PIEL BASE")
                    if "peinado" in chunk_names:
                        phase_categories.append("PEINADO")
                    if "peinado_rostro_rejilla.jpg" in chunk_names:
                        phase_categories.append("REJILLA PEINADO")
                    for token, label in (("pose", "POSE"), ("fondo", "FONDO"),
                                         ("expres", "EXPRESIÓN"), ("tono_piel", "TONO DE PIEL")):
                        if token in chunk_names and label not in phase_categories:
                            phase_categories.append(label)
                elif phase_name == "VESTUARIO":
                    phase_categories = []
                    if any(token in chunk_names for token in ("ropa", "prenda", "vestuario")):
                        phase_categories.append("ROPA")
                    if any(token in chunk_names for token in ("calzado", "zapato", "footwear")):
                        phase_categories.append("CALZADO")
                    if any(token in chunk_names for token in ("uñas", "unas_", "nail")) or self.nail_description():
                        phase_categories.append("UÑAS")
                    if any(token in chunk_names for token in ("complementos de pelo", "complementos_pelo", "accesorio_cabello")):
                        phase_categories.append("COMPLEMENTOS DE PELO")
                    if phase2_modifiers_selected:
                        phase_categories.append("MODIFICADORES")
                else:
                    phase_categories = []
                    if any(token in chunk_names for token in ("accesorio", "complemento", "gafas", "collar", "pulsera", "anillo", "bolso")):
                        phase_categories.append("ACCESORIOS")
                    if (
                        any(token in chunk_names for token in ("maquillaje", "makeup"))
                        or (self.check_vars.get("maquillaje_natural") is not None and self.check_vars["maquillaje_natural"].get())
                    ):
                        phase_categories.append("MAQUILLAJE")
                    if any(token in chunk_names for token in ("tatuaje", "tattoo")):
                        phase_categories.append("TATUAJES")
                    if any(token in chunk_names for token in ("extra",)):
                        phase_categories.append("OTROS EXTRAS")
                    if not phase_categories:
                        phase_categories.append("OTROS EXTRAS")
                phase_detail = " y ".join(phase_categories)
                phase_header = (
                    "PARTE 2: VESTUARIO Y UÑAS. SOBRE LA IMAGEN GENERADA EN LA PARTE ANTERIOR Y RESPETANDO LAS REGLAS ANTERIORMENTE ENVIADAS, aplica ahora los modificadores corporales y de uñas seleccionados, "
                    "junto con ROPA, CALZADO, UÑAS DE MANOS, UÑAS DE PIES y complementos de pelo que estén adjuntos. "
                    "Cuando haya diseño de uñas y longitud/tamaño seleccionados, resuélvelos conjuntamente en esta misma generación: "
                    "el resultado debe salir ya con el diseño y las dimensiones elegidas."
                    if phase_name == "VESTUARIO" else
                    "PARTE 3: DETALLES VARIOS. SOBRE LA IMAGEN GENERADA EN LA PARTE ANTERIOR Y RESPETANDO LAS REGLAS ANTERIORMENTE ENVIADAS, aplica únicamente ACCESORIOS, MAQUILLAJE, TATUAJES y los demás extras seleccionados."
                    if phase_name == "DETALLES" else
                    f"PARTE 1: PERSONA ({phase_detail}). Aplica únicamente BASE, PEINADO, POSE y FONDO seleccionados."
                )
                lines.insert(0, phase_header)
                if "pose.jpg" not in keep_names and part_number > 1:
                    lines = [line for line in lines if not line.startswith("POSE NATURAL:") and not line.startswith("POSE CORPORAL")]
                if part_number == 1:
                    lines.append(
                        "PASO 1 — RESULTADO INTERMEDIO: aplica únicamente los cambios y las fotografías de referencia "
                        "incluidos en esta primera parte. Devuelve una sola imagen completa. Esa imagen será la única "
                        "FOTO BASE de la parte 2; no intentes aplicar cambios cuyas referencias se han reservado "
                        "para partes posteriores. "
                        "No des la generación por finalizada hasta recibir la siguiente parte. En la siguiente "
                        "fase continúa editando ESTA imagen intermedia; no vuelvas a la fotografía original."
                    )
                else:
                    lines = [
                        line.replace("mono.jpg", f"imagen 1 (resultado generado en la parte {part_number - 1})")
                            .replace("original.jpg", f"imagen 1 (resultado generado en la parte {part_number - 1})")
                        for line in lines if not line.startswith("FOTO BASE:")
                    ]
                    lines.insert(0,
                        f"TEXTO {part_number + 1} — CONTINUACIÓN DEL MISMO ENCARGO. REVISIÓN PREVIA OBLIGATORIA DE LA IMAGEN ANTERIOR: antes de aplicar cualquier cambio, examina la imagen generada en la parte {part_number - 1}. Comprueba qué se ha realizado correctamente, qué debe conservarse y si hay incoherencias reales que deban corregirse. No alteres lo que ya esté correcto. "
                        f"PARTE {part_number} — CONTINUAR SOBRE EL RESULTADO DE LA PARTE {part_number - 1}. "
                        f"Utiliza como IMAGEN 1 el resultado real de la parte {part_number - 1}. Si sigues en la misma conversación, "
                        "identifica el último resultado generado; si has cambiado de conversación, adjunta ese resultado "
                        "como primera imagen de este envío. Si no está disponible, solicítalo. No lo sustituyas por "
                        "original.jpg, mono.jpg, una copia renombrada con sufijo _2, una miniatura ni otra referencia. "
                        "Conserva la identidad, el rostro, las proporciones y todos los cambios correctos ya resueltos. "
                        "Las imágenes adicionales adjuntas son únicamente las referencias de esta parte. No reproduzcas "
                        "marcas de agua, controles de interfaz ni rótulos que solo pertenezcan a una vista previa."
                    )
                    lines.append(
                        f"EJECUTA LA PARTE {part_number}: edita la imagen generada en la parte anterior utilizando "
                        "únicamente las referencias adjuntas de esta parte. Conserva todos los cambios previos y "
                        "devuelve únicamente UNA imagen final independiente, con una sola escena continua a pantalla completa; no hagas collage, tríptico, díptico, hoja de contactos, montaje ni paneles con varias fotos. Si falta el resultado anterior, solicítalo; "
                        "nunca lo sustituyas por la fotografía original."
                    )
                if 1 < part_number < len(chunks):
                    lines.append(
                        f"RESULTADO INTERMEDIO PARA LA SIGUIENTE PARTE: esta imagen será la única FOTO BASE "
                        f"de la parte {part_number + 1}. Aplica únicamente las instrucciones de esta parte; "
                        "no adelantes cambios cuyas referencias se han reservado para partes posteriores."
                    )
                language = self.prompt_language()
                lines.append(
                    multi_phase_flow_instruction(part_number, len(chunks), language=language)
                )
                lines.append(self.final_generation_review_line())
                parts.append(("\n".join(lines), order))
        finally:
            for key, image in saved_slot_images.items():
                self.slots[key].image = image
            self.makeup_references = saved_makeup
            self.accessories = saved_accessories
            self.tattoos = saved_tattoos
            self.skin_reference_image = saved_skin_reference
            for name, value in saved_vars.items():
                getattr(self, name).set(value)
            for key, value in saved_checks.items():
                self.check_vars[key].set(value)
            self.background_text.set(saved_text["background_text"])
            self.pose_text.set(saved_text["pose_text"])

        forbidden_references = {"pose_esqueleto.jpg", "mapa_estructura.jpg", "peinado_cabello.jpg"}
        if any(item.get("filename") in forbidden_references for item in full_order):
            raise RuntimeError("No se deben adjuntar pose_esqueleto.jpg ni mapa_estructura.jpg; POSE es la única referencia de postura.")
        first_only_references = (
            "piel_base.jpg", "peinado.jpg", "peinado_rostro_rejilla.jpg", "pose.jpg", "fondo.jpg",
        )
        for first_only_reference in first_only_references:
            occurrences = sum(
                1 for _prompt, order in parts
                for item in order if item.get("filename") == first_only_reference
            )
            if occurrences > 1 or any(
                item.get("filename") == first_only_reference
                for _prompt, order in parts[1:] for item in order
            ):
                raise RuntimeError(
                    f"{first_only_reference} solo puede adjuntarse en la PARTE 1: PERSONA; no debe repetirse en las continuaciones."
                )

        return parts

    # ------------------------------------------------------------------
    # SECCIÓN DE CONSTRUCCIÓN DE PROMPTS AUXILIARES



    def build_prompt_nails(self):
        """Construye instrucciones específicas cuando la solicitud solo afecta a las uñas."""
        base = self.slots["base"].image
        base_filename = "original.jpg"
        order = []
        lines = [
            "ORDEN DIRECTA: edita ahora la fotografía BASE y las referencias adjuntas en una sola generación. Devuelve exactamente una única imagen final, con una sola escena continua. No hagas collage, paneles, versiones alternativas ni resultados intermedios. No redactes otro prompt ni expliques cómo hacerlo: realiza la edición con la herramienta de imágenes disponible.",
            "TERMINOLOGÍA DE IMÁGENES: BASE es la fotografía original cargada y la imagen que debes editar. «Persona de BASE» es la persona que aparece en esa fotografía. Cada foto adicional es una referencia identificada por su nombre y categoría; por ejemplo, UÑAS aporta únicamente el diseño de uñas. No llames PERSONA 1 ni PERSONA 2 a ninguna fotografía.",
            f"BASE — FOTOGRAFÍA ORIGINAL DE PARTIDA: {base_filename} es la imagen que debes editar directamente. La persona de BASE es únicamente la persona que aparece en esa fotografía. Puede ser cualquier tipo de fotografía: cuerpo entero, medio cuerpo, primer plano, manos, pies o una escena en la que solo algunas uñas sean visibles. No presupongas que es un primer plano de manos.",
            "ALCANCE DE LA EDICIÓN DE UÑAS: modifica únicamente las uñas de las manos y/o de los pies que estén visibles de forma natural en la fotografía BASE. No cambies ninguna otra característica ni parte de la imagen.",
            "CONSERVACIÓN ABSOLUTA DE LA BASE: conserva exactamente la identidad, rostro, cuerpo, anatomía, manos, dedos, pies, dedos de los pies, piel, pose, ropa, accesorios, objetos, fondo, encuadre, perspectiva, punto de vista e iluminación. No inventes, añadas, reconstruyas, muevas ni hagas aparecer manos, pies o dedos ocultos. No cambies la pose, la ropa ni el recorte para mostrar uñas que no se ven. No alteres las uñas que no sean objeto de un cambio seleccionado.",
            "FUENTES INDEPENDIENTES: las uñas de las manos y las uñas de los pies son dos categorías separadas. Cada una utiliza exclusivamente su propia referencia si está adjunta. Nunca transfieras el diseño, color, forma, acabado ni ningún detalle de una categoría a la otra. Las referencias aportan únicamente el diseño de uñas correspondiente; nunca copies de ellas manos, pies, dedos, piel, anatomía, identidad ni pose.",
        ];
        lines.extend(self.nail_skin_source_lines());

        if self.slots["unas_manos"].image is not None:
            filename = FILE_NAMES["unas_manos"];
            order.append({"filename": filename, "label": NAMES["unas_manos"], "image": self.slots["unas_manos"].image});
            lines.append(
                f"REFERENCIA EXCLUSIVA DE UÑAS DE MANOS — {filename}: esta imagen es la autoridad visual únicamente para las uñas de las manos. Reproduce cada uña visible de forma individual y fiel: color, tono, saturación, dibujo, patrón, líneas, decoración, distribución, colocación, acabado, textura y todos los pequeños detalles. No simplifiques, omitas, inventes, reorganices, espejes ni reinterpretes ningún elemento. No copies la mano, los dedos ni la piel de la fotografía de referencia."
            );
        else:
            lines.append(
                "SIN REFERENCIA DE UÑAS DE MANOS: utiliza las uñas de las manos de la BASE como fuente. Si no hay ajustes de manos seleccionados, consérvalas exactamente. Si hay ajustes seleccionados, modifica únicamente los atributos indicados y conserva todos los demás detalles originales."
            );

        if self.slots["unas_pies"].image is not None:
            filename = FILE_NAMES["unas_pies"];
            order.append({"filename": filename, "label": NAMES["unas_pies"], "image": self.slots["unas_pies"].image});
            lines.append(
                f"REFERENCIA EXCLUSIVA DE UÑAS DE PIES — {filename}: esta imagen es la autoridad visual únicamente para las uñas de los pies. Reproduce fielmente cada uña visible, con su color, tono, saturación, dibujo, patrón, líneas, decoración, distribución, colocación, acabado, textura y pequeños detalles. El color elegido debe coincidir en todas las uñas visibles de ambos pies, con el mismo tono, intensidad, brillo y acabado. Examina el pie izquierdo y el derecho por separado y corrige cualquier uña más pálida, apagada o diferente. No copies los pies, dedos ni piel de la referencia."
            );
        else:
            lines.append(
                "SIN REFERENCIA DE UÑAS DE PIES: conserva exactamente las uñas de los pies de la BASE, incluido su color y todos sus detalles. No inventes un diseño nuevo ni apliques a los pies los ajustes destinados exclusivamente a las uñas de las manos."
            );

        nail_desc = self.nail_description();
        if nail_desc:
            lines.append(
                f"AJUSTES SELECCIONADOS PARA LAS UÑAS DE LAS MANOS ({nail_desc}): aplica todos los valores indicados con precisión y modifica exclusivamente esos atributos de las uñas de las manos. Si existe referencia de manos, úsala como fuente para todos los demás detalles no modificados; si no existe, conserva esos detalles de la BASE. Estos ajustes nunca deben modificar las uñas de los pies ni sustituir su referencia o su color."
            );

        nail_size_review = self.nail_size_review_line()
        if nail_size_review:
            lines.append(nail_size_review)

        lines.append(self.image_style_prompt_line())

        extra = self.extra.get("1.0", "end").strip();
        if extra:
            lines.append(f"INSTRUCCIONES ADICIONALES DEL USUARIO: {extra}");

        lines.append(
            "COMPROBACIÓN FINAL OBLIGATORIA DE ANATOMÍA Y UÑAS: revisa por separado la mano izquierda, la mano derecha, el pie izquierdo y el pie derecho. Cuando estén visibles, comprueba los diez dedos de las manos y los diez dedos de los pies, con anatomía natural y sin omitir, duplicar, fusionar ni deformar ningún dedo. No inventes ni hagas visibles partes ocultas por la pose, el encuadre o el calzado. Examina individualmente cada uña que se vea de forma natural. La longitud, forma y acabado seleccionados se aplican exclusivamente a las uñas de las manos. Si existe referencia de uñas de pies, comprueba una por una que el color y el acabado coincidan en ambos pies. Corrige cualquier diferencia real antes de entregar la imagen y conserva todo lo que ya esté correcto."
        );
        lines.append(
            "ENTREGA: devuelve únicamente la fotografía editada final, en una sola imagen. Si no puedes acceder a alguna fotografía adjunta, indícalo claramente y solicita que se adjunte; nunca finjas haberla recibido."
        );
        from .referencias import image_index_manifest
        lines.append(image_index_manifest(base_filename, order, language=self.prompt_language()))
        return "\n\n".join(lines), order;

    def build_prompt_detailed(self):
        """Genera un prompt completo en español y devuelve las referencias en orden de subida."""
        adj = [line for line in self.adjustment_lines() if not line.startswith("- TEXTURA NATURAL DE PIEL:")]
        nail_desc = self.nail_description()
        base = self.slots["base"].image
        base_width, base_height = base.size
        base_filename = "original.jpg" if self.base_is_normal else "mono.jpg"
        order = []
        lines = [
            self.image_tool_line(),
            "TERMINOLOGÍA DE IMÁGENES — SIN AMBIGÜEDADES: BASE es la fotografía de partida y la persona que aparece en ella. Cada fotografía adicional se identifica por su nombre y por la categoría de su etiqueta «IMAGEN DE REFERENCIA»: PEINADO aporta cabello, ROPA aporta prendas, UÑAS aporta uñas, CALZADO aporta calzado, POSE aporta postura y FONDO aporta escena. Utiliza cada referencia solo para la función indicada; no confundas nombres de archivo ni categorías.",
            f"PRUEBA VIRTUAL DE VESTUARIO PERSONAL: en la imagen BASE ({base_filename}) aparezco yo. Estoy utilizando Cambiador para probarme virtualmente las prendas seleccionadas y comprobar cómo me quedan, como en un probador o catálogo de moda. Edita mi propia fotografía; no generes otra persona.",
            "Conserva mi identidad reconocible, mi rostro y mis características físicas. No generes otra persona ni sustituyas mi apariencia por la de alguien que aparezca en las referencias.",
            "Utiliza las fotografías adicionales como referencias independientes: cada una aporta únicamente la información visual de la categoría que tiene asignada.",
            "JERARQUÍA ESTRICTA CUANDO HAY VARIAS REFERENCIAS SIMULTÁNEAS: antes de interpretar cualquier referencia, fija la identidad de la persona de BASE como ancla invariable. Conserva su rostro real completo —geometría, pómulos, mandíbula, ojos y párpados, cejas, nariz, labios, sonrisa, expresión, edad aparente y asimetrías— y su tono/subtono de piel. Una referencia de PEINADO solo aporta cabello; aunque muestre otra modelo, no puede aportar ni un solo rasgo facial, expresión, piel, edad ni complexión. ROPA aporta prendas, CALZADO aporta calzado, UÑAS aporta únicamente uñas y sus colores/diseños seleccionados, POSE aporta postura y cada otra categoría solo su atributo asignado. Ninguna referencia secundaria puede convertirse en una segunda identidad, fusionarse con BASE ni modificar la anatomía o complexión de BASE. Esta separación se mantiene aunque haya dos, tres o más referencias, aunque compartan colores o rasgos y aunque el modelo las procese conjuntamente. Si una referencia incidental contradice BASE, prevalece BASE fuera de la categoría autorizada.",
            "CONTROL DE CONTAMINACIÓN ENTRE REFERENCIAS: interpreta cada imagen adicional como una muestra de atributo, nunca como una persona alternativa. No promedies, combines ni transfieras características entre las personas fotografiadas. No uses el rostro, pómulos, forma de ojos, sonrisa, tono de piel, complexión, cadera o muslos de una modelo de PEINADO, ROPA, CALZADO, UÑAS, ACCESORIOS o FONDO. Mantén en BASE la identidad facial, el tono de piel y la complexión corporal no seleccionada. La luz de la escena puede cambiar sombras y exposición de forma física, pero no la identidad ni el tono/subtono propio de la piel.",
            "Aplica sobre mi propia imagen las opciones y modificadores que he seleccionado en la aplicación. Por ejemplo, un cambio de pecho, cintura, caderas, figura, altura, complexión u hombros modifica mi cuerpo BASE; no describe a una persona genérica ni autoriza a copiar el cuerpo de una referencia.",
            "PRIORIDAD ANATÓMICA: conserva cada rasgo corporal de la BASE que no haya sido seleccionado expresamente para cambiar. Aplica exactamente los ajustes anatómicos elegidos por el usuario; no aplanes, reduzcas, aumentes, masculinices ni alteres espontáneamente ninguna característica no seleccionada. Adapta la ropa a la anatomía resultante, no la anatomía a la ropa.",
            "FIDELIDAD CONSTRUCTIVA DEL CALZADO: reproduce todos los componentes visibles de la referencia de CALZADO sin simplificarlos. Conserva el número exacto de tiras, su orientación, separación, anchura, recorrido, posición y cierres laterales/traseros. Si hay tres tiras horizontales, deben seguir siendo tres, claramente separadas y definidas; no las unas, acerques ni omitas. Adapta únicamente la escala y perspectiva al pie BASE.",
            "MÓVIL DELANTE DEL ROSTRO: si un teléfono de la BASE tapa total o parcialmente la cara, retíralo y reconstruye solo la zona oculta a partir de los rasgos visibles. Si no tapa la cara, consérvalo.",
            self.output_framing_line_es(base_width, base_height),
        ]
        if adj:
            lines.append(
                "MODIFICADORES Y AJUSTES SELECCIONADOS: aplica ahora estos cambios únicamente a la persona BASE, "
                "antes de resolver el resto de categorías. No alteres ningún atributo no seleccionado:"
            )
            lines.extend(adj)
        if nail_desc:
            lines.append(
                "AJUSTES DE UÑAS DE MANOS SELECCIONADOS: aplica estas medidas y características junto con la referencia visual de uñas, "
                "en esta misma generación. No acortes ni simplifiques el diseño para acomodar objetos o posturas:"
            )
            lines.append(nail_desc)


        if bool(getattr(self, "base_import_people_var", None) and self.base_import_people_var.get()):
            lines.append("ANÁLISIS DE PERSONAS EN FOTO BASE — IMPORTAR ACTIVADO: examina toda la fotografía BASE y distingue a la persona principal que se está editando de cualquier otra persona visible. Conserva a cada persona adicional que realmente aparezca, en su ubicación, escala, pose, ropa, apariencia y relación originales con la escena. No fusiones personas, no las dupliques ni confundas a una persona secundaria con la identidad BASE. Ajusta únicamente la integración física y la iluminación que sean imprescindibles; no inventes personas nuevas.")
        else:
            lines.append("ANÁLISIS DE PERSONAS EN FOTO BASE — IMPORTAR DESACTIVADO: examina toda la fotografía BASE, identifica a la persona principal que se está editando y elimina de la composición a cualquier otra persona. Reconstruye de forma natural las zonas que ocupaban utilizando el entorno visible. Conserva a la persona principal y su identidad BASE; no añadas personas de reemplazo ni duplicados.")
        if self.base_is_normal:
            if getattr(self, "_skip_vickia_preparation", False):
                lines.append(f"DESCRIPCIÓN DE LA BASE INDICADA POR EL USUARIO: {self.base_description or 'persona con ropa'}.")
            else:
                lines.append(f"TIPO DE FOTO SIN CHROMA INDICADO POR EL USUARIO: {self.base_description or 'persona con ropa normal'}.")
            if not getattr(self, "_skip_vickia_preparation", False):
                lines.append("PASO PREVIO OBLIGATORIO — CONVERTIR LA ROPA EN MONO CHROMA: sustituye únicamente las prendas de la persona por un mono enterizo verde chroma uniforme y mate. Conserva sin reinterpretar la identidad, todos los rasgos faciales, la expresión, el peinado, la línea del cabello, el corte, la longitud, el volumen y la distribución del pelo, así como la anatomía, la silueta y las proporciones corporales originales de la BASE. No estilices, masculinices, feminices, adelgaces, ensanches, aumentes, reduzcas ni remodeles espontáneamente ninguna parte del cuerpo. Mantén también la piel visible, postura, manos, pies, iluminación, encuadre y fondo. No conviertas la piel en verde. El mono es una base técnica temporal, no el vestuario final.")
                lines.append("PASO SIGUIENTE — APLICAR LOS CAMBIOS: sustituye el mono chroma por las prendas seleccionadas y reconstruye como piel natural las zonas que deban quedar descubiertas. La anatomía final debe seguir siendo la de la BASE; solo puede cambiar en los aspectos corporales que el usuario haya solicitado expresamente mediante los selectores o casillas de la aplicación. Aplica exclusivamente esos cambios y conserva intacto todo lo demás. Adapta las prendas a ese cuerpo, nunca remodeles el cuerpo para adaptarlo a la ropa.")

        def add_ref(filename, label, image):
            number = len(order) + 2
            if filename == "peinado.jpg" and image is not None:
                from .preparador_peinado import prepare_hairstyle_reference
                image = prepare_hairstyle_reference(image)
                label = (
                    "PEINADO PREPARADO — cabello frontal, flequillo, mechones laterales, "
                    "volumen y textura aislados; rostro excluido"
                )
                lines.append(
                    "PREPARACIÓN AUTOMÁTICA DE PEINADO: la imagen peinado.jpg adjunta ha sido "
                    "procesada localmente mediante dos segmentadores. Conserva exclusivamente "
                    "los píxeles detectados del cabello sobre fondo gris neutro. Utilízala para "
                    "corte, raya, flequillo, mechones delanteros y laterales, longitud, volumen, "
                    "textura, ondas y rizos. La fotografía original de la persona de referencia "
                    "no se adjunta y no debe reconstruirse su identidad facial. BASE sigue siendo "
                    "la única fuente de identidad, rostro, piel y complexión."
                )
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
            clothing_detail += " Examina la referencia de ropa con atención y extrae solo la prenda: tipo, silueta, patrón de corte, escote, tirantes/mangas, largo, ajuste, colores, tejido, brillo, textura, estampado, costuras y adornos visibles. No copies a la persona, su cara, su cuerpo ni el fondo de esa referencia. " + ("" if getattr(self, "_skip_vickia_preparation", False) else "Sustituye el mono chroma por la prenda o conjunto generado y ajústalo a la anatomía y pose reales de la BASE.")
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
        hair_detail = "REFERENCIA PEINADO — SOLO CABELLO, NADA MÁS: examina esta fotografía exclusivamente para fijarte en el peinado. No analices ni utilices el resto de la imagen. Extrae únicamente el cabello realmente visible: corte, forma, longitud, volumen, raya y su dirección, flequillo, mechones delanteros, asimetría, capas, textura, ondas, rizos, recogido y caída. Conserva exactamente el lado de la raya y la dirección en que cae el pelo; no espejes, inviertas, cambies de lado, centres la raya ni lo rediseñes. Está PROHIBIDO copiar o imitar cualquier rasgo de la persona que lleva ese peinado. La persona final debe seguir siendo inequívocamente BASE. Conserva con fidelidad sus rasgos faciales concretos: contorno y forma de la cara, proporciones y distancias entre los ojos, forma de ojos y párpados, cejas, nariz, labios, pómulos, mandíbula, mentón y orejas; respeta también su edad aparente, asimetrías naturales, textura y tono de piel, pecas, lunares, marcas, cicatrices y gafas. No afines, ensanches, embellezcas, rejuvenezcas, envejezcas, suavices ni remodeles el rostro. Mantén la expresión de BASE salvo que el usuario haya seleccionado expresamente un cambio de expresión. Conserva igualmente el cuerpo y sus proporciones anatómicas exactas de BASE, sin estilizarlo ni modificarlo por adaptar el peinado. La referencia PEINADO aporta exclusivamente el cabello y SUSTITUYE el diseño capilar de BASE en todos los aspectos que contradiga. No unas, mezcles, promedies ni conserves restos del peinado original: si BASE tiene flequillo y PEINADO no, elimínalo; si PEINADO tiene flequillo y BASE no, créalo. Adapta solo el cabello a la cabeza BASE. Repite esta instrucción durante el análisis y la generación y verifica al final que únicamente se ha transferido el peinado. No inventes detalles que no sean visibles. MAPA OBLIGATORIO DE CAÍDA Y SUPERPOSICIÓN DESDE ESTA PRIMERA GENERACIÓN: antes de generar, lee la fotografía PEINADO completa y determina a partir de lo que realmente se ve, sin asumir un peinado concreto: qué secciones caen a cada lado anatómico de la persona; qué mechones pasan por delante de cada hombro y continúan sobre clavículas o pecho; cuáles quedan por detrás de los hombros, cuello o espalda; qué mechones finos o cortos enmarcan cada sien y mejilla; cómo se distribuyen flequillo, raya, coronilla y recogidos; y dónde termina cada sección visible. Conserva exactamente la trayectoria, la asimetría y las capas de superposición de la referencia: un mechón que pasa por delante no puede recolocarse detrás del hombro, y uno que queda detrás no debe adelantarse. La referencia también tiene autoridad absoluta sobre la PRESENCIA O AUSENCIA DE FLEQUILLO: si la frente aparece despejada y no hay flequillo en PEINADO, elimina el flequillo de BASE; no conserves, reconstruyas ni añadas flequillo por inercia. Si PEINADO sí muestra flequillo, reproduce su forma, longitud, densidad y dirección exactas. No confundas mechones laterales o cortos de enmarcado con un flequillo. Solo conserva una zona si realmente está oculta o no puede determinarse en la referencia. Izquierda y derecha se interpretan desde el cuerpo de quien lleva el peinado, no desde el observador. No fuerces que el cabello caiga por delante de ambos hombros ni por detrás: reproduce en cada lado la colocación concreta que muestra PEINADO. La pose de BASE solo determina cómo adaptar la unión del cabello a la cabeza y perspectiva; no autoriza a cambiar el recorrido ni a recuperar la caída original de BASE cuando se ha seleccionado un PEINADO nuevo. Usa la foto completa como autoridad espacial de caída y distribución; las guías aisladas de cabello son complementarias y no sustituyen ese contexto. Si un tramo está oculto o fuera de encuadre en PEINADO, no inventes su recorrido. Comprueba en el resultado, desde la raíz hasta los extremos visibles, cada lado, cada mechón frontal y posterior y cada cruce con los hombros. El color del cabello es independiente de su estructura: cambiar el color jamás debe cambiar corte, forma, longitud, volumen, capas, raya, dirección ni distribución del cabello."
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
                "CABELLO BASE — FIDELIDAD FOTOGRÁFICA TOTAL, SIN REFERENCIA DE PEINADO Y SIN CAMBIOS CAPILARES: BASE es la única fuente y autoridad del cabello. "
                "Copia exactamente lo que realmente se ve en BASE: caída natural de cada mechón, dirección y recorrido, lado por el que cae, raya y nacimiento, silueta, forma, corte, longitud, volumen, textura, ondas, rizos, capas, flequillo y relación con la cara, orejas, cuello y hombros. "
                "No basta con crear un peinado parecido: la distribución y caída deben corresponder a la fotografía BASE, respetando también sus asimetrías, irregularidades y mechones sueltos. "
                "PROHIBIDO INVENTAR: no añadas mechones, flequillos, ondas, rizos, capas, volumen, longitud, raya, recogidos, extensiones ni detalles que BASE no muestre. No rellenes huecos con cabello imaginado, no completes zonas ocultas, no reconstruyas partes que no se ven y no deduzcas cómo continúa el pelo fuera del encuadre. "
                "No estilices, embellezcas, ordenes, peines, alises, rices, rejuvenezcas ni rediseñes el cabello. No cambies su caída para que resulte más simétrico o estético. No espejes, voltees, inviertas, desplaces ni reorganices ningún mechón. "
                "Si un detalle no se distingue con claridad o está oculto, no lo inventes: conserva la zona sin añadir detalles nuevos y respeta los límites de lo que muestra BASE. No uses ninguna otra imagen como referencia capilar."
            )
        category_rule("CALZADO", "calzado", detail="Si no hay referencia específica de calzado, conserva exactamente el calzado original de BASE (modelo, color, forma, materiales y detalles); no lo sustituyas ni inventes otro. Si hay referencia propia, reproduce únicamente ese calzado en los pies.")
        lines.append("PRIORIDAD DEL CALZADO: el calzado seleccionado tiene prioridad sobre el diseño de las uñas de los pies. Si los zapatos cubren los dedos, mantenlos puestos y no descubras, expongas ni remodeles los pies para mostrar las uñas. Aplica detalles de uñas de pies únicamente a los dedos que queden visibles de forma natural. Si hay referencia de uñas de pies, comprueba el color de cada uña visible de ambos pies por separado y asegúrate de que coincide fielmente con el color elegido. Los modificadores de longitud, forma y acabado de uñas nunca se aplican a los pies.")
        nail_detail = "Analiza la referencia de uñas y reproduce únicamente los rasgos visibles del diseño: forma, longitud, color, acabado, patrón y decoración. No copies la mano, los dedos ni el tono de piel de la referencia."
        if nail_desc:
            nail_detail += " Cada selector modifica únicamente su atributo correspondiente; combina los ajustes activos entre sí y solo prevalecen sobre esos mismos atributos de la referencia. Conserva todos los demás rasgos del diseño de referencia."
        if not any(item.get("kind") == "Guantes" for item in self.accessories):
            category_rule("UÑAS DE MANOS", "unas_manos", "", nail_detail)
        category_rule("UÑAS DE PIES", "unas_pies", "", "Utiliza esta fotografía exclusivamente como referencia del diseño de las uñas de los pies. Reproduce el color, acabado, patrón y decoración visibles con fidelidad exacta. Aplica el mismo color seleccionado a cada uña visible de ambos pies: comprueba el pie izquierdo y el derecho por separado y corrige cualquier uña más pálida, apagada, incompleta o de otro tono. Conserva exactamente la longitud, tamaño y forma natural de las uñas de los pies de la foto BASE: no las alargues, extiendas, remodeles ni alteres. Los selectores de longitud, forma y acabado de la aplicación se aplican únicamente a las uñas de las manos y NUNCA a las de los pies. Si no hay referencia específica de pies, conserva las uñas de los pies tal como aparecen en la foto BASE, incluido su color. No transfieras el diseño a las uñas de las manos ni copies la persona o el tono de piel de la referencia.")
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

        for item in self.tattoos:
            n = add_ref(item["filename"], f'referencia de tatuaje · {item.get("location") or "ubicación sin indicar"}', item["image"])
            location = item.get("location", "").strip()
            if location:
                lines.append(f'TATUAJE: utiliza {item["filename"]} (imagen {n}) únicamente como referencia exacta del diseño del tatuaje. Insértalo directamente sobre la piel de la persona de la fotografía BASE, exclusivamente en la ubicación elegida por el usuario ({location}). Conserva el diseño, sus detalles, proporciones y orientación; adapta únicamente su integración a la superficie de piel visible, la curvatura corporal, la perspectiva y la iluminación para que la tinta parezca realmente incorporada a la piel, nunca una pegatina. No utilices la referencia del tatuaje para modificar a la persona, su identidad, cuerpo, pose, ropa o fondo. No cambies la persona BASE, la pose, la ropa, el encuadre ni ningún otro elemento para mostrarlo. No lo desplaces a otra ubicación, no lo dupliques ni lo agrandes arbitrariamente. Si la zona de piel elegida no está visible de forma natural, no la descubras ni la reconstruyas; simplemente no apliques el tatuaje.')
            else:
                lines.append(f'TATUAJE: utiliza {item["filename"]} (imagen {n}) únicamente como referencia del diseño. Como no se ha indicado su ubicación, no lo apliques ni inventes dónde colocarlo.')

        if moments_mode:
            lines.append(
                "FONDO DE MOMENTS: utiliza fondo.jpg como escenario panorámico del diorama. Analiza el entorno y conserva su distribución, perspectiva, objetos e iluminación. Elimina a cualquier persona que aparezca en esa fotografía y reconstruye únicamente las zonas que ocultaba. La figura Funko sustituye a esa persona en la misma ubicación exacta. La instrucción específica de Funko Pop! Moments determina si debe copiarse su postura."
            )
        else:
            category_rule(
                "FONDO", "fondo", self.background_text.get(),
                "Analiza fondo.jpg y extrae el escenario completo: ubicación/interior, paredes, suelo, muebles, objetos, distribución, perspectiva, punto de vista de cámara y encuadre. Registra la paleta y la iluminación ambientales como características del escenario, pero NO las transfieras automáticamente a la persona BASE. Si FONDO se utiliza para ampliar el encuadre de BASE dentro de la misma escena o del mismo lugar, conserva la iluminación, exposición y balance de blancos de BASE: no interpretes la imagen como un lugar distinto ni copies su dominante cálida, oscura o coloreada, ni su tipo o dirección de luz. Solo si se indica expresamente que FONDO representa otra escena, adapta la iluminación ambiental al nuevo escenario de forma coherente, sin alterar el tono ni el subtono natural de la piel de BASE. La persona principal de FONDO será sustituida por BASE. Identifica por separado a las personas secundarias; la casilla «Conservar personas de la escena» determina si permanecen o se eliminan; la casilla «Conservar detalles estéticos de la escena» determina si se extraen detalles compatibles de estilismo de la persona principal. Reproduce el escenario con máxima fidelidad: conserva la distribución espacial, posición de objetos, líneas arquitectónicas, perspectiva, punto de vista, encuadre y detalles visibles. No rediseñes ni inventes otro escenario. Si también hay texto descriptivo, intégralo. Ajusta la integración de BASE mediante escala, perspectiva, sombras y reflejos físicamente coherentes, sin recalcular ni teñir la pigmentación de su piel. La zona difuminada o anonimizada que cubre a la persona original es un recurso técnico artificial: ignora por completo su color, dominante, luminosidad y textura; nunca la utilices como referencia cromática, de iluminación ni de piel. No copies la identidad de ninguna persona del fondo."
            )
            if (
                not moments_mode
                and self.slots["fondo"].image is None
                and not self.background_text.get().strip()
            ):
                vickia_background_exception = (
                    " EXCEPCIÓN VICKIA: si está adjunto base_original_fondo.jpg, utiliza ese archivo exclusivamente "
                    "para recuperar el escenario original y mantén IMAGEN 1 como única BASE humana."
                    if not self.base_is_normal else ""
                )
                lines.append(
                    "FONDO SIN REFERENCIA NI DESCRIPCIÓN: conserva el escenario de la BASE y no inventes otro. "
                    "Mantén su distribución, objetos, perspectiva, encuadre e iluminación."
                    + vickia_background_exception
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
                    "POSE MANDA SOBRE LA POSTURA COMPLETA: reproduce exactamente la postura de pose.jpg, incluida la orientación e inclinación del torso, hombros, pelvis, brazos, manos, piernas, flexión de rodillas y tobillos, pies, cabeza y distribución del peso. Si también hay FONDO, adapta el escenario a la postura: modifica o reconstruye el suelo, escalones, muebles, obstáculos, apoyos y perspectiva local que entren en conflicto. No alteres la pose para acomodarla al fondo ni cambies la profundidad de las cuclillas, la orientación de los pies o los puntos de apoyo. POSE aporta únicamente postura; no copies su fondo, identidad, rostro, complexión, piel, ropa, cabello ni accesorios. FONDO aporta el escenario reconocible y se ajusta espacialmente a la pose. "
                    "SEPARACIÓN ABSOLUTA DE REFERENCIAS: de pose.jpg no copies el fondo, entorno, mobiliario, objetos, iluminación ambiental ni composición de cámara. La fotografía POSE aporta únicamente la postura corporal; FONDO aporta el escenario y su composición. No copies la identidad, rostro, complexión, ropa, cabello ni accesorios de la persona de POSE."
                )

        if moments_mode and not respect_background_pose and self.slots["pose"].image is None and not self.pose_text.get().strip():
            lines.append(
                "POSE DE MOMENTS — SIN MODO DE COPIA: no copies la postura de la persona del fondo. Mantén la figura en su ubicación exacta y aplica la postura definida expresamente en las instrucciones adicionales del usuario para Cambiador. Si no se indica ninguna postura concreta, utiliza una postura Funko natural y estable sin mover la figura."
            )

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
            lines.append(
                "ENTREGA FINAL FUNKO: devuelve exactamente una imagen completa en el formato Funko seleccionado. Conserva sin cambios la escena, la postura, el encuadre y la proporción que tienen autoridad; no crees versiones alternativas ni collages."
            )
        else:
            lines.append("ENTREGA FINAL DEL ESTILO: devuelve exactamente una imagen completa con el estilo visual seleccionado. Conserva sin cambios la escena, postura, encuadre y proporción que tienen autoridad; no crees versiones alternativas ni collages.")
        return "\n".join(lines), order

    # ------------------------------------------------------------------
    # MODO GRATUITO: PAQUETE DE FOTOS + MENSAJE

