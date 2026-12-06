"""Helpers para distribuir referencias de generación sin alterar su orden."""


def split_reference_order(full_order, max_refs=8):
    """Divide referencias completas (instrucción, nombre e imagen) en bloques ordenados."""
    if max_refs < 1:
        raise ValueError("max_refs debe ser al menos 1")
    return [full_order[index:index + max_refs] for index in range(0, len(full_order), max_refs)]
