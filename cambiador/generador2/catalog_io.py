"""Carga opcional y validada de catálogos YAML externos."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

from .catalog import InstructionCatalog
from .models import InstructionFragment

CATALOG_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["schema_version", "fragments"],
    "additionalProperties": False,
    "properties": {
        "schema_version": {"const": 1},
        "fragments": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["id", "category", "template", "selector_keys"],
                "additionalProperties": False,
                "properties": {
                    "id": {"type": "string", "minLength": 1},
                    "category": {"type": "string", "minLength": 1},
                    "template": {"type": "string", "minLength": 1},
                    "selector_keys": {"type": "array", "items": {"type": "string"}},
                    "required_fragments": {"type": "array", "items": {"type": "string"}},
                    "priority": {"type": "integer"},
                    "enabled": {"type": "boolean"},
                    "metadata": {"type": "object"},
                },
            },
        },
    },
}


def load_catalog(path: str | Path) -> InstructionCatalog:
    source = Path(path)
    data = yaml.safe_load(source.read_text(encoding="utf-8"))
    errors = sorted(Draft202012Validator(CATALOG_SCHEMA).iter_errors(data), key=lambda e: list(e.path))
    if errors:
        details = "; ".join(
            f"{'/'.join(map(str, error.path)) or '<raíz>'}: {error.message}"
            for error in errors
        )
        raise ValueError(f"Catálogo inválido ({source}): {details}")
    fragments = [InstructionFragment.model_validate(item) for item in data["fragments"]]
    return InstructionCatalog(fragments)
