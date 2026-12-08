#!/usr/bin/env python3
"""Bread-machine recipes of home/cooking/bread: read them, print them as a PDF.

Usage:
  bread.py pdf [-o FILE] [bread/x.json ...]

pdf writes all the recipes (or the given ones) as A5 pages, in two PDFs
(both gitignored):

  bread/recettes-pain.pdf                 the A5 pages, to read.
  bread/recettes-pain-a4-impression.pdf   the same pages, two on each
                                          side of A4 landscape sheets, to
                                          print and cut.

To make the A5 booklet: print the A4 file on both sides, flipped on the
short edge. Cut the stack in two along the mark in the middle. Put the
left pile on top of the right pile: the pages are then in order.

Each page has large black text, to stay readable from a poor printer:
the ingredient table of each recipe, in all its sizes, with where each
ingredient goes, and the footnotes below it as "*n". The first page
tells what to do with each place in the machine.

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
IMPOSED_SUFFIX = "-a4-impression"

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

SHEET_WIDTH, SHEET_HEIGHT = 841.89, 595.28  # A4 landscape, in points
PAGE_WIDTH, PAGE_HEIGHT = SHEET_WIDTH / 2, SHEET_HEIGHT  # A5 portrait: half a sheet
MARGIN = 28
TOP, BOTTOM = PAGE_HEIGHT - 28, 30
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN
COLUMN_GAP = 22
COLUMN_COUNT = 1
COLUMN_WIDTH = (CONTENT_WIDTH - (COLUMN_COUNT - 1) * COLUMN_GAP) / COLUMN_COUNT
COLUMN_LEFTS = tuple(MARGIN + i * (COLUMN_WIDTH + COLUMN_GAP) for i in range(COLUMN_COUNT))


class Block:
    """Drawing operations, with x from the left of the block and y down from its top."""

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
            self.text(x, dy - (leading - size) / 2 - size * 0.15, line, font, size, gray)
        return dy


class Document:
    """Pages with a full-width block at the top of the first page, then the columns."""

    def __init__(self, title):
        self.title = title
        self.pages = []
        self.column = 0
        self.cursor = None
        self.columns_top = TOP

    def new_page(self):
        self.pages.append([])
        self.column = 0
        self.cursor = self.columns_top = TOP

    def place_wide(self, block):
        """Put a block across the whole width, above the columns of the page."""
        if self.cursor is None:
            self.new_page()
        self.pages[-1].extend(self._render(block.ops, MARGIN, self.cursor))
        self.cursor -= block.height
        self.columns_top = self.cursor

    def place(self, block, gap=0):
        """Put a block below the previous one, in the next column if it does not fit."""
        if self.cursor is None:
            self.new_page()
        elif self.cursor - gap - block.height >= BOTTOM or self.cursor == self.columns_top:
            self.cursor -= 0 if self.cursor == self.columns_top else gap
        elif self.column + 1 < len(COLUMN_LEFTS):
            self.column += 1
            self.cursor = self.columns_top
        else:
            self.new_page()
        self.pages[-1].extend(self._render(block.ops, COLUMN_LEFTS[self.column], self.cursor))
        self.cursor -= block.height

    @staticmethod
    def _render(ops, left, top):
        out = []
        for op in ops:
            kind = op[0]
            if kind == "text":
                _, x, dy, text, font, size, gray = op
                out.append(b"%.3g g BT /%s %.4g Tf %.2f %.2f Td %s Tj ET"
                           % (gray, font.encode(), size, left + x, top - dy, pdf_string(text)))
            elif kind == "line":
                _, x1, dy1, x2, dy2, width, gray, dashed = op
                dash = b"[1.5 1.5] 0 d" if dashed else b"[] 0 d"
                out.append(b"%.3g G %.2f w %s %.2f %.2f m %.2f %.2f l S"
                           % (gray, width, dash, left + x1, top - dy1, left + x2, top - dy2))
            elif kind == "fill":
                _, x, dy, w, h, gray = op
                out.append(b"%.3g g %.2f %.2f %.2f %.2f re f"
                           % (gray, left + x, top - dy - h, w, h))
        return out

    def save(self, path, imposed_path):
        """Write the pages to path, and the sheets to print to imposed_path."""
        Path(path).write_bytes(pdf_bytes(self.pages, self.title, PAGE_WIDTH, PAGE_HEIGHT))
        Path(imposed_path).write_bytes(
            pdf_bytes(impose(self.pages), self.title, SHEET_WIDTH, SHEET_HEIGHT))


CUT_MARK_LENGTH = 12


def impose(pages):
    """Put the pages two by two on A4 landscape sheets, in "cut and stack" order.

    Sheet i (of n) carries leaf i on its left half and leaf n + i on its
    right half. A leaf k has page 2k on its front and page 2k + 1 on its
    back. Printed on both sides, flipped on the short edge, the back of
    the left half is the right half of the back side. Thus, after the cut,
    the left pile (leaves 0 to n - 1) on top of the right pile (leaves n
    to 2n - 1) gives the pages in order. Missing pages stay blank.
    """
    sheet_count = -(-len(pages) // 4)

    def page(number):
        return pages[number] if number < len(pages) else []

    def side(left_page, right_page):
        ops = []
        for dx, number in ((0, left_page), (PAGE_WIDTH, right_page)):
            ops += [b"q 1 0 0 1 %.2f 0 cm" % dx] + page(number) + [b"Q"]
        return ops

    sides = []
    for left_leaf in range(sheet_count):
        right_leaf = sheet_count + left_leaf
        front = side(2 * left_leaf, 2 * right_leaf)
        for y in (BOTTOM - 22, TOP + 10):
            front.append(b"0 G 0.8 w [] 0 d %.2f %.2f m %.2f %.2f l S"
                         % (PAGE_WIDTH, y, PAGE_WIDTH, y + CUT_MARK_LENGTH))
        sides.append(front)
        sides.append(side(2 * right_leaf + 1, 2 * left_leaf + 1))
    return sides


def pdf_bytes(pages, title, width, height):
    """A PDF file of pages of width x height points, each a list of content-stream operators."""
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
                         f"/MediaBox [0 0 {width:.2f} {height:.2f}] "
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

# Large black text and solid lines: the PDF must stay readable from a poor printer.
PDF_TITLE = "Recettes de pain"
WHERE_SHORT = {"doseur": "Doseur", "moule": "Moule", "distributeur": "Distributeur",
               "bip": "Au bip"}
WHERE_COLUMN = 68
SIZE_COLUMN = 54
CELL_PAD = 2
BODY_SIZE = 10
BODY_LEADING = 12
HEADER_SIZE = 9.5
HEADER_HEIGHT = 15
NOTE_SIZE = 9.5
NOTE_LEADING = 11.5
RECIPE_GAP = 14
THIN_LINE, THICK_LINE = 0.6, 1.2


def intro_block():
    """The title, then what to do with each place in the machine."""
    block = Block()
    block.text(0, 18, PDF_TITLE, BOLD, 20)
    dy = block.paragraph(0, 24, "D'après le mode d'emploi de la machine à pain. Généré depuis "
                         "home/cooking/bread/*.json par home/cooking/scripts/bread.py.",
                         CONTENT_WIDTH, size=NOTE_SIZE, leading=NOTE_LEADING)
    dy += 6
    procedure = [
        ("Doseur", "mettre la levure sèche dans le doseur de levure."),
        ("Moule", "mettre les ingrédients dans le moule, dans l'ordre du tableau."),
        ("Distributeur", "mettre les ingrédients dans le distributeur de noix et raisins secs."),
        ("Lancer", "choisir le menu, la taille et la croûte, puis lancer le programme."),
        ("Au bip", "ajouter les ingrédients à la main, puis racler la farine restée sur la "
                   "paroi du moule."),
    ]
    for label, text in procedure:
        block.text(0, dy + BODY_LEADING - 3, label, BOLD, BODY_SIZE)
        dy = block.paragraph(WHERE_COLUMN, dy, text, CONTENT_WIDTH - WHERE_COLUMN,
                             size=BODY_SIZE, leading=BODY_LEADING)
    dy = block.paragraph(0, dy + 6, "c. à c. = cuillère à café · c. à s. = cuillère à soupe · "
                         "œuf (M) = œuf de taille moyenne · tailles de pain M, L, XL · "
                         "*n = renvoi sous la recette", CONTENT_WIDTH, size=NOTE_SIZE,
                         leading=NOTE_LEADING)
    block.line(0, dy + 6, CONTENT_WIDTH, dy + 6, THICK_LINE)
    block.height = dy + 14
    return block


def pdf_details(recipe):
    """"Menu 1 (4 h – 4 h 5 min) · Croûte légère, moyenne ou noire · Départ différé"."""
    parts = [f"Menu {recipe['menu']} ({duration_text(recipe)})"]
    if recipe["crusts"]:
        parts.append(f"Croûte {crust_text(recipe)}")
    if recipe["timer"]:
        parts.append("Départ différé")
    return " · ".join(parts)


def footnote_numbers(recipes):
    """Number each distinct ingredient note, in the order of the recipes."""
    numbers = {}
    for recipe in recipes:
        for ingredient in recipe["ingredients"]:
            if ingredient.get("note"):
                numbers.setdefault(ingredient["note"], len(numbers) + 1)
    return numbers


def recipe_block(recipe, footnotes):
    block = Block()
    width = COLUMN_WIDTH
    block.text(0, 15, recipe["title"], BOLD, 16)
    details = pdf_details(recipe)
    after_title = text_width(recipe["title"], BOLD, 16) + 10
    if after_title + text_width(details, REGULAR, NOTE_SIZE) <= width:
        block.text(after_title, 15, details, REGULAR, NOTE_SIZE)
        dy = 21
    else:
        dy = block.paragraph(0, 18, details, width, size=NOTE_SIZE, leading=NOTE_LEADING) + 3

    sizes = recipe["sizes"]
    name_width = width - WHERE_COLUMN - len(sizes) * SIZE_COLUMN
    x_name = WHERE_COLUMN
    x_sizes = [x_name + name_width + i * SIZE_COLUMN for i in range(len(sizes))]
    headers = ["Quantité"] if sizes == [SINGLE_SIZE] else sizes
    baseline = CELL_PAD + (BODY_LEADING - BODY_SIZE) / 2 + BODY_SIZE * 0.78 + 1

    table_top = dy
    header_baseline = dy + HEADER_HEIGHT - 4.5
    block.text(CELL_PAD, header_baseline, "Où", BOLD, HEADER_SIZE)
    block.text(x_name + CELL_PAD, header_baseline, "Ingrédient", BOLD, HEADER_SIZE)
    for x, header in zip(x_sizes, headers):
        block.text(x + CELL_PAD, header_baseline, header, BOLD, HEADER_SIZE)
    dy += HEADER_HEIGHT
    used_notes = []
    previous_where = None
    for ingredient in recipe["ingredients"]:
        where = ingredient["where"]
        name = ingredient["name"]
        if ingredient.get("note"):
            number = footnotes[ingredient["note"]]
            name += f" *{number}"
            if number not in (n for n, _ in used_notes):
                used_notes.append((number, ingredient["note"]))
        names = wrap(name, REGULAR, BODY_SIZE, name_width - 2 * CELL_PAD)
        height = len(names) * BODY_LEADING + 2 * CELL_PAD
        if where != previous_where:
            block.line(0, dy, width, dy, THICK_LINE)
            block.text(CELL_PAD, dy + baseline, WHERE_SHORT[where], BOLD, HEADER_SIZE)
        else:
            block.line(x_name, dy, width, dy, THIN_LINE)
        for n, line in enumerate(names):
            block.text(x_name + CELL_PAD, dy + baseline + n * BODY_LEADING, line,
                       REGULAR, BODY_SIZE)
        for x, size in zip(x_sizes, sizes):
            block.text(x + CELL_PAD, dy + baseline,
                       format_quantity(ingredient["quantities"][size]), REGULAR, BODY_SIZE)
        dy += height
        previous_where = where
    for x in [0, x_name] + x_sizes + [width]:
        block.line(x, table_top, x, dy, THIN_LINE if x in x_sizes[1:] else THICK_LINE)
    block.line(0, table_top, width, table_top, THICK_LINE)
    block.line(0, dy, width, dy, THICK_LINE)

    dy += 3
    remarks = [f"*{n} {text}" for n, text in used_notes]
    remarks += recipe.get("steps_before", []) + recipe.get("notes", [])
    for remark in remarks:
        dy = block.paragraph(0, dy, remark, width, REGULAR, NOTE_SIZE, leading=NOTE_LEADING)
    block.height = dy
    return block


def imposed_path(path):
    """bread/x.pdf -> bread/x-a4-impression.pdf."""
    path = Path(path)
    return path.with_name(path.stem + IMPOSED_SUFFIX + path.suffix)


def write_pdf(recipes, path):
    """Write the A5 pages and the A4 sheets. Return the number of A5 pages."""
    document = Document(PDF_TITLE)
    document.place_wide(intro_block())
    footnotes = footnote_numbers(recipes)
    for recipe in recipes:
        document.place(recipe_block(recipe, footnotes), gap=RECIPE_GAP)
    document.save(path, imposed_path(path))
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
    sheets = -(-pages // 4)
    print(f"{len(recipes)} recipe(s), {pages} A5 page(s) → {args.output}")
    print(f"{sheets} A4 sheet(s), both sides → {imposed_path(args.output)}")
    print("Print both sides, flipped on the short edge. Cut the stack in two, then put "
          "the left pile on top of the right pile.")


if __name__ == "__main__":
    main()
