#!/usr/bin/env python3
"""Sync the recipes and the meal plan of home/cooking with Mealie.

Usage:
  mealie.py pull
  mealie.py sync-catalog [--apply]
  mealie.py sync-recipes [--apply] [recipes/x.md ...]
  mealie.py sync-plan [--prune] [--apply]
  mealie.py shop [--apply] [--have A,B] [--scale N] [--remove] DATE|recipes/x.md ...
  mealie.py add [--apply] "Article : quantité, précisions" ...

pull writes a read-only snapshot of Mealie to mealie/ (gitignored) and
prints a summary.

sync-catalog applies mealie-catalog.json: it renames foods, adds aliases
to foods, and creates the missing foods and units. Run it first, and
again after each change to that file.

sync-recipes pushes recipes/*.md and bread/*.json to Mealie. A bread
recipe goes in size L (BREAD_SIZE), or in its only size; the note
"Toutes les tailles" gives the others. It gets the tag "Pain". Each ingredient must resolve
to a Mealie food: its "Article" must equal the name, the plural or an
alias of a food (case is ignored, accents are not), and its unit must
be a Mealie unit. The script never
writes an ingredient as free text: a recipe with an unknown Article is
skipped. Add the Article to mealie-catalog.json, as an alias of an
existing food or as a new food, then run sync-catalog. The quantity
gives the amount and the unit, if the unit is in Mealie. The script
finds each recipe by its source marker in the "orgURL" field. Times go
only in the seconds fields (Mealie shows the text field after them, so
"15 min" would show twice), and in the description, the steps and the
notes, a "~" right after a non-space character is escaped (Mealie reads
them as Markdown, where the text between two "~" is struck through).

sync-plan pushes planning.md to the Mealie meal plan. Each "- midi :"
line gives lunch entries, each "- soir :" line dinner entries, any other
line "side" entries: one entry for each linked recipe. The text of the line goes in the first entry. A
line with no recipe gives one note entry. sync-plan lists the Mealie
entries between the first and last day of planning.md that are not in
the file, and removes them only with --prune.

shop adds the ingredients of recipes to the shopping list, without the
optional ones and the PANTRY items. Give recipe files, or days of
planning.md: a day gives all its recipes, except the meals marked
"(restes)". Mealie adds the quantities to the items already on the
list, so do not run shop twice for the same meal. --have "Oignon,Beurre"
gives the Articles that are already in the house: shop does not add them
for this run. --scale 2 multiplies the quantities of every recipe of the
run (Mealie's recipe scale), for guests: run shop once per meal when the
meals need different scales. --remove takes the recipes back off the
list, with the same --scale as when they were added (Mealie's own
"remove recipe": it lowers the merged items, and deletes those left with
nothing), for a meal dropped from the plan.

add puts single items on the shopping list, written like a recipe
ingredient ("Lait : 2 l", "Œufs : 7, 6 au frigo"), for what no recipe
gives: household needs, or a quantity --have can't express (some
already in the house, not all). The Article must be a Mealie food.

The write commands only print what they would do, unless --apply is
given.

Environment:
  MEALIE_TOKEN          API token (required). Inside the nono sandbox it
                        comes from the keyring entry
                        `service nono username mealie_token`.
                        Without nono (laptop legolas), export it from
                        `secret-tool lookup service mealie username claude`.
  MEALIE_BASE_URL       default http://mealie.home.ledcom.fr:9925
  MEALIE_SHOPPING_LIST  shopping list name. Default: the only list, or
                        a new list "Courses" if there is none.

Python standard library only.
"""

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

import bread

COOKING = Path(__file__).resolve().parent.parent
RECIPES = COOKING / "recipes"
BREAD = COOKING / "bread"
SOURCE_PREFIX = "notes-home:home/cooking/recipes/"
BREAD_PREFIX = "notes-home:home/cooking/bread/"
SOURCE_PREFIXES = (SOURCE_PREFIX, BREAD_PREFIX)
BREAD_SIZE = "L"
BREAD_TAGS = "Pain"
PLANNING = COOKING / "planning.md"
CATALOG = COOKING / "mealie-catalog.json"
SNAPSHOT = COOKING / "mealie"
DEFAULT_LIST_NAME = "Courses"

# Always in stock: shop never puts these on the shopping list.
PANTRY = {name.casefold() for name in (
    "Eau", "Sel", "Poivre", "Sucre", "Huile", "Huile d'olive", "Vinaigre",
    "Cumin", "Curcuma", "Paprika", "Garam Masala", "Origan", "Noix de muscade",
)}


# --- HTTP -------------------------------------------------------------------

