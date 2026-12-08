"""Base común para módulos anatómicos de precisión de Modo YO.

Cada módulo corporal configura su modelo y las superficies que admite.
El motor genérico no contiene reglas de anatomía; esta capa garantiza que
un módulo no acepte ubicaciones pertenecientes a otra parte del cuerpo.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .precision_engine import (
    Landmark,
    PrecisionEngine,
    ProjectedPoint,
    SurfaceLocation,
    SurfaceModel,
    SurfaceSample,
)


@dataclass(frozen=True)
class BodyModuleInfo:
    module_id: str
    display_name: str
    anatomical_side: str = "center"
    view_hint: str = "front"
    description: str = ""


class BodyModuleBase:
    """Adaptador modular entre un modelo anatómico y el motor de precisión.

    Un módulo concreto debe aportar:
      - BodyModuleInfo;
      - el modelo de superficie correspondiente;
      - IDs de superficies editables;
      - landmarks de referencia (pueden estar fuera de la zona editable).

    La selección y la validación se filtran aquí, no en la cámara genérica.
    """

    def __init__(
        self,
        info: BodyModuleInfo,
        model: SurfaceModel,
        editable_surface_ids: Iterable[str],
        landmarks: Iterable[Landmark] = (),
    ):
        self.info = info
        self.model = model
        self.editable_surface_ids = frozenset(str(item) for item in editable_surface_ids)
        self._landmarks = tuple(landmarks)
        if not self.info.module_id.strip():
            raise ValueError("El módulo necesita un identificador.")
        if not self.editable_surface_ids:
            raise ValueError("El módulo debe declarar al menos una superficie editable.")

    @property
    def model_id(self) -> str:
        return self.model.model_id

    def is_editable(self, location: SurfaceLocation) -> bool:
        return (
            location.surface_id in self.editable_surface_ids
            and self.model.is_editable(location)
        )

    def point_at(self, location: SurfaceLocation):
        if location.surface_id not in self.editable_surface_ids:
            raise ValueError(
                f"La ubicación pertenece a otra zona, no a {self.info.display_name}."
            )
        return self.model.point_at(location)

    def sample_surface(self, density: int = 24) -> Iterable[SurfaceSample]:
        for sample in self.model.sample_surface(density):
            permitted = (
                sample.location.surface_id in self.editable_surface_ids
                and sample.editable
                and self.model.is_editable(sample.location)
            )
            # Mantiene las muestras de referencia para dibujar el contorno,
            # pero marca como no seleccionables las superficies vecinas.
            yield SurfaceSample(sample.location, sample.point, permitted)

    def landmarks(self) -> Iterable[Landmark]:
        return iter(self._landmarks)

    def project_editable_surface(
        self,
        engine: PrecisionEngine,
        width: float,
        height: float,
        density: int = 24,
    ) -> list[ProjectedPoint]:
        return engine.project_model(self, width, height, density)

    def validate_saved_location(self, location: SurfaceLocation) -> bool:
        return engine_safe_validate(self, location)


def engine_safe_validate(module: BodyModuleBase, location: SurfaceLocation) -> bool:
    """Validación local de un marcador antes de restaurarlo desde un perfil."""
    try:
        module.point_at(location)
        return module.is_editable(location)
    except (KeyError, ValueError, TypeError, IndexError):
        return False
