# Cambiador 1.10gC (compartir)

Esta distribución parte del código de Cambiador 1.10g y conserva sus funciones. Se diferencia de la instalación independiente del propietario en que incorpora el asistente de Primer arranque para cada copia instalada.

## Primer arranque

Al abrir Cambiador por primera vez:

1. Se muestra la bienvenida y la historia de la aplicación.
2. Es necesario leer hasta el final y aceptar las condiciones de uso.
3. Se eligen las carpetas de Modelos/prompts e Imágenes.
4. Se configuran los ajustes rápidos.
5. Se muestran los dos apartados del tutorial.

Al terminar se guarda el marcador `.cambiador_primer_arranque_completado` junto a la instalación. El asistente no vuelve a aparecer en los siguientes inicios de esa copia.

## Carpetas predeterminadas

- **Modelos/prompts:** carpeta `Modelos` junto a la instalación.
- **Imágenes:** `Documentos/Imagenes` del usuario, usando el mismo criterio de rutas que la configuración de Cambiador 1.10g.

El usuario puede elegir otras carpetas durante el asistente. Las rutas elegidas se guardan en un archivo de configuración propio de esta distribución, separado de la instalación independiente.

## Recursos incluidos

El archivo `Yo.png` se conserva en la raíz del paquete de distribución como recurso adicional.

## Distribución

El ZIP contiene la aplicación empaquetada, este documento y `Yo.png`. No incluye el actualizador de la versión Vic.