class Api:
    def __init__(self):
        self.token = os.environ.get("MEALIE_TOKEN")
        if not self.token:
            sys.exit("MEALIE_TOKEN is not set.")
        base = os.environ.get("MEALIE_BASE_URL", "http://mealie.home.ledcom.fr:9925")
        self.base = base.rstrip("/") + "/api"

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method)
        req.add_header("Authorization", "Bearer " + self.token)
        req.add_header("Accept", "application/json")
        req.add_header("Accept-Language", "fr-FR")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as e:
            sys.exit(f"{method} {path}: HTTP {e.code} {e.read()[:500]!r}")
        return json.loads(raw) if raw else None

    def get(self, path):
        return self.call("GET", path)

    def post(self, path, body):
        return self.call("POST", path, body)

    def put(self, path, body):
        return self.call("PUT", path, body)

    def delete(self, path):
        return self.call("DELETE", path)

    def all(self, path, **params):
        """Return every item of a paginated list."""
        params["perPage"] = -1
        sep = "&" if "?" in path else "?"
        return self.get(path + sep + urllib.parse.urlencode(params))["items"]


# --- Catalog: foods and units ----------------------------------------------

def food_index(foods):
    """Map each name, plural and alias (casefolded) to its food."""
    index = {}
    for f in foods:
        names = [f["name"], f.get("pluralName")] + [a["name"] for a in f.get("aliases") or []]
        for n in names:
            if n:
                index.setdefault(n.casefold(), f)
    return index


def unit_index(units):
    index = {}
    for u in units:
        names = [u["name"], u.get("pluralName"), u.get("abbreviation"),
                 u.get("pluralAbbreviation")] + [a["name"] for a in u.get("aliases") or []]
        for n in names:
            if n:
                index.setdefault(n.casefold(), u)
    return index


class Catalog:
    def __init__(self, api):
        self.foods = api.all("/foods")
        self.units = api.all("/units")
        self.food = food_index(self.foods)
        self.unit = unit_index(self.units)


def ref(entry):
    """The short form of a food or a unit, for an ingredient."""
    return {"id": entry["id"], "name": entry["name"]} if entry else None


def cmd_sync_catalog(api, args):
    spec = json.loads(CATALOG.read_text())
    cat = Catalog(api)
    by_name = {f["name"].casefold(): f for f in cat.foods}
    labels = {l["name"]: l["id"] for l in api.all("/groups/labels")}
    changes = 0

    for old, new in spec.get("renames", {}).items():
        food = by_name.get(old.casefold())
        if not food:
            if new["name"].casefold() not in by_name:
                print(f"WARN   rename: no food '{old}'")
            continue
        print(f"RENAME food '{old}' → '{new['name']}'")
        changes += 1
        if args.apply:
            food = api.put(f"/foods/{food['id']}", {**food, **new})
        by_name.pop(old.casefold())
        by_name[new["name"].casefold()] = {**food, **new}

    for spec_food in spec.get("foods", []):
        name = spec_food["name"]
        if name.casefold() in by_name:
            continue
        if spec_food.get("label") not in labels:
            sys.exit(f"Unknown label '{spec_food.get('label')}' for '{name}'.")
        body = {
            "name": name,
            "pluralName": spec_food.get("pluralName"),
            "aliases": [{"name": a} for a in spec_food.get("aliases", [])],
            "labelId": labels[spec_food["label"]],
        }
        print(f"CREATE food '{name}' ({spec_food['label']})")
        changes += 1
        by_name[name.casefold()] = api.post("/foods", body) if args.apply else body

    for article, target in spec.get("aliases", {}).items():
        food = by_name.get(target.casefold())
        if not food:
            print(f"WARN   alias '{article}': no food '{target}'")
            continue
        aliases = food.get("aliases") or []
        if article.casefold() in (a["name"].casefold() for a in aliases):
            continue
        print(f"ALIAS  '{article}' → food '{food['name']}'")
        changes += 1
        food["aliases"] = aliases + [{"name": article}]
        if args.apply:
            by_name[target.casefold()] = api.put(f"/foods/{food['id']}", food)

    for spec_unit in spec.get("units", []):
        if spec_unit["name"].casefold() in cat.unit:
            continue
        print(f"CREATE unit '{spec_unit['name']}'"
              + (f" ({spec_unit['abbreviation']})" if spec_unit.get("abbreviation") else ""))
        changes += 1
        if args.apply:
            api.post("/units", spec_unit)

    units = {u["name"].casefold(): u for u in cat.units}
    for name, fields in spec.get("unitUpdates", {}).items():
        unit = units.get(name.casefold())
        if not unit:
            print(f"WARN   unit update: no unit '{name}'")
            continue
        if all(unit.get(k) == v for k, v in fields.items()):
            continue
        print(f"UPDATE unit '{name}': {fields}")
        changes += 1
        unit.update(fields)
        if args.apply:
            units[name.casefold()] = api.put(f"/units/{unit['id']}", unit)

    for word, target in spec.get("unitAliases", {}).items():
        unit = units.get(target.casefold())
        if not unit:
            print(f"WARN   unit alias '{word}': no unit '{target}'")
            continue
        aliases = unit.get("aliases") or []
        if word.casefold() in (a["name"].casefold() for a in aliases):
            continue
        print(f"ALIAS  unit '{word}' → '{unit['name']}'")
        changes += 1
        unit["aliases"] = aliases + [{"name": word}]
        if args.apply:
            units[target.casefold()] = api.put(f"/units/{unit['id']}", unit)

    print(f"{changes} change(s).")
    if changes and not args.apply:
        print("\nDry run. Run again with --apply to write.")


