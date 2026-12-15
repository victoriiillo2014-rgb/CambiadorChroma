from .constantes import *

from pathlib import Path
from .referencias import (
    attachment_reference_capacities,
    multi_phase_flow_instruction,
    plan_reference_chunks,
)
from tkinter import filedialog, messagebox, colorchooser
from PIL import Image, ImageOps

"""Generación de instrucciones y descripciones para la edición de imágenes."""

class PromptMixin:
    def general_visual_rules_text(self):
        """Carga el Texto 1 común, completo y sin depender de la carpeta de trabajo."""
        path = Path(__file__).with_name("texto_1_integridad_visual.txt")
        if not path.is_file():
            raise FileNotFoundError(f"No se encuentra el documento de reglas generales: {path}")
        content = path.read_text(encoding="utf-8").strip()
        if not content.startswith("Para generar la imagen, ten en cuenta todos estos detalles:"):
            raise ValueError("El Texto 1 no comienza con la frase obligatoria.")
        return content

    def image_style_enabled(self):
        style_var = getattr(self, "image_style_var", None)
        style = style_var.get() if style_var is not None else "Fotorealista"
        return style != "Fotorealista"

    def selected_image_style(self):
        style_var = getattr(self, "image_style_var", None)
        return style_var.get() if style_var is not None else "Fotorealista"

    def image_style_line_en(self):
        style = self.selected_image_style()
        if style == "Anime":
            return self.anime_style_line_en()
        if style == "Funko":
            name = (getattr(self, "funko_name", "") or "invent a creative name inspired by the outfit and attitude").upper()
            category = (getattr(self, "funko_type", "") or "invent a fitting category such as FASHION, URBAN, GAMES or ICONS").upper()
            # La serie conserva exactamente las mayúsculas/minúsculas escritas por el usuario.
            series = getattr(self, "funko_series", "") or "Cambiador de Vic"
            number = getattr(self, "funko_number", "") or "choose a random two-digit number"
            edition = getattr(self, "funko_edition", "Normal")
            units = max(1, int(getattr(self, "funko_units", 1000) or 1000))
            if edition == "Funko Pop! Moments":
                respect_pose = bool(getattr(self, "funko_moments_respect_background_pose", True))
                pose_instruction = (
                    "POSE: copy the background person's body pose faithfully (torso, shoulders, arms, hands, legs, feet, head and weight distribution). "
                    "Do not copy that person's identity, face, body type or clothing. "
                    if respect_pose else
                    "POSE: ignore the background person's body posture completely and use the pose already forced/requested by Cambiador's existing instructions. "
                    "Do not let the background person's gestures or limb positions influence the figure. "
                )
                return (
                    "FUNKO POP! MOMENTS VISUAL STYLE ONLY. Transform the BASE person and complete look into one recognizable collectible vinyl Funko Pop figure: oversized square head, simple black button eyes, compact chibi proportions and smooth vinyl finish. "
                    "The figure must exist exclusively inside one closed, extra-wide panoramic authentic Funko Pop! Moments retail box. BOX MANUFACTURE AND EXTERIOR ONLY: construct the package as a rigid printed-cardboard box, with believable folded cardboard structure, visible folds, clean corners, joined edges, seams, top/bottom construction and solid printed side panels. Integrate one broad transparent plastic viewing window into the front cardboard panel, as a fitted window belonging to the cardboard package; keep substantial printed cardboard visible around it and on the sides. The clear plastic is only this integrated viewing window: never add an outer transparent shell, acrylic/glass display case, plastic sleeve, shrink-wrap or a second layer of plastic around the whole box. The exterior cardboard colors, graphics and decorative artwork are freely designed to harmonize with the composition, atmosphere and color palette of fondo.jpg; invent an attractive, coherent retail package design for this particular scene rather than using a fixed palette. Never place the figure outside the box. "
                    "Use the selected background photograph fondo.jpg as the actual miniature diorama environment and scenic insert inside the box, adapting its setting, architecture, furniture, objects, colors, perspective and lighting into a coherent detailed 3D miniature scene. "
                    "BACKGROUND PERSON REPLACEMENT AND POSITION — ABSOLUTE: if fondo.jpg contains a real person, remove that person completely, reconstruct the hidden background naturally and seamlessly, and leave no trace, silhouette, clothing fragment, shadow or reflection of the original person. Do not add any extra people. The Funko figure replaces that person and MUST retain the person's exact location in the background composition: same left/right/center placement, height in frame, distance and scale relative to the scene, and same spatial relationship to nearby objects. This location rule applies whether the pose is respected or not. "
                    + pose_instruction +
                    "If pose is not respected, change only the body's pose; never move the figure from the original person's location in the scene. "
                    "Keep the figure at the exact position occupied by the background person; it may sit slightly forward in depth within the diorama, but do not shift its left/right placement, height or scene coordinates. Build a richly detailed 3D miniature environment around and behind it, with the selected background interpreted as a printed scenic insert. Preserve the BASE person's recognizable hairstyle, accessories, glasses, clothing, footwear, nails and exact color details on the vinyl figure and on a small 2D printed character illustration on the side/lower front corner of the box. "
                    "OFFICIAL-STYLE BOX TYPOGRAPHY — all text crisp, correctly spelled and legible: upper-left below POP!: MOMENTS; top-center series logo/title: "
                    + series + " (preserve exact spelling, capitalization, spacing and punctuation, including uppercase I/A if present); top-right large circular collection number: "
                    + (number if number else "choose a random two-digit number") +
                    ". Main lower-front title/name: " + name.upper() +
                    ". Below the name: VINYL FIGURE / FIGURINE EN VINYLE / FIGURA DE VINILO. Lower-right: AGE 14+, with a discreet warning below. Do not invent any other category label: the category is always MOMENTS. "
                    "COMPOSITION: ignore the BASE image aspect ratio and use a wide horizontal 4:3 canvas. Close-up panoramic box on a wooden table; box fills 85–90% of the canvas width with even side margins. Keep a softly blurred room background close behind the box. One single finished image, no collage, no extra panels, no alternate versions."
                )
            edition_instruction = {
                "Normal": "",
                "Chase": ' Include a realistic circular "LIMITED EDITION CHASE" sticker adhered to the lower-right area of the clear plastic display window (just above the AGE 14+ circle, without covering the figure). Use the classic yellow and red Funko Chase sticker design with bold geometric sans-serif text ("LIMITED EDITION" curved along the top, large "CHASE" across the center).',
                "Glow in the Dark": ' EDITION — GLOW IN THE DARK: Add a realistic glowing green and black circular "GLOWS IN THE DARK!" sticker adhered to the lower-right plastic window. Give the vinyl figure inside a subtle luminescent, slightly translucent phosphorescent finish with a soft greenish-blue aura around the skin and clothing, while keeping the room lighting warm and natural.',
                "Flocked": ' EDITION — FLOCKED: Add a realistic brown and gold circular "FLOCKED" sticker adhered to the lower-right plastic window. Apply a soft, fuzzy, velvety flocked microfiber texture to the figure\'s hair and knitted clothing, contrasting with the smooth matte vinyl skin.',
                "Metallic": ' EDITION — METALLIC: Add a realistic silver and blue circular "METALLIC" sticker adhered to the lower-right plastic window. Give the figure\'s clothing, hair, and accessories a shiny, reflective metallic chrome paint finish with crisp specular highlights, keeping the skin in smooth matte vinyl.',
                "Diamond Collection": ' EDITION — DIAMOND COLLECTION: Add a realistic diamond-shaped blue and white "DIAMOND COLLECTION" sticker adhered to the lower-right plastic window. Coat the figure\'s clothing, shoes, and accessories in fine, sparkling holographic glitter texture that catches the light.',
                "Special Edition": ' STICKER — SPECIAL EDITION: Include a realistic round red and silver "SPECIAL EDITION" sticker adhered to the lower-right area of the clear plastic display window, above the AGE 14+ circle.',
                "Limited Edition Numbered": f' STICKER — LIMITED EDITION NUMBERED: Include a realistic metallic gold and black circular "LIMITED EDITION - {units} PCS" sticker adhered to the lower-right area of the clear plastic display window (without covering the figure). Use crisp geometric sans-serif typography with a subtle foil sheen on the sticker surface.',
            }.get(edition, "")
            return (
                "FUNKO POP VISUAL STYLE ONLY: transform the BASE person and their complete look into a collectible vinyl "
                "Funko Pop figure (oversized square head, round black button eyes, chibi proportions and vinyl finish), "
                "placed EXCLUSIVELY inside its closed display box with a transparent plastic window. Never show any figure "
                "outside the box. Preserve the BASE person's recognizable features and every look detail (hairstyle, hair "
                "accessories, glasses, clothing, footwear, nails and colors) on both the figure inside and the 2D printed "
                "illustration on the side and lower front corner of the box. FUNKO OFFICIAL TYPOGRAPHY: use only the "
                "characteristic typography of original Funko Pop boxes for all text: clean, thick geometric sans-serif "
                "with slightly rounded edges, uppercase or commercial title case, naturally integrated into printed "
                "cardboard. AUTHENTIC BOX TEXT AND LABELS: render all lettering crisp and legible. Upper-left below POP! "
                f"logo: {category}. Top-center series logo/title: {series}. SERIES TEXT FIDELITY: reproduce the series name exactly as supplied, preserving every uppercase/lowercase letter, spelling, spacing and punctuation; do not normalize or change its capitalization. Top-right large circular collection number: "
                f"{number}. Above the name strip: FIGURE COLLECTION. Main title on lower front name strip, and category/type beneath the POP! logo: render both in ALL UPPERCASE letters, regardless of how the user typed them. Main title: {name}. "
                "Below the name: VINYL FIGURE / FIGURINE EN VINYLE / FIGURA DE VINILO. Lower-right small circle: AGE 14+, "
                f"with a discreet warning beneath. {edition_instruction} If the category is blank, invent a suitable category; if the series is "
                "blank, use exactly Cambiador de Vic; if the number is blank, choose a random two-digit number; if the "
                "name is blank, create a creative name inspired by the outfit and attitude. COMPOSITION: ignore the "
                "elongated BASE aspect ratio and use vertical 3:4. Close-up box on a wooden table; box fills 85–90% of "
                "canvas height, small even margins, no empty space above. Keep the chosen background close and cropped "
                "behind the box."
            )
        if style == "Pixar":
            return (
                "HIGH-QUALITY 3D ANIMATION VISUAL STYLE ONLY (Pixar/DreamWorks-like): change ONLY visual rendering. "
                "Do not add, remove, redesign, reinterpret or alter any content. Preserve identity, facial features, "
                "anatomy, body proportions, hands, feet, pose, left/right laterality, clothing, hair, colors, accessories, "
                "glasses, makeup, nails, objects, complete background, framing, camera angle and all references. Translate "
                "the whole scene into stylized 3D models with soft volumes, tactile materials, strand-like hair, expressive "
                "eyes with natural catchlights and warm cinematic enveloping light. OUTPUT COMPOSITION: return exactly ONE standalone final image, one continuous full-frame scene. Never create a collage, triptych, diptych, contact sheet, montage, multiple panels, inset images or several versions in one canvas. FOOTWEAR DETAIL FIDELITY: preserve and clearly render every visible shoe detail from the references, including exact silhouette, color blocking, laces, eyelets, seams, stitching, panels, closures, sole shape, textures, logos/marks and small decorations. Do not simplify, omit, blur or invent shoe details."
            )
        if style == "Pixel Art":
            return (
                "PIXEL ART VISUAL STYLE ONLY: render the same image as high-quality retro 16-bit/32-bit game pixel art. "
                "Change ONLY the visual style; preserve all content and identity, anatomy, proportions, hands, feet, pose, "
                "laterality, clothes, hair, colors, accessories, glasses, makeup, nails, objects, background, framing, "
                "camera angle and references. Build the entire scene from crisp visible pixels with dithering, defined "
                "pixelated edges and a vibrant harmonious palette. No modern smoothing or blur filters."
            )
        if style == "LEGO":
            return (
                "LEGO MINIFIGURE VISUAL STYLE ONLY: transform the person and their complete look into a shiny articulated "
                "plastic construction-brick minifigure with cylindrical head, stylized friendly face, trapezoid torso, "
                "articulated arms, clip hands and rectangular articulated legs. Preserve recognizable identity and outfit "
                "details adapted to molded hair and printed glasses, clothing design, footwear and colors. Use a vertical "
                "3:4 composition; figure stands on a construction baseplate and fills 80–85% of canvas height, with small "
                "even margins and no empty space above. Close macro background built from plastic bricks, close-cropped "
                "and softly out of focus; studio lighting highlights realistic plastic reflections and seams."
            )
        if style == "GTA":
            return (
                "GTA VISUAL STYLE ONLY: render the same image with the characteristic artistic aesthetic of Grand Theft Auto promotional illustrations / Rockstar Games concept art. Change ONLY visual style. Preserve exactly the identity, facial features, anatomy, proportions, hands, feet, pose, left/right laterality, clothing, hairstyle, colors, accessories, glasses, makeup, nails, objects, complete background, framing, camera and references. Apply semi-realistic illustrated rendering, clean and defined black contours, painterly blocks of color (cel-shading), high contrast, pronounced highlights and a warm, vibrant, saturated palette. NO TEXT OR LOGOS: never add videogame logos, titles, watermarks, interface text, loading bars or words such as \"LOADING\" or \"Grand Theft Auto\". The illustration must be completely clean of added text and logos."
            )
        return ""

    def image_style_line_es(self):
        style = self.selected_image_style()
        if style == "Anime":
            return self.anime_style_line_es()
        if style == "Funko":
            name = getattr(self, "funko_name", "") or "inventa un nombre creativo basado en el conjunto y la actitud"
            category = getattr(self, "funko_type", "") or "inventa una categoría adecuada como FASHION, URBAN, GAMES o ICONS"
            series = getattr(self, "funko_series", "") or "Cambiador de Vic"
            number = getattr(self, "funko_number", "") or "elige un número aleatorio de dos cifras"
            edition = getattr(self, "funko_edition", "Normal")
            units = max(1, int(getattr(self, "funko_units", 1000) or 1000))
            if edition == "Funko Pop! Moments":
                respect_pose = bool(getattr(self, "funko_moments_respect_background_pose", True))
                pose_instruction = (
                    "POSE DE LA FIGURA: copia fielmente la postura corporal de la persona de la fotografía de fondo (torso, hombros, brazos, manos, piernas, pies, cabeza y distribución del peso). No copies su identidad, rostro, complexión ni ropa. "
                    if respect_pose else
                    "POSE DE LA FIGURA: ignora por completo la postura corporal de la persona del fondo y aplica la pose que ya fuerza/solicita el sistema habitual de Cambiador. No dejes que sus gestos ni la posición de sus extremidades influyan en la figura. "
                )
                return (
                    "FUNKO POP! MOMENTS VISUAL STYLE ONLY — ESTILO VISUAL FUNKO POP! MOMENTS ÚNICAMENTE. Transforma a la persona de la BASE y su look completo en una única figura coleccionable de vinilo Funko Pop reconocible: cabeza cuadrada sobredimensionada, ojos negros sencillos tipo botón, proporciones chibi compactas y acabado de vinilo suave. "
                    "La figura debe estar EXCLUSIVAMENTE dentro de una caja auténtica Funko Pop! Moments, cerrada, extra ancha y panorámica. FABRICACIÓN Y EXTERIOR DE LA CAJA ÚNICAMENTE: construye el embalaje como una caja rígida de cartón impreso, con estructura creíble de cartón plegado, pliegues visibles, esquinas bien definidas, uniones, juntas, costuras y construcción superior/inferior propias de una caja fabricada, además de paneles laterales sólidos de cartón impreso. Integra una amplia ventana de plástico transparente en el panel frontal de cartón, como una ventana encajada que forma parte del propio embalaje; deja suficiente cartón impreso visible alrededor de ella y en los laterales. El plástico transparente debe limitarse a esa ventana integrada: nunca añadas una carcasa exterior transparente, urna de metacrilato/cristal, funda de plástico, envoltorio retráctil ni una segunda capa de plástico que rodee toda la caja. Diseña libremente los colores, gráficos e ilustraciones del cartón exterior para que armonicen con la composición, el ambiente y la paleta cromática de fondo.jpg; inventa un diseño comercial atractivo y coherente con esta escena concreta, sin utilizar una paleta fija. Nunca muestres la figura fuera de la caja. "
                    "Utiliza la fotografía seleccionada en la ranura FONDO (fondo.jpg) como escenario real del diorama en miniatura dentro de la caja y como referencia del decorado impreso: adapta su entorno, arquitectura, muebles, objetos, colores, perspectiva e iluminación a una escena 3D miniaturizada, detallada y coherente. "
                    "ELIMINACIÓN Y SUSTITUCIÓN DE LA PERSONA DEL FONDO — REGLA ABSOLUTA: si fondo.jpg contiene una persona real, elimínala por completo, reconstruye de forma natural y continua todo lo que quedaba oculto detrás y no dejes ningún rastro, silueta, fragmento de ropa, sombra ni reflejo de la persona original. No añadas personas adicionales. La figura Funko sustituye a esa persona y DEBE conservar exactamente su ubicación dentro de la composición del fondo: misma posición izquierda/derecha/centro, altura en el encuadre, distancia y escala relativas a la escena y misma relación espacial con los objetos cercanos. Esta regla de ubicación se aplica tanto si se respeta la pose como si no. La ubicación exacta de la persona original nunca cambia. "
                    + pose_instruction +
                    "Si no se respeta la pose, cambia únicamente la postura corporal; nunca desplaces la figura del lugar que ocupaba la persona original dentro de la escena. "
                    "Mantén la figura en el lugar exacto que ocupaba la persona del fondo; puede quedar algo adelantada en profundidad dentro del diorama, pero no desplaces su posición izquierda/derecha, altura ni coordenadas dentro de la escena. Construye alrededor y detrás un entorno 3D en miniatura rico en detalles, usando el fondo elegido como decorado panorámico impreso. Conserva en la figura de vinilo los rasgos reconocibles de la BASE y todos los detalles de peinado, accesorios, gafas, ropa, calzado, uñas y colores exactos. Repite esos detalles en una pequeña ilustración 2D impresa del personaje en el lateral o esquina inferior frontal de la caja. "
                    "ROTULACIÓN DE CAJA CON TIPOGRAFÍA OFICIAL FUNKO — todos los textos deben ser nítidos, estar bien escritos y ser legibles: arriba a la izquierda, debajo de POP!: MOMENTS; arriba en el centro, logotipo/título de serie: "
                    + series + " (conserva exactamente escritura, mayúsculas/minúsculas, espacios y puntuación); arriba a la derecha, círculo grande con número de colección: "
                    + (number if number else "elige un número aleatorio de dos cifras") +
                    ". Título/nombre principal de la franja inferior frontal: "
                    + name.upper() +
                    ". Debajo del nombre: VINYL FIGURE / FIGURINE EN VINYLE / FIGURA DE VINILO. Abajo a la derecha: AGE 14+, con una advertencia discreta debajo. No inventes ninguna otra categoría: la categoría siempre es MOMENTS. "
                    "COMPOSICIÓN: ignora la proporción de la BASE y utiliza un lienzo horizontal panorámico 4:3. Primer plano de la caja panorámica sobre una mesa de madera; la caja ocupa el 85–90% del ancho del lienzo con márgenes laterales uniformes. Mantén detrás de la caja una habitación cercana suavemente desenfocada. Una sola imagen final completa, sin collage, paneles adicionales ni versiones alternativas."
                )
            chase_instruction = (
                ' Include a realistic circular "LIMITED EDITION CHASE" sticker adhered to the lower-right area '
                'of the clear plastic display window (just above the AGE 14+ circle, without covering the figure). '
                'Use the classic yellow and red Funko Chase sticker design with bold geometric sans-serif text '
                '("LIMITED EDITION" curved along the top, large "CHASE" across the center).'
                if getattr(self, "funko_chase", False) else ""
            )
            edition_instruction = {
                "Normal": "",
                "Chase": chase_instruction,
                "Glow in the Dark": ' EDICIÓN GLOW IN THE DARK: añade una pegatina circular verde y negra "GLOWS IN THE DARK!" y un acabado fosforescente sutil en la figura.',
                "Flocked": ' EDICIÓN FLOCKED: añade una pegatina marrón y dorada "FLOCKED" y textura aterciopelada en el pelo y tejidos apropiados; la piel conserva vinilo mate.',
                "Metallic": ' EDICIÓN METALLIC: añade una pegatina plateada y azul "METALLIC" y acabado metálico reflectante en ropa, pelo y accesorios; piel de vinilo mate.',
                "Diamond Collection": ' EDICIÓN DIAMOND COLLECTION: añade una pegatina azul/blanca con forma de diamante y brillo de purpurina holográfica fina en ropa, calzado y accesorios.',
                "Special Edition": ' EDICIÓN SPECIAL EDITION: añade una pegatina circular roja y plateada "SPECIAL EDITION" en la ventana.',
                "Limited Edition Numbered": f' EDICIÓN LIMITADA NUMERADA: añade una pegatina metálica dorada y negra "LIMITED EDITION - {units} PCS" en la ventana.',
            }.get(edition, "")
            return (
                "ESTILO VISUAL FUNKO POP ÚNICAMENTE: transforma a la persona de la BASE y su conjunto en una figura "
                "coleccionable de vinilo estilo Funko Pop (cabeza grande y cuadrada, ojos negros redondos tipo botón, "
                "proporciones chibi y acabado de vinilo) situada EXCLUSIVAMENTE en el interior de su caja expositora "
                "cerrada con ventana de plástico transparente. No muestres ninguna figura fuera de la caja. Conserva al "
                "máximo los rasgos reconocibles de la persona de la BASE y todos los detalles de su look (peinado, "
                "accesorios capilares, gafas, ropa, calzado, uñas y colores), tanto en la figura interior como en la "
                "ilustración 2D impresa en el lateral y la esquina inferior frontal de la caja. TIPOGRAFÍA OFICIAL FUNKO: "
                "utiliza exclusivamente la tipografía característica de las cajas Funko Pop originales en todos los "
                "textos (sans-serif geométrica, gruesa, limpia y de bordes ligeramente redondeados, en mayúsculas o "
                "estilo título comercial, integrada de forma natural sobre el cartón impreso). TEXTOS Y ROTULACIÓN DE "
                "CAJA OFICIAL: completa toda la rotulación de una caja Funko Pop auténtica con letra nítida y legible: "
                f"arriba izquierda bajo POP!: {category}; arriba centro, logotipo/título de serie: {series}; arriba "
                f"derecha, círculo grande con número de colección: {number}; encima de la franja del nombre: "
                "FIGURE COLLECTION; título principal de la franja inferior frontal: "
                f"{name}; debajo del nombre: VINYL FIGURE / FIGURINE EN VINYLE / FIGURA DE VINILO; en el círculo "
                f"pequeño inferior derecho: AGE 14+, con una advertencia discreta debajo. {edition_instruction} Si la categoría está vacía, "
                "inventa una categoría adecuada; si la serie está vacía, utiliza exactamente Cambiador de Vic; si el "
                "número está vacío, elige un número aleatorio de dos cifras; si el nombre está vacío, inventa uno "
                "creativo basado en el conjunto y la actitud. COMPOSICIÓN: ignora la proporción alargada de la BASE y "
                "utiliza formato vertical 3:4; primer plano de la caja sobre una mesa de madera; la caja ocupa el "
                "85–90% de la altura del lienzo, con márgenes pequeños y uniformes y sin espacio vacío arriba. "
                "Mantén el fondo elegido cercano y recortado detrás."
            )
        if style == "Pixar":
            return (
                "ESTILO VISUAL ANIMACIÓN 3D (PIXAR/DREAMWORKS) ÚNICAMENTE: representa la misma imagen con estética de "
                "película de animación 3D cinematográfica de alta calidad. Cambia SOLO el estilo visual. No añadas, "
                "elimines, rediseñes, reinterpretes ni alteres ningún contenido: conserva exactamente identidad, rasgos "
                "faciales, anatomía, proporciones, manos, pies, pose, lateralidad, ropa, peinado, colores, accesorios, "
                "gafas, maquillaje, uñas, objetos, fondo completo, encuadre, cámara y referencias. Traduce toda la escena "
                "a modelos 3D estilizados con volúmenes suaves, materiales táctiles, cabello detallado, ojos expresivos "
                "con reflejos naturales e iluminación cinematográfica cálida y envolvente. COMPOSICIÓN DE SALIDA: devuelve exactamente UNA sola imagen final independiente, con una única escena continua ocupando todo el lienzo. Nunca generes un collage, tríptico, díptico, hoja de contactos, montaje, varios paneles, imágenes insertadas ni varias versiones en un mismo lienzo. FIDELIDAD DE DETALLES DEL CALZADO: conserva y representa claramente todos los detalles visibles de las zapatillas de las referencias, incluida su silueta exacta, bloques de color, cordones, ojales, costuras, pespuntes, paneles, cierres, forma de la suela, texturas, logotipos/marcas y pequeños adornos. No simplifiques, omitas, difumines ni inventes detalles del calzado."
            )
        if style == "Pixel Art":
            return (
                "ESTILO VISUAL PIXEL ART ÚNICAMENTE: representa la misma imagen con estética retro de videojuego clásico "
                "Pixel Art de alta calidad (16/32 bits). Cambia SOLO el estilo visual. Conserva exactamente persona e "
                "identidad, rasgos, anatomía, proporciones, manos, pies, pose, lateralidad, ropa, peinado, colores, "
                "accesorios, gafas, maquillaje, uñas, objetos, fondo completo, encuadre, cámara y referencias. Construye "
                "toda la escena mediante píxeles nítidos y visibles, tramado (dithering), bordes pixelados definidos y "
                "paleta vibrante y armoniosa, sin suavizados modernos ni filtros borrosos."
            )
        if style == "LEGO":
            return (
                "ESTILO VISUAL MINIFIGURA LEGO ÚNICAMENTE: transforma a la persona y su conjunto en una minifigura "
                "articulada de bloques de construcción de plástico brillante, con cabeza cilíndrica, rostro estilizado, "
                "torso trapezoidal, brazos articulados, manos en forma de pinza y piernas rectangulares articuladas. "
                "Conserva rasgos reconocibles y vestuario adaptados a geometría y serigrafía de minifigura. Formato "
                "vertical 3:4; figura de pie sobre placa base, ocupando el 80–85% de la altura, margen pequeño uniforme "
                "y sin espacio sobrante arriba. Fondo cercano construido también con bloques, recortado y desenfocado "
                "con efecto macro; iluminación de estudio que resalte reflejos y uniones realistas del plástico."
            )
        if style == "GTA":
            return (
                "ESTILO VISUAL GTA ÚNICAMENTE: representa la misma imagen con la estética artística característica de las "
                "ilustraciones promocionales de Grand Theft Auto (estilo arte conceptual de Rockstar Games). Cambia SOLO "
                "el estilo visual. Conserva exactamente identidad, rasgos faciales, anatomía, proporciones, manos, pies, "
                "pose, lateralidad izquierda/derecha, ropa, peinado, colores, accesorios, gafas, maquillaje, uñas, "
                "objetos, fondo completo, encuadre, cámara y referencias. Aplica acabado ilustrado semirrealista, "
                "contornos negros limpios y definidos, sombreado pictórico por bloques de color (cel-shading), alto "
                "contraste, reflejos marcados y paleta cálida, vibrante y saturada. SIN TEXTOS NI LOGOTIPOS: no añadas "
                "en ningún caso logotipos de videojuegos, títulos, marcas de agua, textos de interfaz, barras de carga "
                "ni palabras como \"LOADING\" o \"Grand Theft Auto\"; la ilustración debe estar completamente limpia."
            )
        return ""

    @staticmethod
    def anime_style_line_en():
        return (
            "ANIME VISUAL STYLE ONLY: render the same requested image using a coherent anime illustration aesthetic. "
            "This changes ONLY the visual rendering style. Do not add, remove, redesign, reinterpret, beautify or alter "
            "any content: preserve the exact person and identity, facial features, anatomy, body proportions, hands, "
            "feet, pose, left/right orientation, clothing, hair, colors, accessories, tattoos, makeup, nails, objects, "
            "background, framing, camera angle and every instruction/reference. Do not invent details or change the "
            "requested edits. Apply anime linework, cel-style shading and illustrated surface rendering only."
        )

    @staticmethod
    def anime_style_line_es():
        return (
            "ESTILO VISUAL ANIME ÚNICAMENTE: representa la misma imagen solicitada con una estética de ilustración anime "
            "coherente. Este cambio afecta SOLO al estilo de representación visual. No añadas, elimines, rediseñes, "
            "reinterpretes, embellezcas ni alteres ningún contenido: conserva exactamente la persona y su identidad, "
            "rasgos faciales, anatomía, proporciones corporales, manos, pies, pose, lateralidad izquierda/derecha, ropa, "
            "pelo, colores, accesorios, tatuajes, maquillaje, uñas, objetos, fondo, encuadre, ángulo de cámara y todas "
            "las instrucciones y referencias. No inventes detalles ni cambies las modificaciones solicitadas. Aplica "
            "únicamente contornos, sombreado tipo cel y acabado ilustrado propios del anime."
        )

    @staticmethod
    def fidelity_lines_en():
        return [
            "BASE IDENTITY, SKIN AND FACE LOCK — ABSOLUTE: the BASE photo is the sole source of the person's identity, exact facial structure, eyes, nose, lips, jawline, expression and glasses. BASE also defines the natural skin tone and undertone and every individual skin characteristic: freckles, moles, spots, scars, marks, wrinkles, expression lines, pores, texture, small irregularities and asymmetries. Preserve them as photographed; do not erase, smooth, lighten, darken or invent them. Never copy, blend, morph or borrow identity or facial features from makeup, face-mask, head-accessory, HAIRSTYLE or POSE references. Cosmetic masks, clay, cream and makeup are surface layers applied directly onto the BASE face; they must follow its existing anatomy without replacing or reshaping it. Preserve BASE glasses naturally over/around the cosmetic layer. Head direction may follow the POSE reference, but identity, face and skin always remain the BASE person's.",
            "HAND AND FOOT ANATOMY: whenever visible, each hand and each foot must have exactly five naturally placed, clearly separated fingers or toes, with correct proportions and joints. Do not add, omit, merge, duplicate or deform digits.",
            "HAIR SOURCE RULE: if no dedicated hairstyle reference is uploaded and no hair change is selected, reproduce the hair in BASE faithfully and exactly as photographed. Preserve every visible characteristic without reinterpretation: hairstyle, cut, color, length, shape, volume, texture, parting, natural fall, direction, orientation, silhouette, placement and arrangement of all strands and sections, whether the hair is loose, partially tied or fully tied. Preserve how the hair rests on and frames the head, face, neck and shoulders, including its natural irregularities and the exact way it falls. Never invent, redesign, rearrange, mirror, flip, reverse or move any part of the hairstyle. Never take hair from another reference photo. If a dedicated HAIRSTYLE photo is uploaded, it contributes HAIR ONLY: extract only the visible cut, shape, length, volume, parting, fringe, direction, texture and updo. IGNORE EVERYTHING ELSE in that photo: face, identity, age, expression, makeup, skin tone and texture, anatomy, body, clothing, pose, accessories and background. Never copy or blend any feature of the person wearing the hairstyle. Adapt only the hair to the BASE head and verify that BASE face and identity remain unchanged.",
            "POSE LATERALITY: never mirror or flip a pose reference. Preserve the person's anatomical left/right sides and the exact assignment and position of raised, extended, bent, forward or flexed limbs. If only one limb is requested to change, modify only that limb and preserve the rest of the pose.",
            "BASE POSE PRESERVATION — DEFAULT ONLY: preserve the exact BASE posture only when no dedicated POSE reference is supplied and the selected FONDO contains no relevant principal person. If POSE is supplied, POSE alone controls the complete body posture. If POSE is absent but FONDO contains the selected principal person, use that person's posture for BASE without copying identity, face, anatomy, clothing or skin. Never borrow posture from hair, clothing, nails, footwear or any other category reference. Preserve limb placement, contact points and weight distribution faithfully; do not invent gestures or reposition limbs for aesthetics. BASE remains the sole identity and anatomy source.",
            "BACKGROUND REFERENCE LOCK: when a FONDO reference is supplied, reproduce that exact scene and background as faithfully as possible. Preserve its environment, objects, object positions, architecture, colors, perspective, camera viewpoint, lighting, framing and visible details. Do not replace, reinterpret, redesign, simplify, invent or substitute a different background.",
            "POSE REFERENCE LOCK: when a POSE reference is supplied, it controls BODY POSTURE ONLY: torso, shoulders, hips, arms, hands, legs, feet, head direction and weight distribution. It never controls the background, environment, camera viewpoint, scene framing, crop, scale or camera distance when a FONDO reference is present. In that case FONDO is authoritative for the complete scene, environment, camera, framing and composition; adapt the POSE body posture naturally into that selected scene. Never copy any part of pose.jpg's background. Do not mirror the body posture. Follow any explicit exception already defined for Funko Pop! Moments.",
            "REFERENCE CATEGORY LOCK: every reference image controls only its assigned category and must be reproduced faithfully in that category. Never transfer details between categories, omit key details, invent replacements or override a dedicated reference with secondary inspiration.",
            "INDIVIDUAL MODIFIER VERIFICATION — REQUIRED: inspect every selected control separately and compare the generated result with its exact selected value, not merely with the category name. Check body adjustments (chest, figure, height, build and intensity), skin tone, hair color/style/fringe/length, every nail attribute (length, shape and finish for the correct hands/feet), garment type/length/sleeves, footwear, makeup, accessories and their selected positions, tattoos, expression controls, and every active checkbox. Confirm that each requested value is visibly applied only to its own feature, that the selected feature was excluded from BASE as a source, and that all unselected features remain faithful to BASE. If one selected modifier is missing, weak, mixed with the original or applied to the wrong area, correct only that defect and recheck it before delivering the image.",
            "HEAD / HAIR / MAKEUP FUSION: when a head accessory, hairstyle and facial makeup/mask are all selected, combine them as three separate, non-conflicting layers on the BASE person. The BASE face remains untouched as the identity anchor; makeup is a surface overlay; hair follows only its hair reference; the head accessory is extracted only from its own reference. Resolve overlaps naturally without merging the accessory with a face mask or borrowing another person's face.",
            "UPPER GARMENT — CROP MUST NOT REDESIGN THE NECKLINE OR SHOULDERS: when an upper-garment reference is supplied, preserve its exact original neckline, shoulder cut, sleeve construction, straps and coverage. If CROP MODE is enabled, shorten ONLY the bottom hem so it ends above the waist. Never remove sleeves or straps, expose shoulders that were covered, or convert the garment into a strapless top, bandeau or tank top to imitate the pose reference. The garment reference controls garment design; the pose reference controls pose only.",
            "LOWER GARMENT — SKIRT IS ONE CONTINUOUS GARMENT: when the lower-garment reference is a skirt, preserve it as the same continuous, single-piece skirt. Never add a center seam, crotch division, split panel, shorts or trousers, even if the pose reference shows bent, spread or raised legs. Any requested skirt length reduction may affect ONLY the bottom hem; preserve the skirt construction, waist, fabric and continuous silhouette. The pose must adapt without redesigning the skirt.",
            "FULL-FACE MAKEUP / COSMETIC MASK — COMPLETE EVEN COVERAGE: when a full-face makeup, cosmetic layer, cream, clay, gel or facial-mask reference is supplied, apply the selected cosmetic material completely, uniformly and evenly across the ENTIRE visible face area: forehead, eye area, nose, both cheeks, lips, chin and jawline. Do not leave half the face untreated, patchy, streaked or incomplete. A hand, brush or application gesture in the pose reference must never cause the final cosmetic layer to remain partially applied. Preserve the BASE person's identity, facial anatomy and glasses; only the cosmetic surface layer comes from the makeup reference.",
            "HAIRSTYLE REFERENCE — STRICT STRUCTURE FIDELITY: when peinado.jpg or another dedicated hairstyle reference is supplied, preserve its exact hairstyle structure, parting location and direction, silhouette, volume distribution, styling, length and visible details. Adapt it naturally only to the BASE head angle, perspective and gravity, without redesigning it. Never copy, blend or borrow the hairstyle, parting, fringe or hair volume from the pose reference. The dedicated hairstyle reference controls the hair; the pose reference controls pose only.",
        ]

    @staticmethod
    def fidelity_lines_es():
        return [
            "BLOQUEO ABSOLUTO DE IDENTIDAD, PIEL Y JERARQUÍA FACIAL: la fotografía BASE es la única fuente de identidad, estructura facial exacta, ojos, nariz, labios, mandíbula, expresión y gafas. BASE también determina el tono y subtono natural de la piel y todas sus características particulares: pecas, lunares, manchas, cicatrices, marcas, arrugas, líneas de expresión, poros, textura, pequeñas irregularidades y asimetrías. Conserva esos detalles tal como aparecen; no los borres, suavices, aclares, oscurezcas ni inventes otros. Nunca copies, mezcles, transformes ni tomes rasgos o identidad de referencias de maquillaje, mascarillas, complementos de cabeza, PEINADO o POSE. Las mascarillas cosméticas, arcillas, cremas y el maquillaje son capas superficiales aplicadas directamente sobre el rostro BASE; deben adaptarse a su anatomía existente sin sustituirla ni remodelarla. Conserva las gafas de la BASE integradas naturalmente sobre/alrededor de la capa cosmética. La orientación de la cabeza puede seguir la referencia de POSE, pero la identidad, el rostro y la piel siempre serán los de BASE.",
            "ANATOMÍA DE MANOS Y PIES: cuando sean visibles, cada mano y cada pie deben tener exactamente cinco dedos, colocados de forma natural, claramente separados y con proporciones y articulaciones correctas. No añadas, omitas, fusiones, dupliques ni deformes dedos.",
            "ORIGEN DEL CABELLO: si no se proporciona una referencia específica de pelo y no se ha seleccionado ningún cambio capilar, reproduce fiel y exactamente el cabello de la fotografía BASE, tal como aparece en ella. Conserva todas sus características visibles sin reinterpretarlas: peinado, corte, color, longitud, forma, volumen, textura, raya, caída natural, dirección, orientación, silueta, ubicación y distribución de todos los mechones y secciones, tanto si el pelo está suelto como parcialmente recogido o totalmente recogido. Respeta cómo descansa y enmarca la cabeza, el rostro, el cuello y los hombros, incluidas sus irregularidades naturales y la forma exacta en que cae. No inventes, rediseñes, reorganices, espejes, voltees, inviertas ni desplaces ninguna parte del cabello o del peinado. No tomes el pelo de ninguna otra fotografía de referencia. Si existe una referencia específica de PEINADO, esa fotografía aporta EXCLUSIVAMENTE el cabello: extrae solo corte, forma, longitud, volumen, raya, flequillo, dirección, textura y recogido visibles. IGNORA TODO LO DEMÁS de esa fotografía: cara, identidad, edad, expresión, maquillaje, tono y textura de piel, anatomía, cuerpo, ropa, pose, accesorios y fondo. No copies ni mezcles ningún rasgo de la persona que lleva el peinado. Adapta únicamente el cabello a la cabeza BASE y comprueba que la cara y la identidad BASE permanecen intactas.",
            "LATERALIDAD DE LA POSE: nunca espejes ni voltees horizontalmente una referencia de pose. Conserva los lados anatómicos izquierdo y derecho de la persona y la asignación y posición exactas de cada extremidad levantada, extendida, flexionada, adelantada o doblada. Si se solicita cambiar una sola extremidad, modifica únicamente esa extremidad y conserva el resto de la pose.",
            "CONSERVACIÓN DE LA POSE BASE — SOLO COMO OPCIÓN PREDETERMINADA: conserva exactamente la postura de BASE únicamente cuando no exista una referencia POSE propia y FONDO no contenga ninguna persona principal pertinente. Si se proporciona POSE, esa referencia controla por completo la postura corporal. Si no hay POSE pero FONDO contiene a la persona principal seleccionada, utiliza su postura para BASE sin copiar identidad, rostro, anatomía, ropa ni piel. Nunca tomes la postura de referencias de pelo, ropa, uñas, calzado ni de ninguna otra categoría. Conserva fielmente la colocación de las extremidades, puntos de apoyo y distribución del peso; no inventes gestos ni recoloces extremidades por motivos estéticos. BASE sigue siendo la única fuente de identidad y anatomía.",
            "FIDELIDAD ABSOLUTA DEL FONDO: cuando se proporcione una referencia de FONDO, reproduce esa escena y ese fondo con la máxima fidelidad. Conserva el entorno, objetos, posición de los objetos, arquitectura, colores, perspectiva, punto de vista de cámara, iluminación, encuadre y detalles visibles. No sustituyas, reinterpretes, rediseñes, simplifiques, inventes ni cambies el fondo por otro.",
            "FIDELIDAD ABSOLUTA DE LA REFERENCIA FOTOGRÁFICA POSE: si el usuario ha subido una fotografía en el apartado POSE, esa fotografía queda activa automáticamente, sin casillas ni confirmaciones adicionales. Es la autoridad exclusiva para la POSTURA CORPORAL: orientación e inclinación del torso, hombros y caderas, posición de ambos brazos, codos, manos y dedos, piernas, rodillas, pies, cabeza y distribución del peso. POSE no controla el fondo, escenario, entorno, punto de vista de cámara, encuadre general, recorte, escala ni distancia de cámara cuando existe una referencia FONDO. En ese caso, FONDO es la autoridad absoluta para todo el escenario y su composición; adapta únicamente la postura corporal de POSE a ese escenario. No copies ninguna parte del fondo de pose.jpg. No conserves la postura original de BASE ni la sustituyas por una postura de FONDO cuando existe POSE. No copies de POSE la cara, identidad, edad, piel, anatomía, proporciones, ropa, cabello ni accesorios. BASE sigue siendo la única persona; POSE aporta únicamente la postura. Si no se ha subido fotografía POSE, aplica la regla alternativa: persona de FONDO si existe y contiene una persona pertinente; en caso contrario, postura de BASE. Comprueba expresamente que el resultado sigue la postura de POSE y mantiene íntegro el escenario de FONDO.",
            "FIDELIDAD DE CATEGORÍAS: cada referencia controla únicamente su categoría asignada y debe reproducirse fielmente en ella. Nunca transfieras detalles entre categorías, omitas detalles esenciales, inventes sustituciones ni permitas que una inspiración secundaria contradiga una referencia específica.",
            "VERIFICACIÓN INDIVIDUAL DE CADA MODIFICADOR — OBLIGATORIA: revisa por separado cada control seleccionado y compara el resultado generado con su valor exacto, no solo con el nombre de la categoría. Comprueba los ajustes corporales (pecho, figura, altura, complexión e intensidad), tono de piel, color/estilo/flequillo/longitud del cabello, cada atributo de uñas (longitud, forma y acabado, en la zona correcta de manos o pies), tipo/longitud/mangas de prendas, calzado, maquillaje, complementos y sus posiciones seleccionadas, tatuajes, controles de expresión y todas las casillas activadas. Confirma que cada valor elegido se vea aplicado únicamente en su característica, que esa característica haya quedado excluida de BASE como fuente y que el resto permanezca fiel a BASE. Si falta un modificador, es demasiado débil, se mezcla con el original o aparece en una zona equivocada, corrige únicamente ese defecto y vuelve a comprobarlo antes de entregar la imagen.",
            "FUSIÓN DE COMPLEMENTO / PEINADO / MAQUILLAJE: cuando se seleccionen a la vez un complemento de cabeza, una referencia de peinado y maquillaje o mascarilla facial, intégralos como tres capas separadas y no conflictivas sobre la persona BASE. El rostro BASE permanece como ancla de identidad; el maquillaje es una capa superficial; el cabello sigue únicamente su referencia capilar; el complemento se extrae únicamente de su propia referencia. Resuelve los solapamientos de forma natural sin fusionar el complemento con una mascarilla facial ni tomar el rostro de otra persona.",
            "PRENDA SUPERIOR — CROP SIN REDISEÑAR ESCOTE NI HOMBROS: cuando exista una referencia de prenda superior, conserva exactamente su escote original, corte de hombros, construcción de mangas, tirantes y cobertura. Si está activado el MODO CROP, acorta ÚNICAMENTE el bajo de la prenda para que termine por encima de la cintura. Nunca elimines mangas o tirantes, descubras hombros que estaban cubiertos ni conviertas la prenda en palabra de honor, bandeau o camiseta de tirantes para imitar la referencia de pose. La referencia de ropa controla el diseño de la prenda; la referencia de pose controla únicamente la postura.",
            "PRENDA INFERIOR — LA FALDA ES UNA PIEZA ÚNICA Y CONTINUA: cuando la referencia inferior sea una falda, consérvala como la misma falda continua de una sola pieza. Nunca añadas costura central, división de entrepierna, panel separado, shorts ni pantalones, aunque la referencia de pose muestre piernas flexionadas, separadas o levantadas. Cualquier reducción solicitada de longitud puede afectar ÚNICAMENTE al bajo; conserva la construcción de la falda, cintura, tejido y silueta continua. La pose debe adaptarse sin rediseñar la falda.",
            "MAQUILLAJE / MASCARILLA COSMÉTICA FACIAL COMPLETA — COBERTURA TOTAL Y UNIFORME: cuando exista una referencia de maquillaje, capa cosmética, crema, arcilla, gel o mascarilla facial completa, aplica el material cosmético seleccionado de forma completa, uniforme y homogénea por TODA la superficie visible del rostro: frente, zona de los ojos, nariz, ambas mejillas, labios, barbilla y mandíbula. No dejes media cara sin tratar, zonas a parches, marcas discontinuas ni una aplicación incompleta. Una mano, brocha o gesto de aplicación de la referencia de pose nunca debe hacer que el resultado conserve el cosmético a medio aplicar. Conserva la identidad, anatomía facial y gafas de la persona BASE; solo el material cosmético superficial procede de la referencia de maquillaje.",
            "REFERENCIA DE PEINADO — EXTRACCIÓN EXCLUSIVA Y FIDELIDAD ESTRICTA: cuando se proporcione peinado.jpg, examina esa fotografía únicamente para extraer el cabello: corte, forma, longitud, volumen, raya, flequillo, dirección, textura, ondas, rizos, capas y recogido que sean realmente visibles. IGNORA TODO EL RESTO DE LA FOTOGRAFÍA. Está prohibido copiar, mezclar, imitar o transferir la cara, identidad, edad aparente, expresión, maquillaje, tono o textura de piel, anatomía, cuerpo, ropa, pose, accesorios o fondo de la persona que lleva el peinado. La cara, identidad, tono de piel, imperfecciones y anatomía siguen siendo exclusivamente los de BASE. Adapta el cabello de referencia a la cabeza BASE sin cambiar sus rasgos. Repite esta separación al analizar y al generar, y comprueba al final que solo se ha transferido el cabello.",
        ]

    @staticmethod
    def _join_bits(pairs):
        """Une «etiqueta: valor» para los selectores que no están en Automático."""
        return "; ".join(f"{label}: {value.lower()}" for label, value in pairs if value and value != AUTO)

    @staticmethod
    def secondary_inspiration_line_en():
        """Impide transferencias entre categorías: cada selector tiene una fuente exclusiva."""
        return (
            "STRICT CATEGORY ISOLATION: never use another category's reference as a substitute, "
            "fallback or inspiration for a selector with no dedicated reference. For each category, "
            "use only its own dedicated reference when supplied; otherwise preserve that category "
            "exactly as it appears in BASE, except for an explicit setting assigned to that category. "
            "The only no-reference pose exception is to follow the principal person in BACKGROUND."
        )

    @staticmethod
    def secondary_inspiration_line_es():
        """Impide transferencias entre categorías: cada selector tiene una fuente exclusiva."""
        return (
            "AISLAMIENTO ESTRICTO DE CATEGORÍAS: nunca utilices la referencia de otra categoría como "
            "sustitución, recurso alternativo o inspiración para un selector sin referencia propia. "
            "Cada categoría utiliza exclusivamente su referencia dedicada si existe; si no existe, "
            "conserva exactamente esa categoría de la foto BASE, salvo un ajuste explícito asignado "
            "a esa misma categoría. La única excepción sin referencia es POSE: seguir a la persona "
            "principal del FONDO."
        )

    @staticmethod
    def image_tool_line():
        """Ordena editar las imágenes adjuntas, no redactar otro prompt."""
        return ("ORDEN DIRECTA: REALIZA AHORA LA EDICIÓN DE TODAS LAS FOTOGRAFÍAS ADJUNTAS EN UNA SOLA GENERACIÓN Y DEVUELVE UNA ÚNICA IMAGEN FINAL. "
                "La fotografía BASE y TODAS las referencias disponibles deben analizarse y aplicarse conjuntamente en esta misma petición. ENTREGA: devuelve exactamente UNA imagen final independiente, con una única escena continua a pantalla completa. No entregues collage, tríptico, díptico, hoja de contactos, montaje, paneles múltiples, imágenes insertadas ni varias versiones juntas; no muestres resultados intermedios ni composiciones de las distintas partes. "
                "AISLAMIENTO ESTRICTO DE REFERENCIAS: cada fotografía se utiliza exclusivamente para la categoría de su propio selector. Si una categoría no tiene referencia propia ni un modificador explícito, conserva esa característica de BASE; nunca uses otra referencia como sustitución, alternativa o inspiración. ÚNICA EXCEPCIÓN: FONDO aporta también la postura de la persona principal seleccionada únicamente cuando no existe una referencia POSE independiente. Si hay referencia POSE, esta determina la postura y FONDO aporta solo la escena y las personas que deban conservarse. "
                "No dividas el trabajo en parte 1 y parte 2, no generes resultados intermedios y no solicites una segunda generación. "
                "No me redactes otro prompt ni me expliques cómo hacerlo. Usa la herramienta de edición/generación de imágenes disponible en esta conversación. "
                "La primera fotografía adjunta es la BASE y los demás archivos son referencias por categoría. Si no puedes ver las fotografías "
                "adjuntas, dilo claramente y pide que se adjunten; nunca finjas haberlas recibido ni sustituyas la edición por una propuesta de redactar un prompt.")

    @staticmethod
    def makeup_reference_instruction_en(category):
        instructions = {
            "Facial completo": "Reproduce the complete visible makeup as one coherent design: complexion/base, concealer, contour, bronzer, highlighter, blush, eyeshadow colors and combinations, gradients, eyeliner, mascara, cosmetic lashes, brows, lips, artistic makeup, drawings, face paint, decorative gems, stickers, pearls, glitter and crystals. Match the actual colors, shapes, strokes, textures, finishes, intensity and placement. This full-face reference is exclusive and must not be combined with partial makeup references. If it shows a cosmetic face mask, clay, cream or gel, apply ONLY that visible cosmetic material as a surface overlay directly onto the BASE person's exact face; it is not an identity or face-shape reference. Do not copy the reference person's eyes, nose, lips, jaw, skin identity or glasses.",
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
                f"exactamente {mm} mm de borde libre medidos desde la punta del dedo)"
            )
        return self._join_bits([
            ("longitud de las uñas", length),
            ("forma de las uñas", self.nail_shape_var.get()),
            ("acabado de las uñas", self.nail_finish_var.get()),
        ])

    def nail_length_prompt_en(self):
        length = self.nail_length_var.get()
        if length not in NAIL_LENGTH_MM:
            return ""
        value = self._en(NAIL_LENGTH_EN, length)
        mm = NAIL_LENGTH_MM[length]
        return (
            f"length: {value}, level {NAIL_LENGTH_LEVELS[length]}, "
            f"exactly {mm} mm of free edge extending beyond the fingertip"
        )

    def nail_skin_source_lines(self, english=False):
        """Instrucciones para importar el tono desde la fuente elegida en Modo Solo uñas."""
        variable = getattr(self, "nail_skin_source_var", None)
        source = variable.get() if variable is not None else "Foto base"
        if source == "Fotos modelo":
            if english:
                return [
                    "SKIN TONE SOURCE — MODEL PHOTOS: take the skin tone only from the attached model/nail-reference photographs, and only when their skin is clearly visible. Transfer only the color tone to the naturally visible skin in the BASE image. Do not copy the models' identity, hands, anatomy, proportions, finger shapes, nail shapes, pose or skin texture. Preserve the BASE anatomy and its natural skin texture. Do not arbitrarily lighten, darken or neutralize the tone. If the model photos do not show enough skin to identify the tone reliably, keep the BASE skin tone instead of guessing."
                ]
            return [
                "ORIGEN DEL TONO DE PIEL — FOTOS MODELO: toma el tono de piel únicamente de las fotografías de modelo/referencias de uñas adjuntas, y solo cuando la piel sea claramente visible. Transfiere exclusivamente el tono cromático a la piel que se vea de forma natural en la foto BASE. No copies la identidad, las manos, la anatomía, las proporciones, la forma de los dedos, las uñas, la pose ni la textura de piel de las modelos. Conserva la anatomía y la textura natural de la BASE. No aclares, oscurezcas ni neutralices arbitrariamente el tono. Si las fotos modelo no muestran suficiente piel para identificarlo con fiabilidad, conserva el tono de la BASE en lugar de adivinarlo."
            ]
        if english:
            return [
                "SKIN TONE SOURCE — BASE PHOTO: preserve exactly the BASE person's original skin tone on all visible hands and feet. Do not lighten, darken, neutralize or reinterpret it. Keep natural texture and tonal variation."
            ]
        return [
            "ORIGEN DEL TONO DE PIEL — FOTO BASE: conserva exactamente el tono de piel original de la persona BASE en las manos y los pies visibles. No lo aclares, oscurezcas, neutralices ni reinterpretes. Mantén su textura y variaciones tonales naturales."
        ]

    def final_generation_review_line(self, english=False):
        """Revisión obligatoria del resultado generado antes de entregar cada parte."""
        if english:
            return (
                "FINAL REVIEW AFTER THIS GENERATION — REQUIRED: inspect the actual image against the complete CAMBIOS matrix, "
                "the original BASE authority rules, every selected modifier and this phase's instructions. Verify each selected "
                "setting independently, confirm unselected BASE features remain unchanged, ensure no reference influenced anatomy "
                "outside its category, and ensure no later-phase edit was applied early. Check anatomy, hands, fingers, nails, feet, "
                "physical contacts, objects, materials, clothing construction, perspective, lighting, shadows, reflections and realism. "
                "Before delivery, compare every selected control with its exact chosen value, including body intensity, skin, hair, nail length/shape/finish, clothing, footwear, makeup, accessories and positions, tattoos, expression controls and active checkboxes. "
                "Correct any missing, weak, mixed or misplaced change individually, while preserving everything already correct and legitimate photographic imperfections. Return only the finished image for this phase."
            )
        return (
            "REVISIÓN FINAL OBLIGATORIA DESPUÉS DE ESTA GENERACIÓN: examina la imagen real frente a CAMBIOS, la autoridad "
            "de la BASE original, cada modificador seleccionado y las instrucciones de esta fase. Compara cada control con su valor exacto, incluidos intensidad corporal, tono de piel, cabello, longitud/forma/acabado de uñas, prendas, calzado, maquillaje, complementos y posiciones, tatuajes, expresión y casillas activadas. Verifica por separado que cada cambio se haya aplicado en la zona correcta, que no se haya recuperado de BASE la característica modificada y que los rasgos BASE no seleccionados sigan intactos. Comprueba también que ninguna referencia haya influido en anatomía ajena a su categoría ni se haya adelantado ningún cambio posterior. Revisa anatomía, "
            "manos, dedos, uñas, pies, contactos físicos, objetos, materiales, confección, perspectiva, iluminación, sombras, "
            "reflejos y realismo fotográfico. Corrige cada incumplimiento real antes de entregar esta fase, conservando lo "
            "que ya esté correcto y las imperfecciones fotográficas legítimas. Devuelve únicamente la imagen terminada de esta fase."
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
    def expression_import_lines_en(number, filename, selected):
        descriptions = {
            "importar_sonrisa": "- SMILE EXPRESSION: take ONLY the muscular gesture and overall expression of smiling (how the smile is expressed and the degree of mouth opening). Do NOT copy or change the BASE person's lips, teeth, mouth shape, mouth size or identity.",
            "importar_mirada": "- GAZE: transfer ONLY the direction and focus of the gaze and its expressive quality. Do NOT copy the reference person's eyes, eye shape, iris, color or identity; do not override the separate eye-openness setting.",
            "importar_inclinacion_actitud": "- POSE REINFORCEMENT — INCLINATION AND ATTITUDE: use the POSE photograph to reinforce the complete posture, not only the head. Check and reproduce the head tilt, torso orientation, shoulder alignment, arms, hands, legs, feet, weight distribution and overall demeanor. This instruction reinforces the full-body pose already specified by POSE; it must not narrow, flatten or contradict it. Do not copy the reference person's identity, face, body shape or anatomy.",
            "importar_cejas": "- EYEBROW EXPRESSION: transfer ONLY the expressive movement/position of the brows (raised, relaxed or slightly furrowed). Do NOT copy their shape, thickness, color, grooming or design.",
            "importar_apertura_ojos": "- EYE OPENNESS: transfer ONLY the degree of eye opening (open, partly closed or closed), without copying eye shape, size, iris or identity. CRITICAL GLASSES RULE: if the BASE photo shows glasses, preserve those exact glasses. Never remove, replace, move or distort them; adapt the eye edit naturally behind the existing lenses.",
            "importar_mejillas": "- CHEEK EXPRESSION: transfer ONLY the expressive cheek movement (for example, cheeks lifting with a smile or relaxing), not cheekbone shape, facial structure, volume or identity.",
        }
        if "importar_inclinacion_actitud" in selected:
            lines = [f"POSE REINFORCEMENT ANALYSIS — BEFORE EDITING: inspect image {number} ({filename}) and assess the complete visible posture: head tilt, torso orientation, shoulders, arms, hands, legs, feet, weight distribution and overall attitude. Use this as reinforcement for the full-body POSE reference, without copying identity or anatomy. Assess any other selected facial gestures only if they are clearly visible; do not invent hidden details."]
        else:
            lines = [f"FACIAL EXPRESSION PHOTO ANALYSIS — BEFORE EDITING: inspect image {number} ({filename}) and locate the visible face. Assess the head angle, facial visibility, lighting and whether each enabled expression feature can actually be identified. Extract only the selected gesture details listed below from this photo; do not infer hidden or unclear features. The BASE photo is NEVER an expression source. If the relevant facial area is not clearly visible, preserve the BASE expression and do not invent details."]
        lines.extend(descriptions[key] for key in selected)
        lines.append("STRICT LIMIT: transfer only the selected expression gestures. Preserve the BASE person's identity, facial structure and all unselected facial features.")
        return lines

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
        """Aplica las restricciones de Chroma, Con ropa, Solo peinado y Solo uñas."""
        mode = self.base_description.lower() if self.base_is_normal else "chroma"
        if mode == "solo peinado":
            allowed_slots = {"base", "peinado"}
            self.active_slot = self.slots.get("peinado")
        elif mode == "solo uñas":
            allowed_slots = {"base", "unas_manos", "unas_pies"}
            self.active_slot = self.slots.get("base")
        else:
            allowed_slots = set(self.slots)

        for key, slot in self.slots.items():
            slot.set_enabled(key in allowed_slots)

        # Las casillas de conservación pertenecen a la generación normal;
        # el modo exclusivo Solo uñas mantiene su flujo específico.
        exclusive_nails = mode == "solo uñas"
        # En Solo uñas hay un único prompt común; el selector no debe ofrecer dos rutas.
        prompt_style_combo = getattr(self, "prompt_style_combo", None)
        if prompt_style_combo is not None:
            prompt_style_combo.configure(state="disabled" if exclusive_nails else "readonly")
        for key, check, variable in (
            ("unas_manos", getattr(self, "keep_hand_nails_check", None),
             getattr(self, "keep_hand_nails_var", None)),
            ("unas_pies", getattr(self, "keep_foot_nails_check", None),
             getattr(self, "keep_foot_nails_var", None)),
        ):
            if check is not None:
                if mode in ("solo uñas", "solo peinado"):
                    check.grid_remove()
                else:
                    check.grid()
            if not exclusive_nails and variable is not None and variable.get():
                self.slots[key].set_enabled(False)

        # Los guantes cubren las uñas de las manos: no se permite cargar
        # una referencia de uñas mientras haya una referencia de guantes.
        if any(item.get("kind") == "Guantes" for item in getattr(self, "accessories", [])):
            self.slots["unas_manos"].set_enabled(False)

        full_mode = mode in ("chroma", "con ropa")
        import_frame = getattr(self, "nail_skin_import_frame", None)
        if mode == "solo uñas":
            if hasattr(self.hair_frame, "winfo_children"):
                for child in self.hair_frame.winfo_children():
                    if child is not import_frame:
                        child.grid_remove()
            if import_frame is not None:
                import_frame.grid()
            if hasattr(self.hair_frame, "configure"):
                self.hair_frame.configure(text="Importar tono de piel")
        else:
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
        elif mode == "solo uñas":
            self.hair_frame.grid()
            self.nails_frame.grid()
            self.extra_frame.grid()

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
        skin_description = SKIN_TONE_DESCRIPTIONS.get(skin)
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
            out.append("- AFEITADO FACIAL COMPLETO Y SIN RESTOS: elimina totalmente barba, bigote, perilla, vello del mentón, mejillas, mandíbula y patillas, incluidos los pelos cortos que se confunden con la sombra. No dejes ninguna zona sin tratar: revisa por separado labio superior, barbilla, ambos lados de la mandíbula, mejillas y ambas patillas. Borra también la sombra gris, azulada o verdosa, los puntos oscuros de folículos y el aspecto de barba de un afeitado reciente; el resultado debe parecer una piel naturalmente sin barba, no una barba muy corta. Iguala de forma realista el tono de piel de esas zonas con la piel contigua, conservando poros y textura natural. Mantén exactamente la identidad, facciones, expresión, forma del rostro, nariz, labios, mandíbula y pómulos. No elimines cejas, pestañas ni cabello de la cabeza y no retoques ni suavices ninguna otra zona de la cara. INSPECCIÓN FINAL OBLIGATORIA: antes de entregar, amplía visualmente la zona facial y corrige cualquier pelo, sombra, parche oscuro o resto de barba que aún sea visible.")
        if v["sin_bulto"].get():
            out.append("- SILUETA: dejar lisa y plana la zona de la entrepierna bajo la ropa, sin bulto visible.")
        if v["sin_vello"].get():
            out.append("- ELIMINACIÓN INTEGRAL DEL VELLO CORPORAL VISIBLE: recorre toda la persona de BASE de cabeza a pies y elimina por completo el vello corporal de TODAS las zonas de piel que queden expuestas en el resultado, sin omitir ninguna: axilas, hombros, pecho, abdomen, espalda, brazos, antebrazos, muñecas, manos, dedos, muslos, rodillas, pantorrillas, tobillos, empeines y dedos de los pies, además de cualquier otra zona de piel visible. Comprueba una por una TODAS las zonas al terminar: no debe quedar ningún pelo residual, vello fino, punto oscuro de folículo ni sombra de vello. Corrige cualquier resto antes de entregar la imagen. Mantén intactas la anatomía, las proporciones, el tono y la textura natural de la piel; no borres poros ni imperfecciones. No elimines el cabello de la cabeza, cejas o pestañas, ni el vello facial, salvo que también esté activado Afeitado facial.")
        if v["piel_suave"].get():
            out.append("- PIEL: después de eliminar el vello corporal (si está seleccionado), aplica un suavizado ligero y selectivo de la superficie, sin borrar la textura realista ni la estructura natural de la piel. Conserva los pliegues anatómicos que correspondan a la postura (especialmente en rodillas, codos y articulaciones), las venas sutiles, las pequeñas irregularidades y las variaciones naturales de tono. No conviertas piernas, brazos ni abdomen en superficies uniformes de aspecto artificial o de render.")
        else:
            out.append("- TEXTURA NATURAL DE PIEL: si no se ha seleccionado suavizar piel, conserva la textura natural de la BASE: poros, pequeñas imperfecciones, variaciones reales y brillo natural. No apliques filtro de belleza, suavizado automático ni efecto de piel plástica")
        if v["maquillaje_natural"].get() and not getattr(self, "makeup_references", []):
            out.append("- MAQUILLAJE NATURAL FEMENINO: aplicar maquillaje femenino suave de diario, con acabado ligero y realista, un toque discreto de colorete, ojos y cejas suavemente definidos y labios con un tono natural. Debe aportar una apariencia femenina sin resultar recargado ni ocultar la textura real de la piel.")
        lower_garment = getattr(self, "lower_clothing_var", None)
        lower_garment = lower_garment.get() if lower_garment is not None else ""
        if v.get("reducir_falda_shorts") and v["reducir_falda_shorts"].get() and lower_garment in ("Falda", "Shorts", "Pantalón corto"):
            out.append("- REDUCCIÓN DE FALDA / SHORTS: acorta y reduce ligeramente la longitud de la falda o los shorts seleccionados, manteniendo el diseño, tejido, cintura, ajuste y proporciones naturales. No lo apliques a pantalones largos ni a otras prendas")
        crop_var = getattr(self, "crop_mode_var", None)
        if crop_var is not None and crop_var.get() and getattr(self, "upper_clothing_var", None) is not None and self.upper_clothing_var.get() in ("Camiseta", "Top", "Sudadera"):
            out.append("- MODO CROP: convierte la camiseta, top o sudadera seleccionada en una versión crop/cropped, más corta y terminando por encima de la cintura, con un borde de prenda creíble. Si el ombligo de la BASE está visible, conserva exactamente su forma y ubicación; si la BASE tiene piercing de ombligo, intégralo naturalmente en la misma ubicación. No inventes piercing si no existe en la BASE o no se ha solicitado.")
        return out

    def bare_legs_requested(self):
        """True para Body o traje de baño en Ropa general con la opción activada."""
        return (
            self.clothing_var.get() in ("Body", "Traje de baño")
            and self.slots["ropa"].image is not None
            and bool(self.bare_legs_var.get())
        )


    @staticmethod
    def _accessory_prompt_en(item, number):
        kind = item.get("kind", "")
        filename = item["filename"]
        location = item.get("location", "").strip()
        if kind == "Gafas":
            return (
                f"- GLASSES — EXACT REPLACEMENT: use image {number} ({filename}) as the only and exact glasses reference. "
                "If the BASE person already wears glasses, completely remove the original pair and replace it with this reference; "
                "if the BASE person wears no glasses, add this pair. Do not keep the original glasses, combine them with the reference, "
                "overlay a second pair, duplicate frames or leave remnants. The reference glasses must be the ONLY glasses in the final image. "
                "This specific replacement instruction overrides any general instruction to preserve the BASE glasses. "
                "Preserve the person's identity and fit the glasses naturally."
            )
        if kind == "Reloj":
            wrist = ("the person's own left wrist (the model's left side, not the viewer's)"
                     if location == "Izquierda" else
                     "the person's own right wrist (the model's right side, not the viewer's)")
            return (
                f"- WATCH — SINGLE REPLACEMENT: use image {number} ({filename}) as the only watch reference. "
                f"Place it only on {wrist}, regardless of which wrist has a watch in the BASE. "
                "If the BASE already contains any watch, remove it completely and replace it with this reference watch at the selected wrist. "
                "Do not retain the original watch, add another watch, duplicate it or overlay watches. "
                "The final image must contain exactly this one reference watch and no other watch."
            )
        if kind == "Anillos":
            hand = ("the person's own left hand only" if location == "Izquierda" else
                    "the person's own right hand only")
            return (
                f"- RINGS: use image {number} ({filename}) as the exact reference for the ring(s). "
                f"Place the referenced ring(s) only on {hand}; left and right refer to the model's own sides, not the viewer's. "
                "Keep the ring design and number shown in the reference; do not duplicate them on the other hand or invent additional rings."
            )
        if kind == "Anillos":
            hand = ("solo en la mano izquierda de la persona" if location == "Izquierda" else
                    "solo en la mano derecha de la persona")
            return (
                f"ANILLOS: utiliza la imagen {number} ({filename}) como referencia exacta de los anillos. "
                f"Coloca los anillos de referencia {hand}; izquierda y derecha se refieren a los lados de la propia persona, no a los del espectador. "
                "Conserva el diseño y la cantidad de anillos que aparecen en la referencia; no los dupliques en la otra mano ni inventes anillos adicionales."
            )
        if kind == "Pulseras":
            placement = {
                "Izquierda": "the person's own left wrist only",
                "Derecha": "the person's own right wrist only",
                "Ambas": "both wrists (left and right)",
            }.get(location, "the wrist position selected for this reference")
            both = " Reproduce this same bracelet on both wrists." if location == "Ambas" else ""
            return (
                f"- BRACELET: use image {number} ({filename}) as the exact design reference for this independent bracelet. "
                f"Place it on {placement}; left and right refer to the model's own sides, not the viewer's. "
                f"Do not move it to another position, merge it with another reference or replace another bracelet.{both}"
            )
        if kind == "Tobilleras":
            placement = {
                "Izquierda": "the person's own left ankle only",
                "Derecha": "the person's own right ankle only",
                "Ambas": "both ankles (left and right)",
            }.get(location, "the ankle position selected for this reference")
            both = " Reproduce this same anklet on both ankles." if location == "Ambas" else ""
            return (
                f"- ANKLET: use image {number} ({filename}) as the exact design reference for this independent anklet. "
                f"Place it on {placement}; left and right refer to the model's own sides, not the viewer's. "
                f"Do not move it to another position, merge it with another reference or replace another anklet.{both}"
            )
        if kind == "Piercing":
            return f"- PIERCING: place the piercing from image {number} ({filename}) only on {location}, respecting the selected side, anatomy and realistic scale."
        if kind == "Complementos de cabeza":
            label = str(item.get("label", "")).lower()
            if "diadema" in label or "headband" in label:
                return (
                    f"- HEAD ACCESSORY — ISOLATED EXTRACTION: use image {number} ({filename}) and extract ONLY the selected headband "
                    "(the white towel headband when that is the item selected). Completely ignore the reference person's face, skin, "
                    "facial identity and the transparent gel face mask; the clear mask is NOT the head accessory and must not be applied. "
                    "Do not copy the face or hair from the accessory photo. Place the headband naturally on the BASE person's head, "
                    "preserving the BASE face, head shape, hairline and hairstyle."
                )
            return (
                f"- HEAD ACCESSORY — ISOLATED EXTRACTION: use image {number} ({filename}) to extract ONLY the actual selected head accessory "
                "(for example, the white towel headband when that is the intended item). Completely ignore the reference person's "
                "face, skin, facial identity and any unrelated face mask or cosmetic layer. If a transparent gel face mask is visible, "
                "it is NOT the head accessory: do not copy it, do not apply it and do not confuse it with the requested item. "
                "Do not copy the person's hair or facial features. Place only the accessory naturally on the BASE person's head, "
                "preserving the BASE face, head shape, hairline and hairstyle."
            )
        if kind == "Complementos de pelo":
            return f"- HAIR ACCESSORY: reproduce image {number} ({filename}) faithfully in the corresponding hair area. Preserve the BASE hairstyle's cut, parting, length, direction and volume; add only the accessory itself."
        if kind == "Bolsos y riñoneras":
            return f"- BAG / WAIST BAG: reproduce image {number} ({filename}) faithfully. Keep the BASE person's original pose, arm and hand positions, body anatomy and clothing unchanged. Adapt only the strap placement and bag position as needed to fit the existing pose naturally; never change the pose to display the bag."
        if kind in ("Calcetines", "Medias"):
            return f"- {kind.upper()}: reproduce image {number} ({filename}) faithfully only where naturally visible. Omit the item if it would be hidden or unnecessary under high boots or a long garment; never alter shoes, clothing, pose or anatomy to reveal it."
        if kind == "Guantes":
            return f"- GLOVES: reproduce image {number} ({filename}) faithfully. Respect whether the reference shows one glove or a pair: do not invent a second glove when only one is shown, and do not omit either glove when a pair is shown. Fit them naturally to the BASE hands without changing hand anatomy or pose."
        return f"- ACCESSORY ({kind}): reproduce the piece shown in image {number} ({filename}) faithfully and wear it correctly. Show it only if its location is naturally visible; if hidden by the pose, clothing or framing, omit it rather than changing the pose, clothing or anatomy."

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
        slot = self.slots.get("pose")
        return bool(slot and slot.image is not None)

    def _scene_option(self, name):
        variable = getattr(self, name, None)
        return bool(variable.get()) if variable is not None else False

    def output_framing_line_en(self, base_w, base_h):
        style = self.selected_image_style()
        if style == "Funko" and getattr(self, "funko_edition", "Normal") == "Funko Pop! Moments":
            return "Use the special wide horizontal 4:3 composition defined for Funko Pop! Moments; this overrides the normal scene and BASE framing."
        if style in ("Funko", "LEGO"):
            return "Use the special vertical 3:4 composition defined for the selected Funko/LEGO style; the style-specific framing takes priority."
        if self.base_is_normal and self.base_description.lower() == "solo uñas":
            return f"Keep the exact framing and aspect ratio of BASE ({base_w}×{base_h} pixels); edit only the naturally visible nails."
        if self.slots["fondo"].image is not None:
            return "Match the exact framing, camera distance and aspect ratio of fondo.jpg. Preserve its full scene composition; do not force the BASE crop or orientation. Use the highest native output resolution available without changing that framing."
        if self._pose_reference_active():
            return "Match the exact framing and aspect ratio of pose.jpg. Preserve its crop and composition rather than forcing the BASE framing, and use the highest native output resolution available."
        return f"Keep the exact framing and aspect ratio of BASE ({base_w}×{base_h} pixels); use the highest native output resolution available without cropping or reducing detail."

    def output_framing_line_es(self, base_w, base_h):
        style = self.selected_image_style()
        if style == "Funko" and getattr(self, "funko_edition", "Normal") == "Funko Pop! Moments":
            return "Utiliza la composición horizontal panorámica 4:3 específica de Funko Pop! Moments; tiene prioridad sobre el encuadre normal de escena y BASE."
        if style in ("Funko", "LEGO"):
            return "Utiliza la composición vertical 3:4 específica del estilo Funko/LEGO seleccionado; el encuadre propio del estilo tiene prioridad."
        if self.base_is_normal and self.base_description.lower() == "solo uñas":
            return f"Conserva exactamente el encuadre y la proporción de BASE ({base_w}×{base_h} píxeles); modifica solo las uñas visibles de forma natural."
        if self.slots["fondo"].image is not None:
            return "Respeta exactamente el encuadre, la distancia de cámara y la proporción de fondo.jpg. Conserva toda su composición; no fuerces el recorte ni la orientación de BASE. Utiliza la máxima resolución nativa disponible sin cambiar ese encuadre."
        if self._pose_reference_active():
            return "Respeta exactamente el encuadre y la proporción de pose.jpg. Conserva su recorte y composición, sin forzar el encuadre de BASE, y utiliza la máxima resolución nativa disponible."
        return f"Conserva exactamente el encuadre y la proporción de BASE ({base_w}×{base_h} píxeles); utiliza la máxima resolución nativa disponible sin recortar ni reducir detalles."

    def scene_integration_prompt(self, english):
        """Genera un único bloque de escena, sin instrucciones incompatibles."""
        if self.slots["fondo"].image is None or (
            self.base_is_normal and self.base_description.lower() == "solo uñas"
        ):
            return ""
        use_pose = self._pose_reference_active()
        keep_people = self._scene_option("scene_keep_people_var")
        keep_aesthetic = self._scene_option("scene_keep_aesthetic_var")
        if english:
            parts = [
                "SCENE PHOTO ANALYSIS — BEFORE EDITING: inspect fondo.jpg first. Identify the main focal person who will be replaced by the BASE user, distinguish every other visible person as a secondary person, and note each person's exact location, scale, posture, outfit and relationship to nearby objects. Analyze the complete environment, camera viewpoint, perspective, framing and aspect ratio. The BASE photo is the exclusive source for the replacement person's identity and physical appearance. The two scene checkboxes below determine how secondary people and aesthetic details are handled; follow their actual states rather than making assumptions."
            ]
            if use_pose:
                parts.append("POSE MODE: fondo.jpg controls only the environment, lighting, camera framing, perspective and aspect ratio. Use pose.jpg for the user's body posture and limb gestures, adapting them naturally to the furniture, supports, action and physical layout of fondo.jpg. Do not copy pose.jpg's separate background or force its camera crop over fondo.jpg.")
            else:
                parts.append("INTEGRATED SCENE POSE: no separate POSE photograph has been uploaded. Therefore use fondo.jpg only for the main person's exact body posture, contact points, orientation and position within the scene. The BASE person takes that exact integrated position and posture. Do not invent a different pose.")
            if keep_people:
                parts.append("SECONDARY PEOPLE — KEEP (checkbox enabled): preserve every person in fondo.jpg other than the main focal person being replaced by BASE. Keep each secondary person's exact position, scale, posture, outfit and recognizable appearance. Adapt only gestures, actions, hands or tools when needed to fit the generated scene; keep interactions physically believable. Never transfer a secondary person's identity or face to BASE.")
            else:
                parts.append("SECONDARY PEOPLE — REMOVE (checkbox disabled): replace the main focal person with BASE and remove every other person from fondo.jpg. Naturally reconstruct all environment hidden behind removed people. Remove only people originating in fondo.jpg; leave no traces of those removed people. Any secondary people explicitly imported from the BASE photo are governed by the separate BASE-people setting.")
            if self._scene_option("base_import_people_var"):
                parts.append("BASE PHOTO ADDITIONAL PEOPLE — IMPORT ENABLED: inspect mono.jpg/original.jpg separately from fondo.jpg. Bring every additional person actually visible in the BASE photo into the final scene as a distinct person, preserving their own appearance, position and relationship to the BASE subject as closely as the new scene permits. The main BASE person remains the identity being edited. Do not merge people, duplicate them or borrow faces from fondo.jpg. This BASE-photo import setting is independent of the checkbox controlling secondary people originally in fondo.jpg.")
            else:
                parts.append("BASE PHOTO ADDITIONAL PEOPLE — IMPORT DISABLED: do not bring any secondary people from mono.jpg/original.jpg into the final Fondo scene. Use BASE only for the main person's identity and selected physical features; the separate fondo.jpg secondary-people checkbox applies only to people originally in the scene photo.")
            if keep_aesthetic:
                parts.append("SCENE AESTHETIC DETAILS — KEEP (checkbox enabled): while examining the original main focal person and the area immediately around them in fondo.jpg, identify compatible visible styling details that the user wants transferred to BASE, such as distinctive accessories, decorative elements, surface styling or scene-specific layers. Transfer only those details, not the original person's identity, face, body, anatomy or overall appearance. The user's selected clothing and dedicated references remain the primary design; integrate compatible scene details naturally without duplicating or conflicting with them.")
            else:
                parts.append("SCENE AESTHETIC DETAILS — DO NOT TRANSFER (checkbox disabled): do not extract or transfer the original main person's clothing design, personal accessories, styling or appearance from fondo.jpg. Use the BASE identity and the user's selected references only. Preserve the background environment and its objects unchanged.")
            parts.append("Integrate the BASE person with correct scale, physical contact, lighting, shadows, reflections and perspective")
            return "\n\n" + " ".join(parts)
        parts = [
            "ANÁLISIS DE LA FOTOGRAFÍA DE FONDO — ANTES DE EDITAR: examina primero fondo.jpg. Identifica a la persona principal que será sustituida por la persona BASE y distingue de ella a todas las demás personas como personas secundarias. Observa la ubicación, escala, postura, vestuario y relación espacial de cada una con los objetos cercanos. Analiza también el entorno completo, el punto de vista de cámara, la perspectiva, el encuadre y la proporción. La foto BASE es la única fuente de identidad y aspecto físico de la persona que sustituye a la principal. Las dos casillas de integración de escena determinan cómo se tratarán las personas secundarias y los detalles estéticos; sigue exactamente su estado."
        ]
        if use_pose:
            parts.append("MODO POSE: fondo.jpg controla únicamente el entorno, la iluminación, el encuadre de cámara, la perspectiva y la proporción. Utiliza pose.jpg para la postura corporal y los gestos de la persona, adaptándolos naturalmente al mobiliario, apoyos, acción y disposición física de fondo.jpg. No copies el fondo independiente de pose.jpg ni impongas su recorte de cámara sobre fondo.jpg.")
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
            parts.append("DETALLES ESTÉTICOS DE LA ESCENA — CONSERVAR (casilla activada): al examinar a la persona principal original y la zona que la rodea en fondo.jpg, identifica los detalles de estilismo compatibles que el usuario quiere trasladar a BASE, como complementos distintivos, elementos decorativos, estilismo superficial o capas propias de la escena. Transfiere únicamente esos detalles. No transfieras la identidad, rostro, cuerpo ni anatomía de la persona original, ni su apariencia global. La ropa seleccionada y las referencias específicas del usuario siguen siendo el diseño principal; integra los detalles compatibles sin duplicarlos ni crear conflictos.")
        else:
            parts.append("DETALLES ESTÉTICOS DE LA ESCENA — NO TRANSFERIR (casilla desactivada): No transfieras de fondo.jpg el diseño de ropa, los complementos personales, el estilismo ni la apariencia de la persona principal original a BASE; no extraigas ni traslades esos elementos. Utiliza únicamente la identidad BASE y las referencias seleccionadas por el usuario. Conserva intactos el escenario y sus objetos.")
        parts.append("Integra a la persona BASE con escala, contacto físico, iluminación, sombras, reflejos y perspectiva correctos")
        return "\n\n" + " ".join(parts)

    def build_prompt(self):
        """Devuelve el mensaje con reglas comunes y mapa verificable de referencias."""
        self._save_tattoo_location()
        if self.base_is_normal and self.base_description.lower() == "solo uñas":
            return self.build_prompt_nails()
        if self.prompt_style_var.get().startswith("Breve"):
            prompt, order = self.build_prompt_brief()
        else:
            prompt, order = self.build_prompt_detailed()

        # El idioma debe definirse siempre: también se usa en el bloque fondo + pose,
        # aunque no coincidan los tres tipos de referencia de cabeza.
        english = (prompt.startswith("ONE-PASS") or prompt.startswith("Edit the FIRST image")
                   or "MY OWN PHOTO" in prompt or "BASE IDENTITY" in prompt)

        # Autoridad final de postura y fidelidad del cabello. Este bloque se añade
        # únicamente a los prompts de composición (Mono y composición final VickIA);
        # la preparación previa del vestidor se construye por separado.
        if english:
            prompt += (
                "\\n\\nFINAL BODY-POSE AUTHORITY — STRICT FALLBACK ORDER: "
                "1) If a dedicated POSE photo is uploaded, copy its complete body posture only. "
                "2) If no POSE photo is uploaded and a FONDO photo contains a relevant main person, "
                "use that person's body posture. 3) If neither source provides a usable person/pose, "
                "preserve the original BASE body posture. Never let BASE override an available POSE "
                "or usable FONDO posture. FONDO remains authoritative for the scene, environment, "
                "objects, lighting, camera viewpoint, framing and composition; POSE never replaces "
                "those scene properties. Do not mirror or reverse the posture.\\n\\n"
                "FINAL BASE HAIR LOCK — unless a dedicated hairstyle reference or an explicit hair "
                "change is selected, preserve the original BASE hair exactly: hairstyle, cut, color, "
                "length, parting, hairline, volume, texture, direction, orientation, natural fall, "
                "silhouette and every tied/loose section. Do not redesign, rearrange, mirror, flip, "
                "reverse or move the hair. No other reference may influence it."
            )
        else:
            prompt += (
                "\\n\\nAUTORIDAD FINAL DE LA POSTURA CORPORAL — ORDEN ESTRICTO DE PRIORIDAD: "
                "1) Si hay una fotografía específica en POSE, copia exclusivamente su postura corporal completa. "
                "2) Si no hay foto POSE y la fotografía FONDO contiene una persona principal pertinente, "
                "utiliza la postura corporal de esa persona. 3) Si ninguna de esas fuentes aporta una persona "
                "o postura utilizable, conserva la postura corporal original de BASE. BASE nunca debe imponerse "
                "sobre una postura disponible en POSE o FONDO. FONDO sigue siendo la autoridad del escenario, "
                "entorno, objetos, iluminación, punto de vista de cámara, encuadre y composición; POSE nunca "
                "sustituye esas propiedades de la escena. No espejes ni inviertas la postura.\\n\\n"
                "BLOQUEO DEL CABELLO ORIGINAL DE BASE EN EL MONTAJE FINAL — salvo que se haya seleccionado "
                "una referencia específica de PEINADO o un cambio capilar explícito, conserva exactamente "
                "el cabello original de BASE: peinado, corte, color, longitud, raya, nacimiento, volumen, "
                "textura, dirección, orientación, caída natural, silueta y cada sección suelta o recogida. "
                "No lo rediseñes, reorganices, espejes, voltees, inviertas ni desplaces. Ninguna otra referencia "
                "puede influir en el cabello."
            )

        # El estilo breve también debe respetar la inversión CAMBIOS y los fallbacks
        # de fondo/pose; no depender de las reglas extensas del estilo detallado.
        if self.prompt_style_var.get().startswith("Breve"):
            if english:
                prompt += (
                    "\n\nCHANGE EXCLUSION RULE — apply separately to EVERY selected control, checkbox, "
                    "reference and modifier. When a feature is selected to change by a photo, value, color, "
                    "size, shape, length or written instruction, IGNORE that feature in the BASE completely: "
                    "do not inspect, describe, remember, compare or preserve its original appearance before "
                    "replacing it. Use only the selected value or its dedicated reference for that feature. "
                    "For every feature with no selected change, preserve the BASE exactly and let the existing "
                    "higher-level logic stand. This applies to hair, bust, body shape, height, build, skin tone, "
                    "nails, clothing, footwear, makeup, accessories and all other editable attributes. "
                    "BACKGROUND FALLBACK: use the selected FONDO if present; otherwise preserve the BASE "
                    "background, except when the second VickIA composition explicitly attaches "
                    "fondo_base_original.jpg, which is then the exclusive background source. "
                    "POSE FALLBACK: a dedicated POSE photo has priority; if absent, use the main person's "
                    "posture in FONDO; if FONDO has no main person, preserve the BASE pose. Never borrow "
                    "pose or appearance from unrelated category references."
                )
            else:
                prompt += (
                    "\n\nREGLA DE EXCLUSIÓN CAMBIOS — aplica por separado a CADA control, casilla, "
                    "referencia y modificador seleccionado. Cuando una característica se haya elegido para "
                    "cambiar mediante foto, valor, color, tamaño, forma, longitud o instrucción escrita, "
                    "IGNORA POR COMPLETO esa característica en BASE: no examines, describas, recuerdes, "
                    "compares ni conserves su aspecto original antes de sustituirlo. Utiliza únicamente el "
                    "valor elegido o su referencia específica. Para cada característica sin cambio seleccionado, "
                    "conserva BASE exactamente y deja actuar la lógica superior existente. Se aplica a pelo, "
                    "pecho, figura, altura, complexión, tono de piel, uñas, ropa, calzado, maquillaje, accesorios "
                    "y cualquier otro atributo editable. "
                    "FONDO: utiliza FONDO si existe; si no, conserva el fondo de BASE, salvo que la segunda "
                    "composición VickIA adjunte expresamente fondo_base_original.jpg, que será entonces la única "
                    "fuente del escenario. "
                    "POSE: la fotografía POSE específica tiene prioridad; si no existe, utiliza la postura de "
                    "la persona principal de FONDO; si FONDO no contiene persona principal, conserva la pose de "
                    "BASE. Nunca tomes pose ni aspecto de referencias de otras categorías."
                )

        # Análisis previo obligatorio: razonar sobre la configuración completa antes de ejecutar.
        if english:
            prompt += (
                "\n\nPRE-GENERATION CONFIGURATION ANALYSIS — REQUIRED: before editing, inspect the complete set "
                "of attached references, enabled options and user instructions. Identify which references are active, "
                "the single exclusive purpose of each one, and which details each source is authoritative for. "
                "Resolve overlaps and contradictions explicitly according to the application's stated priorities; "
                "never let one reference overwrite details belonging to another category. Separate identity, facial "
                "expression, head inclination, body posture, clothing, footwear, nails, background and composition. "
                "Treat every unchecked option as a prohibition on changing that feature when the instructions say "
                "it must be preserved. Apply the resulting plan consistently to the whole image and to every person; "
                "do not merely repeat the settings as a checklist."
            )
        else:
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
            if english:
                prompt += (
                    "\\n\\nDRESS MODE — EXCLUSIVE REFERENCE AUTHORITY MAP: "
                    "BASE (image 1, the result of the previous Vestidor step) is the ONLY authority for identity, "
                    "face, skin, hair, anatomy and body proportions. FONDO is the ONLY authority for the actual "
                    "work scene, its furniture, objects, layout, perspective and lighting. If FONDO contains a "
                    "person and a dedicated POSE photo exists, use that person only as a location and scale "
                    "anchor and ignore their posture; POSE then controls the complete body posture. If NO POSE "
                    "photo exists and FONDO contains a usable main person, that person's complete posture — "
                    "torso, head, arms, both hands, legs, feet, orientation and contact points — is the mandatory "
                    "source and must be reproduced by BASE. If FONDO contains no usable main person, preserve the "
                    "original BASE posture. VESTIDO is the ONLY authority for the dress design and construction. "
                    "ZAPATILLAS / footwear reference is the ONLY authority for shoes. Never let one source define "
                    "another source's category. The previous generated image is a continuity canvas: preserve its "
                    "successful edits, but do not treat it as a new authority or use it to reinterpret any original "
                    "reference. In every continuation, preserve the already established scene and posture exactly; "
                    "apply only the new category changes and keep all original category authorities in force."
                )
            else:
                prompt += (
                    "\\n\\nMODO VESTIDO — MAPA EXCLUSIVO DE AUTORIDAD DE REFERENCIAS: "
                    "BASE (imagen 1, resultado del paso previo Vestidor) es la ÚNICA autoridad para identidad, "
                    "rostro, piel, cabello, anatomía y proporciones corporales. FONDO es la ÚNICA autoridad para "
                    "el escenario real del trabajo, muebles, objetos, distribución, perspectiva e iluminación. "
                    "Si existe una fotografía POSE, utiliza la persona de FONDO únicamente como ancla "
                    "de ubicación y escala, e ignora su postura; POSE determina entonces toda la postura corporal. "
                    "Si NO existe fotografía POSE y FONDO contiene una persona principal utilizable, "
                    "su postura completa —torso, cabeza, brazos, ambas manos, piernas, pies, orientación y puntos "
                    "de apoyo— es la autoridad obligatoria y debe reproducirse en BASE. Si FONDO no contiene una "
                    "persona principal utilizable, conserva la postura original de BASE. VESTIDO es la ÚNICA autoridad para "
                    "el diseño y construcción del vestido. La referencia de ZAPATILLAS / calzado es la ÚNICA "
                    "autoridad para los zapatos. Ninguna fuente puede definir la categoría de otra. La imagen "
                    "generada anteriormente es un soporte de continuidad: conserva sus aciertos, pero no la "
                    "conviertas en una nueva autoridad ni la uses para reinterpretar las referencias originales. "
                    "En cada continuación, conserva exactamente el escenario y la postura ya establecidos; "
                    "aplica solo los cambios de las nuevas categorías y mantén vigentes las autoridades originales."
                )
        has_head_accessory = any(item.get("kind") == "Complementos de cabeza" for item in self.accessories)
        has_hair_reference = self.slots["peinado"].image is not None
        has_facial_makeup = bool(self.makeup_references)
        if has_head_accessory and has_hair_reference and has_facial_makeup:
            if english:
                prompt += (
                    "\n\nTHREE-WAY HEAD / HAIR / FULL-FACE MAKEUP FUSION — PRIORITY: "
                    "Use the BASE photo as the one and only facial identity and facial-structure source. "
                    "Apply the full-face makeup or face mask as a thin cosmetic/surface layer directly over "
                    "the BASE face; do not replace, morph, reconstruct from, or blend in the makeup-reference face. "
                    "Use the hairstyle reference only for hair design and direction. Extract ONLY the selected head "
                    "accessory from its reference; ignore the reference person's face, skin and any unrelated facial "
                    "mask (including transparent gel mask). Integrate accessory, hairstyle and makeup together with "
                    "the BASE face in one coherent result: natural contact, edges, scale, perspective, lighting, "
                    "shadows and color transitions; no cut-out seams, floating accessory, mask confusion, identity "
                    "mixing or facial reshaping. Preserve the BASE person's glasses naturally over/around the applied "
                    "cosmetic layer whenever present."
                )
            else:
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
        has_background = self.slots["fondo"].image is not None and not (
            self.base_is_normal and self.base_description.lower() == "solo uñas"
        )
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
            prompt += self.scene_integration_prompt(english)
            selected_person = getattr(self, "background_person_selection", None)
            if selected_person:
                x1, y1, x2, y2 = (float(value) for value in selected_person)
                region = (
                    f"left={x1 * 100:.1f}%, top={y1 * 100:.1f}%, "
                    f"right={x2 * 100:.1f}%, bottom={y2 * 100:.1f}%"
                )
                person_count = int(getattr(self, "background_person_count", 0) or 0)
                if english:
                    prompt += (
                        "\\n\\nUSER-SELECTED MAIN PERSON IN BACKGROUND — AUTHORITATIVE IDENTIFICATION: "
                        f"The user confirmed that fondo.jpg contains {person_count} people and manually marked "
                        f"the MAIN person inside this normalized rectangle (measured from the image's top-left corner): {region}. "
                        "The marked rectangle is a locator only; fondo.jpg remains the complete, uncropped scene. "
                        "Treat the person inside this marked area as the one and only main focal person to be replaced by BASE. "
                        "Do not mistake another person elsewhere in the scene for the main subject. Apply the secondary-person "
                        "keep/remove setting only to the other people outside this selected main-person region. Preserve the "
                        "selected person's exact scene location, scale and relationship to nearby objects."
                    )
                else:
                    prompt += (
                        "\\n\\nIDENTIFICACIÓN AUTORITATIVA DE LA PERSONA PRINCIPAL DEL FONDO — SELECCIÓN DEL USUARIO: "
                        f"El usuario ha confirmado que fondo.jpg contiene {person_count} personas y ha marcado manualmente "
                        f"a la persona PRINCIPAL dentro de este rectángulo normalizado (medido desde la esquina superior izquierda): {region}. "
                        "El rectángulo solo sirve para localizarla; fondo.jpg se conserva como escena completa, sin recortar. "
                        "Considera a la persona situada dentro de esa zona como la única persona principal que debe sustituirse por BASE. "
                        "No confundas a ninguna otra persona de la escena con el sujeto principal. Aplica la opción de conservar/eliminar "
                        "personas secundarias únicamente a las demás personas que quedan fuera de la zona seleccionada. Conserva la "
                        "ubicación exacta de la persona seleccionada, su escala y su relación espacial con los objetos cercanos."
                    )
        elif pose_active:
            if english:
                prompt += "\n\nPOSE REFERENCE: transfer the body posture and limb gestures from pose.jpg while preserving the BASE person's identity and selected outfit."
            else:
                prompt += "\n\nREFERENCIA DE POSE: transfiere la postura corporal y los gestos de pose.jpg, conservando la identidad de la persona BASE y el conjunto seleccionado."

        # Reglas comunes de resolución: aplican al prompt breve y al detallado.
        background = self.slots.get("fondo").image if self.slots.get("fondo") else None
        ratio_image = background or self.slots["base"].image
        ratio_source = "FONDO" if background is not None else "BASE"
        if ratio_image is not None:
            bw, bh = ratio_image.size
            import math
            divisor = math.gcd(bw, bh)
            ratio = f"{bw // divisor}:{bh // divisor}"
            if english:
                prompt += (
                    f"\n\nOUTPUT RESOLUTION AND ASPECT RATIO — HIGH PRIORITY: generate the final image at the platform's MAXIMUM AVAILABLE NATIVE RESOLUTION, using the greatest possible pixel dimensions; do not deliver a thumbnail, reduced preview or low-quality compressed version. The aspect ratio must match EXACTLY the {ratio_source} photograph ({bw}×{bh} pixels; ratio {ratio}, {bw / bh:.6f}:1). Keep that ratio without stretching, deforming, cropping or adding bars to force another aspect ratio. Preserve fine details and natural texture; do not smooth or reduce sharpness when enlarging."
                )
            else:
                prompt += (
                    f"\n\nRESOLUCIÓN Y PROPORCIÓN DE SALIDA — PRIORIDAD ALTA: genera la imagen final con la MÁXIMA RESOLUCIÓN NATIVA DISPONIBLE en la plataforma, con el mayor número de píxeles posible; no entregues una miniatura, vista previa reducida ni versión comprimida de baja calidad. La proporción debe coincidir EXACTAMENTE con la fotografía {ratio_source} ({bw}×{bh} píxeles; proporción {ratio}, {bw / bh:.6f}:1). Mantén esa proporción sin estirar, deformar, recortar ni añadir bandas para forzar otra relación de aspecto. Conserva los detalles finos y la textura natural; no suavices ni reduzcas la nitidez al ampliar."
                )
        elif english:
            prompt += (
                "\n\nOUTPUT RESOLUTION — HIGH PRIORITY: generate the final image at the platform's MAXIMUM AVAILABLE NATIVE RESOLUTION, not as a thumbnail or reduced preview. Preserve fine details and natural texture; avoid smoothing and loss of sharpness."
            )
        else:
            prompt += (
                "\n\nRESOLUCIÓN DE SALIDA — PRIORIDAD ALTA: genera la imagen final con la MÁXIMA RESOLUCIÓN NATIVA DISPONIBLE en la plataforma, no una miniatura ni una vista previa reducida. Conserva los detalles finos y la textura natural; evita suavizado y pérdida de nitidez."
            )
        if self.tattoos:
            prompt += (
                "\n\nTATUAJES — APLICACIÓN LOCALIZADA: utiliza cada fotografía de tatuaje exclusivamente como referencia de su diseño e insértalo directamente sobre la piel visible de la persona de BASE, solo en el lugar elegido por el usuario. Adapta su integración de forma natural a la parte del cuerpo, su anatomía, superficie, curvatura, perspectiva e iluminación. El tatuaje debe poder apreciarse completo y con claridad, respetando fielmente el diseño, sus detalles, proporciones y orientación: no lo deformes, estires, comprimas, recortes ni lo hagas tan pequeño o tenue que resulte inapreciable. Integra la tinta de forma realista en la textura de la piel, nunca como una pegatina. La referencia aporta exclusivamente el diseño del tatuaje. No cambies la persona, pose, ropa, cuerpo, encuadre ni ningún otro elemento de BASE para mostrarlo; tampoco lo desplaces, dupliques ni alteres arbitrariamente. Si la zona elegida no está visible de forma natural, no la descubras ni reconstruyas y no apliques el tatuaje."
            )

        from .referencias import image_index_manifest
        base_filename = (
            "original.jpg" if self.base_is_normal and self.base_description.lower() == "solo uñas"
            else ("original.jpg" if self.base_is_normal else "mono.jpg")
        )
        prompt += "\n\n" + image_index_manifest(base_filename, order, language="en" if english else "es")
        prompt += "\n\n" + self.final_generation_review_line(english)
        return prompt, order
    def build_prompts_two_phase(self, full_order=None):
        """Divide las referencias en dos partes consecutivas, respetando el orden real del prompt."""
        if self.base_is_normal and self.base_description.lower() == "solo uñas":
            raise ValueError("El modo de edición exclusiva de uñas conserva su flujo de una sola fase.")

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
            prompt, order = self.build_prompt()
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

        brief = self.prompt_style_var.get().startswith("Breve")
        if brief:
            prompt1_lines = [
                line for line in prompt1.splitlines()
                if not line.startswith("ONE-PASS GENERATION — IMPORTANT:")
                and not line.startswith("FINAL REVIEW AFTER THIS GENERATION — REQUIRED:")
                and not line.startswith("SECONDARY INSPIRATION:")
                and not line.startswith("INSPIRACIÓN SECUNDARIA:")
                and not (
                    "pose.jpg" in all_names and "pose.jpg" not in phase1_names
                    and line.startswith("- NATURAL POSE:")
                )
            ]
            prompt1_lines.append(
                "STEP 1 — INTERMEDIATE RESULT: apply only the changes and reference photographs included "
                "in this first part. Return exactly one complete, photorealistic image. This image will "
                "become the only BASE for Part 2; do not attempt changes whose references are reserved "
                "for the second part."
            )
            prompt1_lines.append(self.final_generation_review_line(brief))
            prompt2_lines = [
                line for line in prompt2.splitlines()
                if not line.startswith("ONE-PASS GENERATION — IMPORTANT:")
                and not line.startswith("FINAL REVIEW AFTER THIS GENERATION — REQUIRED:")
                and not line.startswith("SECONDARY INSPIRATION:")
                and not line.startswith("INSPIRACIÓN SECUNDARIA:")
                and not (
                    "pose.jpg" not in phase2_names
                    and line.startswith("- NATURAL POSE:")
                )
            ]
            prompt2_lines = [
                line.replace("mono.jpg", "image 1 (the image generated in Part 1)")
                    .replace("original.jpg", "image 1 (the image generated in Part 1)")
                for line in prompt2_lines
                if not line.startswith("FOTO BASE:")
            ]
            prompt2_lines.insert(0,
                "TEXT 3 — CONTINUATION OF THE SAME TASK. MANDATORY PREVIOUS-IMAGE REVIEW: inspect the image "
                "generated in Part 1, identify what is correct and must be preserved, and correct only genuine "
                "inconsistencies. STEP 2 — CONTINUE FROM PART 1. Use YOUR OWN MOST RECENTLY GENERATED FINAL IMAGE from Part 1 "
                "in this same conversation as the ONLY BASE image. You have already generated that image; retrieve "
                "and continue editing that result directly. The images attached with this Part 2 request are ONLY "
                "the additional visual references prepared for the remaining instructions; they are NOT the BASE. "
                "Apply those references only to their corresponding requested changes. Do not use or request the "
                "original photograph, do not treat a reference image as the BASE, and do not recreate the person "
                "from scratch. PRESERVE PART 1: keep the same identity, face, body proportions, clothing, hairstyle "
                "and every successful change from Part 1. Apply only the additional changes represented by the "
                "references attached in this second part. Explicit accessory replacement instructions in this part "
                "take priority over preserving the corresponding original accessory. If you cannot access your own "
                "final generated image from Part 1 in this conversation, say so explicitly instead of substituting "
                "another attached image."
            )
            prompt2_lines.append(
                "EXECUTE PART 2 NOW: edit image 1 (the Part 1 result) using only the references attached "
                "for this second part. Preserve all successful Part 1 changes and return exactly ONE standalone final image with one continuous full-frame scene. Do not make a collage, triptych, diptych, contact sheet, montage, multiple panels or several photos in one canvas. "
                "If image 1 is missing, ask for it; never substitute the original photo."
            )
            prompt2_lines.append(self.final_generation_review_line(brief))
        else:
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
            prompt1_lines.append(self.final_generation_review_line(brief))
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
                "solo incoherencias reales. PASO 2 — CONTINUAR SOBRE LA IMAGEN GENERADA EN LA PARTE 1. Utiliza TU PROPIA ÚLTIMA IMAGEN "
                "FINAL GENERADA EN LA PARTE 1 de esta misma conversación como ÚNICA FOTO BASE. Tú mismo acabas "
                "de generar esa imagen; recupérala del historial de esta conversación y continúa editándola "
                "directamente. Las imágenes adjuntas en esta solicitud de Parte 2 son ÚNICAMENTE las referencias "
                "visuales adicionales preparadas para las instrucciones restantes; NO son la FOTO BASE. Utiliza "
                "cada referencia solo para el cambio que le corresponde. No utilices ni solicites la fotografía "
                "original, no confundas ninguna referencia con la FOTO BASE y no reconstruyas a la persona desde "
                "cero. CONSERVA LA PARTE 1: mantén la misma identidad, rostro, proporciones corporales, ropa, "
                "peinado y todos los cambios correctos de la primera parte. Aplica únicamente las modificaciones "
                "adicionales de esta segunda parte. Si no puedes acceder a tu propia imagen final generada en la "
                "Parte 1 dentro de esta conversación, dilo expresamente; no la sustituyas por otra imagen adjunta. "
                "Las instrucciones específicas de sustitución de accesorios de esta parte tienen prioridad "
                "sobre la conservación del accesorio original correspondiente."
            )
            prompt2_lines.append(
                "EJECUTA LA PARTE 2 AHORA: edita la imagen 1 (resultado de la parte 1) utilizando únicamente "
                "las referencias adjuntas de esta segunda parte. Conserva todos los cambios correctos de la parte 1 "
                "y devuelve únicamente UNA imagen final independiente, con una sola escena continua a pantalla completa; no hagas collage, tríptico, díptico, hoja de contactos, montaje ni paneles con varias fotos. Si falta la imagen 1, solicítala; nunca la sustituyas por "
                "la fotografía original."
            )
            prompt2_lines.append(self.final_generation_review_line(brief))

        return "\n".join(prompt1_lines), order1, "\n".join(prompt2_lines), order2
    @staticmethod
    def multi_phase_continuity_lines(part_number, has_background, has_pose,
                                     background_in_part, pose_in_part, english=False):
        """Bloquea escena y postura entre partes sin volver a adjuntar sus referencias."""
        if part_number <= 1:
            return []
        if english:
            background_rule = (
                ("FONDO is attached in this part: follow that exact scene reference and preserve its complete spatial layout; "
                 + ("POSE is attached in this part, so never borrow anyone's posture from FONDO; POSE alone controls posture. "
                    if pose_in_part or has_pose else
                    "No POSE reference exists anywhere in this task: if FONDO contains people, use the selected main person's posture for BASE, without copying identity or anatomy; if FONDO contains no people, preserve BASE posture. "
                    "FONDO never supplies identity or anatomy. "))
                if background_in_part else
                ("FONDO was already established in an earlier part: preserve that complete scene exactly as it appears in the previous generated image, including every object, layout, perspective, camera framing and lighting. Do not redesign, replace, simplify, move or reframe anything. "
                 if has_background else
                 "No FONDO reference is attached in this task: preserve the complete scene and framing from the previous generated image exactly. Do not invent, replace or reframe the background. ")
            )
            pose_rule = (
                "POSE is attached in this part: follow it exactly for torso, head, shoulders, both arms, hands, fingers, legs, knees, feet, laterality and weight distribution; never borrow any person's identity or anatomy. "
                if pose_in_part else
                ("POSE was already established in an earlier part: preserve the complete body posture from the previous generated image exactly, including torso, head, shoulders, both arms, hands, fingers, legs, knees, feet, laterality, contact points and weight distribution. Do not derive a new pose from FONDO. "
                 if has_pose else
                 "No POSE reference is attached in this task: preserve the complete body posture from the previous generated image exactly. Do not invent movements or derive a new pose from FONDO. ")
            )
            return [
                "MULTI-PART SCENE AND BODY-POSE CONTINUITY — ABSOLUTE: the image generated in the immediately preceding part is the only BASE. "
                + background_rule + pose_rule
                + "Change only the categories and details explicitly assigned to this current part. Preserve every previously correct feature and composition detail."
            ]
        background_rule = (
            ("FONDO está adjunto en esta parte: sigue exactamente esa referencia de escena y conserva toda su distribución espacial. "
             + ("POSE está adjunta en esta parte, así que nunca tomes de FONDO la postura de ninguna persona; POSE controla exclusivamente la postura corporal. "
                if pose_in_part or has_pose else
                "No existe ninguna referencia POSE en este encargo: si FONDO contiene personas, utiliza la postura de la persona principal seleccionada para BASE, sin copiar su identidad ni anatomía; si FONDO no contiene personas, conserva la postura de BASE. "
                "FONDO nunca aporta identidad ni anatomía. "))
            if background_in_part else
            ("FONDO ya se estableció en una parte anterior: conserva exactamente toda esa escena tal como aparece en la imagen generada inmediatamente antes, incluidos cada objeto, distribución, perspectiva, encuadre de cámara e iluminación. No rediseñes, sustituyas, simplifiques, desplaces ni reencuadres nada. "
             if has_background else
             "No se ha adjuntado ninguna referencia FONDO en este encargo: conserva exactamente la escena completa y el encuadre de la imagen generada inmediatamente antes. No inventes, sustituyas ni reencuadres el fondo. ")
        )
        pose_rule = (
            "POSE está adjunta en esta parte: síguela exactamente en torso, cabeza, hombros, ambos brazos, manos, dedos, piernas, rodillas, pies, lateralidad y distribución del peso; no copies identidad ni anatomía. "
            if pose_in_part else
            ("POSE ya se estableció en una parte anterior: conserva exactamente toda la postura corporal de la imagen generada inmediatamente antes, incluidos torso, cabeza, hombros, ambos brazos, manos, dedos, piernas, rodillas, pies, lateralidad, puntos de apoyo y distribución del peso. No deduzcas una postura nueva a partir de FONDO. "
             if has_pose else
             "No se ha adjuntado ninguna referencia POSE en este encargo: conserva exactamente toda la postura corporal de la imagen generada inmediatamente antes. No inventes movimientos ni deduzcas una postura nueva a partir de FONDO. ")
        )
        return [
            "CONTINUIDAD DE ESCENA Y POSTURA ENTRE PARTES — PRIORIDAD ABSOLUTA: la imagen generada en la parte inmediatamente anterior es la única BASE. "
            + background_rule + pose_rule
            + "Modifica únicamente las categorías y detalles asignados expresamente a esta parte. Conserva todos los rasgos y detalles de composición que ya sean correctos."
        ]

    @staticmethod
    def multi_phase_body_hair_review_line(english=False):
        """Revisa el vello corporal en cada continuación sin alterar otros rasgos."""
        if english:
            return (
                "REPEATED BODY-HAIR FINAL CHECK — REQUIRED: inspect every visible skin area from head to feet and remove any remaining body hair, fine hair, stubble, dark follicle dots or hair shadow, including underarms, shoulders, chest, abdomen, back, arms, forearms, wrists, hands, fingers, thighs, knees, calves, ankles, insteps and toes. Preserve natural skin texture, pores, marks, identity, anatomy and proportions. Do not remove scalp hair, eyebrows, eyelashes or facial hair unless facial shaving was separately selected. Do not change any other correct feature."
            )
        return (
            "REVISIÓN REPETIDA DEL VELLO CORPORAL — OBLIGATORIA: examina todas las zonas de piel visibles, de la cabeza a los pies, y elimina cualquier resto de vello corporal, pelo fino, barba de crecimiento, puntos oscuros de folículos o sombra de vello, incluidas axilas, hombros, pecho, abdomen, espalda, brazos, antebrazos, muñecas, manos, dedos, muslos, rodillas, pantorrillas, tobillos, empeines y dedos de los pies. Conserva la textura natural, poros, marcas, identidad, anatomía y proporciones. No elimines el cabello de la cabeza, cejas, pestañas ni vello facial salvo que también se haya seleccionado Afeitado. No alteres ningún otro rasgo que ya sea correcto."
        )

    def build_prompts_multi_phase(
        self,
        full_order=None,
        max_attachments=10,
        first_fixed_attachments=3,
        continuation_fixed_attachments=2,
        first_reserved_attachments=0,
        continuation_reserved_attachments=0,
    ):
        """Divide referencias contando BASE, TXT y fotos adicionales repetidas en cada envío."""
        if self.base_is_normal and self.base_description.lower() == "solo uñas":
            raise ValueError("El modo Solo uñas conserva su flujo de una sola fase.")

        if full_order is None:
            _full_prompt, full_order = self.build_prompt()
        first_part_capacity, continuation_capacity = attachment_reference_capacities(
            max_attachments=max_attachments,
            first_fixed_attachments=first_fixed_attachments,
            continuation_fixed_attachments=continuation_fixed_attachments,
            first_reserved_attachments=first_reserved_attachments,
            continuation_reserved_attachments=continuation_reserved_attachments,
        )
        total = len(full_order)
        if total <= first_part_capacity:
            prompt, order = self.build_prompt()
            actual_count = len(order) + first_fixed_attachments + first_reserved_attachments
            if actual_count > max_attachments:
                raise RuntimeError(
                    f"El envío único necesitaría {actual_count} adjuntos; el máximo es {max_attachments}."
                )
            return [(prompt, order)]

        # La capacidad se calcula descontando archivos fijos y referencias repetidas.
        # Las referencias que dirigen postura o expresión deben estar disponibles
        # desde la primera imagen intermedia. Esto incluye pose.jpg cuando se activa
        # la pose corporal y la foto elegida para las importaciones faciales.
        priority_filenames = []
        if self._pose_reference_active():
            priority_filenames.append(FILE_NAMES.get("pose"))
        else:
            moments_uses_background_pose = (
                self.selected_image_style() == "Funko"
                and getattr(self, "funko_edition", "Normal") == "Funko Pop! Moments"
                and bool(getattr(self, "funko_moments_respect_background_pose", True))
            )
            if (
                self.slots["fondo"].image is not None
                and (not (
                    self.selected_image_style() == "Funko"
                    and getattr(self, "funko_edition", "Normal") == "Funko Pop! Moments"
                ) or moments_uses_background_pose)
            ):
                priority_filenames.append(FILE_NAMES.get("fondo"))
        if self.selected_expression_imports():
            expression_source = self.expression_reference_key()
            expression_filename = FILE_NAMES.get(expression_source) if expression_source else None
            if expression_filename:
                priority_filenames.append(expression_filename)

        chunks, first_part_capacity, continuation_capacity = plan_reference_chunks(
            full_order,
            max_attachments=max_attachments,
            first_fixed_attachments=first_fixed_attachments,
            continuation_fixed_attachments=continuation_fixed_attachments,
            first_reserved_attachments=first_reserved_attachments,
            continuation_reserved_attachments=continuation_reserved_attachments,
            priority_filenames=priority_filenames,
        )
        first_part_names = {item["filename"] for item in chunks[0]}
        missing_priority = [
            filename for filename in dict.fromkeys(priority_filenames)
            if filename and any(item.get("filename") == filename for item in full_order)
            and filename not in first_part_names
        ]
        if missing_priority:
            raise RuntimeError(
                "No se pudieron incluir en la primera parte las referencias necesarias: "
                + ", ".join(missing_priority)
            )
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

            clothing_reference_names = ("ropa.jpg", "parte_arriba.jpg", "parte_abajo.jpg")
            if (
                ("ropa.jpg" in all_names and "ropa.jpg" not in keep_names)
                or (part_number > 1 and "ropa.jpg" not in all_names)
            ):
                self.clothing_var.set("Otros")
            if (
                ("parte_arriba.jpg" in all_names and "parte_arriba.jpg" not in keep_names)
                or (part_number > 1 and "parte_arriba.jpg" not in all_names)
            ):
                self.upper_clothing_var.set(UPPER_CLOTHING_TYPES[0])
            if (
                ("parte_abajo.jpg" in all_names and "parte_abajo.jpg" not in keep_names)
                or (part_number > 1 and "parte_abajo.jpg" not in all_names)
            ):
                self.lower_clothing_var.set(LOWER_CLOTHING_TYPES[0])
            has_later_clothing_reference = any(
                name in all_names and name not in keep_names for name in clothing_reference_names
            )
            if has_later_clothing_reference or (
                part_number > 1 and not any(name in all_names for name in clothing_reference_names)
            ):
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
            if (
                ("tono_piel_referencia.jpg" in all_names and "tono_piel_referencia.jpg" not in keep_names)
                or (part_number > 1 and "tono_piel_referencia.jpg" not in all_names)
            ):
                self.skin_tone_var.set(SKIN_OPTIONS[0])
                self.skin_custom_var.set("")
            if (
                ("uñas_manos.jpg" in all_names and "uñas_manos.jpg" not in keep_names)
                or (part_number > 1 and "uñas_manos.jpg" not in all_names)
            ):
                self.nail_length_var.set(AUTO)
                self.nail_shape_var.set(AUTO)
                self.nail_finish_var.set(AUTO)
            if "pose.jpg" not in keep_names and part_number > 1:
                self.pose_text.set("")
            if "fondo.jpg" not in keep_names and part_number > 1:
                self.background_text.set("")

            # Los ajustes corporales generales se aplican solo en la primera parte.
            if part_number > 1:
                self.chest_var.set(CHEST_OPTIONS[0])
                self.figure_var.set(FIGURE_OPTIONS[0])
                self.height_var.set(HEIGHT_OPTIONS[0])
                self.build_var.set(BUILD_OPTIONS[0])
                self.intensity_var.set(INTENSITY_OPTIONS[1])
                for key in ("sin_bulto", "maquillaje_natural", "sin_vello", "reducir_falda_shorts", "sin_vello_facial", "piel_suave"):
                    if key in self.check_vars:
                        self.check_vars[key].set(False)

            if expression_filename is not None and expression_filename not in keep_names:
                for key in expression_keys:
                    self.check_vars[key].set(False)
            elif part_number > 1 and expression_filename is None:
                for key in expression_keys:
                    self.check_vars[key].set(False)

        def build_part(chunk, part_number):
            keep_names = {item["filename"] for item in chunk}
            prepare_part(keep_names, part_number)
            prompt, order = self.build_prompt()
            expected = [item["filename"] for item in full_order if item["filename"] in keep_names]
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
                brief = self.prompt_style_var.get().startswith("Breve")
                if brief:
                    lines = [
                        line for line in prompt.splitlines()
                        if not line.startswith("ONE-PASS GENERATION — IMPORTANT:")
                        and not line.startswith("FINAL REVIEW AFTER THIS GENERATION — REQUIRED:")
                        and not line.startswith("SECONDARY INSPIRATION:")
                        and not line.startswith("INSPIRACIÓN SECUNDARIA:")
                    ]
                    if "pose.jpg" not in keep_names and part_number > 1:
                        lines = [line for line in lines if not line.startswith("- POSE") and not line.startswith("- NATURAL POSE")]
                    if part_number == 1:
                        lines.append(
                            "STEP 1 — INTERMEDIATE RESULT: apply only the changes and reference photographs included "
                            "in this part. Return one complete photorealistic image. This image becomes the BASE "
                            "for Part 2; do not apply changes whose references are reserved for later parts."
                        )
                    else:
                        lines = [
                            line.replace("mono.jpg", f"image 1 (the result generated in Part {part_number - 1})")
                                .replace("original.jpg", f"image 1 (the result generated in Part {part_number - 1})")
                            for line in lines if not line.startswith("FOTO BASE:")
                        ]
                        lines.insert(0,
                            f"TEXT {part_number + 1} — CONTINUATION OF THE SAME TASK. MANDATORY PREVIOUS-IMAGE REVIEW — before applying any new change, inspect the image generated in Part {part_number - 1}. Identify what is already correct, what must be preserved and whether any genuine inconsistency needs correction. Do not alter correct elements. "
                            f"PART {part_number} — CONTINUE FROM PART {part_number - 1}. Use your own most recently "
                            f"generated final image from Part {part_number - 1} in this same conversation as the ONLY BASE. "
                            "The attached files in this request are only the additional references for this part, not the BASE. "
                            "Preserve the same identity, face, body proportions and all successful previous changes. "
                            "Apply only the instructions and references included in this part. Do not recreate the person "
                            "from scratch or substitute an attached reference for the previous result."
                        )
                        lines.append(
                            f"EXECUTE PART {part_number}: edit the previous part's generated image using only the references "
                            "attached for this part. Preserve all prior successful changes and return one image. "
                            "If the previous result is unavailable in this conversation, ask for it; never use the original photo instead."
                        )
                else:
                    lines = [
                        line for line in prompt.splitlines()
                        if not line.startswith("ORDEN DIRECTA:")
                        and not line.startswith("GENERACIÓN ÚNICA:")
                        and not line.startswith("EJECUCIÓN Y ENTREGA:")
                        and not line.startswith("REVISIÓN FINAL OBLIGATORIA DESPUÉS DE ESTA GENERACIÓN:")
                        and not line.startswith("SECONDARY INSPIRATION:")
                        and not line.startswith("INSPIRACIÓN SECUNDARIA:")
                    ]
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
                            f"Utiliza TU PROPIA ÚLTIMA IMAGEN FINAL GENERADA EN LA PARTE {part_number - 1} de esta misma "
                            "conversación como ÚNICA FOTO BASE. Las imágenes adjuntas en esta solicitud son solo las "
                            "referencias adicionales de esta parte, no la FOTO BASE. Conserva la misma identidad, rostro, "
                            "proporciones y todos los cambios correctos de las partes anteriores. Aplica únicamente las "
                            "instrucciones y referencias de esta parte; no reconstruyas a la persona desde cero ni sustituyas "
                            "el resultado anterior por una referencia adjunta."
                        )
                        lines.append(
                            f"EJECUTA LA PARTE {part_number}: edita la imagen generada en la parte anterior utilizando "
                            "únicamente las referencias adjuntas de esta parte. Conserva todos los cambios previos y "
                            "devuelve únicamente UNA imagen final independiente, con una sola escena continua a pantalla completa; no hagas collage, tríptico, díptico, hoja de contactos, montaje ni paneles con varias fotos. Si falta el resultado anterior en esta conversación, solicítalo; "
                            "nunca lo sustituyas por la fotografía original."
                        )
                if 1 < part_number < len(chunks):
                    if brief:
                        lines.append(
                            f"INTERMEDIATE RESULT FOR THE NEXT PART: this image will become the only BASE "
                            f"for Part {part_number + 1}. Apply only this part's instructions; do not apply "
                            "changes whose references are reserved for later parts."
                        )
                    else:
                        lines.append(
                            f"RESULTADO INTERMEDIO PARA LA SIGUIENTE PARTE: esta imagen será la única FOTO BASE "
                            f"de la parte {part_number + 1}. Aplica únicamente las instrucciones de esta parte; "
                            "no adelantes cambios cuyas referencias se han reservado para partes posteriores."
                        )
                language = (
                    "en" if (
                        prompt.startswith("ONE-PASS")
                        or prompt.startswith("Edit the FIRST image")
                        or "MY OWN PHOTO" in prompt
                        or "BASE IDENTITY" in prompt
                    ) else "es"
                )
                lines.append(
                    multi_phase_flow_instruction(part_number, len(chunks), language=language)
                )
                lines.append(self.final_generation_review_line(brief))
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

        return parts

    # ------------------------------------------------------------------
    # MENSAJE BREVE (en inglés): mismas instrucciones, mucho menos texto
    def _en(self, table, value):
        return table.get(value, "") if value and value != AUTO else ""

    def closing_lines_en(self, base_w, base_h):
        return [
            ("ONE-PASS GENERATION — IMPORTANT: use the BASE photo and ALL attached category references together in this single editing request. Apply all selected changes at once and return exactly ONE final image. Do not split the task into Part 1/Part 2, do not create an intermediate image and do not ask for a second turn." if self.image_style_enabled() else "ONE-PASS GENERATION — IMPORTANT: use the BASE photo and ALL attached category references together in this single editing request. Apply all selected changes at once and return exactly ONE final photograph. Do not split the task into Part 1/Part 2, do not create an intermediate image and do not ask for a second turn."),
            (self.image_style_line_en() if self.image_style_enabled() else "Output a single highly photorealistic, natural-looking edited photograph, not an illustration or beauty-filtered image."),
            ("" if self.image_style_enabled() else "Preserve realistic skin texture, natural facial asymmetry, believable anatomy, material behavior, reflections, shadows and camera perspective. Avoid plastic-looking skin, excessive retouching, artificial proportions, oversharpening and CGI appearance."),
            self.output_framing_line_en(base_w, base_h),
            "EXECUTE THE EDIT NOW: use the image generation/editing tool on the attached files and return the actual finished image. Do not offer to write or optimize another prompt. If the attachments are missing or inaccessible, explicitly ask the user to attach the listed image files; do not pretend to have them.",
        ]

    def adjustment_lines_en(self):
        out = []
        sizes = {
            "Reducidos": "a modest bust volume, below average for this person's own build and chest frame",
            "En la media": "an average, natural bust volume proportionate to this person's own build and chest frame",
            "Por encima de la media": "a fuller bust volume, above average for this person's own build and chest frame",
            # Backward compatibility with previously saved designs.
            "Pequeño": "a modest bust volume, below average for this person's own build and chest frame",
            "Mediano": "an average, natural bust volume proportionate to this person's own build and chest frame",
            "Grande": "a fuller bust volume, above average for this person's own build and chest frame",
        }
        chest = self.chest_var.get()
        if chest in sizes:
            out.append(f"- BUST: adjust bust volume only to {sizes[chest]}. Do not assign or infer a bra cup size; keep anatomy realistic and naturally integrated under clothing.")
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
            or (self.check_vars.get("reducir_falda_shorts") is not None and self.check_vars["reducir_falda_shorts"].get() and getattr(self, "lower_clothing_var", None) is not None and self.lower_clothing_var.get() in ("Falda", "Shorts", "Pantalón corto"))
        )
        v = self.check_vars
        if v["sin_vello_facial"].get():
            out.append("- COMPLETE FACIAL SHAVE: completely remove facial hair from the beard area, moustache, goatee, chin, cheeks, jawline and sideburns. Do not merely remove visible hair: also eliminate grey, bluish or dark beard shadow, follicle dots and any texture or tone suggesting freshly shaved stubble. Leave only these facial-hair growth areas clean, smooth and even, with a natural skin tone and a delicately softened/feminized appearance, without changing the person’s identity, facial shape or structure. Do not smooth or retouch the rest of the face.")
        if v["sin_bulto"].get():
            out.append("- SILHOUETTE: make the groin area under the clothing look smooth and flat, with no visible bulge.")
        if v["sin_vello"].get():
            out.append("- COMPLETE VISIBLE BODY-HAIR REMOVAL: inspect the entire BASE person from head to toe and completely remove body hair from EVERY area of skin exposed in the final image, without omissions: underarms, shoulders, chest, abdomen, back, upper arms, forearms, wrists, hands, fingers, thighs, knees, calves, ankles, insteps and toes, plus every other exposed skin area. Check EVERY area individually before delivery: no residual hair, fine body hair, dark follicle dots or visible hair shadow may remain. Correct every missed patch. Preserve anatomy, proportions, natural skin tone and skin texture; do not erase pores or imperfections. Do not remove scalp hair, eyebrows or eyelashes, or facial hair unless Complete Facial Shave is also selected.")
        if v["piel_suave"].get():
            out.append("- SKIN: after body-hair removal (if selected), apply light, selective surface softening without erasing realistic texture or the skin’s natural structure. Preserve anatomical folds appropriate to the pose (especially at knees, elbows and joints), subtle veins, small irregularities and natural tonal variation. Do not turn the legs, arms or abdomen into uniformly smooth, artificial render-like surfaces.")
        else:
            out.append("- NATURAL SKIN TEXTURE: when skin softening is not selected, preserve the BASE skin's natural pores, minor imperfections, real tonal variation and natural sheen. Do not apply automatic beauty smoothing or plastic skin")
        if v["maquillaje_natural"].get() and not getattr(self, "makeup_references", []):
            out.append("- NATURAL FEMININE MAKEUP: apply subtle everyday feminine makeup with a light realistic complexion, a touch of soft blush, gently defined eyes and brows, and a natural lip tint. Keep it understated and preserve realistic skin texture.")
        lower_garment = getattr(self, "lower_clothing_var", None)
        lower_garment = lower_garment.get() if lower_garment is not None else ""
        if v.get("reducir_falda_shorts") and v["reducir_falda_shorts"].get() and lower_garment in ("Falda", "Shorts", "Pantalón corto"):
            out.append("- SKIRT / SHORTS REDUCTION: slightly shorten the selected skirt or shorts ONLY at the bottom hem while preserving the original design, fabric, waistband, fit and natural proportions. If the selected lower garment is a skirt, it MUST remain one continuous single-piece skirt: never add a center seam, crotch division, split panel, shorts or trousers, regardless of bent, spread or raised legs in the pose reference. Do not apply to long trousers or other garments.")
        crop_var = getattr(self, "crop_mode_var", None)
        if crop_var is not None and crop_var.get() and getattr(self, "upper_clothing_var", None) is not None and self.upper_clothing_var.get() in ("Camiseta", "Top", "Sudadera"):
            out.append("- CROP MODE: turn the selected T-shirt, top or sweatshirt into a cropped version by shortening ONLY its bottom hem so it ends above the waist, with a believable garment edge. Preserve the exact original neckline, shoulder cut, sleeves, straps and coverage from the upper-garment reference. NEVER remove sleeves or straps or convert it into a strapless top, bandeau or tank top to imitate the pose. If the BASE navel is visible, preserve its exact appearance and location; if the BASE has a navel piercing, integrate it naturally in the same location. Do not invent a piercing if it is absent from the BASE or not requested.")
        if has_body_adjustments:
            level = {
                "Ligera": "light, small and discreet",
                "Normal": "clearly visible while remaining natural",
                "Fuerte": "strong and very noticeable",
            }.get(self.intensity_var.get(), "moderate")
            out.append(f"Apply all selected body adjustments with {level} intensity, without distorting the anatomy.")
        return out

    def build_prompt_nails(self):
        """Construye el único prompt en castellano para el modo Solo uñas."""
        base = self.slots["base"].image
        base_filename = "original.jpg"
        order = []
        lines = [
            "ORDEN DIRECTA: edita ahora la fotografía BASE y las referencias adjuntas en una sola generación. Devuelve exactamente una única imagen final, con una sola escena continua. No hagas collage, paneles, versiones alternativas ni resultados intermedios. No redactes otro prompt ni expliques cómo hacerlo: realiza la edición con la herramienta de imágenes disponible.",
            f"FOTOGRAFÍA BASE: {base_filename} es la imagen original que debes editar directamente. Puede ser cualquier tipo de fotografía: cuerpo entero, medio cuerpo, primer plano, manos, pies o una escena en la que solo algunas uñas sean visibles. No presupongas que es un primer plano de manos.",
            "MODO SOLO UÑAS — ALCANCE EXCLUSIVO: modifica únicamente las uñas de las manos y/o de los pies que estén visibles de forma natural en la fotografía BASE. No cambies ninguna otra característica ni parte de la imagen.",
            "CONSERVACIÓN ABSOLUTA DE LA BASE: conserva exactamente la identidad, rostro, cuerpo, anatomía, manos, dedos, pies, dedos de los pies, piel, pose, ropa, accesorios, objetos, fondo, encuadre, perspectiva, punto de vista e iluminación. No inventes, añadas, reconstruyas, muevas ni hagas aparecer manos, pies o dedos ocultos. No cambies la pose, la ropa ni el recorte para mostrar uñas que no se ven. No alteres las uñas que no sean objeto de un cambio seleccionado.",
            "FUENTES INDEPENDIENTES: las uñas de las manos y las uñas de los pies son dos categorías separadas. Cada una utiliza exclusivamente su propia referencia si está adjunta. Nunca transfieras el diseño, color, forma, acabado ni ningún detalle de una categoría a la otra. Las referencias aportan únicamente el diseño de uñas correspondiente; nunca copies de ellas manos, pies, dedos, piel, anatomía, identidad ni pose.",
        ];
        lines.extend(self.nail_skin_source_lines(english=False));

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

        if self.image_style_enabled():
            # Las instrucciones de estilos visuales se conservan deliberadamente en inglés.
            lines.append(self.image_style_line_en());
        else:
            lines.append(
                "REALISMO FOTOGRÁFICO: conserva la textura real de la piel, los poros visibles cuando la resolución lo permita, las variaciones naturales de tono, el vello fino y las pequeñas imperfecciones. Integra el esmalte y la decoración sobre la curvatura real de cada uña, con bordes naturales, reflejos, brillos y sombras coherentes con la iluminación de la escena. Evita el efecto pegatina, los bordes recortados, la piel plástica, los filtros de belleza y el suavizado artificial. Mantén los detalles nítidos."
            );

        extra = self.extra.get("1.0", "end").strip();
        if extra:
            lines.append(f"INSTRUCCIONES ADICIONALES DEL USUARIO: {extra}");

        lines.append(
            "COMPROBACIÓN FINAL OBLIGATORIA DE ANATOMÍA Y UÑAS: revisa por separado la mano izquierda, la mano derecha, el pie izquierdo y el pie derecho. Cuando estén visibles, comprueba los diez dedos de las manos y los diez dedos de los pies, con anatomía natural y sin omitir, duplicar, fusionar ni deformar ningún dedo. No inventes ni hagas visibles partes ocultas por la pose, el encuadre o el calzado. Examina individualmente cada uña que se vea de forma natural. La longitud, forma y acabado seleccionados se aplican exclusivamente a las uñas de las manos. Si existe referencia de uñas de pies, comprueba una por una que el color y el acabado coincidan en ambos pies. Corrige cualquier diferencia real antes de entregar la imagen y conserva todo lo que ya esté correcto."
        );
        lines.append(
            "ENTREGA: devuelve únicamente la fotografía editada final, en una sola imagen. Si no puedes acceder a alguna fotografía adjunta, indícalo claramente y solicita que se adjunte; nunca finjas haberla recibido."
        );
        return "\n\n".join(lines), order;

    def build_prompt_brief(self):
        """Mensaje corto con la estructura del que funcionó: misma información, menos reglas."""
        if self.base_is_normal and self.base_description.lower() == "solo uñas":
            return self.build_prompt_nails()
        base = self.slots["base"].image
        base_w, base_h = base.size
        hand = self.base_is_normal and self.base_description.lower() == "solo uñas"
        base_filename = "original.jpg" if self.base_is_normal else "mono.jpg"
        order = []
        selected_expressions = [] if hand else self.selected_expression_imports()
        expression_source = self.expression_reference_key() if selected_expressions else None

        def ref(key_or_name, label, image):
            order.append({"filename": key_or_name, "label": label, "image": image})
            number = len(order) + 1
            # Inserta el análisis facial junto a la referencia concreta que lo aporta.
            if (
                selected_expressions
                and expression_source
                and key_or_name == FILE_NAMES.get(expression_source)
            ):
                lines.extend(self.expression_import_lines_en(
                    number, key_or_name, selected_expressions
                ))
            return number

        extra = self.extra.get("1.0", "end").strip()
        moments_mode = (
            self.selected_image_style() == "Funko"
            and getattr(self, "funko_edition", "Normal") == "Funko Pop! Moments"
        )
        respect_background_pose = bool(getattr(self, "funko_moments_respect_background_pose", True))
        lines = []

        # ---- Modo exclusivo de uñas: cualquier fotografía BASE y dos referencias independientes
        if hand:
            lines.append(
                f"Edit the FIRST image ({base_filename}) directly. It may be ANY original photograph, "
                "not necessarily a close-up of a hand. Preserve the exact scene, person, identity, "
                "anatomy, pose, framing, clothing, background, perspective and lighting. Modify ONLY "
                "the fingernails and/or toenails that are naturally visible in the BASE photo. "
                "Never invent, add, reconstruct, reveal or reposition hands, feet or toes; never change "
                "the pose or crop to expose hidden nails."
            )
            lines.extend(self.nail_skin_source_lines(english=True))
            if self.slots["unas_manos"].image is not None:
                n = ref(FILE_NAMES["unas_manos"], NAMES["unas_manos"], self.slots["unas_manos"].image)
                lines.append(
                    f"- FINGERNAILS: reproduce the exact design from image {n} ({FILE_NAMES['unas_manos']}): "
                    "each nail's individual color, pattern, artwork, lines, decoration, placement, finish, "
                    "texture and visible small details. Do not simplify, omit, rearrange, mirror, invent "
                    "or reinterpret the design. Do not copy the reference hand, fingers or skin."
                )
            else:
                lines.append("- FINGERNAILS: use the BASE fingernails as the source. If no hand-nail selector is active, preserve them unchanged; otherwise modify only the selected attributes and preserve every other original detail.")
            if self.slots["unas_pies"].image is not None:
                n = ref(FILE_NAMES["unas_pies"], NAMES["unas_pies"], self.slots["unas_pies"].image)
                lines.append(
                    f"- TOENAILS: reproduce the exact separate design from image {n} ({FILE_NAMES['unas_pies']}): "
                    "each nail's individual color, pattern, artwork, lines, decoration, placement, finish, "
                    "texture and visible small details. Do not simplify, omit, rearrange, mirror, invent "
                    "or reinterpret it. Match the selected reference color faithfully on every visible toenail, "
                    "with the same hue, saturation, brightness and finish on the LEFT and RIGHT feet. "
                    "Inspect each foot separately and do not leave one foot paler, duller or differently colored. "
                    "Do not copy the reference feet, toes or skin, and never transfer the fingernail design "
                    "to the toenails or vice versa."
                )
            else:
                lines.append("- TOENAILS: do not create a new design; preserve the BASE toenails unchanged, including their original color.")
            bits = [b for b in (
                self.nail_length_prompt_en(),
                f"shape: {self._en(NAIL_SHAPE_EN, self.nail_shape_var.get())}" if self._en(NAIL_SHAPE_EN, self.nail_shape_var.get()) else "",
                f"finish: {self._en(NAIL_FINISH_EN, self.nail_finish_var.get())}" if self._en(NAIL_FINISH_EN, self.nail_finish_var.get()) else "",
            ) if b]
            if bits:
                lines.append(f"- HAND NAIL SETTINGS ONLY (do not override the feet reference): combine the selected settings and modify only these attributes: {', '.join(bits)}. Preserve all other nail attributes from the hand-nail reference if attached; otherwise preserve them from BASE.")
            if self.image_style_enabled():
                lines.append(self.image_style_line_en())
            else:
                lines.append(
                    "PHOTOGRAPHIC REALISM: retain natural skin texture, visible pores and subtle tone variations; "
                    "preserve fine hair and small natural imperfections. Integrate polish and nail art onto each "
                    "curved nail surface with natural edges, realistic reflections, soft shadows and lighting "
                    "consistent with the original environment. No sticker effect, cut-out edges, plastic skin, "
                    "beauty filter or artificial over-smoothing. Keep details sharp; do not add artificial motion blur."
                )
            lines.extend(self.fidelity_lines_en())
            if extra:
                lines.append(f"Additional instructions from the user: {extra}")
            lines.append(
                "FINAL 20-DIGIT ANATOMY AND NAIL CHECK: verify the ten fingers and ten toes as separate anatomical digits. "
                "Check LEFT HAND, RIGHT HAND, LEFT FOOT and RIGHT FOOT independently. Do not omit, duplicate, fuse or deform "
                "digits; do not invent or expose parts hidden by the original pose, framing or footwear. Inspect every naturally "
                "visible nail individually. Hand length/shape/finish settings apply ONLY to fingernails. If a toenail reference "
                "is attached, its exact color must match across both feet, nail by nail; correct any pale, dull or mismatched nail. "
                "Recheck the complete result before delivery."
            )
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
        tone_changes = tone in SKIN_TONE_DESCRIPTIONS
        if tone_changes:
            lines.append("Preserve the person's identity and body proportions except for selected adjustments. Change skin tone only as explicitly selected.")
        else:
            lines.append("Preserve the person's identity, natural skin tone and body proportions except for explicitly selected adjustments.")
        lines.append("Only change what is listed below.")
        lines.append("BASE IDENTITY: preserve the same recognizable person, facial features, expression and natural anatomy. Use references only for the visual changes requested.")
        if bool(getattr(self, "base_import_people_var", None) and self.base_import_people_var.get()):
            lines.append("BASE PHOTO — IMPORT ADDITIONAL PEOPLE: before editing, inspect the entire BASE image and distinguish the main person being edited from any other people. Keep each additional person who is actually present, in their original location, scale, pose, clothing, appearance and relationship to the scene. Do not merge people, duplicate them or mistake a secondary person for the BASE identity. Adapt only unavoidable lighting and physical integration; do not invent extra people.")
        else:
            lines.append("BASE PHOTO — DO NOT IMPORT ADDITIONAL PEOPLE: inspect the entire BASE image, identify the main person being edited, and remove any other people from the composition. Reconstruct the areas they occupied naturally from the surrounding scene. Keep the main BASE person and their identity unchanged; do not create replacement people or duplicates.")
        lines.append("ANATOMY PRIORITY: preserve the BASE person's natural anatomy, body shape and proportions unless a specific body change is explicitly selected in the app. Apply every selected anatomical adjustment accurately; never flatten, reduce, enlarge, masculinize or otherwise alter an unselected feature. Fit the clothing to the resulting anatomy, not the other way around.")
        lines.append("PHONE OBSTRUCTION: if a mobile phone in the BASE photo covers any part of the face, remove only the phone and naturally reconstruct the hidden facial area from the visible features. Preserve identity, proportions and expression. If it does not cover the face, leave it unchanged.")
        if adj:
            lines.append("SELECTED APP SETTINGS: apply every enabled option and body adjustment at its chosen intensity. These explicit settings take priority over conflicting proportions in references; preserve all unselected characteristics from the BASE photo.")
        if self.image_style_enabled():
            lines.append(self.image_style_line_en())
        else:
            lines.append(
                "PHOTOGRAPHIC REALISM — APPLY TO THE ENTIRE COMPOSITION: the final result must look like an authentic, "
                "spontaneous camera photograph (smartphone or DSLR), not an AI-polished render, beauty-filter image or "
                "catalogue-perfect composite. Preserve natural skin texture with visible pores when resolution allows, "
                "subtle uneven tone, fine body hair and minor real-life imperfections; retain believable hair texture, "
                "individual loose strands and slight natural irregularity. Keep fabrics, seams, hair, hands, fingers, "
                "nails, feet and all small details with organic edges and material-specific texture. Integrate every edit "
                "with the BASE scene's actual perspective, scale, ambient light, reflections, soft shadows and exposure. "
                "Allow subtle natural camera grain only when appropriate; avoid excessive sharpening, plastic skin, "
                "uniform smoothing, artificial symmetry, sticker-like details, cut-out edges and synthetic gloss. "
                "Do not add motion blur or reduce detail unless it is genuinely present in the BASE photograph."
            )
        lines.extend(self.fidelity_lines_en())
        if (self.slots["ropa"].image is not None or self.slots["parte_arriba"].image is not None
                or (self.slots["parte_abajo"].image is not None and not self.bare_legs_requested())):
            lines.append("GARMENT FIDELITY: reproduce the visible cut, fit, colors, material and construction of the selected clothing references. Keep unclear or hidden details simple rather than guessing.")
        if self.accessories or self.tattoos:
            lines.append("ACCESSORY FIDELITY: reproduce only the selected items, in their specified locations and realistic scale.")
        if self.accessories:
            lines.append("ACCESSORY VISIBILITY: show each selected accessory only when its exact location is naturally visible in the final pose and framing. If clothing, hair, the pose or the crop hides it, omit it. Never change the person's pose, clothing, anatomy or framing merely to reveal an accessory.")
        if (not moments_mode or not respect_background_pose) and (self.slots["pose"].image is not None or self.pose_text.get().strip() or self.bare_legs_requested()):
            lines.append("NATURAL PHYSICAL INTEGRATION: adapt the selected pose and clothing to the BASE person's real anatomy and balance.")
        if moments_mode and not respect_background_pose and self.slots["pose"].image is None and not pose_text:
            lines.append("MOMENTS POSE — NO: do not copy the background person's posture. Keep the Funko at that person's exact location, and use the pose already specified in the user's other Cambiador instructions; if no specific pose is supplied, use a natural stable Funko pose without moving the figure.")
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
        if self.bare_legs_requested() and self.slots["ropa"].image is not None:
            n = ref(FILE_NAMES["ropa"], NAMES["ropa"], self.slots["ropa"].image)
            if self.clothing_var.get() == "Body":
                text = f"- GENERAL CLOTHING — BODY: use image {n} ({FILE_NAMES['ropa']}) as the complete outfit reference. Describe it as a one-piece athletic bodysuit only when that genuinely matches the visible garment. Preserve its exact cut, fabric, texture, neckline, straps, fit, opacity, finish and coverage; do not turn it into a dress, tunic, jumpsuit, costume or cosplay. Leave the legs uncovered from the garment's actual edge, without adding trousers, leggings, tights or other lower-body covering. Do not copy the reference person's identity or background."
            else:
                text = f"- GENERAL CLOTHING — SWIMWEAR: use image {n} ({FILE_NAMES['ropa']}) as the exact swimwear reference. If the visible garment is a bikini, identify and preserve it unequivocally as a two-piece beach/pool swimsuit, regardless of the scene, pose, setting or activity. It is NOT panties, briefs, underwear, lingerie or a spa/depilation outfit; never reinterpret or replace the bikini bottom as ordinary underwear. Preserve the actual bikini design, top and bottom, cut, coverage, colors, fabric, fit, straps, ties, seams and details. If the reference is a one-piece swimsuit, keep it one-piece. Leave the legs uncovered from the garment's actual edge, without adding trousers, leggings, tights or other lower-body covering. Do not copy the reference person's identity or background."
            if bits:
                text += f" Selected garment details: {', '.join(bits)}."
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
            upper_type_label = self.upper_clothing_var.get()
            upper_line = f"- UPPER-BODY CLOTHING: use image {n} ({FILE_NAMES['parte_arriba']}) only for the upper garment ({upper_type_label}). Reproduce its visible cut, neckline, sleeves or straps, length, fit, color, fabric, texture and details. Treat Body as an ordinary upper-body garment, without the special general-clothing Body rule or bare-leg instructions."
            lines.append(upper_line)
        if has_upper and not has_lower and not self.bare_legs_requested():
            lines.append("- LOWER-BODY CLOTHING WITHOUT ITS OWN REFERENCE: preserve exactly the lower garment worn by the BASE person, including cut, length, fit, color, fabric and details. Do not invent a neutral garment or borrow one from another reference.")
        if self.bare_legs_requested():
            if self.clothing_var.get() == "Body":
                lines.append("- GENERAL BODY OUTFIT COMPOSITION: reproduce the ROPA GENERAL Body reference faithfully as a one-piece athletic bodysuit only when the visible design supports that classification. Preserve its exact design, color, fabric, cut, neckline, straps, fit, finishes and actual coverage. Leave the legs uncovered from the garment's actual edge; do not add lower-body clothing.")
            else:
                lines.append("- GENERAL SWIMWEAR OUTFIT COMPOSITION: reproduce the ROPA GENERAL swimwear reference faithfully. If it is a bikini, keep it a bikini swimsuit for beach/pool use, not panties, briefs, underwear, lingerie or a spa/depilation outfit, whatever the scene or activity. Preserve its exact design and actual coverage. Leave the legs uncovered from the garment's actual edge; do not add lower-body clothing.")
            lines.append("Preserve the BASE person's identity, silhouette and proportions except for explicitly selected adjustments. Keep the composition natural and balanced, and preserve footwear and all other elements specified by their respective references.")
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
            text = "- HAIRSTYLE: use the BASE person's own hair as the source and modify only the explicitly selected attributes."
        else:
            text = ""
        if text:
            if color_en:
                text += f" Hair color: {color_en}. Hair color changes must affect only color, never hairstyle structure, cut, length, volume, parting, direction or arrangement."
            if bits:
                text += f" Combine all selected settings and override only their matching attributes: {', '.join(bits)}. Preserve every other detail from the hairstyle reference when one is attached; otherwise preserve it exactly from BASE."
            elif self.slots["peinado"].image is not None and not color_en:
                text += " Use the attached hairstyle reference for its visible hair attributes, while preserving BASE identity and all non-hair features."
            lines.append(text)

        # Uñas
        bits = [b for b in (
            self.nail_length_prompt_en(),
            f"shape: {self._en(NAIL_SHAPE_EN, self.nail_shape_var.get())}" if self._en(NAIL_SHAPE_EN, self.nail_shape_var.get()) else "",
            f"finish: {self._en(NAIL_FINISH_EN, self.nail_finish_var.get())}" if self._en(NAIL_FINISH_EN, self.nail_finish_var.get()) else "",
        ) if b]
        gloves_selected = any(item.get("kind") == "Guantes" for item in self.accessories)
        preserve_hand_nails = bool(getattr(self, "keep_hand_nails_var", None) and self.keep_hand_nails_var.get())
        preserve_foot_nails = bool(getattr(self, "keep_foot_nails_var", None) and self.keep_foot_nails_var.get())
        if not preserve_hand_nails and self.slots["unas_manos"].image is None and not gloves_selected:
            if bits:
                lines.append("- FINGERNAILS WITHOUT DEDICATED REFERENCE: use the BASE fingernails as the source. Apply only the selected length, shape and/or finish settings; preserve the BASE color, polish, pattern, decoration and every other nail detail that has not been explicitly selected for change. Never borrow nail designs from another category.")
            else:
                lines.append("- FINGERNAILS WITHOUT DEDICATED REFERENCE: preserve the BASE person's own fingernails exactly. Never borrow nail designs from hair, clothing, footwear, accessories or any other reference.")
        if preserve_hand_nails:
            lines.append("- FINGERNAILS: preserve the BASE person's original fingernails exactly. Do not modify their length, shape, color, polish, art, texture or details; do not use any hand-nail reference.")
        elif self.slots["unas_manos"].image is not None and not gloves_selected:
            n = ref(FILE_NAMES["unas_manos"], NAMES["unas_manos"], self.slots["unas_manos"].image)
            text = f"- FINGERNAILS: apply the design (shape, length, color, pattern) shown in image {n} ({FILE_NAMES['unas_manos']}) to the person's fingernails only, if visible."
            if bits:
                text += f" Combine all selected settings and override only their matching attributes: {', '.join(bits)}. Preserve every other detail from the nail reference."
            lines.append(text)
        elif bits and not gloves_selected:
            lines.append(f"- FINGERNAILS: use the BASE person's own nails and modify only these selected attributes: {', '.join(bits)}. Preserve their original color, pattern, decoration and every other attribute not selected for change (only if visible).")
        if preserve_foot_nails:
            lines.append("- TOENAILS: preserve the BASE person's original toenails exactly. Do not modify their length, shape, color, polish, art, texture or details; do not use any foot-nail reference.")
        elif self.slots["unas_pies"].image is not None:
            n = ref(FILE_NAMES["unas_pies"], NAMES["unas_pies"], self.slots["unas_pies"].image)
            lines.append(f"- TOENAILS: use image {n} ({FILE_NAMES['unas_pies']}) only as the toenail design reference, if visible. Reproduce its chosen color faithfully on every visible toenail of BOTH feet, checking the left and right foot separately for identical color, saturation, brightness and finish. Preserve the BASE person's natural toenail length, size and shape exactly; do not lengthen, extend, reshape or otherwise alter the toenails. Hand-nail length, shape and finish modifiers NEVER apply to toenails. Do not transfer this design to fingernails or other areas.")
        lines.append("FOOTWEAR PRIORITY: the selected footwear takes precedence over toenail styling. If shoes cover the toes, keep the shoes on and do not expose, uncover or reshape the feet to show toenails. Apply toenail details only to toes that are naturally visible. When a foot-nail reference is attached, match its color on every naturally visible toenail of both feet; inspect left and right separately and correct any mismatch. The hand-nail length, shape and finish modifiers never apply to feet.")

        # Fondo y pose
        bg_text = self.background_text.get().strip()
        moments_mode = (
            self.selected_image_style() == "Funko"
            and getattr(self, "funko_edition", "Normal") == "Funko Pop! Moments"
        )
        respect_background_pose = bool(getattr(self, "funko_moments_respect_background_pose", True))
        if self.slots["fondo"].image is not None:
            n = ref(FILE_NAMES["fondo"], NAMES["fondo"], self.slots["fondo"].image)
            if moments_mode:
                text = f"- MOMENTS BACKGROUND: use image {n} ({FILE_NAMES['fondo']}) as the actual diorama scene. Remove any real person in it completely, reconstruct the hidden background naturally and replace that person with the Funko at the exact same location, scale and spatial relationship to the scene. Do not leave traces or add other people."
            else:
                text = f"- BACKGROUND: inspect image {n} ({FILE_NAMES['fondo']}) and use its environment: room/location, walls, floor, furniture, objects, colors, layout, perspective, camera viewpoint and lighting. Recreate the scene faithfully. The scene-integration rules below determine whether people and aesthetic details are retained."
            if bg_text:
                text += f" Also follow this description: {bg_text}."
            lines.append(text)
        elif bg_text and not moments_mode:
            lines.append(f"- BACKGROUND: place the person in this setting: {bg_text}. Adjust the lighting, shadows and color on the person so it looks natural and photorealistic.")
        pose_text = self.pose_text.get().strip()
        if (not moments_mode or not respect_background_pose) and self._pose_reference_active():
            n = ref(FILE_NAMES["pose"], NAMES["pose"], self.slots["pose"].image)
            if self.slots["fondo"].image is not None:
                text = f"- POSE — BODY POSTURE ONLY: use image {n} ({FILE_NAMES['pose']}) for the exact body posture, torso, arms, hands, legs, feet and head direction. Adapt it naturally to the furniture, supports and perspective of fondo.jpg. Do not copy pose.jpg's background, framing, scale or camera distance; fondo.jpg controls the scene composition."
            else:
                text = f"- POSE — STRICT REFERENCE MATCH: use image {n} ({FILE_NAMES['pose']}) for the exact body position, orientation, torso, weight distribution, arms, hands, legs, feet and head angle. Preserve its position in frame, scale, camera distance, crop and composition. Do not mirror or reinterpret it, and do not copy the reference person's identity, face, body shape, clothing or background"
            if pose_text:
                text += f" Also follow this description: {pose_text}."
            if moments_mode:
                lines.append(text + " For Funko Pop! Moments, use this image only for body posture. Ignore the reference person's location, scale, camera distance, framing and composition; the background person's exact location in fondo.jpg is always authoritative.")
            else:
                lines.append(text + " Use that image only as a pose reference: do not copy that person's face, body, clothes or background.")
        elif pose_text and (not moments_mode or not respect_background_pose):
            lines.append(f"- POSE: change the person's pose to this: {pose_text}.")
        if self.slots["calzado"].image is not None:
            n = ref(FILE_NAMES["calzado"], NAMES["calzado"], self.slots["calzado"].image)
            lines.append(f"- SHOES: inspect image {n} ({FILE_NAMES['calzado']}) and take ONLY the footwear design: shoe/sandal type, color, material, straps, heel/sole, buckles and visible details. Fit it correctly to the BASE person's feet and pose; do not copy anything else from the reference.")
        for item in getattr(self, "makeup_references", []):
            n = ref(item["filename"], f'makeup reference · {item["category"]}', item["image"])
            lines.append(
                f"- MAKEUP — {item['category'].upper()}: use image {n} ({item['filename']}) exclusively for this category. "
                + self.makeup_reference_instruction_en(item["category"])
                + " If this reference contains a cosmetic face mask, clay, cream, gel or facial treatment, extract ONLY the cosmetic material and apply it as a surface layer directly onto the BASE person's exact face; ignore the reference face and identity. Preserve the BASE person's exact facial identity, anatomy, natural skin tone, proportions and glasses; adapt cosmetics to the BASE face without reshaping any feature. Do not copy the reference person's face or identity."
            )

        # Accesorios y tatuajes son categorías independientes.
        bracelet_positions = []
        for item in self.accessories:
            n = ref(item["filename"], f'{item["kind"]}: {item["label"]}', item["image"])
            lines.append(self._accessory_prompt_en(item, n))
            if item.get("kind") == "Pulseras":
                bracelet_positions.append(
                    f"image {n} ({item['filename']}): {item.get('location', '').strip() or 'position unspecified'}"
                )
        if bracelet_positions:
            lines.append(
                "BRACELET DISTRIBUTION — COORDINATE ALL SELECTED BRACELETS TOGETHER: "
                + "; ".join(bracelet_positions)
                + ". Treat this list as one combined placement map. First identify the model's own left and right "
                "wrists, then place EACH referenced bracelet only on its assigned wrist. Different references "
                "assigned to opposite wrists must remain on opposite wrists; never gather all bracelets on one "
                "wrist, swap their sides, merge their designs or duplicate them. 'Left' and 'right' always mean "
                "the person's own anatomical sides, not the viewer's."
            )
        for item in self.tattoos:
            n = ref(item["filename"], f'tattoo reference · {item.get("location") or "location not specified"}', item["image"])
            location = item.get("location", "").strip()
            if location:
                lines.append(f'- TATUAJE: utiliza la imagen {n} ({item["filename"]}) exclusivamente como referencia del diseño. Insértalo directamente sobre la piel de la persona de la fotografía BASE, únicamente en la ubicación elegida por el usuario ({location}). Adapta la integración de forma natural a esa parte del cuerpo, su superficie, anatomía, curvatura, perspectiva e iluminación. El tatuaje debe poder apreciarse completo y con claridad, respetando fielmente el diseño, sus detalles, proporciones y orientación: no lo deformes, estires, comprimas, recortes ni lo hagas tan pequeño o tenue que resulte inapreciable. La adaptación debe hacer que la tinta parezca integrada de forma realista en la piel, nunca una pegatina. La referencia del tatuaje no aporta identidad, cuerpo, pose, ropa ni fondo. No cambies la persona BASE, la pose, la ropa, el cuerpo, el encuadre ni ningún otro elemento para mostrarlo; tampoco lo desplaces, dupliques ni alteres arbitrariamente. Si la zona elegida no está visible de forma natural, no la descubras ni reconstruyas y no apliques el tatuaje.')
            else:
                lines.append(f'- TATTOO: use image {n} ({item["filename"]}) only as a tattoo-design reference. Its placement is not specified, so do not apply it and do not invent a location.')

        # Tono de piel
        tone = self.skin_tone_var.get()
        tone_description_en = SKIN_TONE_DESCRIPTIONS_EN.get(tone)
        if tone_description_en:
            lines.append(
                f"- SKIN TONE: adjust all visible skin to the exact selected tone «{tone}» "
                f"({tone_description_en}). Apply it consistently while preserving natural "
                "lighting variation, shadows, volume, skin texture and pores. Do not alter "
                "identity, facial features, anatomy or skin texture, and do not shift lighter "
                "or darker than the selected tone."
            )


        # Pose también puede aportar expresión facial sin activar la transferencia de postura.
        # ref() coloca el análisis facial inmediatamente junto a la imagen fuente.
        if (
            selected_expressions
            and expression_source == "pose"
            and self.slots["pose"].image is not None
            and not any(item["filename"] == FILE_NAMES["pose"] for item in order)
        ):
            ref(FILE_NAMES["pose"], NAMES["pose"], self.slots["pose"].image)
        if selected_expressions and expression_source is None:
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
            lines.append("Remove the chroma suit only from areas that are explicitly covered by a selected final garment. Do not invent a garment for an empty selector; where no garment reference or explicit garment choice exists, preserve the BASE appearance/coverage rather than borrowing from another category.")
        lines.append(
            "UNIVERSAL SELECTOR SOURCE PRIORITY — APPLIES TO EVERY SELECTOR IN EVERY WORKFLOW, INCLUDING MONO/CHROMA BASE: "
            "For EACH selector independently, first check whether its own dedicated reference image is attached. "
            "If it is attached, use that image as the sole visual source for that selector's category and transfer only the selected attribute, never the reference person's identity, face, skin, body, pose, clothing or background. "
            "If its own reference is NOT attached, preserve that same category exactly as it appears on the BASE; do not guess, invent, redesign, remove, replace or borrow the feature from another selector's photo. "
            "This rule applies separately to general clothing, upper clothing, lower clothing, hairstyle, hair color, hand nails, toenails, footwear, makeup, every accessory type, tattoos, skin tone, facial expression, body adjustments, background and pose. "
            "A reference belonging to one selector must never become a substitute source for another selector. "
            "Explicit settings chosen in Cambiador (for example garment type/length/sleeves, hair color, nail shape/length/finish, accessory kind/location and body adjustments) apply only to their own named attributes and take priority only for those attributes. "
            "In MONO mode, the chroma suit is the technical BASE clothing: a clothing selector with its own reference may replace only its assigned clothing category; an empty clothing selector must not cause another clothing category or unrelated reference to be invented or copied. "
            "Keep the chroma BASE intact wherever no selected garment explicitly replaces it, and do not expose skin or add clothing merely to fill an empty selector. "
            "Repeat this source check for every selector during analysis, generation and final review."
        )
        if extra:
            lines.append(f"Additional instructions from the user: {extra}")
        lines.append(
            "FINAL CHECK — 20 DIGITS AND NAIL FIDELITY: verify all ten fingers and ten toes as separate anatomical digits. "
            "Inspect LEFT HAND, RIGHT HAND, LEFT FOOT and RIGHT FOOT independently. Do not omit, duplicate, fuse or deform "
            "digits; do not invent or expose hidden parts. Check every naturally visible nail individually. Length, shape and "
            "finish modifiers apply ONLY to fingernails. When a toenail reference is attached, reproduce its exact color on "
            "every visible toenail of both feet, with matching hue, saturation, brightness and finish; correct any mismatch. "
            "Recheck anatomy and nail details before delivery."
        )
        lines.append("FINAL CHECK: keep anatomy, proportions, materials, lighting and perspective coherent. Avoid malformed details, duplicated elements, cut-out edges and invented features.")
        lines.extend(self.closing_lines_en(base_w, base_h))
        return "\n".join(lines), order

    # ------------------------------------------------------------------
    # MENSAJE DETALLADO (en español)
    def build_prompt_detailed(self):
        """Genera un prompt completo en español y devuelve las referencias en orden de subida."""
        if self.base_is_normal and self.base_description.lower() == "solo uñas":
            return self.build_prompt_nails()
        adj = self.adjustment_lines()
        base = self.slots["base"].image
        base_width, base_height = base.size
        base_filename = "original.jpg" if self.base_is_normal else "mono.jpg"
        order = []
        if self.base_is_normal and self.base_description.lower() == "solo uñas":
            lines = [
                self.image_tool_line(),
                f"FOTO BASE: {base_filename} es la fotografía original elegida por el usuario. Puede ser cualquier tipo de fotografía (cuerpo entero, medio cuerpo, manos, pies o una escena donde solo algunas uñas sean visibles). Edita directamente esa misma imagen y devuelve la fotografía modificada.",
                "MODO SOLO UÑAS — EDICIÓN SELECTIVA: modifica exclusivamente las uñas de manos y/o pies que estén realmente visibles de forma natural en la BASE. No presupongas que la BASE es un primer plano de una mano.",
                "CONSERVACIÓN ABSOLUTA: conserva identidad, rostro, anatomía, manos, dedos, pies, dedos de los pies, piel, pose, ropa, accesorios, fondo, encuadre, perspectiva e iluminación. No inventes, añadas, reconstruyas, muevas ni hagas aparecer manos, pies o dedos ocultos. No cambies pose, ropa ni recorte para mostrar uñas que no se ven.",
                "FIDELIDAD E INTEGRACIÓN: cada diseño debe seguir la curvatura y superficie de cada uña individual. Conserva todos los colores, dibujos, líneas, patrones, decoración, distribución, acabado, textura y pequeños detalles de la referencia correspondiente. No simplifiques, omitas, inventes, reorganices, espejes ni reinterpretes ningún elemento. Los bordes deben ser naturales, sin efecto pegatina ni contornos recortados; adapta brillos, reflejos y sombras suaves a la luz real de la escena.",
            ]
            lines.extend(self.nail_skin_source_lines(english=False))
            if self.slots["unas_manos"].image is not None:
                order.append({"filename": FILE_NAMES["unas_manos"], "label": NAMES["unas_manos"], "image": self.slots["unas_manos"].image})
                lines.append(f"REFERENCIA EXCLUSIVA DE UÑAS DE MANOS: {FILE_NAMES['unas_manos']} es la autoridad visual para las uñas de las manos. Reproduce fielmente cada diseño visible, sin copiar la mano, dedos ni piel de la referencia.")
            else:
                lines.append("SIN REFERENCIA DE UÑAS DE MANOS: utiliza las uñas de la BASE como fuente. Si no hay selectores activos, consérvalas exactamente; si los hay, modifica solo los atributos seleccionados y conserva todos los demás detalles originales.")
            if self.slots["unas_pies"].image is not None:
                order.append({"filename": FILE_NAMES["unas_pies"], "label": NAMES["unas_pies"], "image": self.slots["unas_pies"].image})
                lines.append(f"REFERENCIA EXCLUSIVA DE UÑAS DE PIES: {FILE_NAMES['unas_pies']} es la autoridad visual para las uñas de los pies. Reproduce fielmente cada diseño visible, sin copiar los pies, dedos ni piel de la referencia. El color elegido en esta referencia debe coincidir en todas las uñas visibles de ambos pies; revisa el pie izquierdo y el derecho por separado y corrige cualquier diferencia de tono, intensidad, brillo o cobertura.")
            else:
                lines.append("SIN REFERENCIA DE UÑAS DE PIES: conserva exactamente las uñas de los pies de la BASE, incluido su color; no inventes un diseño ni apliques los modificadores de manos.")
            nail_desc = self.nail_description()
            if nail_desc:
                lines.append(f"AJUSTES DE UÑAS DE LA APLICACIÓN ({nail_desc}): combina todos los selectores activos y modifica únicamente los atributos indicados. Si hay referencia de manos, conserva de ella todos los demás detalles; si no la hay, conserva esos detalles de BASE. Se aplican exclusivamente a las uñas de las manos y nunca deben alterar ni sustituir el diseño ni el color elegido para las uñas de los pies.")
            if self.image_style_enabled():
                lines.append(self.image_style_line_es())
            else:
                lines.append(
                    "REALISMO FOTOGRÁFICO: conserva la textura real de la piel, poros visibles cuando la resolución lo permita, "
                    "variaciones naturales de tono, vello fino e imperfecciones leves. Evita filtros de belleza, piel plástica "
                    "y suavizado uniforme. Integra esmalte y decoración con reflejos, brillo, desgaste sutil y sombras "
                    "coherentes con la iluminación ambiental original. Mantén bordes orgánicos y detalles nítidos; "
                    "no añadas desenfoque de movimiento artificial ni grano excesivo."
                )
            lines.extend(self.fidelity_lines_es())
            extra = self.extra.get("1.0", "end").strip()
            if extra:
                lines.append(f"INSTRUCCIONES ADICIONALES DEL USUARIO (también deben cumplirse): {extra}")
            return "\n".join(lines), order
        lines = [
            self.image_tool_line(),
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
            else:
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
            slot_ref["pose"] = add_ref(
                FILE_NAMES["pose"], NAMES["pose"], self.slots["pose"].image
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
            "FONDO: si hay una fotografía FONDO seleccionada, utiliza su escenario y no recuperes el fondo de BASE. Si no hay fotografía FONDO ni descripción de fondo seleccionada, conserva el escenario de BASE; EXCEPCIÓN: en el segundo paso VickIA, si se adjunta fondo_base_original.jpg, utiliza ese archivo como única fuente del escenario y conserva la imagen intermedia como única BASE humana. Si hay una descripción escrita de fondo, aplícala como cambio y no uses el fondo original como modelo del escenario. "
            "POSE: una fotografía POSE específica tiene prioridad. Si no existe, utiliza primero la postura de la persona principal de FONDO, respetando orientación, torso, brazos, manos, piernas, pies y distribución del peso. Si no hay FONDO o no contiene una persona principal, conserva la pose de BASE. "
            "MODO MONO: el mono chroma es la cobertura técnica de BASE. Sustitúyelo solo en las categorías de ropa que tengan una prenda final seleccionada; en las demás conserva la cobertura chroma. "
            "Repite esta comprobación antes de generar y durante la revisión final. La característica modificada nunca debe recuperarse de BASE, ni siquiera parcialmente."
        )
        if self.image_style_enabled():
            lines.append(self.image_style_line_es())
        else:
            lines.append(
                "REALISMO FOTOGRÁFICO GENERAL — OBLIGATORIO EN TODA LA COMPOSICIÓN: el resultado debe parecer una "
                "fotografía auténtica y espontánea tomada con móvil o cámara DSLR, no un render pulido por IA ni una "
                "imagen pasada por un filtro de belleza. Conserva la textura natural de la piel, poros visibles cuando "
                "la resolución lo permita, pequeñas variaciones de tono, vello fino e imperfecciones leves. El pelo debe "
                "mantener textura, mechones individuales y pequeñas irregularidades naturales, sin acabado uniforme "
                "artificial. Reproduce texturas propias de cada material en ropa, tejidos, costuras, cabello, piel, manos, "
                "dedos, uñas y pies; evita bordes recortados o demasiado perfectos. Integra todos los elementos con la "
                "perspectiva, escala, exposición, luz ambiental, reflejos y sombras reales de la escena BASE. Puede haber "
                "un grano fotográfico muy sutil si resulta coherente con la imagen original, nunca excesivo. Evita piel "
                "plástica, suavizado uniforme, nitidez artificial, simetría perfecta, brillo sintético y efecto pegatina. "
                "No añadas desenfoque de movimiento ni reduzcas la nitidez de los detalles si no existen en la BASE. "
                "Este criterio se aplica a TODAS las composiciones y modificaciones, no solo a uñas o piel. "
                "Cuando aparezcan varias personas, incluidas composiciones de cuatro personas, aplica el mismo "
                "nivel de realismo a cada una por separado y al conjunto: conserva la identidad y anatomía individual, "
                "diferencia correctamente rostros, manos, extremidades y vestuario, y mantén escala, perspectiva, "
                "distancia, iluminación y sombras coherentes entre todas. Evita duplicar, fusionar o intercambiar "
                "rasgos entre personas; revisa especialmente manos que se cruzan, brazos superpuestos, contactos "
                "entre cuerpos y apoyos compartidos. Ninguna persona debe quedar con un acabado más artificial "
                "o menos detallado que las demás."
            )
        lines.extend(self.fidelity_lines_es())
        if self.slots["ropa"].image is not None or self.slots["parte_arriba"].image is not None or self.slots["parte_abajo"].image is not None:
            lines.append("FIDELIDAD DE PRENDAS: respeta los colores, cortes, materiales y detalles visibles de las referencias de ropa seleccionadas.")
        if self.slots["peinado"].image is not None:
            lines.append("FIDELIDAD DEL CABELLO: conserva los detalles visibles de la referencia y aplica solo los cambios capilares seleccionados, sin inventar rasgos no visibles.")
        elif self.hair_description() or self.hair_color_var.get() not in ("Automático", AUTO):
            lines.append("AJUSTES DE CABELLO: aplica únicamente los cambios capilares seleccionados y conserva la estructura y los rasgos del cabello BASE que no se hayan pedido modificar.")
        if self.bare_legs_requested():
            garment_result = ("maillot deportivo" if self.clothing_var.get() == "Body" else "bikini o bañador")
            lines.append(f"RESULTADO FINAL: conserva una presentación natural y equilibrada. Respeta el diseño, la construcción y la cobertura visibles del {garment_result}, junto con los elementos definidos por sus referencias independientes.")
        if order:
            lines.append(self.secondary_inspiration_line_es())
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
        if moments_mode:
            lines.append("FORMATO MOMENTS — PRIORIDAD ABSOLUTA: genera un lienzo horizontal panorámico 4:3. Esta composición prevalece sobre cualquier formato u orientación heredados de la BASE o de instrucciones generales.")
        final_style = {
            "Fotorealista": "una única fotografía final fotorrealista",
            "Anime": "una única ilustración anime final",
            "Funko": "una única imagen final de una figura Funko dentro de su caja",
            "Pixar": "una única imagen final de animación 3D",
            "Pixel Art": "una única imagen final en Pixel Art",
            "LEGO": "una única imagen final de una minifigura LEGO",
            "GTA": "una única ilustración final estilo GTA",
        }.get(self.selected_image_style(), "una única fotografía final fotorrealista")
        lines.append(f"GENERACIÓN ÚNICA: utiliza {base_filename} y las referencias adjuntas para aplicar todos los cambios seleccionados en una sola edición. Devuelve {final_style}.\nEJECUCIÓN Y ENTREGA: edita ahora los archivos adjuntos y devuelve la imagen final. Si faltan archivos, pide que se adjunten; no finjas haberlos recibido. Utiliza la máxima calidad y resolución nativa disponibles.")
        return "\n".join(lines), order

    # ------------------------------------------------------------------
    # MODO GRATUITO: PAQUETE DE FOTOS + MENSAJE

