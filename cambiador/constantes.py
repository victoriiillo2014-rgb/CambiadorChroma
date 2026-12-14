import os
from pathlib import Path

# La versión base está centralizada; el entrypoint puede aplicar un override
# de distribución sin duplicar la versión en varios módulos.
from .version import APP_VERSION as _DEFAULT_APP_VERSION
APP_VERSION = os.environ.get("CAMBIADOR_APP_VERSION", _DEFAULT_APP_VERSION)
_VERSION_FOR_FILE = APP_VERSION.split()[0].replace("-", "_")
if getattr(__import__("sys"), "frozen", False):
    _APP_ROOT = Path(__import__("sys").executable).resolve().parent
else:
    _APP_ROOT = Path(__file__).resolve().parent.parent
_CONFIG_DIR = _APP_ROOT
CONFIG_FILE = Path(os.environ.get(
    "CAMBIADOR_CONFIG_FILE",
    str(_CONFIG_DIR / f"Cambiador_{_VERSION_FOR_FILE}_configuracion.json")
))

SLOTS = [
    ("base", "1. Foto base (mono o normal)"),
    ("peinado", "2. Peinado"),
    ("unas_manos", "3. Uñas de manos"),
    ("unas_pies", "4. Uñas de pies"),
    ("ropa", "5. Ropa general"),
    ("parte_arriba", "6. Parte de arriba"),
    ("parte_abajo", "7. Parte de abajo"),
    ("fondo", "8. Fondo"),
    ("pose", "9. Pose"),
    ("calzado", "10. Calzado"),
    ("maquillaje", "11. Maquillaje"),
    ("tatuajes", "12. Tatuajes"),
]

NAMES = {
    "base": "mono.jpg — foto BASE original",
    "ropa": "ropa.jpg — referencia de vestuario general",
    "parte_arriba": "parte_arriba.jpg — referencia de prenda de arriba",
    "parte_abajo": "parte_abajo.jpg — referencia de prenda de abajo",
    "peinado": "peinado.jpg — referencia de peinado",
    "unas_manos": "uñas_manos.jpg — referencia de uñas de manos",
    "unas_pies": "uñas_pies.jpg — referencia de uñas de pies",
    "fondo": "fondo.jpg — referencia de fondo",
    "pose": "pose.jpg — referencia de pose corporal",
    "calzado": "calzado.jpg — referencia de calzado",
    "maquillaje": "maquillaje.jpg — referencia de maquillaje",
}

FILE_NAMES = {
    "base": "mono.jpg",
    "ropa": "ropa.jpg",
    "parte_arriba": "parte_arriba.jpg",
    "parte_abajo": "parte_abajo.jpg",
    "peinado": "peinado.jpg",
    "unas_manos": "uñas_manos.jpg",
    "unas_pies": "uñas_pies.jpg",
    "fondo": "fondo.jpg",
    "pose": "pose.jpg",
    "calzado": "calzado.jpg",
    "maquillaje": "maquillaje.jpg",
}

CHEST_OPTIONS = ["Sin editar", "Reducidos", "En la media", "Por encima de la media"]
BODY_ADJUSTMENT_DEFAULTS = {
    "pecho": "Sin editar",
    "figura": "Sin editar",
    "altura": "Sin editar",
    "complexion": "Sin editar",
    "intensidad": "",
}
FIGURE_OPTIONS = [
    "Sin editar", "Cintura más marcada", "Caderas más anchas", "Reloj de arena",
]
CHECK_OPTIONS = [
    ("sin_bulto", "Silueta lisa en la entrepierna (sin bulto)"),
    ("maquillaje_natural", "Maquillaje natural femenino"),
    ("sin_vello", "Sin vello en brazos y piernas"),
    ("reducir_falda_shorts", "Reducir falda / shorts"),
    ("sin_vello_facial", "Afeitado"),
    ("piel_suave", "Piel suave y uniforme"),
    ("importar_sonrisa", "Importar sonrisa"),
    ("importar_mirada", "Importar mirada"),
    ("importar_inclinacion_actitud", "Importar inclinación y actitud"),
    ("importar_cejas", "Importar expresión de cejas"),
    ("importar_apertura_ojos", "Importar apertura de ojos"),
    ("importar_mejillas", "Importar expresión de mejillas"),
]

# Se conservan los valores iniciales de las seis casillas originales.
# Las nuevas importaciones de expresión empiezan desactivadas.
CHECK_DEFAULTS = {
    "sin_bulto": True,
    "maquillaje_natural": True,
    "sin_vello": True,
    "reducir_falda_shorts": False,
    "sin_vello_facial": True,
    "piel_suave": True,
    "importar_sonrisa": False,
    "importar_mirada": False,
    "importar_inclinacion_actitud": False,
    "importar_cejas": False,
    "importar_apertura_ojos": False,
    "importar_mejillas": False,
}