# --- Markdown parsing -------------------------------------------------------

LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")


def plain(text):
    """Remove Markdown links and emphasis, keep the text."""
    text = LINK.sub(r"\1", text)
    return text.replace("**", "").replace("*", "")


def sections(md):
    """Split a Markdown file into {"## heading": [lines]}."""
    out, current = {}, None
    for line in md.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            out[current] = []
        elif current:
            out[current].append(line)
    return out


def bullets(lines):
    """Join each "- " bullet with its indented continuation lines."""
    items = []
    for line in lines:
        if line.startswith("- "):
            items.append(line[2:].strip())
        elif line.startswith("  ") and items:
            items[-1] += " " + line.strip()
    return items


# --- Recipes ----------------------------------------------------------------

OPTIONAL = re.compile(r"\s*\(facultatif\)", re.IGNORECASE)
NUMBER = r"(?:\d+(?:,\d+)?|½|¼|¾)"
AMOUNT = re.compile(rf"^~?\s*({NUMBER})(?:\s*[–-]\s*({NUMBER}))?(?=\s|$)\s*")
ARTICLE_ONE = re.compile(r"^(?:un|une)\s+")
FRACTIONS = {"½": 0.5, "¼": 0.25, "¾": 0.75}


def to_number(text):
    return FRACTIONS.get(text) or float(text.replace(",", "."))


def split_quantity(description):
    """Split "2 cs, à l'ancienne" into ("2 cs", "à l'ancienne").

    The quantity stops at the first ", " outside brackets. "~6,5 dl" has
    no space after its comma, so it stays whole.
    """
    depth = 0
    for i, c in enumerate(description):
        depth += (c == "(") - (c == ")")
        if depth == 0 and description.startswith(", ", i):
            return description[:i].strip(), description[i + 2:].strip()
    return description.strip(), ""


def parse_amount(quantity, units):
    """Return (number or None, unit or None, rest of the text).

    A range ("2–3 gousses") gives its upper bound: the shopping list
    should not run short. "une pincée" counts as 1 when a unit follows.
    """
    m = AMOUNT.match(quantity)
    number = None
    if m:
        number = to_number(m.group(2) or m.group(1))
        rest = quantity[m.end():]
    else:
        m = ARTICLE_ONE.match(quantity)
        rest = quantity[m.end():] if m else quantity
    word = rest.split(" ", 1)[0]
    unit = units.get(word.casefold()) if word else None
    if unit and (number is not None or m):
        number = 1.0 if number is None else number
        rest = rest[len(word):].strip()
    elif number is None:
        return None, None, quantity
    return number, unit, rest


def numbered(lines):
    """Join each "1. " step with its indented continuation lines."""
    steps = []
    for line in lines:
        m = re.match(r"^\d+\.\s+", line)
        if m:
            steps.append(line[m.end():].strip())
        elif line.startswith("  ") and steps:
            steps[-1] += " " + line.strip()
    return steps


def parse_ingredient(text, cat):
    """Parse one "Article : quantité, précisions" line.

    Return (ingredient, Article); the ingredient is None when the Article
    is not a Mealie food.
    """
    original = plain(text).strip()
    optional = bool(OPTIONAL.search(original))
    line = OPTIONAL.sub("", original)
    article, _, description = (p.strip() for p in line.partition(":"))
    food = cat.food.get(article.casefold())
    if not food:
        return None, article
    quantity, details = split_quantity(description)
    number, unit, rest = parse_amount(quantity, cat.unit)
    rest = rest.lstrip("—– ").strip()
    note = ", ".join(p for p in (rest, details) if p)
    if optional:
        note = (note + " (facultatif)").strip()
    return {
        "article": article,
        "optional": optional,
        "quantity": number,
        "unit": ref(unit),
        "food": ref(food),
        "note": note,
        "originalText": original,
        "title": None,
        "display": "",
        "referenceId": str(uuid.uuid4()),
    }, article


