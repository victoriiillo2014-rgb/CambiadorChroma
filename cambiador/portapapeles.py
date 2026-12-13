"""Construcción comprobable de los formatos Unicode del portapapeles de Windows."""


def build_clipboard_payload(files, prompt):
    """Devuelve CF_HDROP y CF_UNICODETEXT con terminadores NUL reales."""
    file_data = ("\0".join(str(path) for path in files) + "\0\0").encode("utf-16le")
    text_data = (str(prompt) + "\0").encode("utf-16le")
    return file_data, text_data
