import json
import math
import tkinter as tk
from tkinter import filedialog, messagebox


class BackViewer:
    """Prototipo incremental del módulo ESPALDA: referencias y giro horizontal limitado."""

    BACK_CENTER = math.pi
    YAW_LIMIT = 1.12  # aprox. 64 grados hacia cada costado; no alcanza el pecho.

    def __init__(self, root):
        self.root = root
        root.title("Modo YO — ESPALDA · prueba de referencias")
        root.geometry("1100x760")
        root.minsize(760, 560)

        self.yaw = self.BACK_CENTER
        self.zoom = 1.0
        self.panx = 0.0
        self.pany = 0.0
        self.points = []
        self.drag = None
        self.mode = False

        bar = tk.Frame(root)
        bar.pack(fill="x", padx=8, pady=8)
        tk.Button(bar, text="Colocar peculiaridad", command=self.place).pack(side="left", padx=3)
        tk.Button(bar, text="Guardar posiciones", command=self.save).pack(side="left", padx=3)
        tk.Label(
            bar,
            text="Arrastrar horizontal: girar hacia los costados · Rueda: zoom · Botón derecho: desplazar",
        ).pack(side="left", padx=12)

        self.canvas = tk.Canvas(root, bg="#f3f4f6", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.canvas.bind("<Configure>", lambda _e: self.draw())
        self.canvas.bind("<ButtonPress-1>", self.down)
        self.canvas.bind("<B1-Motion>", self.move)
        self.canvas.bind("<ButtonRelease-1>", self.up)
        self.canvas.bind("<ButtonPress-3>", self.pan_down)
        self.canvas.bind("<B3-Motion>", self.pan_move)
        self.canvas.bind("<MouseWheel>", self.wheel)
        self.canvas.bind("<Button-4>", lambda _e: self.zoom_by(1.1))
        self.canvas.bind("<Button-5>", lambda _e: self.zoom_by(0.9))
        self.draw()

    @property
    def yaw_min(self):
        return self.BACK_CENTER - self.YAW_LIMIT

    @property
    def yaw_max(self):
        return self.BACK_CENTER + self.YAW_LIMIT

    def place(self):
        self.mode = True
        self.canvas.config(cursor="crosshair")
        messagebox.showinfo(
            "Colocar peculiaridad",
            "Haz clic en el punto aproximado de la espalda. En esta prueba se conserva el registro 2D anterior.",
        )

    def save(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON", "*.json")],
            initialfile="peculiaridades_espalda.json",
        )
        if path:
            data = {
                "zona": "espalda",
                "version_prueba": 2,
                "restricciones_giro": {
                    "eje": "vertical",
                    "solo_horizontal": True,
                    "centro_espalda_rad": round(self.BACK_CENTER, 4),
                    "limite_lateral_rad": round(self.YAW_LIMIT, 4),
                    "rango_rad": [round(self.yaw_min, 4), round(self.yaw_max, 4)],
                },
                "sistema_coordenadas": "proyeccion_2d_provisional",
                "puntos": self.points,
            }
            with open(path, "w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=2)
            messagebox.showinfo("Guardado", "Posiciones y configuración de giro guardadas.")

    def down(self, event):
        if self.mode:
            return
        self.drag = (event.x, event.y, self.yaw)

    def move(self, event):
        if self.drag and not self.mode:
            start_x, _start_y, start_yaw = self.drag
            requested = start_yaw + (event.x - start_x) * 0.008
            self.yaw = max(self.yaw_min, min(self.yaw_max, requested))
            self.draw()

    def up(self, event):
        if self.mode:
            self.points.append({
                "x": round((event.x - self.cx) / self.scale, 4),
                "y": round((event.y - self.cy) / self.scale, 4),
                "yaw": round(self.yaw, 4),
            })
            self.mode = False
            self.canvas.config(cursor="")
            self.draw()
        self.drag = None

    def pan_down(self, event):
        self.pan_drag = (event.x, event.y, self.panx, self.pany)

    def pan_move(self, event):
        if hasattr(self, "pan_drag") and self.pan_drag:
            x, y, px, py = self.pan_drag
            self.panx = px + event.x - x
            self.pany = py + event.y - y
            self.draw()

    def wheel(self, event):
        self.zoom_by(1.1 if event.delta > 0 else 0.9)

    def zoom_by(self, factor):
        self.zoom = max(0.55, min(3.0, self.zoom * factor))
        self.draw()

    def project(self, x, y, z=0.0):
        ca, sa = math.cos(self.yaw), math.sin(self.yaw)
        rx = x * ca - z * sa
        depth = x * sa + z * ca
        return self.cx + rx * self.scale, self.cy + y * self.scale, depth

    def line3d(self, points, color, width=2, dash=None, smooth=False):
        projected = [self.project(*p) for p in points]
        coords = [value for point in projected for value in point[:2]]
        self.canvas.create_line(*coords, fill=color, width=width, dash=dash, smooth=smooth)

    def oval3d(self, x, y, rx, ry, fill, outline=""):
        px, py, _ = self.project(x, y, 0)
        rxx = max(2, abs(rx * self.scale * math.cos(self.yaw)))
        ryy = max(2, ry * self.scale)
        self.canvas.create_oval(px-rxx, py-ryy, px+rxx, py+ryy,
                                fill=fill, outline=outline or fill)

    def label3d(self, x, y, text, anchor="w", color="#62564f"):
        px, py, _ = self.project(x, y, 0)
        self.canvas.create_text(px, py, text=text, anchor=anchor,
                                fill=color, font=("Segoe UI", 9, "bold"))

    def draw(self):
        c = self.canvas
        c.delete("all")
        width = max(c.winfo_width(), 1)
        height = max(c.winfo_height(), 1)
        self.cx = width / 2 + self.panx
        self.cy = height / 2 + self.pany
        self.scale = min(width / 3.2, height / 2.5) * self.zoom

        # Referencias exteriores: brazos, codos y muñecas. No son editables en ESPALDA.
        for side in (-1, 1):
            shoulder = (side * 0.48, 0.70, 0)
            elbow = (side * 0.78, 0.08, 0)
            wrist = (side * 0.91, -0.55, 0)
            hand = (side * 0.94, -0.76, 0)
            p1 = self.project(*shoulder)
            p2 = self.project(*elbow)
            p3 = self.project(*wrist)
            p4 = self.project(*hand)
            c.create_line(p1[0], p1[1], p2[0], p2[1], p3[0], p3[1],
                          p4[0], p4[1], fill="#b98f78", width=max(10, int(0.10*self.scale)),
                          capstyle=tk.ROUND, joinstyle=tk.ROUND, smooth=True)
            for x, y, name in [(side*0.78, 0.08, "Codo"), (side*0.91, -0.55, "Muñeca")]:
                px, py, _ = self.project(x, y, 0)
                c.create_oval(px-5, py-5, px+5, py+5, fill="#7d665a", outline="white")
                self.label3d(x + side*0.06, y, name, anchor="w" if side > 0 else "e")

        # Cuello y cabeza como referencias anatómicas no editables.
        self.oval3d(0, 1.12, 0.19, 0.25, "#cda58f", "#80695d")
        neck_top = self.project(0, 1.00, 0)
        neck_bottom = self.project(0, 0.77, 0)
        c.create_line(neck_top[0], neck_top[1], neck_bottom[0], neck_bottom[1],
                      fill="#b98f78", width=max(18, int(0.20*self.scale)), capstyle=tk.ROUND)
        self.label3d(0.25, 1.18, "Cabeza (referencia)")
        self.label3d(0.24, 0.91, "Cuello / nuca")

        # Silueta esquemática original: se conserva deliberadamente como base de esta iteración.
        sections = [
            (-1.35, .30, .23), (-1.15, .42, .25), (-.78, .53, .27),
            (-.35, .48, .22), (0, .39, .20), (.35, .43, .22),
            (.65, .55, .24), (.90, .48, .21), (1.05, .28, .16),
        ]
        left = [self.project(-rx, y, 0) for y, rx, _rz in sections]
        right = [self.project(rx, y, 0) for y, rx, _rz in sections]
        polygon = [(p[0], p[1]) for p in left + right[::-1]]
        if len(polygon) > 2:
            c.create_polygon(polygon, fill="#d7b6a0", outline="#725d52",
                             width=2, smooth=True)

        # Líneas anatómicas de referencia sobre la espalda.
        self.line3d([(-.43, .61, 0), (-.25, .48, 0), (0, .42, 0),
                     (.25, .48, 0), (.43, .61, 0)], "#9b7765", 2, smooth=True)
        self.label3d(.47, .55, "Omóplato der.")
        self.label3d(-.47, .55, "Omóplato izq.", anchor="e")
        self.line3d([(0, .67, 0), (0, .35, 0), (0, -.05, 0),
                     (0, -.48, 0), (0, -.80, 0)], "#8c6b5b", 2, dash=(3, 3), smooth=True)
        self.label3d(.05, .17, "Columna")
        self.line3d([(-.40, -.28, 0), (-.22, -.35, 0), (0, -.37, 0),
                     (.22, -.35, 0), (.40, -.28, 0)], "#a17f6b", 2, smooth=True)
        self.label3d(.43, -.31, "Cintura")
        self.line3d([(-.47, -1.02, 0), (-.25, -1.08, 0), (0, -1.10, 0),
                     (.25, -1.08, 0), (.47, -1.02, 0)], "#9a6f60", 2, smooth=True)
        self.label3d(.48, -1.03, "Límite superior glúteos")
        # Referencia de ropa interior: guía visual, no límite de edición anatómica definitivo.
        self.line3d([(-.49, -1.22, 0), (-.30, -1.18, 0), (0, -1.17, 0),
                     (.30, -1.18, 0), (.49, -1.22, 0)], "#765b50", 2, dash=(5, 3), smooth=True)
        self.label3d(.51, -1.22, "Línea de braguitas")

        # Las marcas siguen siendo las coordenadas de pantalla de la prueba original.
        for index, point in enumerate(self.points):
            x = self.cx + point["x"] * self.scale
            y = self.cy + point["y"] * self.scale
            c.create_oval(x-7, y-7, x+7, y+7, fill="#d62828",
                          outline="white", width=2)
            c.create_text(x+12, y-10, text=str(index+1),
                          fill="#8b1111", anchor="w")

        # Indicador del límite de giro actual.
        angle = math.degrees(self.yaw - self.BACK_CENTER)
        c.create_text(16, 16, text="ESPALDA · referencias anatómicas (no editables)",
                      anchor="nw", fill="#444", font=("Segoe UI", 10, "bold"))
        c.create_text(16, 39,
                      text=f"Giro lateral: {angle:+.0f}°   ·   límites: ±{math.degrees(self.YAW_LIMIT):.0f}°",
                      anchor="nw", fill="#555")
        c.create_text(16, 62,
                      text="Prototipo esquemático: la geometría y las marcas aún no son una superficie 3D anatómica.",
                      anchor="nw", fill="#777")


if __name__ == "__main__":
    root = tk.Tk()
    BackViewer(root)
    root.mainloop()
