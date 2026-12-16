"""Revisión independiente del tercer TXT frente a una instantánea de lógica maestra."""
from .auditor import RevisorGenerador2
from .models import MasterLogicSnapshot, ReviewReport

__all__ = ["RevisorGenerador2", "MasterLogicSnapshot", "ReviewReport"]
