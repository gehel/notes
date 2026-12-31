# Changelog

Every change to the Mealie deployment, in order, with the evidence that it worked. Newest at
the bottom. See [README.md](README.md) for the current state.

## 2026-11-03 — area created, nothing deployed

Wrote the manifests and the setup procedure. Nothing exists at Infomaniak yet: no project,
cluster, DNS record or certificate. Nothing has been applied to a cluster, so nothing is
verified against a running system.

Versions picked (latest stable that day, from the GitHub releases API): Mealie v3.30.0
(2026-10-31), Traefik Helm chart 42.3.0 (2026-11-03, Traefik v3.7.17), cert-manager v1.21.3
(2026-10-23). The registries themselves (ghcr.io, quay.io) were blocked from the sandbox, so
the image and OCI chart pulls are untested.

Checked in upstream source rather than assumed:

- Mealie's entrypoint (`docker/entry.sh` at v3.30.0) skips its usermod/chown/gosu step when
  started directly as `$PUID` (911 by default), so `runAsUser: 911` works without root. All of
  Mealie's writes go under `/app/data` (`mealie/core/settings/directories.py`).
- Mealie's default admin (`changeme@example.com` / `MyPassword`) is hard-coded
  (`_DEFAULT_EMAIL`/`_DEFAULT_PASSWORD`, private settings), hence the split between `k8s/app/`
  and `k8s/`.
- Traefik v3.7.17: an Ingress's router takes TLS only from annotations, not from
  `spec.tls` (`pkg/provider/kubernetes/ingress/kubernetes.go`); the redirect middleware
  passes the request through when the target URL equals the request URL
  (`pkg/middlewares/redirect/redirect.go`). The entrypoint-wide redirect's router gets
  priority `MaxInt-1` (`pkg/config/static/entrypoints.go`), which would win over
  cert-manager's challenge router.
- cert-manager v1.21.3's HTTP-01 solver pods are non-root, RuntimeDefault seccomp, no
  capabilities (`pkg/issuer/acme/http/pod.go`), so they pass the `mealie` namespace's
  `restricted` Pod Security level.

## 2026-12-07 — installed as a Home Assistant add-on; API access planned

Guillaume installed Mealie as an HA add-on (`a0d7b954_mealie`, ingress at
https://home.ledcom.fr/a0d7b954_mealie). The Infomaniak cluster was never created; that plan
is on hold.

Checked from the sandbox: the ingress URL answers 200 on `home.ledcom.fr:443`. Ports 8123 and
9925 on `home.ledcom.fr` fail (proxy 502), and `192.168.20.60` is not on the nono allowlist
(proxy 403). So there is no API path for a Mealie token yet. Decided: a LAN host port on the
add-on behind `mealie.home.ledcom.fr`, with a non-admin `claude` Mealie user's token, rather
than an HA long-lived token through ingress. Mealie runs next to KitchenOwl for now. Steps in
README.md, "API access from the sandbox". Nothing of it is done or verified yet.

**Token (2026-12-07):** the first `secret-tool store` ran in the IDE's terminal and saved the
token outside the GNOME keyring (`[no path]`). nono, which reads the real keyring, said
`Secret not found in keystore: mealie_token`, also in a plain `nono run --env-credential-map`
on the host. Stored again from a normal terminal: entry `[/19]`, `service = nono`,
`username = mealie_token`, in the `login` collection next to KitchenOwl's `[/18]`. Not yet
checked from inside the sandbox.

**API access verified (2026-12-07, after a Claude restart):** `MEALIE_TOKEN` is set in the
sandbox. `GET /api/app/about` gives `v3.29.0`, not v3.30.0 as the Kubernetes plan pinned.
`GET /api/users/self` gives `claude`, household `Family`, group `Home`, `admin` false,
`canOrganize` true, the other `can*` false. Shopping lists, meal plans, recipes, foods and
units all list with `total 0`. Write check: created a shopping list `claude-test` and
deleted it (HTTP 200).

## 2026-12-07 — catalog, recipes and meal plan from home/cooking

Guillaume loaded Mealie's French seed foods (576) and units (23). Added
`cooking/scripts/mealie.py` and `cooking/mealie-catalog.json`, then, all with `--apply`:

- `sync-catalog`: 55 changes. Renamed the seed's `tomato paste`, `canned tomato` and `polente`
  to French. Created 25 foods (with labels) and 11 units (`décilitre`, `centimètre`,
  `feuille`, `tête`…). Added 12 food aliases for recipe `Article` names (`Épinards` →
  `épinard`…), the unit aliases `cs`/`cc`, and set centilitre's abbreviation to `cl` (the seed
  had `fl oz`). A second run: `0 change(s)`.