AUTO = "Automático"
HEIGHT_OPTIONS = ["Sin editar", "Más alto/a", "Más bajo/a"]
BUILD_OPTIONS = ["Sin editar", "Más delgado/a", "Más corpulento/a", "Más musculoso/a"]
INTENSITY_OPTIONS = ["Ligera", "Normal", "Fuerte"]
HAIR_COLORS = [AUTO, "Negro", "Castaño oscuro", "Castaño claro", "Rubio", "Rubio platino",
               "Pelirrojo", "Gris/plateado", "Fantasía", "Personalizado"]
HAIR_FANTASY_COLORS = [
    "Seleccionar tono", "Rosa pastel", "Rosa chicle", "Rosa neón", "Fucsia", "Magenta",
    "Lila", "Lavanda", "Violeta", "Morado", "Azul pastel", "Azul cielo", "Azul eléctrico",
    "Azul turquesa", "Turquesa", "Verde menta", "Verde pastel", "Verde neón",
    "Verde esmeralda", "Amarillo", "Naranja", "Coral", "Rojo intenso", "Blanco",
    "Gris plata", "Plateado", "Dorado", "Arcoíris", "Combinación de varios tonos",
]

MAKEUP_CATEGORIES = ("Facial completo", "Rostro", "Ojos", "Labios")
MAKEUP_FILE_NAMES = {
    "Facial completo": "maquillaje_facial_completo.jpg",
    "Rostro": "maquillaje_rostro.jpg",
    "Ojos": "maquillaje_ojos.jpg",
    "Labios": "maquillaje_labios.jpg",
}
BANGS_OPTIONS = [AUTO, "Sin flequillo", "Flequillo recto", "Flequillo cortina", "Flequillo lateral",
                 "Flequillo corto", "Flequillo desfilado"]
HAIRSTYLE_OPTIONS = [AUTO, "Suelto", "Coleta alta", "Coleta baja", "Moño alto", "Moño bajo", "Trenza",
                     "Semirrecogido", "Con ondas", "Liso", "Rizado"]
HAIR_LENGTH_OPTIONS = [AUTO, "Muy corto", "Corto", "Media melena", "Por los hombros", "Largo", "Muy largo"]
SKIN_OPTIONS = [
    "Automático", "Blanco nórdico", "Porcelana", "Beige", "Miel", "Caramelo",
    "Mulato", "Canela", "Chocolate", "Ébano",
]
SKIN_TONE_DESCRIPTIONS = {
    "Blanco nórdico": "Muy pálido, casi blanco.",
    "Porcelana": "Blanco claro y suave.",
    "Beige": "Piel clarita, ligeramente cálida.",
    "Miel": "Dorado suave, como piel tostada ligeramente.",
    "Caramelo": "Marrón dorado, cálido.",
    "Mulato": "Marrón medio, con matices cálidos.",
    "Canela": "Moreno intenso, tono marrón cálido.",
    "Chocolate": "Marrón oscuro y profundo.",
    "Ébano": "Muy oscuro, profundo y uniforme.",
}
SKIN_TONE_DESCRIPTIONS_EN = {
    "Blanco nórdico": "Very pale, almost white.",
    "Porcelana": "Soft, light porcelain tone.",
    "Beige": "Light skin with a slightly warm undertone.",
    "Miel": "Soft golden tone, like lightly tanned skin.",
    "Caramelo": "Warm golden-brown tone.",
    "Mulato": "Medium brown tone with warm undertones.",
    "Canela": "Deep tan, warm brown tone.",
    "Chocolate": "Deep, dark brown tone.",
    "Ébano": "Very dark, deep and even tone.",
}
NAIL_LENGTH_OPTIONS = [AUTO, "Muy cortas", "Cortas", "Algo cortas", "Medias", "Algo largas", "Largas", "Muy largas"]
# Medida operativa del borde libre: milímetros que sobresalen de la punta del dedo.
# No existe una nomenclatura universal de salón; esta escala gradual mantiene saltos visibles.
NAIL_LENGTH_LEVELS = {
    "Muy cortas": 0, "Cortas": 1, "Algo cortas": 2, "Medias": 3,
    "Algo largas": 4, "Largas": 5, "Muy largas": 6,
}
NAIL_LENGTH_MM = {
    "Muy cortas": 0.5, "Cortas": 2.0, "Algo cortas": 3.5, "Medias": 5.0,
    "Algo largas": 7.0, "Largas": 9.0, "Muy largas": 12.0,
}
NAIL_SHAPE_OPTIONS = [AUTO, "Cuadradas", "Cuadradas redondeadas", "Redondas", "Ovaladas", "Almendra",
                      "Estilete", "Bailarina (coffin)"]
