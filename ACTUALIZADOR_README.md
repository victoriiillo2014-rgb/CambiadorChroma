# Actualizador modular de Cambiador

## Estado
Esta es la primera base del actualizador. Todavía no está conectado al arranque
de la aplicación ni se distribuye como un ejecutable independiente. No modifica
la versión estable ni el EXE de arranque.

## Diseño de seguridad
- Se ejecuta por separado con Cambiador completamente cerrado.
- Descarga el manifiesto y el ZIP únicamente por HTTPS.
- Comprueba SHA-256 del ZIP y de cada módulo antes de instalar nada.
- Solo acepta rutas dentro de `cambiador/`; no toca `Cambiador.exe`,
  `config.json`, fotografías, modelos ni otros datos del usuario.
- Prepara todos los archivos y valida sus hashes antes de sustituirlos.
- Guarda los módulos anteriores en `actualizador_backup/` y restaura los
  archivos si una sustitución falla.
- Si la descarga o validación falla, no comienza la instalación.

## Manifiesto esperado
El manifiesto JSON remoto tiene esta estructura:

```json
{
  "version": "0.1.1",
  "package_url": "https://servidor.example/modulos.zip",
  "package_sha256": "HASH_SHA256_DEL_ZIP",
  "files": {
    "cambiador/prompts.py": "HASH_SHA256_DEL_ARCHIVO",
    "cambiador/constantes.py": "HASH_SHA256_DEL_ARCHIVO"
  }
}
```

El ZIP debe contener exactamente los archivos indicados, con esas rutas desde
la raíz. Se publicarán hashes reales al preparar cada versión; los valores de
ejemplo no son utilizables.

## Uso técnico de prueba
Con la aplicación cerrada y Python disponible:

```powershell
python actualizador.py --manifest-url https://servidor/manifest.json
```

## Pendiente antes de activarlo para usuarios
1. Generar y publicar automáticamente el manifiesto y el ZIP de módulos en cada
   versión.
2. Probar actualización, interrupción, restauración y repetición en Windows.
3. Preparar una forma cómoda de ejecutar el actualizador sin exigir Python.
4. Integrarlo con el inicio de Cambiador solo después de superar esas pruebas.
