"""Generate self-made benchmark pages with known text and structure for the docling plan.

Every page, sentence and table here is self-made, so the pages and their ground truth can be
committed and shared. Run from the repository root:

    uv run python docs/demos/2026-12-08-docling-check/make_pages.py <output folder>

It writes page01.png ... page12.png, pages.pdf (the same pages, image-only, in the same order) and
truth.json. truth.json uses the block fields of the JSON export (schema_version 1, notes.md#d2):
page, order, kind, text, level, rows, bbox. Equation text is LaTeX. Boxes are fractions of the page
width and height (left, top, right, bottom). A table's text is its cells, one row per line.
Running it twice gives identical bytes.
"""

from __future__ import annotations

import json
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

FONTS = "/usr/share/fonts"
SERIF = f"{FONTS}/liberation-serif-fonts/LiberationSerif-Regular.ttf"
SERIF_BOLD = f"{FONTS}/liberation-serif-fonts/LiberationSerif-Bold.ttf"
SERIF_ITALIC = f"{FONTS}/liberation-serif-fonts/LiberationSerif-Italic.ttf"
SANS = f"{FONTS}/liberation-sans-fonts/LiberationSans-Regular.ttf"
SANS_BOLD = f"{FONTS}/liberation-sans-fonts/LiberationSans-Bold.ttf"

DPI = 150  # letter pages are 1275 x 1650 pixels; pages.pdf carries the same pixels at this DPI
LETTER = (1275, 1650)
PHONE = (1080, 2340)
INK = (20, 20, 20)
PAPER = (255, 255, 255)

# --- Self-made text -------------------------------------------------------------------------

EN = {
    "title": "The Mill by the River",
    "p1": (
        "The river carried seven paper boats past the old mill. Children followed them along the "
        "bank, counting each one as it slipped under the wooden bridge. Nobody knew who had folded "
        "them, but every boat had a small blue star drawn on its side."
    ),
    "p2": (
        "Morning light fell across the kitchen table and the open map. The miller traced the road "
        "to the market with one finger and decided to leave before the bells rang. He packed two "
        "sacks of flour, a jar of honey and a lantern for the way back."
    ),
    "h_morning": "Morning at the Market",
    "p3": (
        "She counted forty-two steps between the gate and the well. At the top of the square the "
        "baker had already opened his door, and the smell of warm bread reached the fountain. "
        "Every Tuesday he left a loaf on the step for whoever came first."
    ),
    "fn1": "1 The mill was rebuilt twice after the spring floods.",
    "h_two": "Notes on the Valley",
    "c1": (
        "A quiet wind moved the wheat like a slow green tide. The farmers say the valley breathes "
        "twice a day, once at dawn and once before the evening rain. Their fields climb the hills "
        "in narrow steps that catch the water as it runs down."
    ),
    "c2": (
        "The lantern swung twice before the storm reached the hill. Shepherds read the clouds the "
        "way sailors read the sea, and they rarely wait for the first drop before calling the "
        "flock home."
    ),
    "c3": (
        "In winter the river freezes near the mill but never in the middle. Skaters keep to the "
        "edges, where the ice is thick and white, and leave the dark water to the ducks."
    ),
    "c4": (
        "When spring returns the bridge is painted again, always the same faded red. The colour "
        "comes from clay dug behind the church, mixed with milk and a little salt."
    ),
    "h_table": "Bread Sold in One Week",
    "p_table": (
        "The bakery kept a careful record of every loaf it sold. The table below shows one "
        "ordinary week in early autumn."
    ),
    "caption": "Table 1. Loaves sold at the bakery on each weekday.",
    "rows": [
        ["Day", "White", "Rye", "Sweet"],
        ["Monday", "40", "12", "8"],
        ["Tuesday", "55", "15", "10"],
        ["Wednesday", "38", "9", "6"],
        ["Thursday", "47", "14", "11"],
    ],
    "h_eq": "Measuring the Wheel",
    "pe1": (
        "The water wheel turns faster when the river is high. To compare one season with another, "
        "the miller wrote down a few simple rules."
    ),
    "pe2": "The first rule relates the energy of the falling water to its mass.",
    "pe3": "The second rule gives the length of the wheel's diagonal brace.",
    "pe4": "The last rule adds the flour from the two grinding stones.",
    "phone_h": "A Letter from the Coast",
    "phone": [
        (
            "Dear Ana, the boats came back early this morning with nets full of silver fish. The "
            "harbour smelled of salt and tar, and the gulls followed every cart up the hill."
        ),
        (
            "We walked to the lighthouse after lunch. The keeper showed us the great lens, which "
            "he cleans every evening with a soft cloth and a little vinegar."
        ),
        (
            "Tomorrow we take the slow train inland. I will write again from the valley, where "
            "the river turns the old mill."
        ),
    ],
    "header": "Self-made Test Pages",
}

