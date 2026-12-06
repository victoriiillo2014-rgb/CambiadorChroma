"""Reglas de disponibilidad y compatibilidad para los accesorios de CambiadorChroma 1.06a."""
ACCESSORY_ORDER = [
    "Complementos de cabeza", "Complementos de pelo", "Gafas", "Pendientes", "Piercing",
    "Collares", "Reloj", "Pulseras", "Anillos", "Bolsos y riñoneras", "Cinturones",
    "Guantes", "Tobilleras", "Medias", "Calcetines",
]
HEAD_HAIR_GROUP = {"Complementos de cabeza", "Complementos de pelo"}
LEG_ACCESSORY_GROUP = {"Tobilleras", "Medias", "Calcetines"}
SINGLE_REFERENCE_KINDS = {"Collares", "Reloj", "Bolsos y riñoneras", "Guantes", "Medias", "Calcetines"}
PIERCING_AREA_ORDER = ("Nariz", "Ceja", "Labio", "Lengua", "Oreja", "Ombligo")
PIERCING_FIXED_LOCATIONS = ("Nariz", "Labio", "Lengua", "Ombligo")
PIERCING_SIDE_AREAS = ("Ceja", "Oreja")

def available_piercing_locations(accessories):
    used = {str(item.get("location", "")).strip().casefold() for item in accessories if item.get("kind") == "Piercing"}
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
    if kind not in ACCESSORY_ORDER:
        return False
    if kind == "Guantes" and nails_hands_present:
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
    return [kind for kind in ACCESSORY_ORDER if can_add_accessory(kind, accessories, nails_hands_present=nails_hands_present)]

def available_piercing_areas(accessories):
    """Devuelve primero la zona anatómica; el lado se pregunta en un segundo paso."""
    available = set(available_piercing_locations(accessories))
    return [
        area for area in PIERCING_AREA_ORDER
        if area in available or any(option.startswith(f"{area} ·") for option in available)
    ]


def available_piercing_sides(accessories, area):
    """Devuelve solo los lados compatibles de Ceja u Oreja."""
    available = set(available_piercing_locations(accessories))
    return [
        side for side in ("Izquierda", "Derecha", "Ambas")
        if f"{area} · {side}" in available
    ]
