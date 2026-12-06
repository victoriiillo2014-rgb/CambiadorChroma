"""Asistente de primer arranque y acceso directo a las instrucciones."""
import tkinter as tk
from tkinter import messagebox, ttk

from .configuracion import app_folder, save_config
from .constantes import CHECK_OPTIONS, CHECK_DEFAULTS
from .condiciones import accept_current_terms, TERMS_TEXT


WELCOME_MARKER = ".cambiador_primer_arranque_completado"


def _marker_path():
    return app_folder() / WELCOME_MARKER


def show_first_run(app):
    """Muestra el asistente solo cuando todavía no se ha completado."""
    if _marker_path().exists():
        app.deiconify()
        return
    _show_wizard(app, first_run=True, start_page=0)


def show_relearn_instructions(app):
    """Abre directamente la explicación de funcionamiento, sin repetir el arranque."""
    _show_wizard(app, first_run=False, start_page=4)


def _show_wizard(app, first_run, start_page):
    win = tk.Toplevel(app)
    win.title("Bienvenido a Cambiador")
    win.geometry("760x650")
    win.minsize(620, 520)
    # En el primer arranque, la bienvenida debe ser independiente de la ventana
    # principal: así podemos ocultar esta última sin que Windows oculte también
    # el asistente. En las instrucciones posteriores sí mantenemos la relación modal.
    if not first_run:
        win.transient(app)
    if first_run:
        win.protocol("WM_DELETE_WINDOW", app.destroy)
    else:
        win.protocol("WM_DELETE_WINDOW", win.destroy)

    outer = ttk.Frame(win, padding=18)
    outer.pack(fill="both", expand=True)
    heading = ttk.Label(outer, text="", font=("Segoe UI", 16, "bold"))
    heading.pack(anchor="w", pady=(0, 8))
    intro = ttk.Label(outer, text="", wraplength=700, justify="left")
    intro.pack(anchor="w", fill="x", pady=(0, 8))

    settings_frame = ttk.LabelFrame(outer, text="Ajustes rápidos", padding=10)
    settings_vars = {}
    saved_defaults = app.cfg.get("ajustes_iniciales", {})
    for key, label in CHECK_OPTIONS:
        settings_vars[key] = tk.BooleanVar(
            master=win,
            value=bool(saved_defaults.get(key, CHECK_DEFAULTS.get(key, False))),
        )

    text_frame = ttk.Frame(outer)
    text_frame.pack(fill="both", expand=True)
    text_frame.rowconfigure(0, weight=1)
    text_frame.columnconfigure(0, weight=1)
    viewer = tk.Text(text_frame, wrap="word", padx=12, pady=10, font=("Segoe UI", 10))
    scroll = ttk.Scrollbar(text_frame, orient="vertical", command=viewer.yview)
    viewer.grid(row=0, column=0, sticky="nsew")
    scroll.grid(row=0, column=1, sticky="ns")

    buttons = ttk.Frame(outer)
    buttons.pack(fill="x", pady=(14, 0))
    back_button = ttk.Button(buttons, text="Atrás")
    back_button.pack(side="left")
    next_button = ttk.Button(buttons, text="Aceptar")
    next_button.pack(side="right")

    state = {"page": start_page, "part": 1}

    page1_text = (
        "Cambiador es una aplicación creada para preparar fotografías y referencias "
        "visuales, y organizar las instrucciones que después utilizarás en una inteligencia "
        "artificial para realizar la transformación.\n\n"
        "La aplicación fue desarrollada por Victor Ortiz.\n\n"
        "Para generar imágenes necesitarás conexión a Internet y una cuenta activa de "
        "Google/Gemini o ChatGPT en tu navegador.\n\n"
        "A continuación podrás revisar unos ajustes iniciales, leer las condiciones de uso "
        "y conocer cómo funciona Cambiador."
    )
    page4_text = (
        "Todo empezó con una idea muy sencilla: hacer la pose típica de Sheldon "
        "presentando «Diversión con banderas».\n\n"
        "Me llamo Victor Ortiz, y nunca imaginé que esa sencilla tarea acabaría en lo "
        "que estás a punto de ver."
    )
    page5a_text = (
        "1. ELIGE LA FOTOGRAFÍA DE PARTIDA\n\n"
        "En la primera casilla es obligatorio subir una fotografía de referencia. Es la "
        "imagen que Cambiador utilizará como punto de partida para realizar la transformación.\n\n"
        "Preferiblemente, utiliza una fotografía en la que lleves un mono de un solo color. "
        "Esto facilita la identificación de los rasgos físicos y la conservación de la apariencia "
        "de la persona de la fotografía original.\n\n"
        "2. AÑADE TUS MODELOS DE REFERENCIA\n\n"
        "Una vez seleccionada la fotografía inicial, puedes añadir modelos de referencia "
        "en las distintas casillas disponibles: pelo, ropa, pose, uñas, accesorios y otros "
        "elementos que quieras incorporar o modificar.\n\n"
        "3. SIGUE PERSONALIZANDO\n\n"
        "Si bajas por la pantalla encontrarás más opciones de personalización que te "
        "permitirán ajustar el resultado a tu gusto. Puedes combinar las referencias y "
        "las opciones disponibles para conseguir una transformación más completa."
    )
    page5b_text = (
        "4. PULSA «GENERAR»\n\n"
        "Cuando hayas terminado de seleccionar la fotografía, las referencias y las "
        "opciones de personalización, pulsa el botón «Generar», situado en la parte superior.\n\n"
        "SI HAS UTILIZADO POCAS FOTOGRAFÍAS\n\n"
        "Aparecerá una ventana para confirmar el proceso. Al aceptarla, se abrirá una "
        "carpeta en segundo plano que puedes cerrar si quieres. El contenido ya estará "
        "en el portapapeles: entra en la IA que prefieras y pulsa Ctrl + V (Pegar). "
        "Aparecerán las fotografías y el mensaje de instrucciones preparado por Cambiador. "
        "Envía la consulta y la IA se encargará del resto.\n\n"
        "SI HAS UTILIZADO MUCHAS FOTOGRAFÍAS\n\n"
        "Cambiador dividirá el trabajo en tantas partes como sean necesarias. Cada parte "
        "contendrá un máximo de 9 fotografías, contando la imagen base.\n\n"
        "Pulsa «Copiar parte 1», pega el contenido en la IA y envía la consulta. Después "
        "vuelve a Cambiador, pulsa «Copiar parte 2» y repite el proceso. Continúa con las "
        "siguientes partes si las hay, siempre en orden y dentro de la misma conversación.\n\n"
        "No tienes que organizar las instrucciones ni las fotografías manualmente. "
        "Cambiador prepara cada parte para que la IA mantenga el orden de las indicaciones "
        "y sus referencias correspondientes.\n\n"
        "Si has entendido todo esto, habrás visto que es muy sencillito (para gente como yo, "
        "de pensar poquito pero de manera eficiente).\n\n"
        "Al pulsar «Aceptar», por fin aparecerás en la pantalla principal."
    )

    def save_quick_settings():
        values = {key: bool(var.get()) for key, var in settings_vars.items()}
        app.cfg["ajustes_iniciales"] = values
        save_config(app.cfg)
        for key, var in app.check_vars.items():
            if key in values:
                var.set(values[key])

    def scroll_changed(first, last):
        scroll.set(first, last)
        if state["page"] == 2 and float(last) >= 0.999:
            next_button.configure(state="normal")

    viewer.configure(yscrollcommand=scroll_changed)

    def update_terms_gate():
        if state["page"] == 2:
            try:
                next_button.configure(state="normal" if viewer.yview()[1] >= 0.999 else "disabled")
            except tk.TclError:
                next_button.configure(state="disabled")

    def render():
        page = state["page"]
        settings_frame.pack_forget()
        viewer.configure(state="normal")
        viewer.delete("1.0", "end")
        intro.configure(text="")
        next_button.configure(state="normal")
        back_button.configure(text="Atrás")

        if page == 0:
            heading.configure(text="Bienvenida")
            intro.configure(text="¡Bienvenido/a a Cambiador!")
            viewer.insert("1.0", page1_text)
        elif page == 1:
            heading.configure(text="Ajustes rápidos")
            intro.configure(
                text="Marca las opciones que quieres activadas por defecto. "
                     "Podrás cambiarlas más adelante desde «Ajustes iniciales»."
            )
            settings_frame.pack(fill="x", pady=(0, 8), before=text_frame)
            for child in settings_frame.winfo_children():
                child.destroy()
            for row, (key, label) in enumerate(CHECK_OPTIONS):
                ttk.Checkbutton(
                    settings_frame, text=label, variable=settings_vars[key]
                ).grid(row=row, column=0, sticky="w", pady=2)
            viewer.insert("1.0", "Estos ajustes se aplicarán al iniciar un nuevo trabajo y al utilizar «Limpiar todo».")
        elif page == 2:
            heading.configure(text="Condiciones de uso")
            intro.configure(
                text="Antes de continuar, lee las condiciones de uso. El botón «Aceptar» "
                     "se habilitará cuando hayas llegado al final del texto.\n\n"
                     "Si decides aceptarlas sin leerlas, yo ya he cumplido con la legalidad vigente, allá tú."
            )
            viewer.insert("1.0", TERMS_TEXT)
            next_button.configure(state="disabled")
        elif page == 3:
            heading.configure(text="Cómo nació Cambiador")
            intro.configure(text="Una pequeña idea que fue creciendo.")
            viewer.insert("1.0", page4_text)
        elif page == 4 and state["part"] == 1:
            heading.configure(text="Cómo funciona Cambiador · 1/2")
            intro.configure(text="Primero, prepara la fotografía y las referencias.")
            viewer.insert("1.0", page5a_text)
            if not first_run:
                back_button.configure(text="Cerrar")
        elif page == 4:
            heading.configure(text="Cómo funciona Cambiador · 2/2")
            intro.configure(text="Por último, genera y envía las instrucciones a la IA.")
            viewer.insert("1.0", page5b_text)
            next_button.configure(text="Aceptar")
        viewer.configure(state="disabled")
        viewer.yview_moveto(0)
        if page == 2:
            next_button.configure(state="disabled")
            win.after(120, update_terms_gate)
        if page == 4 and state["part"] == 1:
            next_button.configure(text="Continuar")
        if page < 4:
            next_button.configure(text="Aceptar")

    def go_back():
        if state["page"] == 4:
            if state["part"] == 2:
                state["part"] = 1
                render()
            elif not first_run:
                win.destroy()
            else:
                state["page"] = 3
                render()
        elif state["page"] > 0:
            state["page"] -= 1
            render()

    def go_next():
        page = state["page"]
        if page == 0:
            state["page"] = 1
            render()
        elif page == 1:
            save_quick_settings()
            state["page"] = 2
            render()
        elif page == 2:
            if viewer.yview()[1] < 0.999:
                return
            if not accept_current_terms():
                messagebox.showerror(
                    "No se pudo guardar la aceptación",
                    "No se ha podido guardar la aceptación de las condiciones. La aplicación seguirá bloqueada.",
                    parent=win,
                )
                return
            state["page"] = 3
            render()
        elif page == 3:
            state["page"] = 4
            state["part"] = 1
            render()
        elif page == 4 and state["part"] == 1:
            state["part"] = 2
            render()
        elif page == 4:
            if first_run:
                try:
                    _marker_path().write_text("Primer arranque completado", encoding="utf-8")
                except OSError as exc:
                    messagebox.showerror(
                        "No se pudo guardar el primer arranque",
                        f"No se ha podido guardar el estado del asistente.\n\nDetalle: {exc}",
                        parent=win,
                    )
                    return
            win.destroy()
            if first_run:
                app.deiconify()
                app.lift()
                app.focus_force()
                try:
                    app.state("zoomed")
                except tk.TclError:
                    pass

    back_button.configure(command=go_back)
    next_button.configure(command=go_next)
    if not first_run:
        back_button.configure(text="Cerrar")
    render()
    win.update_idletasks()

    # Centrar el asistente en la pantalla, no respecto a la ventana principal.
    width = max(win.winfo_reqwidth(), 760)
    height = max(win.winfo_reqheight(), 650)
    x = max(0, (win.winfo_screenwidth() - width) // 2)
    y = max(0, (win.winfo_screenheight() - height) // 2)
    win.geometry(f"{width}x{height}+{x}+{y}")
    win.lift()
    win.wait_visibility()

    if first_run:
        # Ocultar la pantalla principal solo cuando la bienvenida ya está visible.
        app.withdraw()
    win.grab_set()
    win.focus_force()
    win.wait_window()
