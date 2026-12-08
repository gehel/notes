#!/usr/bin/env python3
"""Bread-machine recipes of home/cooking/bread: read them, print them as a PDF.

Usage:
  bread.py pdf [-o FILE] [bread/x.json ...]

pdf writes all the recipes (or the given ones) to one PDF, by default
bread/recettes-pain.pdf (gitignored). The PDF has the ingredient table
of each recipe, in all its sizes, and the steps that come from where
each ingredient goes.

mealie.py imports this module to push the same recipes to Mealie.

The recipes come from the recipe pages of the bread machine's manual
(scanned in pain.pdf). One file per recipe, bread/<slug>.json:

  title              the name of the recipe.
  group              the heading of the manual that the recipe is under.
  menu               the program number of the machine.
  duration_minutes   [shortest, longest] duration of the program.
  crusts             the crusts the program can do: "légère", "moyenne",
                     "noire". Empty if the program has no crust choice.
  timer              true if the delayed start can be used.
  sizes              the loaf sizes: some of "M", "L", "XL", or
                     ["unique"] when the manual gives one size only.
  steps_before       (optional) steps to do before the machine steps.
  ingredients        in the order of the manual, each with:
    name             the text of the manual.
    article          the Mealie food (see mealie-catalog.json).
    where            "doseur" (yeast dispenser), "moule" (bread pan, in
                     the order of the list), "distributeur" (raisin and
                     nut dispenser) or "bip" (put in by hand at the beep).
    quantities       {size: {"amount": number, "unit": unit or null}}
                     for each size. Units: g, mL, c. à c., c. à s., tasse.
    note             (optional) the footnote of the manual.
  notes              (optional) other remarks.
  category           the Mealie category.

Python standard library only.
"""

import argparse
import json
import sys
import zlib
from pathlib import Path

COOKING = Path(__file__).resolve().parent.parent
BREAD = COOKING / "bread"
DEFAULT_PDF = BREAD / "recettes-pain.pdf"

WHERE = {
    "doseur": "Doseur de levure",
    "moule": "Moule à pain",
    "distributeur": "Distributeur",
    "bip": "Au bip",
}
UNITS = {"g", "mL", "c. à c.", "c. à s.", "tasse", None}
CRUSTS = ("légère", "moyenne", "noire")
SINGLE_SIZE = "unique"
REQUIRED_KEYS = ("title", "group", "menu", "duration_minutes", "crusts", "timer", "sizes",
                 "ingredients", "category")


# --- Recipes ----------------------------------------------------------------

def load(path):
    """Read and check one recipe file. Stop with a message if it is wrong."""
    path = Path(path)
    try:
        recipe = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        sys.exit(f"{path}: {e}")
    missing = [k for k in REQUIRED_KEYS if k not in recipe]
    if missing:
        sys.exit(f"{path}: missing {', '.join(missing)}")
    sizes = recipe["sizes"]
    if not sizes or (SINGLE_SIZE in sizes and len(sizes) > 1):
        sys.exit(f"{path}: bad sizes {sizes}")
    if len(recipe["duration_minutes"]) != 2:
        sys.exit(f"{path}: duration_minutes must be [shortest, longest]")
    bad_crusts = set(recipe["crusts"]) - set(CRUSTS)
    if bad_crusts:
        sys.exit(f"{path}: unknown crusts {sorted(bad_crusts)}")
    for ingredient in recipe["ingredients"]:
        where = f"{path}: {ingredient.get('name')}"
        if ingredient.get("where") not in WHERE:
            sys.exit(f"{where}: 'where' must be one of {', '.join(WHERE)}")
        if not ingredient.get("article"):
            sys.exit(f"{where}: no article")
        if set(ingredient["quantities"]) != set(sizes):
            sys.exit(f"{where}: quantities for {sorted(ingredient['quantities'])}, "
                     f"sizes are {sizes}")
        for quantity in ingredient["quantities"].values():
            if quantity.get("unit") not in UNITS:
                sys.exit(f"{where}: unknown unit {quantity.get('unit')!r}")
    recipe["path"] = path
    return recipe


def load_all(paths=None):
    """The recipes, by menu number, then by title."""
    paths = [Path(p) for p in paths] if paths else sorted(BREAD.glob("*.json"))
    return sorted((load(p) for p in paths), key=lambda r: (r["menu"], r["title"]))


FRACTIONS = {0.25: "¼", 0.5: "½", 0.75: "¾"}