NAIL_FINISH_OPTIONS = [AUTO, "Brillo", "Mate", "Efecto gel", "Glitter", "Cromado / espejo", "Francesa",
                       "Perlado", "Degradado"]

# Descripciones sencillas que se muestran al elegir cada modificador.
INTENSITY_DESCRIPTIONS = {
    "Ligera": "Cambios pequeños y discretos.",
    "Normal": "Cambios claramente visibles, manteniendo un aspecto natural.",
    "Fuerte": "Cambios muy evidentes y pronunciados.",
}
INTENSITY_DESCRIPTIONS_EN = {
    "Ligera": "Small, subtle changes.",
    "Normal": "Clearly visible changes while keeping a natural look.",
    "Fuerte": "Very noticeable and pronounced changes.",
}
NAIL_LENGTH_DESCRIPTIONS = {
    "Muy cortas": "Nivel 0 · 0,5 mm de borde libre desde la punta del dedo. Casi al ras, con apenas una línea visible.",
    "Cortas": "Nivel 1 · 2 mm de borde libre desde la punta del dedo. Cortas, prácticas y discretas.",
    "Algo cortas": "Nivel 2 · 3,5 mm de borde libre desde la punta del dedo. Un poco más visibles que las cortas.",
    "Medias": "Nivel 3 · 5 mm de borde libre desde la punta del dedo. Longitud intermedia y claramente apreciable.",
    "Algo largas": "Nivel 4 · 7 mm de borde libre desde la punta del dedo. Más largas, con una silueta elegante.",
    "Largas": "Nivel 5 · 9 mm de borde libre desde la punta del dedo. Longitud larga, muy visible.",
    "Muy largas": "Nivel 6 · 12 mm de borde libre desde la punta del dedo. Longitud muy pronunciada y llamativa.",
}
NAIL_LENGTH_DESCRIPTIONS_EN = {
    "Muy cortas": "Almost flush with the fingertip, with very little free edge.",
    "Cortas": "A small visible free edge, practical and understated.",
    "Algo cortas": "Short nails, but with a little more length.",
    "Medias": "Medium length, visible without standing out too much.",
    "Algo largas": "Longer than medium, with an elegant silhouette.",
    "Largas": "Clearly long and easy to notice.",
    "Muy largas": "Very long, bold and pronounced.",
}
NAIL_SHAPE_DESCRIPTIONS = {
    "Cuadradas": "Punta recta y esquinas marcadas.",
    "Cuadradas redondeadas": "Punta recta con esquinas suavemente redondeadas.",
    "Redondas": "Borde redondeado que sigue la forma de la yema.",
    "Ovaladas": "Forma alargada con punta ovalada.",
    "Almendra": "Laterales afinados y punta suave, como una almendra.",
    "Estilete": "Laterales muy afinados y punta marcada.",
    "Bailarina (coffin)": "Laterales afinados y punta recta, como una bailarina.",
}
NAIL_SHAPE_DESCRIPTIONS_EN = {
    "Cuadradas": "Straight tip with defined corners.",
    "Cuadradas redondeadas": "Straight tip with softly rounded corners.",
    "Redondas": "Rounded edge following the fingertip.",
    "Ovaladas": "Elongated shape with an oval tip.",
    "Almendra": "Tapered sides and a soft almond-like tip.",
    "Estilete": "Strongly tapered sides and a pointed tip.",
    "Bailarina (coffin)": "Tapered sides with a flat ballerina-style tip.",
}
NAIL_FINISH_DESCRIPTIONS = {
    "Brillo": "Superficie brillante que refleja la luz.",
    "Mate": "Superficie sin brillo, con aspecto suave.",
    "Efecto gel": "Brillo intenso y aspecto pulido, como esmalte de gel.",
    "Glitter": "Pequeñas partículas de purpurina visibles.",
    "Cromado / espejo": "Acabado metálico muy reflectante, como un espejo.",
    "Francesa": "Base natural con la punta de otro color, normalmente blanca.",
    "Perlado": "Brillo suave con reflejos nacarados.",
    "Degradado": "Transición gradual entre dos o más tonos.",
}
NAIL_FINISH_DESCRIPTIONS_EN = {
    "Brillo": "Glossy surface that reflects light.",
    "Mate": "Non-glossy surface with a soft appearance.",
    "Efecto gel": "High-shine, polished gel-like finish.",
    "Glitter": "Visible tiny glitter particles.",
    "Cromado / espejo": "Highly reflective metallic, mirror-like finish.",
    "Francesa": "Natural base with a contrasting, usually white, tip.",
    "Perlado": "Soft shine with pearlescent reflections.",
    "Degradado": "Gradual transition between two or more shades.",
}