def parse_recipe(path, cat):
    """Read a recipe file. Return (recipe fields, unknown Articles)."""
    md = path.read_text()
    title = next(l[2:].strip() for l in md.splitlines() if l.startswith("# "))
    secs = sections(md)
    ingredients, unknown = [], []
    for text in bullets(secs.get("Ingrédients", [])):
        ingredient, article = parse_ingredient(text, cat)
        if ingredient:
            ingredients.append(ingredient)
        else:
            unknown.append(article)
    header, meta = [], {}
    for b in bullets(md.split("## ", 1)[0].splitlines()):
        m = META_BULLET.match(b)
        if m:
            meta[m.group(1)] = m.group(2).strip()
        else:
            header.append(plain(b))
    steps = numbered(secs.get("Étapes", []))
    notes = []
    for heading in ("Notes", "Historique"):
        body = plain("\n".join(secs.get(heading, [])).strip())
        if body:
            notes.append({"title": heading, "text": body})
    recipe = {
        "name": title,
        "description": "\n".join("- " + h for h in header),
        "orgURL": SOURCE_PREFIX + path.name,
        "recipeIngredient": ingredients,
        "recipeInstructions": [{"id": str(uuid.uuid4()), "title": "", "summary": "",
                                "text": s, "ingredientReferences": []} for s in steps],
        "notes": notes,
        **parse_meta(meta, path.name),
    }
    return recipe, unknown


def bread_size(recipe):
    """The size of a bread recipe that goes to Mealie."""
    return BREAD_SIZE if BREAD_SIZE in recipe["sizes"] else recipe["sizes"][0]


def parse_bread(path, cat):
    """Read a bread/*.json recipe. Return (recipe fields, unknown Articles and units)."""
    recipe = bread.load(path)
    size = bread_size(recipe)
    ingredients, unknown = [], []
    for item in recipe["ingredients"]:
        food = cat.food.get(item["article"].casefold())
        if not food:
            unknown.append(item["article"])
        quantity = item["quantities"][size]
        unit = cat.unit.get(quantity["unit"].casefold()) if quantity["unit"] else None
        if quantity["unit"] and not unit:
            unknown.append(f"unit '{quantity['unit']}'")
        if not food or (quantity["unit"] and not unit):
            continue
        food_names = {food["name"].casefold(), (food.get("pluralName") or "").casefold()}
        details = [] if item["name"].casefold() in food_names else [item["name"]]
        ingredients.append({
            "article": item["article"],
            "optional": False,
            "quantity": float(quantity["amount"]),
            "unit": ref(unit),
            "food": ref(food),
            "note": "; ".join(details + ([item["note"]] if item.get("note") else [])),
            "originalText": f"{item['name']} : {bread.format_quantity(quantity)}",
            "title": None,
            "display": "",
            "referenceId": str(uuid.uuid4()),
        })
    several_sizes = len(recipe["sizes"]) > 1
    header = [f"Recette du mode d'emploi de la machine à pain. {bread.summary_line(recipe)}.",
              "Assiette du soir de Guillaume : non — féculent."]
    if several_sizes:
        header.append(f"Quantités pour la taille {size}. Toutes les tailles sont dans les notes.")
    notes = []
    if several_sizes:
        rows = [f"- {i['name']} : " + ", ".join(f"{s} {bread.format_quantity(i['quantities'][s])}"
                                                for s in recipe["sizes"])
                for i in recipe["ingredients"]]
        notes.append({"title": "Toutes les tailles", "text": "\n".join(rows)})
    if recipe.get("notes"):
        notes.append({"title": "Notes", "text": "\n".join("- " + n for n in recipe["notes"])})
    loaf = "1 pain" + (f" (taille {size})" if several_sizes else "")
    meta = {"Rendement": loaf,
            "Temps": f"total {bread.format_minutes(recipe['duration_minutes'][1])}",
            "Catégorie": recipe["category"],
            "Tags": BREAD_TAGS,
            "Ustensiles": "Machine à pain"}
    fields = {
        "name": recipe["title"],
        "description": "\n".join("- " + h for h in header),
        "orgURL": BREAD_PREFIX + path.name,
        "recipeIngredient": ingredients,
        "recipeInstructions": [{"id": str(uuid.uuid4()), "title": "", "summary": "",
                                "text": s, "ingredientReferences": []}
                               for s in bread.steps(recipe, size)],
        "notes": notes,
        **parse_meta(meta, path.name),
    }
    return fields, unknown


def markdown_safe(text):
    """Escape the "~" of text that Mealie shows as Markdown.

    Mealie renders the description, the steps and the notes as Markdown,
    where a span between two "~" is struck through: "~54 pancakes (~6"
    comes out struck. A "~" before a non-space character opens a span; a
    "~" after a non-space character closes an open span, as in "(~6".
    Escape only a "~" that would close a span ("\\~" shows a plain "~"),
    and leave the others as they are (Guillaume, 2026-12-09).
    """
    out = []
    span_open = False
    for i, c in enumerate(text):
        if c != "~":
            out.append(c)
            continue
        after_text = i > 0 and not text[i - 1].isspace()
        before_text = i + 1 < len(text) and not text[i + 1].isspace()
        if span_open and after_text:
            out.append("\\~")
            continue
        out.append("~")
        span_open = span_open or before_text
    return "".join(out)


