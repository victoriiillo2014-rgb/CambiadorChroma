# Primer arranque copia

Copia de trabajo aislada para incorporar el asistente de Primer arranque a la versión normal de Cambiador.

## Contenido deliberadamente mínimo

La rama `main` ya contiene estos módulos y no hay que duplicarlos:
- `cambiador/bienvenida.py`: asistente, bienvenida, condiciones, selección/validación/guardado de carpetas, ajustes rápidos y tutoriales.
- `cambiador/condiciones.py`: texto y registro independiente de aceptación de condiciones en el perfil de Windows.

Por tanto, la pieza de integración que falta en la versión normal es conectar el asistente con el arranque de `app.py`. El archivo `integracion_app.py.patch` contiene únicamente ese cambio.

## Incorporación prevista

1. Añadir el import de `show_first_run` en `app.py`.
2. Invocarlo después de crear `App()` y configurar `report_callback_exception`, antes de `mainloop()`.
3. No incorporar `app_compartir.py`, configuración JSON exclusiva de compartir ni lógica de arranque específica de esa distribución.

## Comprobaciones antes de integrar

- La carpeta de imágenes predeterminada del asistente debe coincidir con la carpeta estándar de Cambiador definida en `cambiador/configuracion.py` (actualmente `Documentos/Imagenes`); el asistente actual usa un valor predeterminado distinto cuando no existe una ruta guardada. Ajustar esa inicialización al integrar.
- El flujo opcional «¿Quieres crear tu YO virtual?» se acordó como parte del primer arranque, pero no está implementado en el `bienvenida.py` actual. No se incluye código ficticio en esta copia; habrá que añadir esa pantalla y conectarla con el editor/perfil «Yo» cuando esa función esté disponible.
- El marcador `.cambiador_primer_arranque_completado` evita repetir el asistente en los siguientes inicios.

Esta copia no modifica `main` ni incorpora todavía el asistente a la versión normal.
