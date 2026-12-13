"""Genera el GIF de precarga de Cambiador a partir de su icono oficial."""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
ICON_PATH = ROOT / "icono.ico"
OUTPUT_PATH = ROOT / "assets" / "precarga.gif"


def generar_precarga():
    if not ICON_PATH.is_file():
        raise FileNotFoundError(f"No se encuentra el icono oficial: {ICON_PATH}")

    with Image.open(ICON_PATH) as source:
        icon = source.convert("RGBA")
        icon.thumbnail((132, 132), Image.Resampling.LANCZOS)

    width, height = icon.size
    frames = []
    for step in range(1, 17):
        reveal_height = round(height * step / 16)
        mask = Image.new("L", (width, height), 0)
        ImageDraw.Draw(mask).rectangle(
            (0, height - reveal_height, width, height), fill=255
        )
        frame = Image.new("RGBA", (width, height), (7, 21, 48, 255))
        frame.paste(icon, (0, 0), mask)
        frames.append(frame.convert("P", palette=Image.Palette.ADAPTIVE))

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        OUTPUT_PATH,
        save_all=True,
        append_images=frames[1:],
        duration=75,
        loop=0,
        disposal=2,
        optimize=False,
    )
    return OUTPUT_PATH


if __name__ == "__main__":
    print(f"GIF de precarga creado: {generar_precarga()}")