def markdown_fields(recipe):
    """Return recipe with its Markdown text fields made safe."""
    return {**recipe,
            "description": markdown_safe(recipe["description"]),
            "recipeInstructions": [{**s, "text": markdown_safe(s["text"])}
                                   for s in recipe["recipeInstructions"]],
            "notes": [{**n, "text": markdown_safe(n["text"])} for n in recipe["notes"]]}


def parse_file(path, cat):
    """Read a recipes/*.md or a bread/*.json recipe."""
    recipe, unknown = (parse_bread if path.suffix == ".json" else parse_recipe)(path, cat)
    return markdown_fields(recipe), unknown


def source_path(name):
    """The recipe file of a Mealie source name: recipes/x.md or bread/x.json."""
    return (BREAD if name.endswith(".json") else RECIPES) / name


META_BULLET = re.compile(
    r"^\*\*(Portions|Rendement|Temps|Catégorie|Tags|Ustensiles) :\*\*\s*(.*)$", re.DOTALL)
TIME_PART = re.compile(r"^(préparation|cuisson|total)\s+(.+)$")
TIME_FIELDS = {"préparation": "prepTime", "cuisson": "performTime", "total": "totalTime"}
DURATION = re.compile(r"^(?:(\d+)\s*h)?\s*(?:(\d+)\s*(?:min)?)?$")


def seconds(duration, where):
    """"1 h 30" or "45 min" -> seconds."""
    m = DURATION.match(duration.strip())
    if not m or not (m.group(1) or m.group(2)):
        sys.exit(f"{where}: cannot read the duration '{duration}'.")
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60


def names(text):
    return [n.strip() for n in text.split(",") if n.strip()]


def parse_meta(meta, where):
    """The Mealie fields of the "Portions", "Temps", "Tags"... header bullets.

    Every field is always set, so that a bullet removed from a file is
    also cleared in Mealie.
    """
    fields = {"recipeServings": 0, "recipeYieldQuantity": 0, "recipeYield": "",
              "prepTime": None, "performTime": None, "totalTime": None,
              "prepTimeSeconds": None, "performTimeSeconds": None, "totalTimeSeconds": None,
              "recipeCategory": [], "tags": [], "tools": []}
    if "Portions" in meta:
        fields["recipeServings"] = to_number(meta["Portions"].split()[0])
    if "Rendement" in meta:
        number, _, unit = meta["Rendement"].partition(" ")
        fields["recipeYieldQuantity"] = to_number(number)
        fields["recipeYield"] = unit.strip()
    for part in names(meta.get("Temps", "")):
        m = TIME_PART.match(part)
        if not m:
            sys.exit(f"{where}: cannot read the time '{part}'.")
        key = TIME_FIELDS[m.group(1)]
        # Mealie shows the seconds field, and the text field after it: only the
        # seconds, or "15 min" shows twice ("15 minutes 15 min").
        fields[key] = ""
        fields[key + "Seconds"] = seconds(m.group(2), where)
    fields["recipeCategory"] = names(meta.get("Catégorie", ""))
    fields["tags"] = names(meta.get("Tags", ""))
    fields["tools"] = names(meta.get("Ustensiles", ""))
    return fields


ORGANIZERS = {"recipeCategory": "categories", "tags": "tags", "tools": "tools"}


class Organizers:
    """Categories, tags and tools by name, created when missing."""

    def __init__(self, api, apply):
        self.api, self.apply = api, apply
        self.known = {key: {o["name"].casefold(): o for o in api.all(f"/organizers/{path}")}
                      for key, path in ORGANIZERS.items()}
        self.created = []

    def resolve(self, key, wanted):
        out = []
        for name in wanted:
            found = self.known[key].get(name.casefold())
            if not found:
                self.created.append(f"{ORGANIZERS[key]}: {name}")
                if self.apply:
                    found = self.api.post(f"/organizers/{ORGANIZERS[key]}", {"name": name})
                else:
                    found = {"id": None, "name": name, "slug": None}
                self.known[key][name.casefold()] = found
            out.append(found)
        return out


def comparable(recipe):
    """The fields that sync-recipes writes, in a form that compares."""
    def amount(q):
        return None if q is None else round(float(q), 3)
    return (
        recipe.get("name"), recipe.get("description") or "", recipe.get("orgURL"),
        [(amount(i.get("quantity")), (i.get("unit") or {}).get("id"),
          (i.get("food") or {}).get("id"), i.get("note") or "")
         for i in recipe.get("recipeIngredient") or []],
        [s.get("text") for s in recipe.get("recipeInstructions") or []],
        [(n.get("title"), n.get("text")) for n in recipe.get("notes") or []],
        float(recipe.get("recipeServings") or 0), float(recipe.get("recipeYieldQuantity") or 0),
        recipe.get("recipeYield") or "",
        [recipe.get(k) or None for k in ("prepTime", "performTime", "totalTime")],
        [recipe.get(k + "Seconds") for k in ("prepTime", "performTime", "totalTime")],
        [sorted(o["name"].casefold() for o in recipe.get(k) or []) for k in ORGANIZERS],
    )


