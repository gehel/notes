# Cooking

Recipe collection and meal planning for the family. Started 2026-10-29. Read this first — it
holds the household constraints every meal plan has to respect, and links everything else.

## Household

- **Who eats:** 4 people — Guillaume, his companion France, and two kids: Oscar (10) and
  Augustin (7). No allergies; the family eats pretty much anything.
- **No kids' menus.** The kids eat anything, so elaborate meals are fine — even when
  Guillaume cooks for just the kids.
- **Portions:** Oscar eats an adult portion (sometimes more); Augustin slightly less in some
  cases. E.g. halloumi on 2026-10-29: Augustin ~80 g, Oscar a full portion and then some.
  Size meals as ~3 adults plus Augustin, not 2 adults plus 2 kids.
- **Known tastes:** Augustin doesn't love halloumi, but accepts it pan-fried.
- **Everything is homemade** — spätzli, etc. Baselines should assume cooking from scratch,
  not bought shortcuts.
- **Kitchen:** rice cooker, bread machine, pasta machine, Actifry — homemade bread doesn't tie up the oven.
- **Guillaume's diet: no carbs in the evening.** Everyone else does eat carbs. So a
  typical dinner is a shared low-carb main (protein + veg) that everyone eats, plus a carb
  side that only France and the kids eat. Guillaume makes up the missing volume with extra
  protein and cooked vegetables, not with a second dish to cook.
- **Guillaume wants plenty of vegetables at dinner** — beyond what's in a sauce. He almost
  never eats salad, so a cooked vegetable side is the default, not a green salad.
- **Not super strict:** it's about starches (pasta, spätzli, bread, potatoes, rice). Sweeter
  veg like beetroot are fine on his plate. **Legumes count as starches**: beans (green beans
  included), peas, lentils, etc. — never the vegetable side on his plate.
- **Watch the fat on his plate too:** the butter chicken of 2026-11-04 (40 g butter, 1.5 dl
  cream) was good but a bit too fatty.
- Lunch has no carb restriction.
- **Plant-based proteins, at least from time to time** (asked 2026-11-05, for the planet):
  meal proposals should regularly offer a non-animal protein, not default to meat or fish.
  Beans and lentils can't fill that role on Guillaume's evening plate (see above), but they
  can at lunch. Tofu is fine on his evening plate (confirmed 2026-11-05), even though it's
  soy. *(Unknown: tempeh.)*
- **Vegetarian doesn't mean tofu** (2026-11-09): vary the meat-free meals instead of making
  tofu the default. For Guillaume's evening plate that means eggs (omelette, frittata,
  shakshuka), cheese (halloumi, feta, gratins without the starch), seitan, or a vegetable
  main with one of those as the protein. Legumes stay a lunch option.

## Weekly rhythm

Recurring slots that constrain what to cook (from 2026-11-02). Days not listed: no known
constraint yet.

| Slot | Who's there | What it needs |
| --- | --- | --- |
| Mon lunch | Guillaume alone with the kids; France back later | Quick, and reheats well for France |
| Mon dinner | Guillaume eats before his Kendo lesson | Not too heavy |
| Tue lunch | Guillaume and France eat at a restaurant | Nothing to plan |
| Tue dinner | Guillaume alone with the kids; France works late and eats at work | Cook for 3 — no portion for France (confirmed 2026-11-17) |

## Layout

- `recipes/` — one file per dish, in French, reusable across meals (e.g. halloumi poêlé goes
  with more than spätzli). Each file says whether it fits Guillaume's evening plate
  (**Assiette du soir de Guillaume**), and whether it's **version de Guillaume** or still a
  **recette de base générique** waiting to be replaced by how he actually makes it. A
  `## Historique` section at the end logs each time the dish was cooked, with how it went —
  the raw material for learning what the family likes and for suggesting future meals.
