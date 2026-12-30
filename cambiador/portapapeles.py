"""Portapapeles Windows: prepara y publica archivos + texto Unicode de forma segura."""


def build_clipboard_payload(files, prompt):
    """Devuelve CF_HDROP y CF_UNICODETEXT con terminadores NUL reales."""
    file_data = ("\0".join(str(path) for path in files) + "\0\0").encode("utf-16le")
    text_data = (str(prompt) + "\0").encode("utf-16le")
    return file_data, text_data


def publish_clipboard_payload(file_data, text_data):
    """Publica ambos formatos y libera la memoria si Windows no acepta la transferencia."""
    import ctypes
    from ctypes import wintypes

    class DROPFILES(ctypes.Structure):
        _fields_ = [
            ("pFiles", wintypes.DWORD),
            ("pt_x", wintypes.LONG),
            ("pt_y", wintypes.LONG),
            ("fNC", wintypes.BOOL),
            ("fWide", wintypes.BOOL),
        ]

    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalFree.restype = wintypes.HGLOBAL
    kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    user32.SetClipboardData.restype = wintypes.HANDLE
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]

    hdrop = None
    htext = None
    clipboard_open = False
    try:
        drop = DROPFILES(ctypes.sizeof(DROPFILES), 0, 0, False, True)
        hdrop = kernel32.GlobalAlloc(0x0002, ctypes.sizeof(drop) + len(file_data))
        if not hdrop:
            raise OSError("No se pudo reservar memoria para copiar las fotografías.")
        ptr = kernel32.GlobalLock(hdrop)
        if not ptr:
            raise OSError("No se pudo acceder a la memoria de las fotografías.")
        ctypes.memmove(ptr, ctypes.byref(drop), ctypes.sizeof(drop))
        ctypes.memmove(ptr + ctypes.sizeof(drop), file_data, len(file_data))
        kernel32.GlobalUnlock(hdrop)

        htext = kernel32.GlobalAlloc(0x0002, len(text_data))
        if not htext:
            raise OSError("No se pudo reservar memoria para copiar el prompt.")
        tptr = kernel32.GlobalLock(htext)
        if not tptr:
            raise OSError("No se pudo acceder a la memoria del prompt.")
        ctypes.memmove(tptr, text_data, len(text_data))
        kernel32.GlobalUnlock(htext)

        if not user32.OpenClipboard(None):
            raise OSError("Windows no ha permitido abrir el portapapeles.")
        clipboard_open = True
        user32.EmptyClipboard()
        if not user32.SetClipboardData(15, hdrop):
            raise OSError("No se pudieron copiar las fotografías.")
        hdrop = None
        if not user32.SetClipboardData(13, htext):
            raise OSError("No se pudo copiar el texto del prompt.")
        htext = None
    finally:
        if clipboard_open:
            user32.CloseClipboard()
        if hdrop:
            kernel32.GlobalFree(hdrop)
        if htext:
            kernel32.GlobalFree(htext)



def publish_image_to_clipboard(image):
    """Publica una imagen RGB como CF_DIB para pegarla directamente en otras aplicaciones."""
    import ctypes
    from ctypes import wintypes
    from io import BytesIO

    if image is None:
        raise ValueError("No hay ninguna imagen para copiar.")
    if __import__("os").name != "nt":
        raise OSError("La copia directa de imágenes está disponible en Windows.")

    bitmap = BytesIO()
    image.convert("RGB").save(bitmap, format="BMP")
    dib_data = bitmap.getvalue()[14:]  # CF_DIB espera BITMAPINFOHEADER, sin BITMAPFILEHEADER.
    if not dib_data:
        raise OSError("No se pudo preparar la imagen para el portapapeles.")

    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalFree.restype = wintypes.HGLOBAL
    kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    user32.SetClipboardData.restype = wintypes.HANDLE
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]

    handle = kernel32.GlobalAlloc(0x0002, len(dib_data))  # GMEM_MOVEABLE
    if not handle:
        raise OSError("No se pudo reservar memoria para copiar la referencia.")
    clipboard_open = False
    try:
        pointer = kernel32.GlobalLock(handle)
        if not pointer:
            raise OSError("No se pudo acceder a la memoria de la referencia.")
        ctypes.memmove(pointer, dib_data, len(dib_data))
        kernel32.GlobalUnlock(handle)

        if not user32.OpenClipboard(None):
            raise OSError("Windows no ha permitido abrir el portapapeles.")
        clipboard_open = True
        user32.EmptyClipboard()
        if not user32.SetClipboardData(8, handle):  # CF_DIB
            raise OSError("Windows no ha podido copiar la referencia.")
        handle = None  # Windows pasa a ser propietario de la memoria.
    finally:
        if clipboard_open:
            user32.CloseClipboard()
        if handle:
            kernel32.GlobalFree(handle)