def format_amount(amount):
    """1.5 -> "1½", 400 -> "400", 0.75 -> "¾"."""
    whole = int(amount)
    fraction = round(amount - whole, 3)
    if fraction and fraction not in FRACTIONS:
        return f"{amount:g}".replace(".", ",")
    return (str(whole) if whole or not fraction else "") + FRACTIONS.get(fraction, "")


def format_quantity(quantity):
    text = format_amount(quantity["amount"])
    return f"{text} {quantity['unit']}" if quantity.get("unit") else text


def format_minutes(minutes):
    hours, rest = divmod(minutes, 60)
    if not hours:
        return f"{rest} min"
    return f"{hours} h {rest} min" if rest else f"{hours} h"


def duration_text(recipe):
    shortest, longest = recipe["duration_minutes"]
    if shortest == longest:
        return format_minutes(shortest)
    return f"{format_minutes(shortest)} – {format_minutes(longest)}"


def joined(words, last_word="et"):
    """["a", "b", "c"] -> "a, b et c"."""
    words = list(words)
    if len(words) < 2:
        return "".join(words)
    return ", ".join(words[:-1]) + f" {last_word} " + words[-1]


def crust_text(recipe):
    return joined(recipe["crusts"], "ou")


def lower_first(text):
    return text[:1].lower() + text[1:]


def steps(recipe, size=None):
    """The steps, from where each ingredient goes in the machine.

    Give a size to name it in the program step.
    """
    by_where = {w: [lower_first(i["name"]) for i in recipe["ingredients"] if i["where"] == w]
                for w in WHERE}
    out = list(recipe.get("steps_before", []))
    if by_where["doseur"]:
        out.append(f"Mettre dans le doseur de levure : {joined(by_where['doseur'])}.")
    if by_where["moule"]:
        out.append(f"Mettre dans le moule à pain, dans cet ordre : {joined(by_where['moule'])}.")
    if by_where["distributeur"]:
        out.append(f"Mettre dans le distributeur de noix et raisins secs : "
                   f"{joined(by_where['distributeur'])}.")
    choices = [f"le menu {recipe['menu']}"]
    if size and size != SINGLE_SIZE and len(recipe["sizes"]) > 1:
        choices.append(f"la taille {size}")
    if recipe["crusts"]:
        choices.append(f"la croûte ({crust_text(recipe)})")
    program = f"Choisir {joined(choices)}, puis lancer le programme ({duration_text(recipe)})."
    if recipe["timer"]:
        program += " Le départ différé est possible."
    out.append(program)
    if by_where["bip"]:
        out.append(f"Au bip, ajouter à la main : {joined(by_where['bip'])}. Racler la farine "
                   f"restée sur la paroi du moule.")
    return out


def summary_line(recipe):
    """"Basique · Menu 1 (4 h – 4 h 5 min) · Croûte légère, moyenne ou noire · …"."""
    parts = [recipe["group"], f"Menu {recipe['menu']} ({duration_text(recipe)})"]
    if recipe["crusts"]:
        parts.append(f"Croûte {crust_text(recipe)}")
    if recipe["timer"]:
        parts.append("Départ différé possible")
    return " · ".join(parts)


# --- PDF: fonts and text ----------------------------------------------------

