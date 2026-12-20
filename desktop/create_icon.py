"""Draw the original Atlas compass mark as a Windows icon."""

from pathlib import Path
from PIL import Image, ImageDraw


def draw(size):
    scale = 4
    edge = size * scale
    image = Image.new("RGBA", (edge, edge), (0, 0, 0, 0))
    pen = ImageDraw.Draw(image)
    unit = edge / 256

    def box(coords):
        return tuple(round(v * unit) for v in coords)

    def points(coords):
        return [(round(x * unit), round(y * unit)) for x, y in coords]

    pen.rounded_rectangle(box((12, 12, 244, 244)), radius=round(54 * unit), fill="#17232b")
    pen.rounded_rectangle(box((19, 19, 237, 237)), radius=round(48 * unit), outline="#bb9657", width=round(5 * unit))
    pen.ellipse(box((47, 47, 209, 209)), outline="#e3c88a", width=round(5 * unit))
    pen.ellipse(box((62, 62, 194, 194)), outline="#786f5a", width=round(2 * unit))
    pen.polygon(points([(128, 35), (144, 111), (128, 101), (112, 111)]), fill="#f0d294")
    pen.polygon(points([(128, 221), (112, 145), (128, 155), (144, 145)]), fill="#b88c50")
    pen.polygon(points([(35, 128), (111, 112), (101, 128), (111, 144)]), fill="#b88c50")
    pen.polygon(points([(221, 128), (145, 144), (155, 128), (145, 112)]), fill="#b88c50")
    pen.polygon(points([(128, 80), (146, 128), (128, 176), (110, 128)]), fill="#d7b672")
    pen.polygon(points([(128, 94), (139, 128), (128, 162), (117, 128)]), fill="#17232b")
    pen.ellipse(box((120, 120, 136, 136)), fill="#f4deb0")
    return image.resize((size, size), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    folder = Path(__file__).resolve().parent / "OblivionAtlas.Desktop" / "Assets"
    folder.mkdir(parents=True, exist_ok=True)
    images = [draw(size) for size in (256, 128, 64, 48, 32, 16)]
    images[0].save(folder / "OblivionAtlas.png")
    images[0].save(folder / "OblivionAtlas.ico", format="ICO", append_images=images[1:], sizes=[i.size for i in images])
