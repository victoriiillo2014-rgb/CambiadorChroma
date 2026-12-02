# Cambiador modular (distribución inicial)

Esta rama contiene la primera separación del programa en módulos externos.

## Ejecutar
Descomprime el ZIP completo y ejecuta `Cambiador.exe` desde la carpeta extraída. No muevas el EXE fuera de esa carpeta: necesita los archivos de soporte que lo acompañan.

## Módulos
- `cambiador/constantes.py`: opciones compartidas.
- `cambiador/configuracion.py`: preferencias y carpetas.
- `cambiador/vistas_imagen.py`: controles y recortes de imagen.
- `cambiador/prompts.py`: construcción de instrucciones.
- `app.py`: interfaz y coordinación principal.

## Importante
Esta es una versión preliminar para iniciar la migración modular. Conserva la versión estable anterior. El actualizador automático todavía no está incluido; se añadirá después de validar esta distribución.
