"""Convert a portrait photo into a Braille portrait and inject it into assets/terminal.svg.

Usage:
    pip install pillow
    python scripts/photo_to_braille.py path/to/portrait.jpg
"""

import re
import sys
from pathlib import Path

SVG_PATH = Path(__file__).resolve().parent.parent / "assets" / "terminal.svg"
COLS = 36
ROWS = 23

# Unicode Braille bit offsets for a 2x4 cell
DOT_MAP = (
    (0x01, 0x08),
    (0x02, 0x10),
    (0x04, 0x20),
    (0x40, 0x80),
)


def image_to_braille(image_path: Path, invert: bool = False) -> list[str]:
    """Convert an image into `ROWS` lines of `COLS` Braille characters."""
    try:
        from PIL import Image, ImageEnhance, ImageOps
    except ImportError as exc:
        raise SystemExit("Pillow is required: run `pip install pillow` first.") from exc

    img = Image.open(image_path).convert("L")
    img = ImageOps.autocontrast(img, cutoff=2)
    img = ImageEnhance.Contrast(img).enhance(1.35)
    img = img.resize((COLS * 2, ROWS * 4), Image.Resampling.LANCZOS)

    px = img.load()
    lines: list[str] = []
    for row in range(0, ROWS * 4, 4):
        chars: list[str] = []
        for col in range(0, COLS * 2, 2):
            code = 0x2800
            for dy in range(4):
                for dx in range(2):
                    val = px[col + dx, row + dy]
                    lit = val < 125 if invert else val > 115
                    if lit:
                        code |= DOT_MAP[dy][dx]
            chars.append(chr(code))
        lines.append("".join(chars))
    return lines


def inject_into_svg(lines: list[str]) -> None:
    """Replace the Braille tspan block inside assets/terminal.svg."""
    tspans = []
    for idx, line in enumerate(lines):
        dy = "0" if idx == 0 else "14.5"
        tspans.append(f'      <tspan x="189" dy="{dy}">{line}</tspan>')
    block = "\n".join(tspans)

    svg = SVG_PATH.read_text(encoding="utf-8")
    pattern = r'(<text x="189" y="112"[^>]*>\n)(.*?)(\n    </text>)'
    updated, count = re.subn(pattern, rf"\g<1>{block}\g<3>", svg, flags=re.DOTALL)
    if count != 1:
        raise RuntimeError("Could not locate Braille <text> block in assets/terminal.svg")

    SVG_PATH.write_text(updated, encoding="utf-8")


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python scripts/photo_to_braille.py <image_path> [--invert]")

    image_path = Path(sys.argv[1])
    invert = "--invert" in sys.argv[2:]
    lines = image_to_braille(image_path, invert=invert)
    inject_into_svg(lines)
    print(f"Updated {SVG_PATH} with {len(lines)}x{COLS} Braille portrait.")


if __name__ == "__main__":
    main()
