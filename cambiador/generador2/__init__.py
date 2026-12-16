"""Infraestructura modular para la construcción del tercer TXT de Cambiador 1.80.

Este paquete no reemplaza todavía el constructor histórico. La integración se
realiza mediante un adaptador explícito cuando el catálogo cubra la lógica real.
"""
from .builder import Generador2Modular
from .catalog import InstructionCatalog
from .models import GenerationResult, InstructionFragment, SelectionSnapshot

__all__ = [
    "Generador2Modular",
    "InstructionCatalog",
    "GenerationResult",
    "InstructionFragment",
    "SelectionSnapshot",
]