- [`planning.md`](planning.md) — the meal plan, past and upcoming, from 2026-10-29 on: one
  `## YYYY-MM-DD` heading per day, one line per meal (midi/soir), linking the recipes eaten.
  It is the source for Mealie's meal plan. Every side gets a recipe (even plain
  [pâtes](recipes/pates.md)), so that it lands on the planner; sausages and ham stay as text.
  (It replaced `meal-log.md`; the meal feedback moved into the recipes' `## Historique`.)
- `scripts/mealie.py` — syncs with the family's Mealie (`home/mealie/`, a Home Assistant
  add-on, API at `http://mealie.home.ledcom.fr:9925`), **the only app in use** since
  2026-12-09 (it replaced KitchenOwl, whose script was deleted that day). Commands: `pull`
  (snapshot to `mealie/`, gitignored), `sync-catalog`, `sync-recipes`, `sync-plan` (lists
  the plan entries that aren't in `planning.md`, removes them only with `--prune`) and `shop DATE|recipe.md…` (a day skips meals marked
  `*(restes)*`), dry runs unless given `--apply`. The meal plan keeps lunch/dinner and each
  line's text. Its shopping list is `Courses`: set
  `MEALIE_SHOPPING_LIST=Courses` for `shop`, since Mealie has other lists too. `shop --have "Oignon,Beurre"` leaves off the
  list the `Article`s already in the house, for that run only; `--scale 2` multiplies the quantities, for guests (one run per
  meal when the meals need different scales), and `shop --remove` with the same `--scale` takes
  a dropped meal's recipe back off the list. `PANTRY` staples (salt, oil,
  dried spices…) are never added. A non-recipe item (lessive…) is a Mealie food too: add it
  to `mealie-catalog.json` (label `Foyer` for household goods) before putting it on the
  list. The token is `MEALIE_TOKEN`: the nono sandbox sets it from the keyring entry
  `service nono username mealie_token`. On the laptop `legolas`, which doesn't use nono, set
  it from that machine's own entry:
  `export MEALIE_TOKEN="$(secret-tool lookup service mealie username claude)"`. The script's
  header holds the details.
- `bread/` — the 25 bread-machine recipes of the machine's manual (scanned 2026-12-08), one
  JSON file each, in French as printed: menu number, program duration, crusts, delayed start,
  and each ingredient with its Mealie `article`, where it goes in the machine (yeast
  dispenser, bread pan, raisin/nut dispenser, by hand at the beep) and its quantity for each
  loaf size (M, L, XL, or one size). The format is described in `scripts/bread.py`. These are
  the manual's recipes, not Guillaume's: his own bread is [`recipes/pain.md`](recipes/pain.md).
- `scripts/bread.py pdf` — prints `bread/*.json` as an A5 booklet (both PDFs gitignored):
  every size of each recipe and where each ingredient goes; the first page says what to do
  with each place in the machine. `bread/recettes-pain.pdf` has the A5 pages, to read;
  `bread/recettes-pain-a4-impression.pdf` puts them two by two on A4 landscape, to print on
  both sides **flipped on the short edge**, cut in two along the marks, then left pile on
  top of right pile ("cut and stack": the pages come out in order). 10 pt black text:
  Guillaume's printer is poor, and grey or small text (2026-12-08: 7.5 pt, grey details)
  does not read once printed. Standard
  library only, no PDF package needed. `mealie.py sync-recipes` pushes the same files to
  Mealie (size L, or the only size; the other sizes go in a note), with the tag `Pain`. Their source marker is
  `notes-home:home/cooking/bread/<file>.json`.
- [`mealie-catalog.json`](mealie-catalog.json) — how recipe `Article` names map to Mealie
  foods and units: aliases of existing foods, foods and units to create, renames of the seed
  data's English names. **Every ingredient must be a real Mealie food, never free text**
  (Guillaume, 2026-12-07): `sync-recipes` skips a recipe with an unknown `Article`. Add it to
  this file (as an alias if Mealie has the food under another name, else as a new food with
  a label), run `sync-catalog --apply`, then `sync-recipes`.

## Recipes