ES = {
    "title": "El Molino junto al Río",
    "p1": (
        "El niño guardó la canción en una caja de cartón azul. Cada tarde la abría junto al "
        "molino y la cantaba en voz baja para que nadie más la oyera. Su abuela decía que las "
        "canciones guardadas duran más."
    ),
    "p2": (
        "La señora Núñez cruzó el puente antes del amanecer. Llevaba una cesta con pan, queso y "
        "dos naranjas para el camino. En la otra orilla la esperaban sus hermanos con el carro "
        "lleno de leña."
    ),
    "h_morning": "La Mañana en el Mercado",
    "p3": (
        "Había ocho pájaros sobre el tejado de la estación vieja. Cuando pasó el tren de las nueve "
        "volaron todos a la vez hacia la plaza. Allí el panadero ya había abierto su puerta."
    ),
    "fn1": "1 La estación se cerró durante tres inviernos seguidos.",
    "h_two": "Notas sobre el Valle",
    "c1": (
        "Mañana iremos al mercado a comprar limones y café. Los puestos abren temprano y los "
        "mejores limones se venden antes de las ocho. Mi tía siempre elige los más pequeños "
        "porque dice que tienen más jugo."
    ),
    "c2": (
        "El reloj de la plaza marcó las doce con un sonido grave. Los vecinos dejaron lo que "
        "hacían y miraron hacia la torre, porque el reloj llevaba un mes parado."
    ),
    "c3": (
        "Aquí termina el camino y empieza el bosque de pinos. Los leñadores conocen cada sendero "
        "y marcan los árboles con una cinta roja."
    ),
    "c4": (
        "En otoño el bosque se llena de setas y de visitantes con cestas. Nadie se lleva más de "
        "lo que necesita para la cena."
    ),
    "h_table": "Pan Vendido en una Semana",
    "p_table": (
        "La panadería anotaba con cuidado cada barra que vendía. La tabla muestra una semana "
        "normal de principios de otoño."
    ),
    "caption": "Tabla 1. Barras vendidas en la panadería cada día laborable.",
    "rows": [
        ["Día", "Blanco", "Centeno", "Dulce"],
        ["Lunes", "40", "12", "8"],
        ["Martes", "55", "15", "10"],
        ["Miércoles", "38", "9", "6"],
        ["Jueves", "47", "14", "11"],
    ],
    "h_eq": "Medir la Rueda",
    "pe1": (
        "La rueda del molino gira más deprisa cuando el río viene crecido. Para comparar una "
        "estación con otra, el molinero apuntó unas reglas sencillas."
    ),
    "pe2": "La primera regla relaciona la fuerza del agua con su masa.",
    "pe3": "La segunda regla da el área de la piedra de moler.",
    "pe4": "La última regla suma la harina de las dos piedras.",
    "phone_h": "Una Carta desde la Costa",
    "phone": [
        (
            "Querida Ana, los barcos volvieron temprano esta mañana con las redes llenas de peces "
            "plateados. El puerto olía a sal y a brea."
        ),
        (
            "Después de comer subimos al faro. El farero nos enseñó la gran lente, que limpia cada "
            "tarde con un paño suave y un poco de vinagre."
        ),
        (
            "Mañana tomamos el tren lento hacia el interior. Te escribiré de nuevo desde el valle, "
            "donde el río mueve el viejo molino."
        ),
    ],
    "header": "Páginas de Prueba Propias",
}

# Equations as drawn (Unicode) and as LaTeX truth.
EQUATIONS_EN = [
    ("E = mc²", "E = mc^{2}"),
    ("c² = a² + b²", "c^{2} = a^{2} + b^{2}"),
    ("F = x₁ + x₂", "F = x_{1} + x_{2}"),
]
EQUATIONS_ES = [
    ("F = m · a", "F = m \\cdot a"),
    ("A = π r²", "A = \\pi r^{2}"),
    ("H = h₁ + h₂", "H = h_{1} + h_{2}"),
]


# --- Layout ---------------------------------------------------------------------------------


