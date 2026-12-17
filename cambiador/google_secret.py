"""Almacenamiento seguro de la clave de Google en Credenciales de Windows."""
import os

_SERVICE = "Cambiador-1.80GOOGLE"
_ACCOUNT = "Gemini-API"


def _windows_keyring():
    if os.name != "nt":
        raise RuntimeError(
            "El almacenamiento seguro de la clave está disponible en Windows."
        )
    try:
        import keyring
    except ImportError as exc:
        raise RuntimeError(
            "Falta el componente de almacenamiento seguro. Reinstala Cambiador."
        ) from exc

    backend = keyring.get_keyring()
    if not type(backend).__module__.startswith("keyring.backends.Windows"):
        raise RuntimeError(
            "No está disponible el Administrador de credenciales de Windows. "
            "La clave no se guardará en texto plano."
        )
    return keyring


def get_google_api_key():
    return _windows_keyring().get_password(_SERVICE, _ACCOUNT) or ""


def save_google_api_key(value):
    value = str(value or "").strip()
    if not value:
        raise ValueError("La clave está vacía.")
    _windows_keyring().set_password(_SERVICE, _ACCOUNT, value)


def delete_google_api_key():
    keyring = _windows_keyring()
    try:
        keyring.delete_password(_SERVICE, _ACCOUNT)
    except keyring.errors.PasswordDeleteError:
        pass
