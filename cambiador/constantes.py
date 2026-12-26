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
# La distribución independiente 1.83d conserva el nombre de configuración
# de la edición independiente anterior para reutilizar las preferencias existentes.
_DEFAULT_CONFIG_NAME = (
    "Cambiador_1.82c_independiente_configuracion.json"
    if os.environ.get("CAMBIADOR_INDEPENDIENTE_LIMPIO") == "1"
    else f"Cambiador_{_VERSION_FOR_FILE}_configuracion.json"
)
CONFIG_FILE = Path(os.environ.get(
    "CAMBIADOR_CONFIG_FILE",
    str(_CONFIG_DIR / _DEFAULT_CONFIG_NAME)
))

SLOTS = [
    ("base", "1. PERSONA"),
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
SKIN_TONE_PROMPT_DESCRIPTIONS = {
    "Blanco nórdico": (
        "Piel extremadamente clara y muy pálida, propia de quien apenas coge sol, "
        "con matices fríos o neutros suaves y volumen natural bajo la luz sin parecer "
        "quemada ni artificial."
    ),
    "Porcelana": (
        "Piel muy clara y luminosa, ligeramente menos extrema que el blanco nórdico, "
        "con subtono suave (neutro o rosado claro) y textura cutánea visible."
    ),
    "Beige": (
        "Piel clara a media-clara de equilibrio neutro o cálido suave, natural y "
        "luminosa, sin aspecto bronceado ni apagado."
    ),
    "Miel": (
        "Piel dorada o cálida clara-media, con un matiz ambarino o ligeramente "
        "soleado, manteniendo poros y variaciones tonales reales."
    ),
    "Caramelo": (
        "Piel cálida media con tonos tostados o acaramelados moderados, rica en "
        "matices naturales y sombras suaves según la luz."
    ),
    "Mulato": (
        "Piel media a morena cálida con matices oliva o cobrizos equilibrados y "
        "profundidad tonal natural."
    ),
    "Canela": (
        "Piel morena cálida con subtonos especiados o cobrizos suaves, conservando "
        "textura real, brillos localizados y sombras coherentes."
    ),
    "Chocolate": (
        "Piel oscura rica y profunda con subtonos cálidos o neutros, evitando tanto "
        "el aplastamiento de sombras como los brillos plásticos."
    ),
    "Ébano": (
        "Piel muy oscura y profunda con matices intensos y naturales, cuidando el "
        "rango dinámico, los reflejos propios de la piel y el detalle en zonas "
        "iluminadas y en sombra."
    ),
}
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

NAIL_LENGTH_OPTIONS = [
    AUTO,
    "Tamaño 1 — 5 mm — XS (Corta / Natural)",
    "Tamaño 2 — 8 mm — S (Corta de salón)",
    "Tamaño 3 — 11 mm — M (Media)",
    "Tamaño 4 — 14 mm — M / L (Media-larga)",
    "Tamaño 5 — 17 mm — L (Larga)",
    "Tamaño 6 — 20 mm — L / XL (Muy larga)",
    "Tamaño 7 — 23 mm — XL (Extra larga)",
    "Tamaño 8 — 26 mm — XXL (Extrema)",
    "Tamaño 9 — 29 mm — XXL (Casi 3 cm de borde libre)",
    "Tamaño 10 — 32 mm — XXXL (Más de 3 cm fuera del dedo)",
]
# Los milímetros indican el borde libre que sobresale de la punta del dedo.
NAIL_LENGTH_LEVELS = {
    option: level
    for level, option in enumerate(NAIL_LENGTH_OPTIONS[1:], start=1)
}
NAIL_LENGTH_MM = {
    option: mm
    for option, mm in zip(NAIL_LENGTH_OPTIONS[1:], (5, 8, 11, 14, 17, 20, 23, 26, 29, 32))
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
NAIL_LENGTH_DESCRIPTIONS = {
    "Tamaño 1 — 5 mm — XS (Corta / Natural)": "5 mm de borde libre: longitud corta y natural, apenas sobresale de la yema.",
    "Tamaño 2 — 8 mm — S (Corta de salón)": "8 mm de borde libre: longitud corta de salón, claramente visible pero discreta.",
    "Tamaño 3 — 11 mm — M (Media)": "11 mm de borde libre: longitud media, con una extensión equilibrada.",
    "Tamaño 4 — 14 mm — M / L (Media-larga)": "14 mm de borde libre: longitud media-larga, con extensión evidente.",
    "Tamaño 5 — 17 mm — L (Larga)": "17 mm de borde libre: longitud larga, sobresale claramente del dedo.",
    "Tamaño 6 — 20 mm — L / XL (Muy larga)": "20 mm de borde libre: longitud muy larga, estilizada y prominente.",
    "Tamaño 7 — 23 mm — XL (Extra larga)": "23 mm de borde libre: longitud extra larga, muy visible.",
    "Tamaño 8 — 26 mm — XXL (Extrema)": "26 mm de borde libre: longitud extrema, muy pronunciada.",
    "Tamaño 9 — 29 mm — XXL (Casi 3 cm de borde libre)": "29 mm de borde libre: casi 3 cm fuera de la punta del dedo.",
    "Tamaño 10 — 32 mm — XXXL (Más de 3 cm fuera del dedo)": "32 mm de borde libre: más de 3 cm fuera del dedo, la longitud máxima de la escala.",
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

# El tipo se pregunta al cargar la foto del hueco «Ropa», no en un selector permanente.
CLOTHING_TYPES = ["Vestido", "Conjunto de dos prendas", "Traje de baño", "Conjunto deportivo", "Mono", "Body", "Otros"]
UPPER_CLOTHING_TYPES = ["Camiseta", "Top", "Polo", "Blusa", "Camisa", "Body", "Chaleco", "Jersey",
                        "Sudadera", "Chaqueta", "Abrigo", "Otra"]
LOWER_CLOTHING_TYPES = ["Shorts", "Pantalón corto", "Falda", "Pantalón", "Leggings", "Mallas", "Otra"]
GARMENT_LENGTH_OPTIONS = [AUTO, "Corto", "Por encima de la rodilla", "Midi", "Largo"]
SLEEVE_OPTIONS = [AUTO, "Sin mangas", "Tirantes", "Mangas cortas", "Tres cuartos", "Mangas largas"]
OUTPUT_FORMATS = ["WEBP", "PNG", "JPG"]

# Las etiquetas internas se mantienen estables para compatibilidad con diseños guardados.
FORMATS = {
    "JPEG": (".jpg", "JPEG"),
    "PNG": (".png", "PNG"),
    "WEBP": (".webp", "WEBP"),
}
