"""Reglas de categorías, compatibilidad y prompts de accesorios de Cambiador 1.06a-Vic."""
ACCESSORY_ORDER = [
    "Complementos de cabeza", "Complementos de pelo", "Gafas", "Pendientes", "Piercing",
    "Collares", "Reloj", "Pulseras", "Anillos", "Bolsos y riñoneras", "Cinturones",
    "Guantes", "Tobilleras", "Medias", "Calcetines", "Tatuaje",
]
HEAD_HAIR_GROUP = {"Complementos de cabeza", "Complementos de pelo"}
LEG_ACCESSORY_GROUP = {"Tobilleras", "Medias", "Calcetines"}
SINGLE_REFERENCE_KINDS = {"Collares", "Reloj", "Bolsos y riñoneras", "Guantes", "Medias", "Calcetines"}
PIERCING_AREA_ORDER = ("Nariz", "Ceja", "Labio", "Lengua", "Oreja", "Ombligo")
PIERCING_FIXED_LOCATIONS = ("Nariz", "Labio", "Lengua", "Ombligo")
PIERCING_SIDE_AREAS = ("Ceja", "Oreja")


def available_piercing_locations(accessories):
    used = {str(item.get("location", "")).strip().casefold()
            for item in accessories if item.get("kind") == "Piercing"}
    available = [loc for loc in PIERCING_FIXED_LOCATIONS if loc.casefold() not in used]
    for area in PIERCING_SIDE_AREAS:
        left, right, both = (f"{area} · Izquierda", f"{area} · Derecha", f"{area} · Ambas")
        l_used, r_used, b_used = left.casefold() in used, right.casefold() in used, both.casefold() in used
        if b_used:
            continue
        if not l_used and not r_used:
            available.extend((left, right, both))
        elif l_used and not r_used:
            available.append(right)
        elif r_used and not l_used:
            available.append(left)
    return available


def can_add_accessory(kind, accessories, nails_hands_present=False):
    kinds = [item.get("kind") for item in accessories]
    if kind not in ACCESSORY_ORDER or (kind == "Guantes" and nails_hands_present):
        return False
    if kind in SINGLE_REFERENCE_KINDS and kind in kinds:
        return False
    if kind in HEAD_HAIR_GROUP and any(k in HEAD_HAIR_GROUP and k != kind for k in kinds):
        return False
    if kind in LEG_ACCESSORY_GROUP and any(k in LEG_ACCESSORY_GROUP and k != kind for k in kinds):
        return False
    if kind == "Piercing" and not available_piercing_locations(accessories):
        return False
    return True


def available_accessory_kinds(accessories, nails_hands_present=False):
    return [kind for kind in ACCESSORY_ORDER if can_add_accessory(kind, accessories, nails_hands_present)]


def available_piercing_areas(accessories):
    available = set(available_piercing_locations(accessories))
    return [area for area in PIERCING_AREA_ORDER if area in available or any(option.startswith(f"{area} ·") for option in available)]


def available_piercing_sides(accessories, area):
    available = set(available_piercing_locations(accessories))
    return [side for side in ("Izquierda", "Derecha", "Ambas") if f"{area} · {side}" in available]


def accessory_prompt_en(kind, location, filename, number):
    descriptions = {
        "Complementos de cabeza": "headwear only, matching its visible design and placement",
        "Complementos de pelo": "hair accessory only, matching its exact design and placement in the hair",
        "Gafas": "eyewear only, fitting naturally without changing facial identity",
        "Pendientes": "earrings only, placed on the visible ear(s) at realistic scale",
        "Collares": "necklace only, following the neck and neckline naturally",
        "Reloj": "wristwatch only, placed on the selected wrist",
        "Pulseras": "bracelet(s) only, placed on the selected wrist(s)",
        "Anillos": "ring(s) only, fitted to the visible finger(s)",
        "Bolsos y riñoneras": "bag or waist bag only, worn naturally according to the pose",
        "Cinturones": "belt only, placed correctly around the waist or garment",
        "Guantes": "gloves only, fitted naturally to hands and fingers",
        "Tobilleras": "anklet only, placed on the selected ankle(s)",
        "Medias": "hosiery/tights/stockings only, fitted naturally to the legs",
        "Calcetines": "socks only, fitted naturally to feet and lower legs",
        "Tatuaje": "tattoo design only, placed precisely at the specified body location",
        "Piercing": "piercing only, placed precisely at the specified anatomical location",
    }
    loc = f" at {location}" if location else ""
    return f"- ACCESSORY ({kind}): use image {number} ({filename}) to reproduce {descriptions.get(kind, 'the specific accessory only')} faithfully{loc}. Do not copy unrelated details or invent hidden features."


def accessory_prompt_es(kind, location, filename, number):
    descriptions = {
        "Complementos de cabeza": "solo el complemento de cabeza, respetando diseño y colocación visibles",
        "Complementos de pelo": "solo el complemento de pelo, respetando diseño y colocación exacta",
        "Gafas": "solo las gafas, adaptadas al rostro sin alterar la identidad",
        "Pendientes": "solo los pendientes, colocados en las orejas visibles con escala realista",
        "Collares": "solo el collar, adaptado naturalmente al cuello y escote",
        "Reloj": "solo el reloj, colocado en la muñeca elegida",
        "Pulseras": "solo las pulseras, colocadas en las muñecas elegidas",
        "Anillos": "solo los anillos, ajustados a los dedos visibles",
        "Bolsos y riñoneras": "solo el bolso o riñonera, llevado naturalmente según la pose",
        "Cinturones": "solo el cinturón, colocado correctamente alrededor de la cintura o prenda",
        "Guantes": "solo los guantes, adaptados a manos y dedos",
        "Tobilleras": "solo la tobillera, colocada en el tobillo elegido",
        "Medias": "solo las medias o pantis, adaptadas naturalmente a las piernas",
        "Calcetines": "solo los calcetines, adaptados a pies y parte baja de las piernas",
        "Tatuaje": "solo el diseño del tatuaje, colocado exactamente en la zona indicada",
        "Piercing": "solo el piercing, colocado exactamente en la ubicación anatómica indicada",
    }
    loc = f" en {location}" if location else ""
    return f"- ACCESORIO ({kind}): utiliza la imagen {number} ({filename}) para reproducir {descriptions.get(kind, 'solo el accesorio concreto')} fielmente{loc}. No copies detalles ajenos ni inventes zonas ocultas."