# Advance widths (1/1000 em) of the WinAnsi characters 32..255, from
# Ghostscript's metric-compatible Helvetica fonts. Oblique = regular.
HELVETICA_WIDTHS = [int(w) for w in """
278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556
556 556 278 278 584 584 584 556 1015 667 667 722 722 667 611 778 722 278 500 667 556 833 722
778 667 778 722 667 611 722 667 944 667 667 611 278 278 278 469 556 333 556 556 500 556 556 278
556 556 222 222 500 222 833 556 556 556 556 333 500 278 556 500 722 500 500 500 334 260 334 584
0 556 0 222 556 333 1000 556 556 333 1000 667 333 1000 0 611 0 0 222 222 333 333 350 556 1000
333 1000 500 333 944 0 500 667 278 333 556 556 556 556 260 556 333 737 370 556 584 333 737 333
400 584 333 333 333 556 537 278 333 333 365 556 834 834 834 611 667 667 667 667 667 667 1000
722 667 667 667 667 278 278 278 278 722 722 778 778 778 778 778 584 778 722 722 722 722 667 667
611 556 556 556 556 556 556 889 500 556 556 556 556 278 278 278 278 556 556 556 556 556 556 556
584 611 556 556 556 556 500 556 500
""".split()]
HELVETICA_BOLD_WIDTHS = [int(w) for w in """
278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556
556 556 333 333 584 584 584 611 975 722 722 722 722 667 611 778 722 278 556 722 611 833 722 778
667 778 722 667 611 722 667 944 667 667 611 333 278 333 584 556 333 556 611 556 611 556 333 611
611 278 278 556 278 889 611 611 611 611 389 556 333 611 556 778 556 556 500 389 280 389 584 0
556 0 278 556 500 1000 556 556 333 1000 667 333 1000 0 611 0 0 278 278 500 500 350 556 1000 333
1000 556 333 944 0 500 667 278 333 556 556 556 556 280 556 333 737 370 556 584 333 737 333 400
584 333 333 333 611 556 278 333 333 365 556 834 834 834 611 722 722 722 722 722 722 1000 722
667 667 667 667 278 278 278 278 722 722 778 778 778 778 778 584 778 722 722 722 722 667 667 611
556 556 556 556 556 556 889 556 556 556 556 556 278 278 278 278 611 611 611 611 611 611 611 584
611 611 611 611 611 556 611 556
""".split()]
FONTS = {  # resource name -> (PDF base font, widths)
    "F1": ("Helvetica", HELVETICA_WIDTHS),
    "F2": ("Helvetica-Bold", HELVETICA_BOLD_WIDTHS),
    "F3": ("Helvetica-Oblique", HELVETICA_WIDTHS),
}
REGULAR, BOLD, ITALIC = "F1", "F2", "F3"


def encode(text):
    """The WinAnsi bytes of a text. Characters outside WinAnsi become "?"."""
    return text.encode("cp1252", errors="replace")


def text_width(text, font, size):
    widths = FONTS[font][1]
    return sum(widths[b - 32] if b >= 32 else 0 for b in encode(text)) * size / 1000


def wrap(text, font, size, width):
    """Split a text into lines no wider than width (a long word stays whole)."""
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split(" "):
            candidate = f"{line} {word}" if line else word
            if line and text_width(candidate, font, size) > width:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
    return lines


def pdf_string(text):
    raw = encode(text)
    return b"(" + raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)") + b")"


# --- PDF: drawing -----------------------------------------------------------

PAGE_WIDTH, PAGE_HEIGHT = 595.28, 841.89  # A4, in points
MARGIN = 50
TOP, BOTTOM = PAGE_HEIGHT - 56, 56
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN


class Block:
    """Drawing operations with y measured down from the top of the block."""

    def __init__(self):
        self.ops = []
        self.height = 0

    def text(self, x, dy, text, font=REGULAR, size=9, gray=0):
        """dy is the baseline, down from the top of the block."""
        self.ops.append(("text", x, dy, text, font, size, gray))

    def line(self, x1, dy1, x2, dy2, width=0.5, gray=0, dashed=False):
        self.ops.append(("line", x1, dy1, x2, dy2, width, gray, dashed))

    def fill(self, x, dy, w, h, gray):
        """A filled rectangle with its top-left corner at (x, dy)."""
        self.ops.append(("fill", x, dy, w, h, gray))

    def paragraph(self, x, dy, text, width, font=REGULAR, size=9, leading=None, gray=0):
        """Wrapped text from dy (top of the first line). Return the dy below it."""
        leading = leading or size * 1.25
        for line in wrap(text, font, size, width):
            dy += leading
            self.text(x, dy - (leading - size) / 2 - 1, line, font, size, gray)
        return dy


