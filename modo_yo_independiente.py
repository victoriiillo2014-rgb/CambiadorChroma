"""Punto de entrada de Modo YO independiente.

No importa app.py ni inicia la generación de Cambiador. El perfil YO se crea,
edita y guarda localmente como archivo .yo.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from cambiador.modo_yo import ModoYOEditor


class ModoYOApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("Modo YO — Perfil personal")
        root.geometry("560x300")
        root.minsize(480, 260)

        shell = ttk.Frame(root, padding=24)
        shell.pack(fill="both", expand=True)

        ttk.Label(shell, text="Modo YO", font=("Segoe UI", 22, "bold")).pack(anchor="w")
        ttk.Label(
            shell,
            text=(
                "Crea tu perfil personal con fotografías recortadas por zonas "
                "corporales y peculiaridades individuales. Todo se guarda en un "
                "archivo .yo local; esta aplicación no envía imágenes ni genera "
                "paquetes para Google."
            ),
            wraplength=500,
            justify="left",
        ).pack(anchor="w", pady=(12, 22))

        ttk.Button(
            shell,
            text="Abrir editor de mi perfil YO",
            command=self.open_editor,
        ).pack(anchor="w")

        ttk.Label(
            shell,
            text="Aplicación independiente · No necesita tener Cambiador abierto",
            foreground="#666666",
        ).pack(anchor="w", side="bottom")

    def open_editor(self):
        ModoYOEditor(self.root)


def main() -> None:
    root = tk.Tk()
    ModoYOApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
