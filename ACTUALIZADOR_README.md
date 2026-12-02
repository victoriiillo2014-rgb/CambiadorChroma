# Actualizador modular de Cambiador

## Uso en Windows

1. Descarga \`Actualizador.exe\` desde la versión de prueba.
2. Colócalo en la misma carpeta que \`Cambiador.exe\`.
3. Conserva intacta la carpeta \`_internal\` (o la carpeta \`cambiador\`, según la distribución).
4. Cierra Cambiador y abre \`Actualizador.exe\` con doble clic.
5. Pulsa **Buscar y actualizar** y confirma.

El actualizador muestra una ventana; no necesita abrir PowerShell ni escribir comandos.

## Qué actualiza y qué conserva

- Solo instala archivos dentro de \`cambiador/\`.
- No sustituye \`Cambiador.exe\`, ni toca fotografías, configuración, modelos o datos.
- Descarga el manifiesto y el ZIP por HTTPS y verifica SHA-256 antes de instalar.
- Prepara todos los módulos y comprueba sus hashes antes de sustituirlos.
- Guarda la versión anterior en \`actualizador_backup/\` y restaura los archivos si falla una sustitución.
- Se ejecuta manualmente, con Cambiador cerrado. No se inicia en segundo plano.

## Estado

Esta compilación incorpora la interfaz gráfica siguiendo el flujo del actualizador de MotorLocal. La compilación de GitHub no sustituye la prueba real en Windows: hay que confirmar que la ventana abre y que la actualización y la restauración funcionan en la instalación modular.