class Document:
    def __init__(self, title):
        self.title = title
        self.pages = []
        self.cursor = None

    def new_page(self):
        self.pages.append([])
        self.cursor = TOP

    def place(self, block, gap=0):
        """Put a block below the previous one, on a new page if it does not fit."""
        if self.cursor is None or (self.cursor - gap - block.height < BOTTOM
                                   and self.cursor < TOP):
            self.new_page()
        else:
            self.cursor -= gap
        top = self.cursor
        self.pages[-1].extend(self._render(block.ops, top))
        self.cursor = top - block.height

    @staticmethod
    def _render(ops, top):
        out = []
        for op in ops:
            kind = op[0]
            if kind == "text":
                _, x, dy, text, font, size, gray = op
                out.append(b"%.3g g BT /%s %.4g Tf %.2f %.2f Td %s Tj ET"
                           % (gray, font.encode(), size, x, top - dy, pdf_string(text)))
            elif kind == "line":
                _, x1, dy1, x2, dy2, width, gray, dashed = op
                dash = b"[2 2] 0 d" if dashed else b"[] 0 d"
                out.append(b"%.3g G %.2f w %s %.2f %.2f m %.2f %.2f l S"
                           % (gray, width, dash, x1, top - dy1, x2, top - dy2))
            elif kind == "fill":
                _, x, dy, w, h, gray = op
                out.append(b"%.3g g %.2f %.2f %.2f %.2f re f" % (gray, x, top - dy - h, w, h))
        return out

    def save(self, path):
        total = len(self.pages)
        for number, page in enumerate(self.pages, 1):
            footer = f"{self.title} · page {number} / {total}"
            x = (PAGE_WIDTH - text_width(footer, REGULAR, 8)) / 2
            page.append(b"0.4 g BT /F1 8 Tf %.2f 30 Td %s Tj ET" % (x, pdf_string(footer)))
        Path(path).write_bytes(pdf_bytes(self.pages, self.title))


