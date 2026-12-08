"""Núcleo técnico genérico para visores de precisión 3D de Modo YO.

Este módulo no conoce partes del cuerpo ni contiene geometría anatómica.
Cada módulo corporal implementará el contrato SurfaceModel y reutilizará
Camera3D, PrecisionEngine y los datos de ubicación de este núcleo.
Solo usa la biblioteca estándar y no depende de Tkinter.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from math import cos, sin, sqrt
from typing import Iterable, Protocol, runtime_checkable


@dataclass(frozen=True)
class Vec3:
    x: float
    y: float
    z: float

    def __add__(self, other: "Vec3") -> "Vec3":
        return Vec3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: "Vec3") -> "Vec3":
        return Vec3(self.x - other.x, self.y - other.y, self.z - other.z)

    def scaled(self, factor: float) -> "Vec3":
        return Vec3(self.x * factor, self.y * factor, self.z * factor)

    def length_squared(self) -> float:
        return self.x * self.x + self.y * self.y + self.z * self.z


@dataclass(frozen=True)
class SurfaceLocation:
    """Ubicación estable sobre una superficie definida por un módulo corporal."""
    surface_id: str
    u: float
    v: float
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "surface_id": self.surface_id,
            "u": float(self.u),
            "v": float(self.v),
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SurfaceLocation":
        return cls(
            surface_id=str(data["surface_id"]),
            u=float(data["u"]),
            v=float(data["v"]),
            metadata=dict(data.get("metadata") or {}),
        )


@dataclass(frozen=True)
class SurfaceSample:
    """Muestra de superficie generada por el módulo anatómico."""
    location: SurfaceLocation
    point: Vec3
    editable: bool = True


@dataclass(frozen=True)
class Landmark:
    """Referencia visual. Puede estar fuera de la zona editable."""
    label: str
    location: SurfaceLocation
    editable: bool = False


@runtime_checkable
class SurfaceModel(Protocol):
    """Contrato que implementará cada módulo corporal, sin cambiar el motor."""

    model_id: str

    def point_at(self, location: SurfaceLocation) -> Vec3:
        """Devuelve el punto 3D de una ubicación estable sobre el modelo."""
        ...

    def is_editable(self, location: SurfaceLocation) -> bool:
        """Indica si la ubicación pertenece a la superficie activa de este módulo."""
        ...

    def sample_surface(self, density: int = 24) -> Iterable[SurfaceSample]:
        """Devuelve muestras para dibujado y selección; el módulo filtra sus zonas."""
        ...

    def landmarks(self) -> Iterable[Landmark]:
        """Devuelve guías anatómicas, incluidas las que solo sirven de referencia."""
        ...


@dataclass
class Camera3D:
    """Cámara genérica: órbita, inclinación, escala y desplazamiento."""
    yaw: float = 0.0
    pitch: float = 0.0
    zoom: float = 1.0
    pan_x: float = 0.0
    pan_y: float = 0.0
    min_zoom: float = 0.35
    max_zoom: float = 4.0

    def orbit(self, dx: float, dy: float, sensitivity: float = 0.01) -> None:
        self.yaw += dx * sensitivity
        self.pitch = max(-1.52, min(1.52, self.pitch + dy * sensitivity))

    def zoom_by(self, factor: float) -> None:
        if factor <= 0:
            return
        self.zoom = max(self.min_zoom, min(self.max_zoom, self.zoom * factor))

    def pan(self, dx: float, dy: float) -> None:
        self.pan_x += dx
        self.pan_y += dy

    def reset(self) -> None:
        self.yaw = 0.0
        self.pitch = 0.0
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0

    def rotate_world_to_camera(self, point: Vec3) -> Vec3:
        cy, sy = cos(self.yaw), sin(self.yaw)
        x = point.x * cy - point.y * sy
        y = point.x * sy + point.y * cy
        cp, sp = cos(self.pitch), sin(self.pitch)
        y2 = y * cp - point.z * sp
        z2 = y * sp + point.z * cp
        return Vec3(x, y2, z2)


@dataclass(frozen=True)
class ProjectedPoint:
    x: float
    y: float
    depth: float
    location: SurfaceLocation | None = None
    editable: bool = False


class PrecisionEngine:
    """Operaciones comunes de proyección y selección de superficie."""

    def __init__(self, camera: Camera3D | None = None):
        self.camera = camera or Camera3D()

    def project(
        self,
        point: Vec3,
        viewport_width: float,
        viewport_height: float,
        location: SurfaceLocation | None = None,
        editable: bool = False,
    ) -> ProjectedPoint:
        transformed = self.camera.rotate_world_to_camera(point)
        scale = min(viewport_width, viewport_height) * 0.45 * self.camera.zoom
        return ProjectedPoint(
            x=viewport_width * 0.5 + self.camera.pan_x + transformed.x * scale,
            y=viewport_height * 0.5 + self.camera.pan_y - transformed.z * scale,
            depth=-transformed.y,
            location=location,
            editable=editable,
        )

    def project_model(
        self,
        model: SurfaceModel,
        viewport_width: float,
        viewport_height: float,
        density: int = 24,
    ) -> list[ProjectedPoint]:
        result = []
        for sample in model.sample_surface(density):
            result.append(self.project(
                sample.point, viewport_width, viewport_height,
                sample.location, sample.editable and model.is_editable(sample.location),
            ))
        return result

    def pick_surface(
        self,
        projected: Iterable[ProjectedPoint],
        screen_x: float,
        screen_y: float,
        max_distance: float = 24.0,
    ) -> ProjectedPoint | None:
        """Elige una muestra editable cercana; entre solapadas prioriza la más frontal.

        Primero limita la selección a una tolerancia de pantalla. Dentro de esa
        vecindad selecciona la muestra con menor profundidad de cámara (la cara orientada hacia la cámara tiene profundidad menor), evitando
        que un clic frontal elija por error una muestra de la cara posterior.
        """
        candidates = []
        max_dist_sq = max_distance * max_distance
        for item in projected:
            if not item.editable or item.location is None:
                continue
            distance_sq = (item.x - screen_x) ** 2 + (item.y - screen_y) ** 2
            if distance_sq <= max_dist_sq:
                candidates.append((item.depth, distance_sq, item))
        if not candidates:
            return None
        candidates.sort(key=lambda entry: (entry[0], entry[1]))
        return candidates[0][2]

    @staticmethod
    def validate_location(model: SurfaceModel, location: SurfaceLocation) -> bool:
        """Valida la ubicación al cargar o guardar un marcador."""
        try:
            model.point_at(location)
            return model.is_editable(location)
        except (KeyError, ValueError, TypeError, IndexError):
            return False