def to_api(ingredient):
    """Drop the local-only keys of an ingredient."""
    return {k: v for k, v in ingredient.items() if k not in ("article", "optional")}


def managed(summaries):
    """Map each recipe file name to the Mealie recipe made from it."""
    by_file = {}
    for summary in summaries:
        url = summary.get("orgURL") or ""
        for prefix in SOURCE_PREFIXES:
            if url.startswith(prefix):
                by_file[url[len(prefix):]] = summary
    return by_file


def describe(i, scale=1):
    unit = f" {i['unit']['name']}" if i["unit"] else ""
    qty = f"{i['quantity'] * scale:g}{unit} " if i["quantity"] is not None else ""
    note = f" — {i['note']}" if i["note"] else ""
    return f"{qty}{i['food']['name']}{note}"


def cmd_sync_recipes(api, args):
    cat = Catalog(api)
    organizers = Organizers(api, args.apply)
    summaries = api.all("/recipes")
    by_file = managed(summaries)
    by_name = {r["name"].casefold(): r for r in summaries}
    paths = ([Path(p).resolve() for p in args.recipes]
             or sorted(RECIPES.glob("*.md")) + sorted(BREAD.glob("*.json")))
    skipped = {}
    for path in paths:
        recipe, unknown = parse_file(path, cat)
        if unknown:
            skipped[path.name] = unknown
            print(f"SKIP   {path.name}: not in Mealie: {', '.join(unknown)}")
            continue
        target = by_file.get(path.name)
        if not target and recipe["name"].casefold() in by_name:
            other = by_name[recipe["name"].casefold()]
            if not args.adopt:
                print(f"SKIP   {path.name}: Mealie already has '{other['name']}' "
                      f"({other['slug']}), made in the app. Use --adopt to replace it.")
                continue
            target = other
        current = api.get(f"/recipes/{target['slug']}") if target else None
        api_recipe = {**recipe, "recipeIngredient": [to_api(i) for i in recipe["recipeIngredient"]]}
        for key in ORGANIZERS:
            api_recipe[key] = organizers.resolve(key, recipe[key])
        if current and comparable(current) == comparable(api_recipe):
            print(f"OK     {path.name}")
            continue
        print(f"{'UPDATE ' + target['slug'] if target else 'CREATE'} {path.name} → '{recipe['name']}'")
        if args.verbose or not target:
            for i in recipe["recipeIngredient"]:
                print(f"         {describe(i)}")
        if not args.apply:
            continue
        if not target:
            slug = api.post("/recipes", {"name": recipe["name"]})
            current = api.get(f"/recipes/{slug}")
        api.put(f"/recipes/{current['slug']}", {**current, **api_recipe})
    if organizers.created:
        print(f"\nNew organizers{'' if args.apply else ' (created with --apply)'}: "
              + "; ".join(organizers.created))
    if skipped:
        print(f"\n{len(skipped)} recipe(s) skipped. Add the missing Articles to "
              f"{CATALOG.name}, then run sync-catalog.")
    if not args.apply:
        print("\nDry run. Run again with --apply to write.")


# --- Meal plan --------------------------------------------------------------

DAY = re.compile(r"## (\d{4}-\d{2}-\d{2})\b")
RECIPE_LINK = re.compile(r"\]\(recipes/([^)]+\.md)\)")
LEFTOVERS = re.compile(r"\(restes\)", re.IGNORECASE)
MEAL = re.compile(r"^(midi|soir)\b[^:]*:\s*", re.IGNORECASE)
ENTRY_TYPES = {"midi": "lunch", "soir": "dinner"}


def parse_planning(path=PLANNING):
    """Return [(date, entry type, text, [recipe files], leftovers?)]."""
    days, current = {}, None
    for line in path.read_text().splitlines():
        m = DAY.match(line)
        if m:
            current = dt.date.fromisoformat(m.group(1))
            days[current] = []
        elif line.startswith("## "):
            current = None
        elif current:
            days[current].append(line)
    meals = []
    for date, lines in days.items():
        for meal in bullets(lines):
            m = MEAL.match(meal)
            if m:
                kind = ENTRY_TYPES[m.group(1).lower()]
            else:
                kind = "side"
                print(f"WARN   {date}: no 'midi :' or 'soir :', planned as 'side': "
                      f"{plain(meal)[:50]}…")
            meals.append((date, kind, plain(meal),
                          RECIPE_LINK.findall(meal), bool(LEFTOVERS.search(meal))))
    return meals


def find_recipes(summaries):
    """Return a function: recipe file name -> Mealie recipe summary, or None."""
    by_file = managed(summaries)

    def find(name):
        return by_file.get(name)
    return find