| Recipe | Evening plate for Guillaume? | Status |
| --- | --- | --- |
| [Spätzli](recipes/spatzli.md) | No — carb side | Baseline |
| [Halloumi poêlé](recipes/halloumi-poele.md) | Yes | Baseline |
| [Betteraves rouges poêlées](recipes/betteraves-poelees.md) | Yes | Baseline |
| [Chou rouge aux lardons](recipes/chou-rouge-lardons.md) | Yes | Guillaume's version |
| [Riz](recipes/riz.md) | No — carb side | Guillaume's version (rice cooker) |
| [Courge rôtie au four](recipes/courge-rotie.md) | Yes | Baseline |
| [Spaghetti primavera](recipes/spaghetti-primavera.md) | No — pasta (lunch dish) | Baseline, steps incomplete |
| [Soupe de courge](recipes/soupe-courge.md) | Yes | Guillaume's version (coconut milk) |
| [Pain](recipes/pain.md) | No — carb side | Guillaume's version (bread machine) |
| [Poulet rôti aux légumes](recipes/poulet-roti-legumes.md) | Yes | Baseline |
| [Pommes de terre rôties](recipes/pommes-de-terre-roties.md) | No — carb side | Baseline |
| [Pommes de terre bouillies](recipes/pommes-de-terre-bouillies.md) | No — carb side | Baseline |
| [Pâtes](recipes/pates.md) | No — carb side (fine at lunch) | Baseline |
| [Polenta](recipes/polenta.md) | No — starch | Baseline |
| [Ragoût de champignons, poireau et épinards](recipes/ragout-champignons.md) | Yes (add a protein) | Baseline |
| [Poulet au beurre](recipes/poulet-au-beurre.md) | Yes (without the rice) | Baseline |
| [Saumon au four et brocoli](recipes/saumon-brocoli.md) | Yes | Baseline |
| [Cabillaud au four et brocoli](recipes/cabillaud-brocoli.md) | Yes | Baseline |
| [Boulettes de viande à la sauce tomate](recipes/boulettes-sauce-tomate.md) | Yes (without the pasta) | Baseline |
| [Tofu fumé rôti](recipes/tofu-fume-roti.md) | Yes | Baseline |
| [Choux de Bruxelles rôtis](recipes/choux-de-bruxelles-rotis.md) | Yes | Baseline |
| [Tarte aux poireaux](recipes/tarte-aux-poireaux.md) | No — pastry (lunch dish) | Guillaume's ingredients, baseline steps |
| [Hachis parmentier](recipes/hachis-parmentier.md) | Bolognese only, without the mash | Baseline (France cooks it) |
| [Tofu sauté aux légumes](recipes/tofu-saute-legumes.md) | Yes (without the rice) | Baseline |
| [Frittata aux poireaux, champignons et épinards](recipes/frittata-poireaux-champignons.md) | Yes | Baseline |
| [Carottes et chou-fleur rôtis](recipes/carottes-chou-fleur-rotis.md) | Yes | Baseline |
| [Poulet basquaise](recipes/poulet-basquaise.md) | Yes (without the bread) | Baseline |
| [Curry de paneer, épinards et chou-fleur](recipes/curry-paneer-epinards-chou-fleur.md) | Yes (without the rice) | Baseline |
| [Ailes de poulet à l'Actifry](recipes/ailes-de-poulet-actifry.md) | Yes | Guillaume's ingredients, baseline steps |
| [Omelettes au micro-ondes](recipes/omelette-micro-ondes.md) | Yes | Baseline |
| [Filet mignon de porc, carottes et panais rôtis](recipes/filet-mignon-porc-carottes-panais.md) | Yes (without the spätzli) | Baseline |
| [Gratin de chou-fleur et brocoli au gruyère](recipes/gratin-chou-fleur-brocoli.md) | Yes | Baseline |
| [Cabillaud au four sur lit de poireaux fondus](recipes/cabillaud-poireaux-fondus.md) | Yes | Baseline |
| [Bœuf bourguignon](recipes/boeuf-bourguignon.md) | Yes (without the mash) | Baseline |
| [Purée de pommes de terre](recipes/puree-pommes-de-terre.md) | No — carb side | Baseline |
| [Plateau de fromages](recipes/plateau-de-fromages.md) | Yes | Baseline |
| [Carottes rôties au four](recipes/carottes-roties.md) | Yes | Baseline |
| [Dhal de lentilles corail](recipes/dhal-lentilles-corail.md) | No — legumes (lunch dish) | Baseline |
| [Poulet sauce moutarde](recipes/poulet-sauce-moutarde.md) | Yes (without the mash) | Baseline |
| [Cabillaud poêlé sur lit d'épinards à l'ail](recipes/cabillaud-epinards.md) | Yes | Baseline |
| [Saucisses aux choux, poireaux fondus et carottes](recipes/saucisses-aux-choux-poireaux-carottes.md) | Yes (without the potatoes) | Baseline |
| [Bacon au four](recipes/bacon-au-four.md) | Not really — fatty (brunch dish) | Baseline |
| [Œufs du brunch : au plat, pochés, brouillés](recipes/oeufs-brunch.md) | Yes | Baseline |
| [Pancakes à l'américaine](recipes/pancakes.md) | No — flour and sugar (brunch dish) | Marmiton recipe (18 pancakes), no butter (Guillaume) |
| [Filets de truite au four](recipes/truite-au-four.md) | Yes | Baseline |
| [Pâte à crêpes](recipes/pate-a-crepes.md) | No — flour (brunch or lunch) | Swissmilk recipe |
| [Pâte à pizza](recipes/pate-a-pizza.md) | No — dough (lunch dish) | Swissmilk recipe |
| [Endives au jambon, béchamel au gruyère](recipes/endives-au-jambon.md) | Yes (light béchamel, without the spätzli) | Baseline |
| [Curry de butternut et tofu, tomate et coco](recipes/curry-butternut-tofu.md) | Yes (without the rice) | Baseline |
| [Risotto au citron](recipes/risotto-au-citron.md) | No — rice (lunch dish) | Baseline |
| [Escalopes de poulet](recipes/escalopes-de-poulet.md) | Yes | Baseline |
| [Gratin de spätzli au lard](recipes/gratin-de-spatzli-au-lard.md) | No — spätzli (lunch dish) | Baseline |
| [Riz au lait au lait de coco](recipes/riz-au-lait-coco.md) | No — rice and sugar (dessert) | Baseline |
| [Foie gras mi-cuit sous vide, vanille et whiskey](recipes/foie-gras-mi-cuit-vanille-whiskey.md) | Yes, a small slice without bread — very fatty (starter) | Guillaume's ingredients and cooking (56 °C, 1 h), other steps baseline |
| [Fenouil vapeur](recipes/fenouil-vapeur.md) | Yes | Baseline |
| [Brocoli vapeur](recipes/brocoli-vapeur.md) | Yes | Baseline |
| [Sardines en boîte](recipes/sardines-en-boite.md) | Yes (without the rice) | Baseline |
| [Pâtes au brocoli, pois chiches et citron](recipes/pates-brocoli-pois-chiches.md) | No — pasta and legumes (lunch dish) | Baseline |
| [Hauts de cuisse de poulet à l'Actifry, carottes et oignons](recipes/hauts-de-cuisse-poulet-actifry.md) | Yes (without the potatoes) | Guillaume's idea, baseline quantities and steps |
| [Saumon poêlé, peau croustillante](recipes/saumon-poele.md) | Yes | Guillaume's idea, baseline quantities and steps |
| [Moules marinières, fenouil et carottes](recipes/moules-marinieres.md) | Yes (without the fries) | Baseline |
| [Frites de patates douces](recipes/frites-patates-douces.md) | No — carb side | Guillaume's idea, baseline quantities and steps |
| [Pâtes fraîches maison](recipes/pates-fraiches.md) | No — carb side (fine at lunch) | Guillaume's version (pasta machine, no eggs) |
| [Pâtes au citron, parmesan et petits pois](recipes/pates-citron-parmesan-petits-pois.md) | No — pasta and legumes (lunch dish) | Guillaume's idea, baseline quantities and steps |
| [Saint-Jacques snackées au citron](recipes/saint-jacques-snackees.md) | Yes | Guillaume's idea, baseline quantities and steps |
| [Purée de carottes](recipes/puree-de-carottes.md) | Yes | Baseline |
| [Fondue de poireaux](recipes/fondue-de-poireaux.md) | Yes | Baseline |

## Conventions

- **Recipes are in French** (since 2026-11-02), to match the app's French food catalog. This README stays in English. Recipe file names are
  French slugs of the title, ASCII only.
- **One ingredient per line, `Article : quantité, précisions`**, e.g.
  `- Carottes : ~500 g, en bâtonnets`. `Article` is the name, plural or alias of a Mealie
  food (matched ignoring case, but not accents: "Cèleri-rave"). The quantity comes first
  after the colon, then the details. Mark optional items `(facultatif)`. Run `sync-recipes`
  without `--apply` to see which names Mealie doesn't know yet.
- **Quantities in grams or millilitres, never "boîte"** (Guillaume, 2026-12-10): canned and
  packed goods take a weight or a volume, e.g. `- Tomates en morceaux : 800 g`.
- **Propose first, then write to Mealie** (Guillaume, 2026-12-19): give him the menu and the
  shopping changes, and touch Mealie (plan, recipes, catalog, `Courses`) only after his OK.
  Local drafts (recipe files) are fine before that.
- **Planning a meal:** once agreed, add it to `planning.md`, then `mealie.py sync-catalog --apply` if a
  recipe brings a new `Article`, `sync-recipes --apply` for any new recipe,
  `sync-plan --apply`, and `shop DATE --apply` if it needs shopping. Run `pull` first:
  the family also edits the planner and the shopping list in the app. A planner change made
  in the app goes back into `planning.md` (or `sync-plan` re-adds what was removed).
- **Logging a meal once cooked:** add a line to each recipe's `## Historique`, as
  `- YYYY-MM-DD midi|soir — avec quoi. Bilan, retours de la famille.`, then
  `sync-recipes --apply`. If the meal changed from the plan, fix `planning.md` and
  `sync-plan --prune --apply`. "midi"/"soir"
  rather than "dîner"/"souper", which mean different meals in Switzerland and in France.
  Family feedback is always worth recording — "les enfants n'y ont pas touché" included.
- **Recipe metadata for Mealie** (2026-12-07): after the prose bullets (`Assiette du soir`,
  `Statut`, `Pour`), each recipe header has structured bullets that `mealie.py` turns into
  Mealie fields, and keeps out of the description:
  - `**Portions :** 4` — how many people the quantities feed (4 = the whole family; 3 =
    Guillaume and the kids, or France and the kids for a carb side).
  - `**Rendement :** 24 boulettes` — only where a count or volume means something (bread,
    tart, meatballs, soup).
  - `**Temps :** préparation 20 min, cuisson 30 min, total 50 min` — `1 h 30` style. Only
    the parts the recipe's steps or notes actually give; leave the others out. Mealie
    shows these times, so don't repeat them as free text in `## Notes` ("~30 min en
    tout"): keep only what the fields can't say (start at 15 h, unattended part…)
    (2026-12-09).
  - `**Catégorie :**` — one of `Plat principal`, `Accompagnement légumes`,
    `Accompagnement féculent`, `Soupe`, `Entrée`, `Dessert`.
  - `**Tags :**` — from: `Assiette du soir` (fits Guillaume's evening plate, possibly
    without the carb side), the protein (`Volaille`, `Bœuf`, `Porc`, `Poisson`,
    `Végétarien`, `Protéine végétale`), `Plat de midi`, `Rapide` (≤ ~30 min),
    `Avant le kendo`, `Se réchauffe`, `Version de Guillaume`, `Pain` (every bread). Reuse these before inventing
    new ones; `sync-recipes` creates any new tag, category or tool.
  - `**Ustensiles :**` — the equipment it needs (`Four`, `Plaque`, `Actifry`,
    `Cuiseur à riz`, `Machine à pain`…).
- When Guillaume describes how he makes a dish, his version replaces the baseline and the
  status flips to "version de Guillaume". Never present a baseline as his recipe.
- Quantities are for the whole family unless stated otherwise; carb sides are sized for the
  people who eat them (not Guillaume).

## Lessons

- **Don't edit a `Courses` item through the API to change its quantity** (2026-12-18). A
  `PUT` on the choux de Bruxelles item (500 g → 1 kg, with a longer note) dropped its link
  to the recipe, and the app showed it as "bruxelles" (cause unclear: the API's `display`
  was right). Fix the recipe instead, delete the item, and re-run `shop` on that recipe.