- `sync-recipes`: created all 40 recipes. No recipe skipped: every ingredient is a Mealie food.
  A second run: 40 `OK`. Spot check of `poulet-sauce-moutarde` through the API: foods, units
  (plural display) and 5 steps as expected.
- `sync-plan`: 99 entries for 2026-10-29..2026-12-07. A second run: `99 entries already in
  sync`. 2026-11-07's "repas à préciser" line went in as `side`.
- `shop 2026-12-07` dry run only: nothing on a shopping list yet, and no list exists.

## 2026-12-07 — servings, times, categories, tags and tools

Added structured header bullets to the 40 recipes (`Portions`, `Rendement`, `Temps`,
`Catégorie`, `Tags`, `Ustensiles`; convention in the cooking README) and taught
`mealie.py` to push them. `sync-recipes --apply` created 4 categories, 12 tags and 24 tools
and updated all 40 recipes. A second run: 40 `OK`. Spot check through the API of
`boulettes-de-viande-a-la-sauce-tomate` (servings 4, yield 24 boulettes, 20/30/50 min,
`totalTimeSeconds` 3000, category, 3 tags, 4 tools) and `pain` (yield 1 pain, prep only).
Times come only from what each recipe's steps or notes give: `hachis-parmentier` and
`spaghetti-primavera` have none. Also pushed to KitchenOwl (`kitchenowl.py sync-recipes
--apply`: 39 updated, `spaghetti-primavera` skipped as before, a recipe made in the app).

## 2026-12-09 — KitchenOwl retired; open item 5 closed

Guillaume no longer uses KitchenOwl: Mealie is the family's only meal app. Done in
`home/cooking/`: the README calls Mealie the only app (commit 278fd52); `kitchenowl.py` was
deleted and the helpers `mealie.py` needed moved into it (commit 0e313a3); the raw KitchenOwl
snapshot (`home/cooking/kitchenowl/`, pulled 2026-12-07) is deleted. That closes open item 5
("Relation to KitchenOwl"). Nothing was changed in KitchenOwl itself: its household and data
are still there.

Before deleting the snapshot, it was compared with `home/cooking/`: two recipes were only in
KitchenOwl, both from Swissmilk, and are now `recipes/pate-a-crepes.md` and
`recipes/pate-a-pizza.md`. The pizza dough brings a new food, `levure fraîche`, added to
`mealie-catalog.json`. **Not yet pushed to Mealie**: `sync-catalog --apply` then
`sync-recipes --apply` are still to run.

## 2026-12-15 — API access from the laptop legolas, without nono

Guillaume doesn't use nono on `legolas`. The `claude` user's token is in that machine's GNOME
keyring as `service mealie username claude`; export it as `MEALIE_TOKEN` before running
`home/cooking/scripts/mealie.py` (documented in `home/cooking/README.md`). Checked:
`GET /api/users/self` gives `claude`, household `Family`, `admin` false. Then pushed the new
recipe `curry-butternut-tofu.md` and the dinner of 2026-12-15; a second run gives `OK` for the
recipe and `125 entries already in sync`.

Also pushed `pate-a-crepes.md` and `pate-a-pizza.md`, left over from 2026-12-09
(`sync-catalog` gives `0 change(s)`: `levure fraîche` was already in Mealie). The lunch of
2026-12-24, added in the app, is now in `planning.md`. A second run: 74 recipes `OK`,
`126 entries already in sync`. There are now two shopping lists (`Courses`, `Livres Oscar`),
so `shop` needs `MEALIE_SHOPPING_LIST=Courses`.