@dataclass
class Page:
    size: tuple[int, int]
    language: str
    layout: str
    image: Image.Image = field(init=False)
    draw: ImageDraw.ImageDraw = field(init=False)
    blocks: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.image = Image.new("RGB", self.size, PAPER)
        self.draw = ImageDraw.Draw(self.image)

    def add(
        self,
        kind: str,
        text: str,
        box: tuple[float, float, float, float],
        *,
        level: int | None = None,
        rows: list[list[str]] | None = None,
    ) -> None:
        width, height = self.size
        left, top, right, bottom = box
        self.blocks.append(
            {
                "kind": kind,
                "text": text,
                "level": level,
                "rows": rows,
                "bbox": [
                    round(left / width, 4),
                    round(top / height, 4),
                    round(right / width, 4),
                    round(bottom / height, 4),
                ],
            }
        )


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def wrap(
    draw: ImageDraw.ImageDraw, text: str, face: ImageFont.FreeTypeFont, width: int
) -> list[str]:
    lines: list[str] = []
    line = ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if draw.textlength(candidate, font=face) <= width or not line:
            line = candidate
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def text_block(
    page: Page,
    kind: str,
    text: str,
    x: int,
    y: int,
    width: int,
    face: ImageFont.FreeTypeFont,
    *,
    leading: float = 1.35,
    level: int | None = None,
    center: bool = False,
) -> int:
    """Draw wrapped text from (x, y); record the block; return the y below it."""
    lines = wrap(page.draw, text, face, width)
    step = round(face.size * leading)
    left = right = None
    top = y
    for line in lines:
        line_width = page.draw.textlength(line, font=face)
        lx = x + (width - line_width) / 2 if center else x
        page.draw.text((lx, y), line, fill=INK, font=face)
        left = lx if left is None else min(left, lx)
        right = lx + line_width if right is None else max(right, lx + line_width)
        y += step
    assert left is not None and right is not None
    page.add(kind, text, (left, top, right, y - step + face.size * 1.15), level=level)
    return y