def pdf_bytes(pages, title):
    """A PDF file of pages, each a list of content-stream operators."""
    objects = []

    def add(body):
        objects.append(body)
        return len(objects)

    catalog_id = add(None)
    pages_id = add(None)
    fonts = " ".join(
        f"/{name} {add(f'<< /Type /Font /Subtype /Type1 /BaseFont /{base} '
                       f'/Encoding /WinAnsiEncoding >>'.encode())} 0 R"
        for name, (base, _) in FONTS.items())
    kids = []
    for page in pages:
        stream = zlib.compress(b"\n".join(page))
        content_id = add(b"<< /Length %d /Filter /FlateDecode >>\nstream\n%s\nendstream"
                         % (len(stream), stream))
        kids.append(add((f"<< /Type /Page /Parent {pages_id} 0 R "
                         f"/MediaBox [0 0 {PAGE_WIDTH} {PAGE_HEIGHT}] "
                         f"/Resources << /Font << {fonts} >> >> "
                         f"/Contents {content_id} 0 R >>").encode()))
    objects[catalog_id - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode()
    objects[pages_id - 1] = (f"<< /Type /Pages /Count {len(kids)} "
                             f"/Kids [{' '.join(f'{k} 0 R' for k in kids)}] >>").encode()
    info_id = add(b"<< /Title %s /Producer (home/cooking/scripts/bread.py) >>" % pdf_string(title))

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += (b"trailer\n<< /Size %d /Root %d 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n"
            % (len(objects) + 1, catalog_id, info_id, xref))
    return bytes(out)


# --- PDF: layout ------------------------------------------------------------

PDF_TITLE = "Recettes de pain"
WHERE_COLUMN = 78
SIZE_COLUMN = 62
CELL_PAD = 4
LIGHT_GRAY, MID_GRAY = 0.88, 0.55


def intro_block():
    block = Block()
    block.text(MARGIN, 24, PDF_TITLE, BOLD, 24)
    dy = block.paragraph(MARGIN, 34, "Pour la machine à pain, d'après les recettes de son mode "
                         "d'emploi. Généré depuis home/cooking/bread/*.json par "
                         "home/cooking/scripts/bread.py.", CONTENT_WIDTH, size=9, gray=0.35)
    dy += 10
    block.text(MARGIN, dy + 10, "Où mettre les ingrédients", BOLD, 10)
    dy += 14
    legend = [
        ("Doseur de levure", "la levure sèche mesurée va dans le doseur de levure."),
        ("Moule à pain", "les ingrédients vont dans le moule, dans l'ordre de la recette."),
        ("Distributeur", "les ingrédients vont dans le distributeur de noix et raisins secs."),
        ("Au bip", "ajouter les ingrédients à la main au bip, et racler la farine restée sur "
                   "la paroi du moule."),
    ]
    for label, text in legend:
        block.text(MARGIN, dy + 10, label, BOLD, 9)
        dy = block.paragraph(MARGIN + 90, dy, text, CONTENT_WIDTH - 90, size=9)
    dy += 6
    dy = block.paragraph(MARGIN, dy, "c. à c. = cuillère à café ; c. à s. = cuillère à soupe ; "
                         "œuf (M) = œuf de taille moyenne. Tailles de pain : M, L, XL.",
                         CONTENT_WIDTH, size=9, gray=0.35)
    block.line(MARGIN, dy + 8, MARGIN + CONTENT_WIDTH, dy + 8, 1)
    block.height = dy + 8
    return block


def table_rows(recipe, name_width):
    """[(where, name lines, note lines, [quantity texts], height)]."""
    rows = []
    for ingredient in recipe["ingredients"]:
        names = wrap(ingredient["name"], REGULAR, 9, name_width)
        notes = wrap(ingredient["note"], ITALIC, 7.5, name_width) if ingredient.get("note") else []
        height = len(names) * 11 + len(notes) * 9 + 2 * CELL_PAD
        quantities = [format_quantity(ingredient["quantities"][s]) for s in recipe["sizes"]]
        rows.append((ingredient["where"], names, notes, quantities, height))
    return rows


def recipe_block(recipe):
    block = Block()
    block.text(MARGIN, 15, recipe["title"], BOLD, 15)
    dy = block.paragraph(MARGIN, 20, summary_line(recipe), CONTENT_WIDTH, size=9, gray=0.35)
    dy += 6

    sizes = recipe["sizes"]
    size_columns = len(sizes)
    name_width = CONTENT_WIDTH - WHERE_COLUMN - size_columns * SIZE_COLUMN - 2 * CELL_PAD
    x_name = MARGIN + WHERE_COLUMN
    x_sizes = [x_name + name_width + 2 * CELL_PAD + i * SIZE_COLUMN for i in range(size_columns)]
    right = MARGIN + CONTENT_WIDTH
    headers = ["Quantité"] if sizes == [SINGLE_SIZE] else sizes

    table_top = dy
    block.fill(MARGIN, dy, CONTENT_WIDTH, 15, LIGHT_GRAY)
    block.text(MARGIN + CELL_PAD, dy + 11, "Où", BOLD, 8.5)
    block.text(x_name + CELL_PAD, dy + 11, "Ingrédient", BOLD, 8.5)
    for x, header in zip(x_sizes, headers):
        block.text(x + CELL_PAD, dy + 11, header, BOLD, 8.5)
    dy += 15
    previous_where = None
    for where, names, notes, quantities, height in table_rows(recipe, name_width):
        new_group = where != previous_where
        if new_group:
            block.line(MARGIN, dy, right, dy, 0.6, dashed=previous_where is not None)
            block.text(MARGIN + CELL_PAD, dy + CELL_PAD + 8, WHERE[where], BOLD, 8)
        else:
            block.line(x_name, dy, right, dy, 0.3, MID_GRAY)
        line_dy = dy + CELL_PAD
        for name in names:
            line_dy += 11
            block.text(x_name + CELL_PAD, line_dy - 2.5, name, REGULAR, 9)
        for note in notes:
            line_dy += 9
            block.text(x_name + CELL_PAD, line_dy - 2, note, ITALIC, 7.5, 0.3)
        for x, quantity in zip(x_sizes, quantities):
            block.text(x + CELL_PAD, dy + CELL_PAD + 8.5, quantity, REGULAR, 9)
        dy += height
        previous_where = where
    for x in [MARGIN, x_name] + x_sizes + [right]:
        block.line(x, table_top, x, dy, 0.6)
    block.line(MARGIN, table_top, right, table_top, 0.6)
    block.line(MARGIN, dy, right, dy, 0.6)

    dy += 6
    for number, step in enumerate(steps(recipe), 1):
        block.text(MARGIN, dy + 10, f"{number}.", BOLD, 9)
        dy = block.paragraph(MARGIN + 14, dy, step, CONTENT_WIDTH - 14, size=9)
    for note in recipe.get("notes", []):
        block.text(MARGIN, dy + 10, "•", REGULAR, 9, 0.3)
        dy = block.paragraph(MARGIN + 14, dy, note, CONTENT_WIDTH - 14, ITALIC, 8.5, gray=0.3)
    block.height = dy
    return block


def write_pdf(recipes, path):
    document = Document(PDF_TITLE)
    document.place(intro_block())
    for recipe in recipes:
        document.place(recipe_block(recipe), gap=22)
    document.save(path)
    return len(document.pages)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("pdf", help="write the recipes to a PDF")
    p.add_argument("-o", "--output", default=DEFAULT_PDF, type=Path)
    p.add_argument("recipes", nargs="*")
    args = parser.parse_args()
    recipes = load_all(args.recipes)
    pages = write_pdf(recipes, args.output)
    print(f"{len(recipes)} recipe(s), {pages} page(s) → {args.output}")


if __name__ == "__main__":
    main()