def cmd_sync_plan(api, args):
    find = find_recipes(api.all("/recipes"))
    meals = parse_planning()
    first, last = min(m[0] for m in meals), max(m[0] for m in meals)
    wanted, missing = {}, False
    for date, kind, text, names, _ in meals:
        if not names:
            wanted[(date.isoformat(), kind, None, text)] = {"text": ""}
            continue
        for n, name in enumerate(names):
            recipe = find(name)
            if not recipe:
                print(f"{date}: {name} is not in Mealie yet. Run sync-recipes first.")
                missing = True
                continue
            wanted[(date.isoformat(), kind, recipe["id"], "")] = {
                "text": text if n == 0 else "", "name": recipe["name"]}
    if missing:
        sys.exit("Nothing written.")
    remote = {}
    for e in api.all("/households/mealplans", start_date=first.isoformat(),
                     end_date=last.isoformat()):
        key = (e["date"], e["entryType"], e.get("recipeId"),
               "" if e.get("recipeId") else e.get("title") or "")
        remote[key] = e
    same = 0
    for key in sorted(wanted, key=lambda k: (k[0], k[1])):
        date, kind, recipe_id, title = key
        label = wanted[key].get("name") or title[:70]
        body = {"date": date, "entryType": kind, "recipeId": recipe_id,
                "title": title, "text": wanted[key]["text"]}
        if key not in remote:
            print(f"ADD    {date} {kind:6} {label}")
            if args.apply:
                api.post("/households/mealplans", body)
        elif (remote[key].get("text") or "") != wanted[key]["text"]:
            print(f"UPDATE {date} {kind:6} {label}: note")
            if args.apply:
                api.put(f"/households/mealplans/{remote[key]['id']}", {**remote[key], **body})
        else:
            same += 1
    for key in sorted(remote.keys() - wanted.keys(), key=lambda k: (k[0], k[1])):
        e = remote[key]
        label = (e.get("recipe") or {}).get("name") or e.get("title")
        if args.prune:
            print(f"REMOVE {key[0]} {key[1]:6} {label}")
            if args.apply:
                api.delete(f"/households/mealplans/{e['id']}")
        else:
            print(f"ONLY IN MEALIE {key[0]} {key[1]:6} {label}: add it to planning.md, "
                  f"or use --prune.")
    print(f"{same} entries already in sync ({first}..{last}).")
    if not args.apply:
        print("\nDry run. Run again with --apply to write.")


# --- Shopping list ----------------------------------------------------------

def on_hand(value):
    """Return the casefolded Articles of a --have value ("Oignon,Beurre")."""
    return {name.strip().casefold() for name in (value or "").split(",") if name.strip()}


def warn_unused_on_hand(on_hand_names, used_names):
    """Warn about --have names that match no ingredient (a typo, usually)."""
    for name in sorted(on_hand_names - used_names):
        print(f"WARN   --have '{name}' matches no ingredient of these recipes.")


def shopping_list(api, create):
    lists = api.all("/households/shopping/lists")
    wanted = os.environ.get("MEALIE_SHOPPING_LIST")
    if wanted:
        found = [l for l in lists if l["name"] == wanted]
        if not found:
            sys.exit(f"No shopping list '{wanted}'.")
        return found[0]
    if len(lists) == 1:
        return lists[0]
    if lists:
        sys.exit(f"Several shopping lists ({', '.join(l['name'] for l in lists)}): "
                 f"set MEALIE_SHOPPING_LIST.")
    if not create:
        return {"id": None, "name": DEFAULT_LIST_NAME + " (new)"}
    return api.post("/households/shopping/lists", {"name": DEFAULT_LIST_NAME})


def cmd_shop(api, args):
    cat = Catalog(api)
    find = find_recipes(api.all("/recipes"))
    names = []
    meals = None
    for arg in args.what:
        try:
            date = dt.date.fromisoformat(arg)
        except ValueError:
            names.append(Path(arg).name)
            continue
        meals = meals if meals is not None else parse_planning()
        day = [m for m in meals if m[0] == date]
        if not day:
            sys.exit(f"{date} is not in planning.md.")
        names += [n for _, _, _, files, leftovers in day if not leftovers for n in files]
    target = shopping_list(api, args.apply)
    have = on_hand(args.have)
    have_used = set()
    bulk = []
    for name in dict.fromkeys(names):
        recipe = find(name)
        if not recipe:
            sys.exit(f"{name} is not in Mealie yet. Run sync-recipes first.")
        parsed, unknown = parse_file(source_path(name), cat)
        if unknown:
            sys.exit(f"{name}: no Mealie food for {', '.join(unknown)}.")
        have_used |= {i["article"].casefold() for i in parsed["recipeIngredient"]
                      if i["article"].casefold() in have}
        keep = [i for i in parsed["recipeIngredient"]
                if not i["optional"] and i["article"].casefold() not in PANTRY
                and i["article"].casefold() not in have]
        if args.remove:
            print(f"REMOVE {recipe['name']}" + (f" ×{args.scale:g}" if args.scale != 1 else ""))
            if args.apply:
                api.post(f"/households/shopping/lists/{target['id']}/recipe/{recipe['id']}"
                         "/delete", {"recipeDecrementQuantity": args.scale})
            continue
        print(f"{recipe['name']}" + (f" ×{args.scale:g}:" if args.scale != 1 else ":"))
        for i in keep:
            print(f"  {describe(i, args.scale)}")
        bulk.append({"recipeId": recipe["id"], "recipeIncrementQuantity": args.scale,
                     "recipeIngredients": [to_api(i) for i in keep]})
    warn_unused_on_hand(have, have_used)
    print(f"→ shopping list '{target['name']}'")
    if args.apply and bulk and not args.remove:
        api.post(f"/households/shopping/lists/{target['id']}/recipe", bulk)
    if not args.apply:
        print("\nDry run. Run again with --apply to write.")