def header(page: Page, text: str, margin: int) -> None:
    width, _ = page.size
    small = font(SANS, round(width / 70))
    text_block(page, "page_header", text, margin, margin // 2, width - 2 * margin, small)


def footer(page: Page, number: int, margin: int) -> None:
    width, height = page.size
    small = font(SANS, round(width / 70))
    label = str(number)
    text_block(
        page,
        "page_footer",
        label,
        margin,
        height - margin // 2 - round(small.size),
        width - 2 * margin,
        small,
        center=True,
    )


def footnote(page: Page, text: str, margin: int, y_bottom: int) -> None:
    width, _ = page.size
    small = font(SERIF, round(width / 60))
    lines = len(wrap(page.draw, text, small, width - 2 * margin))
    top = y_bottom - round(lines * small.size * 1.35)
    page.draw.line((margin, top - 18, margin + width // 4, top - 18), fill=INK, width=2)
    text_block(page, "footnote", text, margin, top, width - 2 * margin, small)


def table(page: Page, rows: list[list[str]], x: int, y: int, width: int) -> int:
    body = font(SERIF, 30)
    bold = font(SERIF_BOLD, 30)
    row_h = 56
    col_w = width // len(rows[0])
    for r, row in enumerate(rows):
        for c, cell in enumerate(row):
            face = bold if r == 0 else body
            page.draw.text((x + c * col_w + 14, y + r * row_h + 12), cell, fill=INK, font=face)
    for r in range(len(rows) + 1):
        page.draw.line(
            (x, y + r * row_h, x + col_w * len(rows[0]), y + r * row_h), fill=INK, width=2
        )
    for c in range(len(rows[0]) + 1):
        page.draw.line((x + c * col_w, y, x + c * col_w, y + row_h * len(rows)), fill=INK, width=2)
    text = "\n".join(" ".join(row) for row in rows)  # cells row by row, for text scoring
    page.add("table", text, (x, y, x + col_w * len(rows[0]), y + row_h * len(rows)), rows=rows)
    return y + row_h * len(rows)


# --- Page builders --------------------------------------------------------------------------


def one_column(t: dict[str, Any], number: int) -> Page:
    page = Page(LETTER, "en" if t is EN else "es", "one-column")
    m = 120
    header(page, t["header"], m)
    w = LETTER[0] - 2 * m
    y = text_block(page, "heading", t["title"], m, 170, w, font(SERIF_BOLD, 56), level=1) + 30
    body = font(SERIF, 32)
    y = text_block(page, "paragraph", t["p1"], m, y, w, body) + 28
    y = text_block(page, "paragraph", t["p2"], m, y, w, body) + 40
    y = text_block(page, "heading", t["h_morning"], m, y, w, font(SERIF_BOLD, 42), level=2) + 24
    text_block(page, "paragraph", t["p3"], m, y, w, body)
    footnote(page, t["fn1"], m, LETTER[1] - 170)
    footer(page, number, m)
    return page


def two_column(t: dict[str, Any], number: int, split: float, with_footnote: bool) -> Page:
    layout = "two-column" if split == 0.5 else "two-column-uneven"
    page = Page(LETTER, "en" if t is EN else "es", layout)
    m, gap = 110, 60
    header(page, t["header"], m)
    full = LETTER[0] - 2 * m
    y0 = text_block(page, "heading", t["h_two"], m, 170, full, font(SERIF_BOLD, 50), level=1) + 34
    left_w = round((full - gap) * split)
    right_w = full - gap - left_w
    body = font(SERIF, 30)
    y = text_block(page, "paragraph", t["c1"], m, y0, left_w, body) + 26
    text_block(page, "paragraph", t["c2"], m, y, left_w, body)
    x2 = m + left_w + gap
    y = text_block(page, "paragraph", t["c3"], x2, y0, right_w, body) + 26
    text_block(page, "paragraph", t["c4"], x2, y, right_w, body)
    if with_footnote:
        footnote(page, t["fn1"], m, LETTER[1] - 170)
    footer(page, number, m)
    return page


def table_page(t: dict[str, Any], number: int) -> Page:
    page = Page(LETTER, "en" if t is EN else "es", "table")
    m = 120
    header(page, t["header"], m)
    w = LETTER[0] - 2 * m
    y = text_block(page, "heading", t["h_table"], m, 170, w, font(SERIF_BOLD, 46), level=2) + 28
    y = text_block(page, "paragraph", t["p_table"], m, y, w, font(SERIF, 32)) + 40
    y = table(page, t["rows"], m, y, w) + 22
    text_block(page, "caption", t["caption"], m, y, w, font(SERIF_ITALIC, 28))
    footer(page, number, m)
    return page


def equation_page(t: dict[str, Any], equations: list[tuple[str, str]], number: int) -> Page:
    page = Page(LETTER, "en" if t is EN else "es", "equations")
    m = 120
    header(page, t["header"], m)
    w = LETTER[0] - 2 * m
    body = font(SERIF, 32)
    math = font(SERIF_ITALIC, 44)
    y = text_block(page, "heading", t["h_eq"], m, 170, w, font(SERIF_BOLD, 46), level=2) + 28
    y = text_block(page, "paragraph", t["pe1"], m, y, w, body) + 30
    for intro, (drawn, latex) in zip((t["pe2"], t["pe3"], t["pe4"]), equations, strict=True):
        y = text_block(page, "paragraph", intro, m, y, w, body) + 24
        start = len(page.blocks)
        y = text_block(page, "equation", drawn, m, y, w, math, center=True) + 34
        page.blocks[start]["text"] = latex
    footer(page, number, m)
    return page


def phone_page(t: dict[str, Any], number: int) -> Page:
    page = Page(PHONE, "en" if t is EN else "es", "phone")
    m = 70
    w = PHONE[0] - 2 * m
    y = text_block(page, "heading", t["phone_h"], m, 200, w, font(SANS_BOLD, 58), level=1) + 50
    for paragraph in t["phone"]:
        y = text_block(page, "paragraph", paragraph, m, y, w, font(SANS, 46), leading=1.45) + 50
    return page


def build() -> list[Page]:
    return [
        one_column(EN, 1),
        one_column(ES, 2),
        two_column(EN, 3, 0.5, with_footnote=False),
        two_column(ES, 4, 0.5, with_footnote=False),
        two_column(EN, 5, 0.6, with_footnote=True),
        two_column(ES, 6, 0.4, with_footnote=True),
        table_page(EN, 7),
        table_page(ES, 8),
        equation_page(EN, EQUATIONS_EN, 9),
        equation_page(ES, EQUATIONS_ES, 10),
        phone_page(EN, 11),
        phone_page(ES, 12),
    ]


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    pages = build()
    truth: dict[str, Any] = {"schema_version": 1, "pages": []}
    for number, page in enumerate(pages, 1):
        file_name = f"page{number:02d}.png"
        page.image.save(out / file_name, optimize=False)
        blocks = [
            {"page": number, "order": order, **block} for order, block in enumerate(page.blocks)
        ]
        # Field order as in the JSON export.
        blocks = [
            {k: b[k] for k in ("page", "order", "kind", "text", "level", "rows", "bbox")}
            for b in blocks
        ]
        truth["pages"].append(
            {
                "number": number,
                "file": file_name,
                "language": page.language,
                "layout": page.layout,
                "size": list(page.size),
                "blocks": blocks,
            }
        )
    fixed = time.strptime("2026-12-08", "%Y-%m-%d")  # fixed dates keep the PDF reproducible
    pages[0].image.save(
        out / "pages.pdf",
        save_all=True,
        append_images=[p.image for p in pages[1:]],
        resolution=DPI,
        title="scanscribe self-made test pages",
        author="scanscribe",
        creationDate=fixed,
        modDate=fixed,
    )
    (out / "truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=1) + "\n", "utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
