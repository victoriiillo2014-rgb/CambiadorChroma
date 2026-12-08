"""Visor 3D interactivo de referencias anatómicas para el ajuste de precisión de Modo YO.

Primera pieza autónoma: no se conecta aún al editor ni al guardado del perfil.
Usa únicamente Tkinter y la biblioteca estándar; los puntos se almacenan sobre
coordenadas paramétricas de la superficie para que sigan unidos al modelo al girarlo.
"""
from __future__ import annotations

import math
import tkinter as tk
from tkinter import ttk, messagebox


# Cada punto de referencia usa (ángulo alrededor del eje, altura normalizada).
# Las etiquetas orientan; no son botones ni zonas obligatorias de selección.
LANDMARKS = {
    "torso": [
        ("Cuello", 0.0, 0.98), ("Hombro izq.", -0.78, 0.88),
        ("Hombro der.", 0.78, 0.88), ("Pezón izq.", -0.42, 0.68),
        ("Pezón der.", 0.42, 0.68), ("Ombligo", 0.0, 0.34),
    ],
    "arm": [
        ("Hombro", 0.0, 0.98), ("Codo", 0.0, 0.52),
        ("Muñeca", 0.0, 0.08),
    ],
    "forearm": [
        ("Codo", 0.0, 0.98), ("Muñeca", 0.0, 0.08),
    ],
    "leg": [
        ("Cadera", 0.0, 0.98), ("Rodilla", 0.0, 0.52),
        ("Tobillo", 0.0, 0.06),
    ],
    "hand": [
        ("Muñeca", 0.0, 0.08), ("Nudillos", 0.0, 0.82),
        ("Base índice", -0.30, 0.90), ("Base meñique", 0.30, 0.90),
    ],
    "foot": [
        ("Tobillo", 0.0, 0.96), ("Talón", math.pi, 0.30),
        ("Base dedos", 0.0, 0.12),
    ],
}

SHAPE_NAMES = {
    "torso": "Pecho y torso",
    "arm": "Brazo",
    "forearm": "Antebrazo",
    "leg": "Pierna",
    "hand": "Mano",
    "foot": "Pie",
}


