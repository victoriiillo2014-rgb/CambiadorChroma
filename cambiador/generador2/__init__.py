"""Infraestructura modular para la construcción del tercer TXT de Cambiador 1.80.

Este paquete no reemplaza todavía el constructor histórico. La integración se
realiza mediante un adaptador explícito cuando el catálogo cubra la lógica real.
"""
from .builder import Generador2Modular
from .catalog import InstructionCatalog
from .catalog_io import load_catalog
from .models import GenerationResult, InstructionFragment, SelectionSnapshot
from .plugins import collect_plugin_fragments, create_plugin_manager
from .snapshot import capture_selection_snapshot
from .selection_registry import CATEGORY_SELECTOR_KEYS, selected_categories

__all__ = [
    "Generador2Modular",
    "GenerationResult",
    "InstructionCatalog",
    "InstructionFragment",
    "SelectionSnapshot",
    "CATEGORY_SELECTOR_KEYS",
    "capture_selection_snapshot",
    "selected_categories",
    "collect_plugin_fragments",
    "create_plugin_manager",
    "load_catalog",
]
