"""Render the public GitHub avatar as a grayscale-sampled ASCII SVG."""

from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

from PIL import Image, ImageOps

AVATAR_URL = "https://github.com/dharshith15.png?size=256"
OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "portrait.svg"
RAMP = " .:-=+*#%@"
COLUMNS, ROWS = 44, 23
MAX_AVATAR_BYTES = 2 * 1024 * 1024


def render_portrait(data: bytes) -> str:
    with Image.open(BytesIO(data)) as avatar:
        avatar = ImageOps.exif_transpose(avatar).convert("RGBA")
        background = Image.new("RGBA", avatar.size, "#0b1512")
        grayscale = Image.alpha_composite(background, avatar).convert("L")
        square = ImageOps.fit(grayscale, (256, 256), Image.Resampling.LANCZOS)
        # Character cells are taller than they are wide.
        sampled = square.resize((COLUMNS, ROWS), Image.Resampling.LANCZOS)
        sampled = ImageOps.autocontrast(sampled, cutoff=1)

    lines = []
    for y in range(ROWS):
        characters = "".join(
            RAMP[sampled.getpixel((x, y)) * (len(RAMP) - 1) // 255]
            for x in range(COLUMNS)
        )
        line = escape(characters).replace(" ", "&#160;")
        lines.append(f'    <text x="19" y="{47 + y * 10}">{line}</text>')
    ascii_rows = "\n".join(lines)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="304" height="297" viewBox="0 0 304 297" role="img" aria-labelledby="title">
  <title id="title">ASCII portrait from Dharshith Murugan's GitHub avatar</title>
  <rect x="1" y="1" width="302" height="295" rx="12" fill="#0b1512" stroke="#386050" stroke-width="2"/>
  <path d="M1 31H303M1 278H303" stroke="#29483c"/>
  <circle cx="17" cy="16" r="3" fill="#7af3b4"/>
  <text x="28" y="20" fill="#c6e7d7" font-family="monospace" font-size="11">avatar / ascii</text>
  <g font-family="monospace" font-size="10" fill="#a5f5ca">
{ascii_rows}
  </g>
  <text x="19" y="291" fill="#9fc9b5" font-family="monospace" font-size="10">@dharshith15</text>
</svg>
"""


def main() -> None:
    request = Request(AVATAR_URL, headers={"User-Agent": "github-profile-portrait"})
    with urlopen(request, timeout=25) as response:
        data = response.read(MAX_AVATAR_BYTES + 1)
    if len(data) > MAX_AVATAR_BYTES:
        raise ValueError("GitHub avatar exceeds the download size limit")

    svg = render_portrait(data).encode("utf-8")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if OUTPUT.exists() and OUTPUT.read_bytes() == svg:
        return

    with NamedTemporaryFile(dir=OUTPUT.parent, delete=False) as temporary:
        temporary_path = Path(temporary.name)
        try:
            temporary.write(svg)
            temporary.close()
            temporary_path.replace(OUTPUT)
        finally:
            temporary_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