## 2026-12-15 — free-text shopping items filed under a label

`Cif Crème` and `Mouchoirs` were on `Courses` as free text, without a label. Added them to
`home/cooking/mealie-catalog.json` as foods (label `Foyer`), ran `sync-catalog --apply`, then
linked the two list items to these foods through the API. Read back: both show the label
`Foyer`; `sync-catalog` gives `0 change(s)`. Then the same for `biscottes` (`Céréales`) and
`fruits` (`Fruits & Légumes`): no item on `Courses` is without a label any more.

## 2026-12-19 — weekend with guests: scaled, removed and single shopping items

`home/cooking/scripts/mealie.py shop` gained `--scale N` (sent as Mealie's
`recipeIncrementQuantity`) and `--remove` (Mealie's own
`POST /households/shopping/lists/{id}/recipe/{recipe_id}/delete`, with
`recipeDecrementQuantity`), and a new `add` command creates single items
(`POST /households/shopping/items`). Read back after use: the curry at `--scale 2` gave
900 g of tofu for the recipe's 450 g (`recipeScale` 2.0); removing the salmon (×1) and the
filet mignon and spätzli (×2) deleted their items and took the merged garlic from 10 to 4
cloves, the curry's share, with its reference intact. `add` gave `2 litres lait` and `7 œufs`,
with no recipe reference.

`sync-catalog --apply` created the foods `gousse de vanille` (Baking), `lait de coco en
brique` (Produits sains, kept apart from canned `lait de coco` so the list does not add them
up) and `petits pois et carottes` (Conserves). `sync-recipes` pushed
`gratin-de-spatzli-au-lard.md` and `riz-au-lait-coco.md`, which created the category
`Dessert`. `sync-plan` afterwards: `147 entries already in sync`.

From now on, Guillaume approves the menu and the shopping changes before anything is written
to Mealie (see `home/cooking/README.md`). The first version of this weekend (salmon, filet
mignon) went to Mealie without that and was taken back off.

## 2026-12-26 — 9V battery on the shopping list

Added the food `pile 9V` (label `Foyer`) to `home/cooking/mealie-catalog.json`, ran
`sync-catalog --apply`, then `add --apply "pile 9V : 1"`. Read back: `1 pile 9V` on `Courses`,
unchecked, label `Foyer`.

## 2026-12-31 — shopping list `Vacations`

Created the list `Vacations` through the API, with the 56 lines of the packing list in
`home/vacations/README.md` as free-text items (no food, no label: they are not groceries),
prefixed with who they are for. Read back: 56 items, same text and order as the file.

Later that day, deleted `Oscar : carte Disney` from it, a duplicate of `Famille : cartes
Disneyland Paris`. Read back: 55 items, same as the file.

Then added the 14 suggestions Guillaume accepted, and renumbered the positions so each sits
with its section. Read back: 69 items, same text and order as the file.

Added `Famille : moulin à café` and `Famille : café`. Read back: 71 items, same as the file.

Then replaced the prefixes with labels and real quantities (Guillaume's request), through the new
`home/vacations/sync-mealie.py`: created the labels `Oscar`, `Augustin`, `Guillaume`, `Enfants`
and `Famille`, first in the label order of `Vacations` only. Tested on a temporary list, since
deleted: Mealie merges items with the same text even when their labels differ, so the script ends
each section's items with a different number of zero-width spaces. Read back: 71 items under the
right labels, nothing merged; a second run gives `0 to add, 0 to update`.

Then replaced the zero-width spaces with a visible suffix (Guillaume's request), only on texts used
in several sections: `pyjamas (Oscar)`, `pyjamas (Augustin)`. 25 items renamed in place. Read back:
the same 71 items, checks and quantities unchanged, no zero-width space left; a second run gives
`0 to add, 0 to update`.

Added `appareil dentaire` for Oscar. A second run gives `0 to add, 0 to update` (72 items).
