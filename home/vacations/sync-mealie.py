#!/usr/bin/env python3
"""Push the "## Liste" section of README.md to the Mealie shopping list "Vacations".

Usage: sync-mealie.py [--prune] [--apply]

Each "### Section" becomes a Mealie label, and "- 2 pyjamas" an item with quantity 2 and
text "pyjamas" (no number: quantity 0, which Mealie doesn't show). Items on Mealie that are
not in the file are listed, and removed only with --prune. Checked items stay checked.
Dry run unless --apply is given. MEALIE_TOKEN: see home/cooking/README.md.

Mealie merges items with the same text even when their labels differ (tested 2026-12-31,
v3.29.0: 2 pyjamas for Oscar + 2 for Augustin = "4 pyjamas" for Oscar). So a text used in
several sections gets the section as a suffix: "pyjamas (Oscar)", "pyjamas (Augustin)".
"""

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cooking" / "scripts"))
from mealie import Api  # noqa: E402

LIST = "Vacations"
COLORS = ["#1E88E5", "#43A047", "#FB8C00", "#8E24AA", "#E53935", "#00897B", "#6D4C41"]


def base(note, section):
    """The text as written in README.md, without the suffix."""
    return note.removesuffix(f" ({section})")


def parse():
    sections, items = [], []
    text = (HERE / "README.md").read_text().split("\n## Liste\n")[1].split("\n## ")[0]
    for line in text.splitlines():
        if line.startswith("### "):
            sections.append(line[4:].strip())
        elif line.startswith("- "):
            quantity, note = re.fullmatch(r"(?:(\d+) )?(.+)", line[2:].strip()).groups()
            items.append((sections[-1], note, int(quantity or 0)))
    seen = Counter(note.casefold() for _, note, _ in items)
    return sections, [
        (section, f"{note} ({section})" if seen[note.casefold()] > 1 else note, quantity)
        for section, note, quantity in items]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--prune", action="store_true")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    api = Api()
    sections, wanted = parse()

    labels = {l["name"]: l["id"] for l in api.all("/groups/labels")}
    for n, name in enumerate(sections):
        if name not in labels:
            print(f"NEW LABEL {name}")
            if args.apply:
                labels[name] = api.post("/groups/labels", {
                    "name": name, "color": COLORS[n % len(COLORS)]})["id"]

    path = "/households/shopping/lists/" + next(
        l["id"] for l in api.all("/households/shopping/lists") if l["name"] == LIST)
    current = api.get(path)
    names = {i: name for name, i in labels.items()}
    have = {(x["labelId"], base(x["note"], names.get(x["labelId"]))): x
            for x in current["listItems"]}
    if len(have) != len(current["listItems"]):
        sys.exit("Two items have the same label and text: fix that in Mealie first.")

    create, update = [], []
    for position, (section, note, quantity) in enumerate(wanted):
        item = have.pop((labels.get(section), base(note, section)), None)
        fields = {"note": note, "quantity": quantity, "position": position}
        if item is None:
            print(f"ADD    {section}: {quantity or ''} {note}")
            create.append({"shoppingListId": current["id"], "labelId": labels.get(section),
                           "checked": False, **fields})
        elif any(item[k] != v for k, v in fields.items()):
            if item["note"] != note:
                print(f"RENAME {section}: {item['note']} → {note}")
            update.append({**item, **fields})
    print(f"{len(create)} to add, {len(update)} to update (text, quantity or position)")
    for item in have.values():
        print(f"{'REMOVE' if args.prune else 'EXTRA '} {item['display']}"
              + (" (checked)" if item["checked"] else ""))

    if not args.apply:
        print("\nDry run. Run again with --apply to write.")
        return
    if update:
        api.put("/households/shopping/items", update)
    if create:
        api.post("/households/shopping/items/create-bulk", create)
    if args.prune:
        for item in have.values():
            api.delete("/households/shopping/items/" + item["id"])

    # Sections in the order of the file, before the grocery labels.
    settings = sorted(api.get(path)["labelSettings"], key=lambda s: (
        sections.index(s["label"]["name"]) if s["label"]["name"] in sections
        else len(sections), s["position"]))
    api.put(path + "/label-settings", [
        {**s, "position": n} for n, s in enumerate(settings)])


if __name__ == "__main__":
    main()