# El tipo se pregunta al cargar la foto del hueco «Ropa», no en un selector permanente.
CLOTHING_TYPES = ["Vestido", "Conjunto de dos prendas", "Traje de baño", "Conjunto deportivo", "Mono", "Body", "Otros"]
UPPER_CLOTHING_TYPES = ["Camiseta", "Top", "Polo", "Blusa", "Camisa", "Body", "Chaleco", "Jersey",
                        "Sudadera", "Chaqueta", "Abrigo", "Otra"]
LOWER_CLOTHING_TYPES = ["Shorts", "Pantalón corto", "Falda", "Pantalón", "Leggings", "Mallas", "Otra"]
GARMENT_LENGTH_OPTIONS = [AUTO, "Corto", "Por encima de la rodilla", "Midi", "Largo"]
SLEEVE_OPTIONS = [AUTO, "Sin mangas", "Tirantes", "Mangas cortas", "Tres cuartos", "Mangas largas"]
OUTPUT_FORMATS = ["WEBP", "PNG", "JPG"]
PROMPT_STYLES = ["Breve (recomendado)", "Detallado"]

# Traducciones para el mensaje breve (en inglés, como la versión que mejor funcionó).
CLOTHING_EN = {"Otros": "an appropriate outfit", "Vestido": "a dress", "Conjunto de dos prendas": "a coordinated two-piece outfit",
               "Traje de baño": "a swimsuit (bikini or one-piece, exactly as shown)", "Conjunto deportivo": "a coordinated sportswear set",
               "Mono": "a one-piece jumpsuit", "Body": "a one-piece athletic bodysuit when appropriate to the visible garment"}
GARMENT_LENGTH_EN = {"Corto": "short", "Por encima de la rodilla": "above the knee", "Midi": "midi", "Largo": "long"}
SLEEVE_EN = {"Sin mangas": "sleeveless", "Tirantes": "thin straps", "Mangas cortas": "short sleeves",
             "Tres cuartos": "three-quarter sleeves", "Mangas largas": "long sleeves"}
HAIR_COLOR_EN = {"Negro": "black", "Castaño oscuro": "dark brown", "Castaño claro": "light brown",
                 "Rubio": "blonde", "Rubio platino": "platinum blonde", "Pelirrojo": "red",
                 "Gris/plateado": "gray / silver", "Fantasía": "a fantasy color"}
BANGS_EN = {"Sin flequillo": "no bangs", "Flequillo recto": "straight bangs", "Flequillo cortina": "curtain bangs",
            "Flequillo lateral": "side-swept bangs", "Flequillo corto": "short bangs",
            "Flequillo desfilado": "layered bangs"}
HAIRSTYLE_EN = {"Suelto": "worn down", "Coleta alta": "high ponytail", "Coleta baja": "low ponytail",
                "Moño alto": "high bun", "Moño bajo": "low bun", "Trenza": "braid", "Semirrecogido": "half-up",
                "Con ondas": "waves", "Liso": "straight", "Rizado": "curly"}
HAIR_LENGTH_EN = {"Muy corto": "very short", "Corto": "short", "Media melena": "medium length",
                  "Por los hombros": "shoulder-length", "Largo": "long", "Muy largo": "very long"}
NAIL_LENGTH_EN = {"Muy cortas": "very short", "Cortas": "short", "Algo cortas": "slightly short",
                  "Medias": "medium", "Algo largas": "slightly long", "Largas": "long",
                  "Muy largas": "very long"}
NAIL_SHAPE_EN = {"Cuadradas": "square", "Cuadradas redondeadas": "squoval", "Redondas": "round", "Ovaladas": "oval",
                 "Almendra": "almond", "Estilete": "stiletto", "Bailarina (coffin)": "coffin"}
NAIL_FINISH_EN = {"Brillo": "glossy", "Mate": "matte", "Efecto gel": "gel", "Glitter": "glitter",
                  "Cromado / espejo": "chrome / mirror", "Francesa": "French", "Perlado": "pearlescent",
                  "Degradado": "ombré"}
FORMATS = {
    "JPEG": (".jpg", "JPEG"),
    "PNG": (".png", "PNG"),
    "WEBP": (".webp", "WEBP"),
}