class Precision3DViewer:
    """Ventana 3D con rotación, zoom, desplazamiento y marcadores de superficie."""

    def __init__(self, parent, part="forearm", on_place=None, markers=None):
        self.parent = parent
        self.part = part if part in SHAPE_NAMES else "forearm"
        self.on_place = on_place
        self.markers = list(markers or [])
        self.yaw = -0.55
        self.pitch = 0.18
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.drag_origin = None
        self.photo = None
        self.selected = None

        self.win = tk.Toplevel(parent)
        self.win.title("Modo YO — Ajuste de precisión 3D")
        self.win.geometry("900x700")
        self.win.minsize(620, 480)
        self.win.transient(parent.winfo_toplevel())

        head = ttk.Frame(self.win, padding=10)
        head.pack(fill="x")
        ttk.Label(head, text=f"Referencias anatómicas · {SHAPE_NAMES[self.part]}",
                  font=("Segoe UI", 13, "bold")).pack(anchor="w")
        ttk.Label(head, text="Arrastra para girar · rueda para zoom · botón central o derecho para desplazar",
                  wraplength=850).pack(anchor="w", pady=(3, 0))

        tools = ttk.Frame(self.win, padding=(10, 0, 10, 8))
        tools.pack(fill="x")
        ttk.Button(tools, text="Vista frontal", command=self.front).pack(side="left")
        ttk.Button(tools, text="Vista lateral", command=self.side).pack(side="left", padx=4)
        ttk.Button(tools, text="Vista posterior", command=self.back).pack(side="left")
        ttk.Button(tools, text="Añadir ubicación", command=self.arm_placement).pack(side="right")

        self.canvas = tk.Canvas(self.win, background="#f5f6f7", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.canvas.bind("<Configure>", lambda _e: self.draw())
        self.canvas.bind("<ButtonPress-1>", self.begin_rotate)
        self.canvas.bind("<B1-Motion>", self.rotate_drag)
        self.canvas.bind("<ButtonRelease-1>", self.end_drag)
        self.canvas.bind("<ButtonPress-2>", self.begin_pan)
        self.canvas.bind("<B2-Motion>", self.pan_drag)
        self.canvas.bind("<ButtonPress-3>", self.begin_pan)
        self.canvas.bind("<B3-Motion>", self.pan_drag)
        self.canvas.bind("<MouseWheel>", self.wheel_zoom)
        self.canvas.bind("<Button-4>", lambda _e: self.zoom_by(1.1))
        self.canvas.bind("<Button-5>", lambda _e: self.zoom_by(0.9))
        self.placing = False
        self.canvas.bind("<Button-1>", self.click_surface, add="+")
        self.draw()

    def front(self):
        self.yaw, self.pitch = 0.0, 0.12
        self.draw()

    def side(self):
        self.yaw, self.pitch = math.pi / 2, 0.12
        self.draw()

    def back(self):
        self.yaw, self.pitch = math.pi, 0.12
        self.draw()

    def arm_placement(self):
        self.placing = True
        self.canvas.configure(cursor="crosshair")
        messagebox.showinfo("Colocar ubicación",
                            "Haz clic aproximadamente sobre la superficie del modelo. "
                            "Las referencias anatómicas te ayudan a orientar la posición.",
                            parent=self.win)

    def begin_rotate(self, event):
        if self.placing:
            return
        self.drag_origin = ("rotate", event.x, event.y)

    def begin_pan(self, event):
        self.drag_origin = ("pan", event.x, event.y)

    def rotate_drag(self, event):
        if not self.drag_origin or self.drag_origin[0] != "rotate":
            return
        _, x, y = self.drag_origin
        self.yaw += (event.x - x) * 0.012
        self.pitch = max(-1.35, min(1.35, self.pitch + (event.y - y) * 0.009))
        self.drag_origin = ("rotate", event.x, event.y)
        self.draw()

    def pan_drag(self, event):
        if not self.drag_origin or self.drag_origin[0] != "pan":
            return
        _, x, y = self.drag_origin
        self.pan_x += event.x - x
        self.pan_y += event.y - y
        self.drag_origin = ("pan", event.x, event.y)
        self.draw()

    def end_drag(self, _event):
        self.drag_origin = None

    def wheel_zoom(self, event):
        self.zoom_by(1.1 if event.delta > 0 else 0.9)

    def zoom_by(self, factor):
        self.zoom = max(0.45, min(3.5, self.zoom * factor))
        self.draw()

    def surface(self, angle, height):
        """Punto paramétrico 3D: ángulo circunferencial y altura [0,1]."""
        h = max(0.0, min(1.0, height))
        if self.part == "torso":
            # Torso ovalado: hombros/pecho anchos, cintura algo más estrecha.
            width = 0.34 + 0.20 * math.sin(math.pi * h) ** 0.65
            depth = 0.19 + 0.07 * math.sin(math.pi * h)
            z = (h - 0.5) * 1.65
        elif self.part in ("arm", "forearm", "leg"):
            if self.part == "arm":
                width = 0.15 + 0.08 * (1 - h) + 0.04 * math.sin(math.pi * h)
            elif self.part == "forearm":
                width = 0.105 + 0.055 * h
            else:
                width = 0.13 + 0.12 * (1 - h) + 0.025 * math.sin(math.pi * h)
            depth = width * 0.82
            z = (h - 0.5) * 1.8
        elif self.part == "hand":
            width = 0.20 + 0.07 * h
            depth = 0.075 + 0.025 * h
            z = (h - 0.5) * 0.95
        else:  # pie
            width = 0.14 + 0.10 * (1 - h)
            depth = 0.11 + 0.07 * (1 - h)
            z = (h - 0.5) * 1.15
        return (width * math.sin(angle), depth * math.cos(angle), z)

    def transform(self, point):
        x, y, z = point
        cy, sy = math.cos(self.yaw), math.sin(self.yaw)
        x, y = x * cy - y * sy, x * sy + y * cy
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        y, z = y * cp - z * sp, y * sp + z * cp
        return x, y, z

    def project(self, point):
        x, y, z = self.transform(point)
        scale = min(self.canvas.winfo_width(), self.canvas.winfo_height()) * 0.48 * self.zoom
        return (self.canvas.winfo_width() / 2 + self.pan_x + x * scale,
                self.canvas.winfo_height() / 2 + self.pan_y - z * scale, y)

    def draw(self):
        if not hasattr(self, "canvas") or not self.canvas.winfo_exists():
            return
        self.canvas.delete("all")
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        if width < 10 or height < 10:
            return

        # Malla de superficie. Las líneas se dibujan por profundidad aproximada.
        for h in [i / 18 for i in range(19)]:
            pts = [self.project(self.surface(a, h)) for a in [i * math.tau / 48 for i in range(49)]]
            self.canvas.create_line(*[coord for p in pts for coord in p[:2]],
                                   fill="#9aa3ad", width=1)
        for i in range(24):
            a = i * math.tau / 24
            pts = [self.project(self.surface(a, h)) for h in [j / 18 for j in range(19)]]
            self.canvas.create_line(*[coord for p in pts for coord in p[:2]],
                                   fill="#b5bdc6", width=1)

        # Etiquetas anatómicas como guías visuales; no son botones.
        for label, angle, h in LANDMARKS[self.part]:
            x, y, depth = self.project(self.surface(angle, h))
            self.canvas.create_oval(x-4, y-4, x+4, y+4, fill="#2463a6", outline="white", width=1)
            offset = 12 if x < width / 2 else -12
            self.canvas.create_text(x+offset, y-8, text=label,
                                   anchor="w" if offset > 0 else "e",
                                   fill="#24496c", font=("Segoe UI", 9, "bold"))

        # Las ubicaciones se recalculan desde sus coordenadas de superficie.
        for index, marker in enumerate(self.markers):
            angle, h = marker.get("angle", 0.0), marker.get("height", 0.5)
            x, y, _depth = self.project(self.surface(angle, h))
            self.canvas.create_oval(x-6, y-6, x+6, y+6,
                                   fill="#d33b42", outline="white", width=2)
            self.canvas.create_text(x+10, y, text=marker.get("name", f"Detalle {index+1}"),
                                   anchor="w", fill="#8b2026", font=("Segoe UI", 9))

        self.canvas.create_text(12, height-12,
            text="Modelo esquemático de orientación · usa referencias anatómicas, no escala clínica",
            anchor="sw", fill="#666666", font=("Segoe UI", 8))

    def click_surface(self, event):
        if not self.placing:
            return
        # Busca el punto de malla visible más cercano al clic y guarda sus coordenadas
        # paramétricas. La ubicación queda adherida al modelo al rotar.
        best = None
        best_dist = float("inf")
        for h_i in range(1, 180):
            h = h_i / 180
            for a_i in range(360):
                angle = a_i * math.tau / 360
                x, y, depth = self.project(self.surface(angle, h))
                dist = (x-event.x)**2 + (y-event.y)**2
                if dist < best_dist:
                    best_dist = dist
                    best = (angle, h, depth)
        if best is None:
            return
        name = f"Detalle {len(self.markers)+1}"
        self.markers.append({"name": name, "angle": best[0], "height": best[1]})
        self.placing = False
        self.canvas.configure(cursor="")
        self.draw()
        if self.on_place:
            self.on_place(dict(self.markers[-1]))

    def get_markers(self):
        return [dict(marker) for marker in self.markers]