def cmd_add(api, args):
    cat = Catalog(api)
    items = []
    for text in args.items:
        ingredient, article = parse_ingredient(text, cat)
        if not ingredient:
            sys.exit(f"No Mealie food for {article}: add it to mealie-catalog.json.")
        items.append(ingredient)
        print(f"  {describe(ingredient)}")
    target = shopping_list(api, args.apply)
    print(f"→ shopping list '{target['name']}'")
    if args.apply:
        for i in items:
            api.post("/households/shopping/items", {
                "shoppingListId": target["id"], "isFood": True,
                "foodId": i["food"]["id"], "unitId": (i["unit"] or {}).get("id"),
                "quantity": i["quantity"] or 0, "note": i["note"]})
    else:
        print("\nDry run. Run again with --apply to write.")


# --- Pull -------------------------------------------------------------------

def cmd_pull(api, args):
    SNAPSHOT.mkdir(exist_ok=True)
    today = dt.date.today()
    data = {
        "recipes": api.all("/recipes"),
        "mealplans": api.all("/households/mealplans",
                             start_date=(today - dt.timedelta(days=14)).isoformat(),
                             end_date=(today + dt.timedelta(days=30)).isoformat()),
        "shoppinglists": [api.get(f"/households/shopping/lists/{l['id']}")
                          for l in api.all("/households/shopping/lists")],
    }
    for name, value in data.items():
        (SNAPSHOT / f"{name}.json").write_text(
            json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    print(f"Recipes ({len(data['recipes'])}):")
    for r in sorted(data["recipes"], key=lambda r: r["name"]):
        mark = " [notes-home]" if (r.get("orgURL") or "").startswith(SOURCE_PREFIXES) else ""
        print(f"  {r['slug']}{mark}")
    print("Meal plan (-14..+30 days):")
    for e in sorted(data["mealplans"], key=lambda e: (e["date"], e["entryType"])):
        label = (e.get("recipe") or {}).get("name") or e.get("title")
        print(f"  {e['date']} {e['entryType']:6} {label}")
    for sl in data["shoppinglists"]:
        print(f"Shopping list {sl['name']}:")
        for i in sl.get("listItems", []):
            mark = "x" if i.get("checked") else " "
            print(f"  [{mark}] {i.get('display') or i.get('note')}")
    print(f"Snapshot written to {SNAPSHOT}/")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("pull")
    p = sub.add_parser("sync-catalog")
    p.add_argument("--apply", action="store_true")
    p = sub.add_parser("sync-recipes")
    p.add_argument("--apply", action="store_true")
    p.add_argument("--adopt", action="store_true",
                   help="replace a recipe of the same name made in the app")
    p.add_argument("-v", "--verbose", action="store_true",
                   help="list the ingredients of updated recipes too")
    p.add_argument("recipes", nargs="*")
    p = sub.add_parser("sync-plan")
    p.add_argument("--apply", action="store_true")
    p.add_argument("--prune", action="store_true")
    p = sub.add_parser("shop")
    p.add_argument("--apply", action="store_true")
    p.add_argument("--have", metavar="A,B", help="Articles already in the house, not to add")
    p.add_argument("--scale", type=float, default=1,
                   help="multiply the recipes' quantities (guests)")
    p.add_argument("--remove", action="store_true",
                   help="take the recipes back off the list")
    p.add_argument("what", nargs="+")
    p = sub.add_parser("add")
    p.add_argument("--apply", action="store_true")
    p.add_argument("items", nargs="+")
    args = parser.parse_args()
    api = Api()
    {
        "pull": cmd_pull,
        "sync-catalog": cmd_sync_catalog,
        "sync-recipes": cmd_sync_recipes,
        "sync-plan": cmd_sync_plan,
        "shop": cmd_shop,
        "add": cmd_add,
    }[args.command](api, args)


if __name__ == "__main__":
    main()
