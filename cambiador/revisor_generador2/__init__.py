"""Revisión independiente del tercer TXT frente a una instantánea de lógica maestra."""
from .auditor import RevisorGenerador2
from .models import MasterLogicSnapshot, ReviewReport

__all__ = ["MasterLogicSnapshot", "ReviewReport", "RevisorGenerador2"]
