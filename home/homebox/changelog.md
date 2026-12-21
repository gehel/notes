# Homebox changelog

Newest entries at the bottom. Every change gets logged here as it happens.

## Planned on the signaire Pi (2026-12-17)

**Request** (Guillaume): a home inventory on the signaire Pi, LAN only: Homebox.

**Checked from the sandbox:** `sysadminsmedia/homebox` latest release v0.27.1
(2026-10-23) ships `homebox_Linux_arm64.tar.gz` (36 MB) and `checksums.txt`. Settings read
from the v0.27.1 sources (`conf.go`, `conf_database.go`, `setup.go`) and docs (storage, proxy).

**Plan** in `README.md`: the binary, a `homebox` system user, one systemd unit on
`127.0.0.1:7745`, a Caddy site `homebox.home.ledcom.fr` on 8443 with Caddy's local CA and a
LAN-only check, and registration closed after the first account. No router change.

## Step 1: binary installed (2026-12-17)

`homebox_Linux_arm64.tar.gz` (34.6 MB) and `checksums.txt` downloaded; `sha256sum --check`:
`homebox_Linux_arm64.tar.gz: OK`. The archive holds one file, `homebox`. Installed as
`/usr/local/bin/homebox` (mode 755), temporary files removed.

## Step 2 failed: no API key pepper (2026-12-17 ~16:22)

User `homebox`, `/etc/homebox/homebox.env` and the unit created, unit enabled. The paste of the
command block is cut in the middle of the unit file (terminal copy); the unit started, so it
exists, to check in the fix with `systemctl cat`. The service then failed 5 times in a row and
systemd stopped trying ("Start request repeated too quickly"):
`panic: auth.api_key_pepper must be set to at least 32 bytes; generate with openssl rand
-base64 48 and provide via HBOX_AUTH_API_KEY_PEPPER`. So `/var/lib/homebox/data` was never
created.

Checked in the v0.27.1 source: `run()` in `backend/app/api/main.go` refuses to start below 32
bytes. That is the only such check before startup. The setting is
`Auth.APIKeyPepper` (`HBOX_AUTH_API_KEY_PEPPER`). **Fix** in `README.md` ("Step 2 fix"):
append a pepper generated on the Pi, `reset-failed`, restart. Step 2 in the README now includes
the pepper line.

## Step 2 fix applied, Homebox running (2026-12-17 ~16:24)

Guillaume, on the Pi (pasted output):
- Pepper appended; `grep -c '^HBOX_AUTH_API_KEY_PEPPER=.\{64\}$'` -> `1` (value not printed).
- `systemctl cat homebox`: `User=homebox`, `EnvironmentFile=/etc/homebox/homebox.env`,
  `ExecStart=/usr/local/bin/homebox`. So the unit is complete despite the cut paste of step 2.
- `homebox.service` `active (running)` since 16:23:59; listens on `127.0.0.1:7745` only;
  `curl -sI http://127.0.0.1:7745/` -> `HTTP/1.1 200 OK`.
- `/var/lib/homebox/data`: `homebox.db`, `-shm`, `-wal` (WAL mode, as set), owned by `homebox`.
- Log: goose migrations up to `20260821000000`, "registering auth provider name=local",
  "Server is running on 127.0.0.1:7745", no error.

## Step 3 done and verified (2026-12-17 ~16:25)

Guillaume, on the Pi (pasted output): Caddyfile saved as `Caddyfile.before-homebox`, the
`homebox.home.ledcom.fr` site appended, `caddy validate` -> `Valid configuration`, `reload`
(same Caddy process, pid 26700, so signaire was not cut). Log: automatic TLS for
`homebox.home.ledcom.fr` and `signaire.ledcom.fr`; `certificate obtained successfully` for
`homebox.home.ledcom.fr` (local CA). The "failed to install root certificate" error and the
OCSP stapling warnings are the expected ones.

## Step 4: account created, registration closed (2026-12-17)

- From the desktop: `curl -skI https://homebox.home.ledcom.fr:8443/` -> `HTTP/2 200`. The name
  resolved, so the Pi-hole record `homebox.home.ledcom.fr` exists (the desktop uses Pi-hole).
- Guillaume registered his account in the browser.
- On the Pi: `HBOX_OPTIONS_ALLOW_REGISTRATION=false` in `/etc/homebox/homebox.env`
  (`grep` confirms), `systemctl restart homebox`.

**Still open:** the login page without "Register" (the functional check of the closed
registration); an item with a photo (attachments under `/var/lib/homebox/data`); the test from
outside the LAN.

## Step 4 verified, open items settled (Guillaume, 2026-12-17)

- Login page: "Register" is gone. Registration is closed (verified).
- An item with a photo works: attachments under `/var/lib/homebox/data` (verified).
  **Correction (2026-12-17, later):** wrong. Guillaume did not test a photo after the install;
  "photo works" was misrecorded here. Uploads never worked until README step 5 (`TMPDIR`).
- Test from outside the LAN: **dropped** by Guillaume ("I don't care"). The site's closure to
  the internet rests on no public DNS name plus Caddy's `remote_ip` check, not tested.
- TLS: **move to Let's Encrypt at some point, not now** (Guillaume). Until then, Caddy's local
  CA and browser warnings; installing the local root on the devices is no longer planned.

## Claude access: MCP chosen, setup planned (2026-12-17)

No official Homebox MCP. Guillaume chose the community server `dgahagan/homebox-mcp`, pinned to
1.5.1 (README, `pyproject.toml` and `homebox_mcp.py` read from the sandbox: `httpx.Client` with
default `trust_env`, so `SSL_CERT_FILE` applies; token in the `Authorization` header).
Checked in the Homebox v0.27.1 source: an invitation (group token) registers a user even with
registration closed. From the sandbox: `~/.config` is not readable, `~/.local/share/uv/tools`
is, `uv`/`uvx` are in `~/.local/bin`.

Claude's attempt to write `.mcp.json` itself was refused by the permission classifier (Claude
registering its own MCP server). So Guillaume writes it (setup step 6). Setup steps 1-7 in
`README.md`, "Claude access (MCP)". Not done yet.

## Claude access: setup steps 2, 4, 5, 6 run (2026-12-17 ~16:35-16:41)

- **Step 4, root certificate** copied to `home/homebox/caddy-root.crt` (committed; certificate
  only, no `PRIVATE` block): `CN = Caddy Local Authority - 2026 ECC Root`, `notAfter=Oct 25
  10:30:25 2036 GMT`, SHA-256
  `0A:C4:FB:E3:2A:92:D4:8B:48:30:63:62:79:EA:3D:73:BF:E8:C4:7C:1D:C7:3B:82:BF:11:43:25:13:2A:BC:A9`.
  The cleanup `ssh ... rm /tmp/caddy-root.crt` failed ("Operation not permitted": the file is
  root's, `/tmp` is sticky); the copy is still on the Pi. README fixed to `sudo rm`.
- **Step 5, binary:** `uv tool install homebox-mcp==1.5.1` installed 34 packages (`httpx`
  0.29.0, `mcp` 2.3.0, ...); `~/.local/bin/homebox-mcp` -> `~/.local/share/uv/tools/...`.
  Checked from the sandbox: `homebox_mcp.py` imports `httpx` (`httpx2` is only used by the MCP
  SDK's client side), and httpx 0.29.0's `_config.py` builds its TLS context from
  `SSL_CERT_FILE` when set. So the local CA is trusted that way.
- **Step 6, `.mcp.json`:** written by Guillaume at the repo root, the content of the README
  (read by Claude). Not committed yet: Guillaume's call.
- **Step 2, token: two problems.**
  - `secret-tool search` printed `[no path]`: the same failure as the Mealie token (stored
    outside the GNOME `login` collection, so nono will not find it). The terminal of the
    paste is probably the IDE's.
  - The pasted `search` output showed the token in clear, so it is now in the Claude session
    transcript. **It must be replaced:** delete that API key in Homebox, create a new one, and
    store the new one from a normal terminal. The leaked value is not written in this repo.
- Steps 1 (user `claude`), 3 (nono profile), 7 (restart): not reported yet.

**Step 1 done** (Guillaume): Homebox user `claude` created; the API key belongs to it.
**Step 2, second try:** `secret-tool search ... username homebox_token` still `[no path]`.
In a regular (desktop) terminal, `mealie_token` shows `[/19]`, so that terminal sees the real
keyring: the `homebox_token` store has to be redone there.

## Claude access verified (2026-12-17)

- **Step 2 done:** `homebox_token` stored again from a regular desktop terminal:
  `secret-tool search ... username homebox_token` -> `[/20]` (in the real keyring).
- **Steps 3 and 7** (Guillaume): nono profile updated, Claude Code restarted.
- From the sandbox: `HOMEBOX_TOKEN` is set (46 characters).
  `curl --cacert home/homebox/caddy-root.crt -H "Authorization: $HOMEBOX_TOKEN"
  https://homebox.home.ledcom.fr:8443/api/v1/users/self` -> `HTTP 200`, user `Claude`
  (`guillaume.lederrey+claude@...`), `isSuperuser` false. So the token, the nono allowlist and
  the local CA all work.
- MCP `homebox` connected, its 39 tools loaded. `inventory_stats`: 2 users, 0 items,
  9 locations, 6 tags. `list_locations`: Attic, Basement, Bathroom, Bedroom, Garage, Kitchen,
  Living Room, Office, Workshop (Homebox's defaults). So the MCP reads through `SSL_CERT_FILE`.
- Not yet tested: a write through the MCP.

## First inventory: workshop parts cupboard (2026-12-17)

Through the MCP (user `claude`), at Guillaume's request, with **made-up positions**:
- Tags created: `Op-amp` and `Capacitor` (children of `Electronics`), `Fastener`, `Screw`
  (child of `Fastener`).
- One `import_csv` of 24 items, which created `Workshop / Parts cupboard / Drawer 1-3` and one
  location per used bin (`D<n> R<row>C<col>`):
  - Drawer 1: 14 DIN 912 A2 socket head screws, M2.5 x 6/8/10/12 (row 1), M3 x 6/8/10/12/16/20
    (row 2), M4 x 8/10/16/20 (row 3).
  - Drawer 2: TL072 (R1C1, 10), TL074 (R1C2, 5), LM386 (R1C3, 4).
  - Drawer 3: radial electrolytics 1, 2.2, 4.7 µF 50V, 10, 22, 47, 100 µF 25V (R1C1-R2C2).
- Verified: `list_locations` shows the tree; `get_item` on TL072 (`000-024`), 2.2µF
  (`000-028`) and M3x10 (`000-016`) shows the right path, quantity, tags and fields.
- Conventions written in `README.md` ("Inventory conventions").

## Rows and columns as separate levels (2026-12-17)

Guillaume: rows and columns as their own levels. Created 6 `Row <r>` locations (Drawer 1:
rows 1-3, Drawer 2: row 1, Drawer 3: rows 1-2). Each existing bin location (`D<n> R<r>C<c>`) was
moved under its row and renamed `Column <c>` (`set_location`, parent by full path), so the
items followed without being touched. Verified with `location_contents` (recursive) on
`Workshop/Parts cupboard`: all 24 items at `Drawer <n> → Row <r> → Column <c>`, matching the
old bin codes. README conventions updated.

## MCP on the laptop legolas: installed, token missing (2026-12-17)

The MCP failed to start on `legolas` (`ENOENT` on `~/.local/bin/homebox-mcp`): nothing from the
desktop's setup is there, no `uv`, no nono, and the checkout is `~/notes`, not
`~/wikimedia/notes-home` as in `.mcp.json`. Done by Claude:
- `homebox-mcp==1.5.1` installed with `pip` in a venv, `~/.local/share/homebox-mcp`
  (`httpx` 0.29.0, `mcp` 2.3.0, as on the desktop).
- `~/.local/bin/homebox-mcp` is a launcher script: it reads the token from the keyring
  (`service homebox username claude`), points `SSL_CERT_FILE` to this checkout when the path in
  `.mcp.json` does not exist, then starts the venv's binary. `.mcp.json` unchanged.
- Tested with a dummy token, started from the `.mcp.json` values: 39 tools listed,
  `GET /api/v1/status` -> 200 over TLS, `inventory_stats` -> 401 as expected.
- **Open:** the keyring entry does not exist yet (Guillaume), so no authenticated call was made.

**Verified (2026-12-17):** token stored in the legolas keyring by Guillaume, `/mcp` reconnected
`homebox`, and `list_locations` returned the full tree (9 top-level locations, `Workshop / Parts
cupboard / Drawer 1-3` with their rows and columns). The open item above is closed.

## Real inventory: drawer "Screws & nails" (2026-12-17)

Guillaume: delete the placeholder drawers and start the real inventory, from 13 photos of the
lowest drawer (named "Screws & nails"). Counts do not matter for now.
- **Deleted:** the 24 placeholder items and `Drawer 1` to `Drawer 3` with their rows and columns.
- **Positions:** the overview photo, straightened onto the Gridfinity grid: 11 rows x 13 columns,
  95 bins covering all 143 units. 93 hold something; R11C1 and R11C3 are empty.
- **Created:** the location `Screws & nails`, tags `Wood screw`, `Nail`, `Wall plug`, `Dowel`,
  `Hook`, `Cable clip` (under `Fastener`) and `Plumbing`, and 94 items by one `import_csv` (one
  per bin, two in R3C8). Sizes: 37 from stickers, 34 estimated (from the 42 mm units), 23 without.
- **Counted** on the photos, where the whole content is visible: R3C8 (2 screws, 2 SMD parts),
  R6C2 (4), R6C7 (6), R6C8 (2), R7C6 (2), R7C7 (4), R9C6 (4), R10C7 (4). Elsewhere 1 = not counted.
- Verified with `export_csv`: 94 items in 93 bins, all tagged, none outside the drawer.
- **Failed:** attaching the labelled photo of the drawer to its location: HTTP 500, "invalid
  cross-device link" (`/tmp` to `/var/lib/homebox`). No attachment left behind. This contradicts
  the "an item with a photo works" check above. Cause and fix: entries "Photo upload broken" and
  "Photo upload fixed" below (closed).
- **Cleanup:** `delete_location` with `confirm_nonempty` deleted only the 3 drawers; Homebox moved
  their 6 rows and 24 columns to the top level (count 144 instead of 114). Deleted by ID through the
  API, after checking that they were exactly the 30 old ones and empty. Verified: top level back
  to the 9 original locations, 114 locations and 94 items in total.
- Positions to check on site: list in `README.md`, Status.

**Answers from Guillaume (2026-12-17):** R3C12 shower curtain rings, R5C12 rubber seals for pipes,
R6C9 Brio train connectors (tag `General` instead of `Dowel`), R11C11 hooks with clips: items renamed.
R10C7 confirmed as long screws. R3C8: the 2 electronic parts are not inventoried, item deleted
(93 items left).

## Photo upload broken: cause found, fix planned (2026-12-17)

Guillaume: photo upload fails. Log on the Pi, `POST /api/v1/entities/<id>/attachments` ->
`status=500`, `failed to write file to bucket ... rename /tmp/<hash>.<n>.tmp
/var/lib/homebox/data/<group>/documents/<hash>: invalid cross-device link`. Homebox's
storage writes uploads to `os.TempDir()` (`/tmp`, a tmpfs on Debian 13), then renames them into
`/var/lib/homebox/data`, on the SD card's filesystem. No OOM, memory fine (470 Mi available).
The install note "photos work" (step 4) was wrong: no photo was tested at install (Guillaume),
so uploads never worked on this install.

Fix planned: `TMPDIR=/var/lib/homebox/tmp` in `/etc/homebox/homebox.env`, restart (README step
5). Not run yet.

## Photo upload fixed (2026-12-17)

Guillaume ran README step 5: `/var/lib/homebox/tmp` created (`homebox`, 0700), `TMPDIR` line
appended to `homebox.env`, Homebox restarted. Verified:
- `systemctl is-active homebox` -> `active`. The new process (PID 28031) has
  `TMPDIR=/var/lib/homebox/tmp` in its environment. No leftover `*.tmp` in `/tmp`.
- Photo upload from the browser, 22:41: `POST /api/v1/entities/<id>/attachments` ->
  `status=201`, no `ERR`. `/var/lib/homebox/tmp` is empty afterwards.
- The `context canceled` pubsub errors at 22:40:57 come from the old process shutting down
  for the restart. They are not a problem.
- Not pasted: the `findmnt` output (tmpfs `/tmp` taken from the error, not checked).

**Photos attached (2026-12-17):** after Guillaume's "fix applied on the Pi", the labelled map was
attached to the drawer and a close-up to 24 items. Verified: all 25 files downloaded again, SHA-256
identical to the local ones. The zip and the extracted photos were then deleted. **Correction
(later the same day):** this entry first said Guillaume had set
`HBOX_STORAGE_CONN_STRING=...?no_tmp_dir=true`. That was the fix Claude (legolas session) had
proposed, written down without checking the Pi. The fix on record is `TMPDIR` (README step 5,
entry "Photo upload fixed" above). Which lines `homebox.env` holds: to check (README, Status).

## Rows and columns dropped as locations (2026-12-17)

Guillaume: rows and columns as locations are too convoluted. New scheme (README, "Inventory
conventions"): items directly in the drawer, position code at the end of the name. R8C6 is now `F8`
(column letter A-M from the left, row number 1-11 from the back); entries above use the old codes.
- 93 items moved to `Screws & nails` and renamed (kind first, then size), `Bin` fields and
  cross-references in notes converted, close-up photos retitled (`Bin F8`).
- The 93 columns and 10 rows deleted from the bottom up, after checking that they were empty.
- Drawer map relabelled A1 to M11 and replaced, position code explained in the drawer's description.
- Verified against the CSV export taken just before: 93 items, 11 locations; only names,
  locations, notes and `Bin` changed.

## Second set of photos, box sizes (2026-12-17)

Guillaume sent 23 more photos of `Screws & nails`, including a new overview, and asked to keep the
size of each Gridfinity box.
- New drawer map from the new overview, straightened to a 13 x 11 grid (230 px per cell) and
  labelled A1 to M11; it replaced the old map. Description of the drawer updated.
- One photo per item, primary, titled `Bin <position>`: a close-up crop, or the map's cell when
  sharper. It replaced the 24 earlier close-ups; the 70 other items had none.
- `Box` field (columns x rows) set on every item, `Bin` field removed (redundant with it).
  64 `1x1`, 19 `1x2`, 8 `2x2`, 2 `1x3`, 1 `2x1`.
- From the photos: H11 is `Nail 1x15`, I11 `Nail 2x23` (stickers), D7 sticker confirmed 3x16,
  F11 holds about 7 thin round-head nails (not one screw), G10 looks double-ended (renamed
  `Dowel screw`, to confirm), C11 is not empty: one screw, new item 000-136. Notes updated for
  B8, B11, D11, E11, J8. From Guillaume: 3 flow sensors in J5 (quantity 3).
- Verified against the export taken just before: 94 items, all in the drawer, 11 locations; box
  cells add up to 142 + 1 empty box (A11) = 143; only the changes above differ; every item has
  exactly 1 photo, primary, and each upload was downloaded again and is byte-identical.

## Position field (2026-12-17)

Guillaume asked for the position in the drawer as a field. `Position` (text, e.g. `F8`) set on the
94 items of `Screws & nails`, taken from the end of each name; the name keeps the code. Verified
with an export: the field equals the name's code on all 94 items, and no other column changed.

## Let's Encrypt planned (2026-12-18)

**Request** (Guillaume): Let's Encrypt on the signaire Pi's Caddy. `signaire.ledcom.fr` has had
a Let's Encrypt certificate since 2026-12-08 (`home/network/changelog.md`), so the work is
for the Homebox site, the only one still on Caddy's local CA.

**Decided** (Guillaume): HTTP-01 over the existing WAN 80 forward, same name
`homebox.home.ledcom.fr`. Claude proposed a public CNAME to `home.ledcom.fr` instead of an A
record, so it follows the WAN address. Details and dependencies in `README.md` (Decisions
2026-12-18), procedure in step 6. No router change.

Not checked from the sandbox: public DNS (UDP 53 to a public resolver is blocked here), so the
current public answer for `home.ledcom.fr` and the CAA records are left to step 6a.

## Step 6a and 6b: CNAME and Let's Encrypt certificate (2026-12-18)

**6a** (Guillaume, Gandi): `homebox.home` CNAME `home.ledcom.fr.` added. From the desktop, on
1.1.1.1 (14:34): `homebox.home.ledcom.fr` -> `home.ledcom.fr.` -> the WAN address;
`home.ledcom.fr` and `signaire.ledcom.fr` -> the same address. No CAA record on `ledcom.fr`, so
any CA may issue.

**6b** (Guillaume, on the Pi, 14:36): backup `/etc/caddy/Caddyfile.before-letsencrypt`;
`grep -c 'tls internal'` -> `1`; after the `sed` and `caddy fmt`, `Valid configuration`, and the
`homebox.home.ledcom.fr` site has `tls { issuer acme { disable_tlsalpn_challenge } }` then the
`route` unchanged. Caddy log after the reload:
- `enabling automatic TLS certificate management` for `signaire.ledcom.fr` and
  `homebox.home.ledcom.fr`.
- `trying to solve challenge` `http-01` (CA `acme-v02.api.letsencrypt.org`), `served key
  authentication` to 7 Let's Encrypt validation addresses in about 0.6 s, then `certificate
  obtained successfully` for `homebox.home.ledcom.fr` at 14:36:23. So WAN 80 -> Caddy works for
  this name, and the `remote_ip` check does not block the challenge (port 80).
- `stapling OCSP ... no OCSP server specified`: the same harmless warning as signaire's.
- No error.

Not checked yet: what clients see on 8443 (step 6c), and the MCP (6d).

## Step 6c verified, 6d started (2026-12-18)

**6c** (Guillaume, from the desktop): `curl -sI https://homebox.home.ledcom.fr:8443/` without
`-k` -> `HTTP/2 200`. Certificate issuer `C = US, O = Let's Encrypt, CN = YE1`, `notAfter=Mar 18
12:37:51 2027 GMT`. `https://signaire.ledcom.fr:8443/` -> still `HTTP/2 200`.

**6d** (Guillaume): `SSL_CERT_FILE` removed from `.mcp.json` (read back by Claude: only
`HOMEBOX_URL` left in `env`). Checked by Claude from the sandbox: `GET /api/v1/users/self` with
the token and no `--cacert` -> `200`, verify result `0`. The MCP of the running session still
fails (`CERTIFICATE_VERIFY_FAILED`), as expected: it started with the old `.mcp.json`.
**Open:** restart Claude Code and check the MCP; the legolas launcher; then remove
`caddy-root.crt`.

## Step 6d: MCP on the desktop verified (2026-12-18)

Claude Code restarted by Guillaume. The MCP, now without `SSL_CERT_FILE`, connects over Let's
Encrypt: `inventory_stats` -> 2 users, 94 items, 11 locations, 17 tags. **Open:** the legolas
launcher (`SSL_CERT_FILE` lines), then remove `caddy-root.crt` from the repo. The file stays
until then: the legolas launcher still points to it.

## `caddy-root.crt` removed (2026-12-18)

Guillaume: remove it now, legolas later. `git rm home/homebox/caddy-root.crt`; README's MCP
section updated (TLS bullet, setup step 4, `.mcp.json` example, check without `--cacert`).
Network docs updated (`vlan.md` signaire row, network changelog entry with the WAN 80
dependency). **Open:** legolas launcher still sets `SSL_CERT_FILE` to the removed file.

## `M screws` drawer inventoried (2026-12-18)

Guillaume sent 38 photos of the drawer above `Screws & nails` (`Photos-1-001.zip`, one overview and
37 close-ups) and asked for its contents, with questions on one image.
- **Orientation:** the overview was shot from the drawer's left side; the close-ups were shot from
  the front, and the stickers read from it. The overview was turned 90° so that the front is at the
  bottom: 13 x 11 cells, as in `Screws & nails`, coded the same way.
- **New location** `Workshop / Parts cupboard / M screws` (000-137). Its description holds the grid,
  the cells with no box (C1 to K2, L1, M1: bare baseplate along the back) and the empty box J4.
  Map photo attached as primary: the turned overview with the A1-M11 grid.
- **New tags** under `Fastener`: `Nut`, `Washer`, `Standoff`, `Threaded insert`.
- **109 items** (000-138 to 000-246), in 104 boxes plus the empty J4: 88 `1x1`, 13 `1x2`, 3 `2x1`,
  1 `1x3`. The boxes cover 123 cells, plus the 20 bare cells, for 143 in all. Where a box's
  compartments hold different parts, there is one item per part, all with the same position (M2,
  M5, B8, I11). Fields: `Position`, `Box`, `Thread`, `Length (mm)`, `Size from`. 81 sizes come
  from stickers, 27 are estimates, and the gauge has none.
- **Photos:** one primary photo per item, titled `Bin <position>`: the box cropped from the
  overview. The crops are re-encoded with no EXIF (the originals carry GPS).
- **Fixed during the work:** with numeric values, the MCP's `create_item` makes `Length (mm)` a
  *number* field. `Screws & nails` stores it as text, and the CSV export shows only text values.
  Set again as text on the 63 items that have it.
- **Verified:** a CSV export taken before and one after. Rows went from 105 to 215, and none of the
  105 old rows changed. The 110 new rows match the intended table on name, `Position`, `Box`,
  `Thread`, `Length (mm)`, `Size from`, tags, notes, location and quantity. Each item has exactly
  1 photo, primary. All 109 photos and the map were downloaded again, and each is byte-identical
  (SHA-256). `inventory_stats`: 203 items, 12 locations, 21 tags.
- **Done without the MCP**, which fails on legolas (next entry). A script called the installed
  `homebox_mcp` module's functions, with the name pinned to `192.168.20.70`.
- **Questions** for Guillaume: `ask-sheet-m-screws.jpg` (one tile per box, not committed). The
  list is in README, Status.

## legolas: two things block the MCP, the launcher and DNS (2026-12-18)

At the start of the `M screws` session on legolas, the MCP tools failed: `list_locations` got
`Connection refused`, and `list_tags` and `list_custom_fields` got `CERTIFICATE_VERIFY_FAILED`.
Two causes, each confirmed from the MCP's own venv (`httpx`):
- **Launcher:** `~/.local/bin/homebox-mcp` still sets `SSL_CERT_FILE` to `caddy-root.crt`,
  which is gone from the repo. With it set: `FileNotFoundError`, before any request. Without it, and
  with the name pinned to `.20.70`, the request returns `200`.
- **DNS:** on legolas the name resolves to **Home Assistant, `192.168.20.60`**. `getent hosts
  homebox.home.ledcom.fr` -> `192.168.20.60 home.ledcom.fr homebox.home.ledcom.fr`.
  `resolvectl query -t A` -> `.20.70`. `-t AAAA` -> "Name 'home.ledcom.fr' does not have any RR
  of the requested type". `dig AAAA @192.168.20.40` -> `CNAME home.ledcom.fr.`, TTL 10800, with no
  `aa`: Pi-hole's local record covers A only, so it forwards the AAAA query, and the public
  CNAME of step 6a comes back. systemd-resolved asks A and AAAA together, follows the CNAME, and
  ends at Pi-hole's local `home.ledcom.fr` (HA). Without the pin, the request gets
  `ConnectError: Connection refused`. Same cause as the `vpn.ledcom.fr` CNAME in `home/network/changelog.md` (2026-10-30): a
  public CNAME to `home.ledcom.fr`, which Pi-hole resolves locally to HA. It started with the public CNAME (step 6a).
  Any client that resolves the same way is affected, browsers included. The desktop's MCP worked
  after 6a (step 6d entry); whether it still does was not checked.

Nothing changed, it's Guillaume's call. Options are in README, Status. Workaround used meanwhile:
`curl --resolve homebox.home.ledcom.fr:8443:192.168.20.70`, and the module pinned the same way.

## `Connectors` drawer inventoried (2026-12-18)

Guillaume sent 26 photos of the drawer labelled "Connectors" (`connectors.zip`: one overview and
25 close-ups) and asked for its contents, with questions on one image. Same method as `M screws`.
- **Orientation:** the overview and close-ups were shot from the drawer's side, with the front (the
  label) on the left. They were turned 90° so that the front is at the bottom: 13 x 11 cells, coded
  as in the other drawers.
- **New location** `Workshop / Parts cupboard / Connectors` (000-247). Its description holds the grid
  and the empty box E2 (sticker `15`). The map is attached as primary: the turned overview with the
  A1-M11 grid.
- **New tags** under `Electronics`: `Connector` (plugs, sockets, headers, terminal blocks, crimp
  terminals), `IC socket`, `Fuse holder`, `LED holder`.
- **101 items** (000-248 to 000-348), in 100 boxes plus the empty E2: 71 `1x1`, 20 `1x2`, 4 `2x2`,
  3 `3x1`, 2 `2x1`, 1 `1x3`, for 143 cells. M7 has two compartments, so it has two items. Fields:
  `Position`, `Box`, and `Size from` where there is a size: 18 from stickers (IC sockets and
  headers), 40 estimates (`~`). Kinds still to confirm are noted "To identify" on the item.
- **Photos:** one primary photo per item, titled `Bin <position>`: the box cropped from the
  overview, re-encoded with no EXIF.
- **Verified:** CSV export before and after. Rows went from 215 to 317, and none of the old rows
  changed. The 102 new rows match the intended table on name, `Position`, `Box`, `Size from`, tags,
  notes, location and quantity. Each item has exactly 1 photo, primary. All 101 photos and the map
  were downloaded again, and each is byte-identical. `inventory_stats`: 304 items, 13 locations,
  25 tags. The 4 new tags have `Electronics` as parent.
- **Still without the MCP on legolas** (launcher and DNS unchanged, `getent hosts` still gives
  `.20.60`). Same pinned-module workaround.
- **Questions** for Guillaume: `ask-sheet-connectors.jpg` (11 tiles, not committed). The list is in
  README, Status.

## Drawer questions moved to `questions/`, photo zips to `photos/` (2026-12-18)

Guillaume asked for a directory for the questions, with one `.md` file to answer inline and one
picture per question.
- `questions/questions.md`: 39 questions (14 `Screws & nails`, 14 `M screws`, 11 `Connectors`),
  each with an **Answer:** line. They replace the three lists in README, Status, which now points
  there. `M screws` H5 (`M5x60` or `M5x80`) became a question.
- One picture per question in `questions/<drawer>/`, named after its positions. Each has the
  drawer map cropped around the box, framed in red, then close-ups. For `Screws & nails`, the
  original photos were deleted on 2026-12-17. Its pictures use the saved map, each item's photo
  downloaded from Homebox, and two crops of the old `ask-sheet.jpg`: F8's sticker and the loose
  hook. 39 JPEGs, 3 MB, none with EXIF.
- Photo zips (Guillaume: keep them for now, do not commit): moved to `photos/` and renamed after
  their drawer, `m-screws.zip` (was `Photos-1-001.zip`) and `connectors.zip`. New
  `home/homebox/.gitignore` ignores `photos/`. `git check-ignore` confirms it.
- The three old question sheets (`ask-sheet.jpg`, `ask-sheet-m-screws.jpg`,
  `ask-sheet-connectors.jpg`, never committed) were deleted at Guillaume's request, since
  `questions/` replaces them.

## Answers from Guillaume, first batch (2026-12-18)

From `questions/questions.md`, `Screws & nails` (codes as they were before the renumbering below):
- F11 (000-128): nails for hanging pictures or frames. Renamed `Nail ~20 mm picture-hanging pin,
  round head`, with the answer in the notes.
- E10 (000-120): PC fan screws. Renamed `Screw PC fan ~5x10, black`.
- G10 (000-121): double-ended dowel screws, confirmed. Notes updated; the size stays an estimate.
- F8 (000-098): the sticker says 3x12. Notes updated; the name already said 3x12.
Verified with `get_item` on each: name, notes, fields, tags and quantity as intended.
The 4 answered questions and their pictures were removed from `questions/` (35 left), at
Guillaume's request.

## Rows renumbered: row 1 is now the front (2026-12-18)

Guillaume: number the rows from front to back instead of back to front; letters unchanged.
**Codes in the entries above this one are the old ones.** Conversion: a cell in old row `r` is
now in row `12 - r`. A box bigger than 1x1 now takes the code of its **front-left** cell (Claude's
choice, so that the code stays its lowest letter and number), so for a box `h` rows deep the code's
row goes from `r` to `13 - r - h` (old `M screws` M2, `1x2` -> M9). Letters, `Box` and asset IDs
are unchanged.
- Homebox, all three drawers (export before/after kept in the scratchpad only):
  - 283 items: name suffix ` · <pos>` and `Position` field. The other 21 are in row 6, or in a box
    centred on it (`M screws` J5, `1x3`), and keep their code.
  - 33 notes that cite positions, by hand rather than by pattern, because `M screws` notes mix
    position codes and threads (`M3`, `M2.5x16`, `A2/A4` steel). Box ranges keep their meaning
    (`Box M2-M3` -> `Box M9-M10`).
  - Each item's photo title, `Bin <pos>`.
  - The three drawer descriptions: new rule, and new codes for the empty boxes (`Screws & nails`
    A1, `M screws` J8 and empty baseplate C10-K11, L11, M11, `Connectors` E10).
  - The maps: relabelled and uploaded as `<drawer> drawer map, A1 to M11 (row 1 at the front)`,
    primary. The old maps were then deleted. `M screws` and `Connectors` were redrawn from their
    overview photo with the same grid. `Screws & nails` has no source photo left (deleted
    2026-12-17), so its old labels were painted over in place.
- Verified:
  - New export: 317 rows, same asset IDs. Changed columns are exactly name (283), `Position`
    (283), notes (33) and description (the 3 drawers), each equal to the plan.
  - Coverage from the new codes and `Box`: 143/123/143 cells, no overlap, nothing outside the grid.
  - Every item has a single photo, titled with its new code.
  - Each new map was downloaded back byte-identical, and is the drawer's only, primary photo.
- `questions/`: the 35 pictures were regenerated with the new codes and texts, under new names.
  Each was compared with its old version and frames the same physical box. In the drawer-map
  views, a box's code is now drawn on its front-left cell. The loose hook close-up was cut out of
  the previous `M9.jpg`, since `ask-sheet.jpg` was gone.
- README: the position convention is rewritten; the examples now use the new codes.

## Answers from Guillaume, second batch (2026-12-18)

From `questions/questions.md` (new codes). Each item checked with `get_item` after the change:
name, notes and fields as intended; position, tags, quantity and the other fields unchanged.
- `M screws` K8, L8, M8, L7, M1: all M3. `Thread` = `M3` set, and the names now say M3
  (`Standoff M3x40 nylon, white, female-female`, ...).
- `M screws` H6: the sticker says M5x60, as already entered; notes updated.
- `Connectors` A8, B10, C10, D10: 2.54 mm female headers, the sticker number is the pin count.
  Renamed `Female header 1x12, 2.54 mm, black` and so on.
- `Connectors` B9: HDMI adapters. Renamed `HDMI adapter, right-angle`.
- `Connectors` DIP-28: D9 has round (turned) pins, the others are flat. Renamed with
  `round pin` / `flat pin`. Guillaume: two of them "are probably the same and can be merged" at
  the next reorg; keep notes. He wrote "D8 and E9", but D8 holds DIP-24 sockets and D9 is the
  odd one out, so Claude read it as **B8** and E9. Noted on both items and in README, Status.
- `Connectors` H11: XLR, male and female. Renamed `XLR connector, metal, male and female`.
  Which is which and the pin count are still open (Guillaume will check), so the question stays
  with only that part.
- `Connectors` H5 to I7, I8: Märklin model train connectors. Renamed `Märklin connector, plug?,
  <colour>`; plug or socket comes from the photos, not confirmed. The notes also say "Maerklin",
  for searching.
- `questions/`: the 6 answered questions and their pictures are removed, H11 is reduced; 29 left.

## DNS fix prepared and tested: `local=` for the name in Pi-hole (2026-12-18)

Guillaume: "let's address the DNS issues". Claude has no access to Pi-hole (Guillaume's), so this
is checked from legolas with ordinary queries to Pi-hole, then tested on a local dnsmasq.
- **Pi-hole** answers `version.bind` `dnsmasq-pi-hole-v2.93+42`, `version.FTL` `v6.9`.
- **The leak is wider than AAAA.** Via Pi-hole: `A` -> `192.168.20.70` (TTL 0, local). `AAAA`
  and `HTTPS` -> `CNAME home.ledcom.fr.` (TTL 10800). Browsers ask for HTTPS records too.
  `getent hosts` on legolas still gives `192.168.20.60` (HA).
- **No other name is affected.** `signaire.ledcom.fr`: A local `.20.70`, AAAA and HTTPS empty
  (its public record is not a CNAME). `getent` gives `.20.70`, the shape the fix aims for.
  `vpn.ledcom.fr`: public A, AAAA empty.
- **Tested** on legolas with dnsmasq 2.92, run by hand on 127.0.0.1 with two instances: a fake
  public server (`homebox` CNAME to `home`) and a Pi-hole stand-in (the local record, plus a
  `server=` for the domain like Pi-hole's conditional forwarding).
  - Without the line: A local, while AAAA, HTTPS and MX all get the CNAME, which is the bug.
  - With `--local=/homebox.home.example/`: A local, AAAA `NODATA-IPv6`, HTTPS and MX `NODATA`,
    none forwarded. The other names under the domain are still forwarded as before.
- **Chosen over a Gandi A record:** no upkeep, and the CNAME keeps Let's Encrypt following the
  WAN address. Steps and checks: README, Status. **Not applied yet.**

## legolas launcher: `SSL_CERT_FILE` removed; Pi-hole change not active yet (2026-12-18)

- **Launcher** `~/.local/bin/homebox-mcp` (Guillaume: "yes, remove the SSL_CERT_FILE lines"): the
  block that set `SSL_CERT_FILE` to the deleted `caddy-root.crt` is removed, and the header comment
  now says why. `bash -n` OK, still executable. `.mcp.json` sets only `HOMEBOX_URL`, so nothing
  else sets the variable. The old copy is in the session scratchpad only. The session's
  workaround already ran without `SSL_CERT_FILE` against Let's Encrypt. The MCP itself is checked
  once DNS is fixed.
- **Pi-hole** (Guillaume: "pihole settings updated"): checked from legolas a few minutes later,
  then again 20 s after that. The line is not in effect:
  - A answers `.20.70` with `aa`, while AAAA, HTTPS, MX, TXT and SRV still return
    `CNAME home.ledcom.fr.`. The never-asked types (MX, TXT, SRV) come with TTL 10800, i.e.
    forwarded fresh.
  - AAAA came back at TTL 7463, a CNAME cached about 55 minutes earlier. Applying
    `misc.dnsmasq_lines` reloads the resolver, which empties that cache, so the resolver had not
    reloaded since before the change.
  - legolas: `resolvectl flush-caches`, then `getent hosts` -> still `192.168.20.60`.
  - Other names unchanged: `home` `.20.60`, `signaire` `.20.70`, `vpn` public.
- Guillaume, after that: the web UI refuses `misc.dnsmasq_lines`. "This config option can only
  be set in pihole.toml, through an environment variable or using pihole-FTL --config, not via
  the API". So the change was never saved, which matches the checks above. The README's web UI
  path is removed; it now gives only the `pihole-FTL --config` commands on the Pi-hole host.

## DNS fixed: Pi-hole answers `homebox.home.ledcom.fr` locally (2026-12-18)

Guillaume set `misc.dnsmasq_lines` to `["local=/homebox.home.ledcom.fr/"]` with
`pihole-FTL --config` on the Pi-hole host. Verified from legolas:
- Via Pi-hole: A -> `192.168.20.70` (`aa`, TTL 0). AAAA, HTTPS, MX and TXT -> `NOERROR`, empty,
  with no CNAME any more. The empty answers carry no `aa` flag, unlike what the README said to
  expect; the README is corrected.
- legolas: `resolvectl flush-caches`, then `getent hosts` and `resolvectl query` both give
  `192.168.20.70`. They gave `.20.60` before.
- Nothing else changed: `home` `.20.60`, `signaire` `.20.70`, `vpn` public, a public name
  resolves.
- End to end, no workaround: the MCP library from the legolas venv, with the launcher's
  environment (no `SSL_CERT_FILE`) and the system resolver. The name resolves to `.20.70`, TLS
  verifies against Let's Encrypt, and `inventory_stats` (304 items) and `get_item 000-169`
  answer.
- The session's MCP server still fails, with `CERTIFICATE_VERIFY_FAILED`. Its process started
  at 20:58, before the launcher fix, and still has `SSL_CERT_FILE` set to the deleted
  `caddy-root.crt`. It needs a restart (`/mcp`); that is open in README, Status.
- Seen while checking: Pi-hole sends forward lookups of DHCP lease names to public DNS, not to
  the router (`legolas.home.ledcom.fr` -> NXDOMAIN from Gandi's SOA; the router answers it).
  Not caused by this line, which matches only `homebox`. Recorded as `home/network` finding 45.

## MCP works on legolas (2026-12-18)

Guillaume reconnected the server (`/mcp`). The new process (started 22:38:56) has no
`SSL_CERT_FILE` in its environment. Through the MCP tools themselves, `inventory_stats` gives 304
items, 13 locations and 25 tags, and `get_item 000-169` gives `Screw M5x60 pan head, slotted ·
H6` with today's notes. Both blockers found earlier that day (launcher, DNS) are closed. An older
`homebox-mcp` process (from 20:58, with the old variable) was still running. Its parent turned
out to be this session's own `claude` process, the same as the new server's, so it was the stale
copy left behind by the reconnect, not another session's. Stopped with `kill` at Guillaume's
request; afterwards only the new server remained, and `inventory_stats` still answered.

## `Electronics`, `Switches` and `Tools & Batteries` photos received (2026-12-19)

Guillaume added `electronics.zip` (33 photos) and `switches.zip` (26 photos) to `home/homebox/`,
then `tools-batteries.zip` (27 photos, drawer "Tools & Batteries") and `ics-components.zip` (52
photos, drawer "ICs & Components"). Moved to `photos/` (gitignored, `git check-ignore` confirms all
four), names unchanged since they already name the drawer. Extracted to the session scratchpad
only.

## `Electronics` drawer created in Homebox (2026-12-19)

From `electronics.zip` (one overview and 32 close-ups). Same method as `Connectors`. CSV export
taken first: 317 rows.
- **Orientation:** the overview was shot with the front (the label) on the left and turned 90°.
  The close-ups already have the front at the bottom.
- **New location** `Workshop / Parts cupboard / Electronics`. Its description holds the grid, the
  empty boxes A8, B8 (sticker `Dallas 18B20`) and L4 (sticker `Green`), and the two things lying
  loose on the drawer front. The map is attached as primary.
- **New tags** under `Electronics`: `Dev board`, `Module`, `Sensor`, `Display`, `LED`, `Relay`,
  `Switch`, `Potentiometer`, `Audio`, `Cable`, `Crystal`, `Resistor`, `Antenna`, `Motor`,
  `Heatsink`, `Fuse`, `Power`. Under `General`: `RC model`. (Some are only used by `Switches`.)
- **90 items** (000-350 to 000-439) in 87 boxes plus the 3 empty ones: 51 `1x1`, 19 `1x2`, 6 `2x1`,
  5 `2x2`, 5 `1x3`, 1 `1x4`, for 143 cells. C1, J1 and L1 each hold two different things, so they
  have two items each. Part numbers from stickers and board markings are in the model field.
  Quantities only where the photos allow a count (Pico W 5, Pico 3, Pi Zero 4, lasers 2, 2 stray
  LEDs). 24 items are "To identify" or "To confirm".
- **Photos:** one primary photo per item, titled `Bin <position>`, cropped from the turned
  overview and re-encoded with no EXIF.

## `Switches` drawer created in Homebox (2026-12-19)

From `switches.zip` (one overview and 25 close-ups), same method. Overview and close-ups were
shot with the front on the left, and both were turned 90°.
- **New location** `Workshop / Parts cupboard / Switches` (000-440). Its description holds the grid,
  the cells with no box (A11-D11, G4-G5, H10-I11 with a loose coil of copper wire, K10-L10, L6,
  M5, M7, M11), and a warning: at the back right (columns J-M, rows 8-11) and for E7 and F9 the
  boxes are not seated on the grid and stick out behind it, so codes there are approximate. On
  the map and in the crops, those boxes are framed where they really are, not on their cells.
- **72 items** (000-441 to 000-512) in 71 boxes: 39 `1x1`, 13 `1x2`, 6 `1x3`, 5 `3x1`, 3 `2x1`,
  2 `2x2`, 1 each of `4x1`, `1x5`, `2x3`. A2 holds two kinds (slide switches; bags of nuts and
  washers), so two items. Tags: 31 `Switch`, 16 `Connector` (headers, XT60, JST, jacks, screw
  terminals), 8 `RC model` (RC car and plane parts), plus `Nut`/`Washer` for the panel hardware.
  `Size from`: 7 stickers (header pin counts, tactile switch heights 15/20/25 mm), 2 estimates.
  14 items are "To identify" or "To confirm".
- **One API error:** the update for the first A2 item (000-454) got an HTTP 500 (`Unknown Error`),
  after the entity was created but before its fields were set, which stopped the run. GET
  showed the entity with only its name and parent. The same PUT, run again by hand, succeeded,
  so the error was transient. The photo was then attached and the run resumed. The script now
  retries a failed PUT up to 3 times, since PUT is idempotent. No other error.
- **Verified (both drawers):** CSV export after. Rows went from 317 to 481, and none of the old
  rows changed. The 164 new rows (2 locations, 162 items) match the planned tables on name,
  notes, model, location, tag, quantity, `Position`, `Box` and `Size from`. Each item has exactly
  1 photo, primary, titled `Bin <position>`. All 162 photos and both maps were downloaded again,
  and each is byte-identical to the uploaded file. None of the 160 local crops has EXIF.
  `inventory_stats`: 466 items, 15 locations, 43 tags. `list_tags`: the 17 new tags have
  `Electronics` as parent, `RC model` has `General`. The Electronics location is 000-349.

## Questions for `Electronics` and `Switches` (2026-12-19)

26 new questions in `questions/questions.md` (17 `Electronics`, 9 `Switches`), which now holds 55.
They cover every item marked "To identify". Pictures in `questions/electronics/` and
`questions/switches/` (26 JPEGs, 2.8 MB, none with EXIF): map crop with the boxes framed in red,
then crops of the close-ups. The question on the things lying loose on the `Electronics` front
uses a crop of the overview. README: Status count and "Drawers so far" updated.

## `Tools & Batteries` drawer created in Homebox (2026-12-19)

From `tools-batteries.zip` (one overview and 26 close-ups), same method. Overview and close-ups
were shot with the front on the left, and both were turned 90°. The drawer's label reads "Tools &
batteries"; the location uses Guillaume's spelling, `Tools & Batteries`.
- **New location** `Workshop / Parts cupboard / Tools & Batteries` (000-513). Its description holds
  the grid, the cells with no box (D10-F11, G11, H11, L10, M10, K5), the I11 box sticking out at
  the back, and a T-handle tap wrench lying loose on the drawer front (in front of J1-L1).
- **New tags** under `Electronics`: `Battery`, `Soldering`, `Memory card`. Under `General`:
  `Tool`, `Bit`, `Blade`, `Marker`, `Adhesive`, `Abrasive`, `3D printing`.
- **66 items** (000-514 to 000-579) in 66 boxes: 30 `1x1`, 15 `1x2`, 7 `1x3`, 6 `1x4`, 4 `3x1`,
  and one each of `2x1`, `2x2`, `4x1`, `5x1` (the glue sticks), for 143 cells with the 11 bare
  ones. Many boxes are 3D-printed holders (batteries, bits, nozzles). 16 items are "To identify"
  or "To confirm".
- **Two transient API errors:** HTTP 500 on the update of 000-531 (M2) and of 000-579 (I11). The
  script's retry (added for `Switches`) redid the PUT and it went through both times.
- **Verified:** export before (481 rows, the one taken after `Switches`) and after (548 rows).
  None of the old rows changed. The 67 new rows match the planned table. Each item has exactly 1
  photo, primary, titled `Bin <position>`. The 66 photos and the map were downloaded again and are
  byte-identical. No EXIF in the 67 files. `inventory_stats`: 532 items, 16 locations, 53 tags.
  The 10 new tags have the intended parents.

## Questions for `Tools & Batteries` (2026-12-19)

9 new questions in `questions/questions.md` (64 in all): the 9 boxes marked "To identify" (C4 and
C5 share one) and the tap wrench lying on the drawer front. Pictures in
`questions/tools-batteries/` (9 JPEGs, 0.8 MB, no EXIF). README: Status count and "Drawers so far"
updated.

## `ICs & Components` drawer created in Homebox (2026-12-19)

From `ics-components.zip` (an overview, a portrait shot of the front-left corner and 50
close-ups), same method. The overview was turned 90°; the close-ups were shot from the front and
needed no turn. Every box has a handwritten label on its back wall, so item names follow the
labels. The labels use an N-like glyph for µ ("15µF", "10µF 16V radial"), with n written
lowercase ("47nF"). The grid is not square on the photo, because columns widen to the right and
rows grow towards the front. It was fitted from measured column and row boundaries, with rows
interpolated from left to right.
- **New location** `Workshop / Parts cupboard / ICs & Components` (000-580). Its description
  holds:
  - the grid;
  - the six two-compartment boxes (A11, A3, C1, E1, H9, I9), each with one item per compartment;
  - the two empty compartments (A11 LM2576T 3.3V, A3 S9012);
  - the cells with no box (B11-M11, J10-M10);
  - the IC shipping tubes lying along the drawer front.
- **New tags** under `Electronics`: `Transistor`, `IC` (logic, timers, MCU, drivers), `Regulator`
  (regulators, references, charge pumps, DC-DC controllers) and `Inductor`. The BBD delay chips,
  the PT2399, the NE571 and the LM386 went under the existing `Audio` tag.
- **127 items** (000-581 to 000-707) in 123 boxes: 119 `1x1` and four `1x2` (F9 solar power
  manager board, L4 N556, L6 10 µF non-polar, L8 power resistors). That makes 143 cells with the
  16 bare ones. By tag:
  - Transistor 34;
  - Capacitor 23;
  - IC 21;
  - Op-amp 17;
  - Regulator 16;
  - Audio 6;
  - Power 3;
  - Sensor 2 and Inductor 2;
  - Relay, Resistor and Module 1 each.

  4 items are "To identify": A1, L1, L8 and A10.
- **One transient API error:** HTTP 500 on the update of 000-705 (H10). The retry went through.
- **Verified:** export before (548 rows, the one taken after `Tools & Batteries`) and after (676
  rows). None of the old rows changed. The 128 new rows match the planned table. Each item has
  exactly 1 photo, primary, titled `Bin <position>`. The 123 box photos and the map were
  downloaded again and are byte-identical. No EXIF in the 124 files. `inventory_stats`: 659 items,
  17 locations, 57 tags. The 4 new tags have `Electronics` as parent (checked with `list_tags`).

## Questions for `ICs & Components` (2026-12-19)

5 new questions in `questions/questions.md` (69 in all): the 4 boxes marked "To identify" (A1,
L1, L8, A10), and the two IC tubes full of DIP chips lying on the drawer front. Pictures in
`questions/ics-components/` (5 JPEGs, 0.45 MB, no EXIF). README: Status count and "Drawers so
far" updated.

## `Potentiometers & knobs` and `Misc` photos received (2026-12-19)

Guillaume added `potentiometer-knobs.zip` (37 photos, drawer "Potentiometers & knobs") and
`misc.zip` (33 photos, drawer "Misc") to `home/homebox/`. Moved to `photos/` (gitignored, `git
check-ignore` confirms both), names unchanged. Extracted to the session scratchpad only.

## `Potentiometers & knobs` drawer created in Homebox (2026-12-19)

From `potentiometer-knobs.zip` (one overview and 36 close-ups), same method. The overview was turned 90°;
the close-ups needed no turn. The photo is skewed (plate slightly rotated, columns leaning), so the
grid was fitted from measured boundaries with separate column boundaries at the back and the front
(new `xs_front` in `build.py`). Column A touches the photo's left edge, so the map's row numbers
are drawn just inside it.
- **New location** `Workshop / Parts cupboard / Potentiometers & knobs` (000-708). Its
  description holds:
  - the grid;
  - the label conventions (A = log, B = linear, x2 = dual gang);
  - the multi-compartment header boxes (E10, G10, I10);
  - the empty box M5;
  - the 24 bare cells (most of rows 10-11, C9, I9, J9, G8-J8).
- **New tags:** `Knob` under `Electronics`, `Guitar` under `General` (tuning machines).
- **79 items** (000-709 to 000-787) in 72 boxes. Box sizes:
  - 35 `1x1`, 28 `1x2`, 5 `1x3`;
  - 2 `2x1`: the header boxes, with four compartments each, so one item per compartment;
  - 2 `2x2`: the large knobs, MF-A03 and MF-A04.

  By tag: Potentiometer 41 (single-turn and multi-turn trimmers, 16 mm and 9 mm pots), Knob 15,
  Connector 11, Guitar 5, Switch 3, Washer 2, Nut 1, LED 1. Five items are "To identify": L10,
  the rotary switches E5, F6 and F5, and M6.
- **One transient API error:** HTTP 500 on the update of 000-732 (C8). The retry went through.
- **Verified:** export before (676 rows, the one taken after `ICs & Components`) and after (756
  rows). None of the old rows changed. The 80 new rows match the planned table. Each item has
  exactly 1 photo, primary, titled `Bin <position>`. The 72 box photos and the map were
  downloaded again and are byte-identical. No EXIF in the 73 files. `inventory_stats`: 738
  items, 18 locations, 59 tags.

## `Misc` drawer created in Homebox (2026-12-19)

From `misc.zip` (one overview and 32 close-ups), same method. The overview was turned 90°; the
close-ups needed no turn. The uniform grid fitted the back and the left side. Rows on the right
side sit about 100 px higher at the front and the front columns sit about 50 px further right, so
`ys_right` and `xs_front` were fitted to the box rims.
- **New location** `Workshop / Parts cupboard / Misc` (000-788). Its description holds:
  - the grid;
  - the multi-compartment box H2 (jumper caps, six colours);
  - `D0`, which is not a cell but a box of clear LEDs standing on the drawer floor in front of D1,
    sticking out past the front (its photo is a fixed crop: new `crops` option in `build.py`);
  - what lies loose in front of the grid: two long springs (in front of J1-L1) and a small black
    finned part with two magnets (in front of F1);
  - the 8 bare cells: H11-K11, J10, L10, L9, L5.
- **New tags:** `Magnet`, `Bearing` and `Game` under `General`, `Bracket` under `Fastener`.
- **75 items** (000-789 to 000-863) in 70 boxes. Box sizes:
  - 33 `1x1`, 13 `1x2`, 1 `1x3`, 1 `1x4`;
  - 7 `2x1`, 11 `2x2`, 4 `3x1`;
  - the `1x3` box H2 has six compartments (jumper caps by colour), so one item per compartment.

  By tag: Connector 20 (ferrules E5008 to E10-12, ring terminals, jumper caps, sockets and
  plugs), Cable 11, General 9, Magnet 5, Fuse 4, Fuse holder 3, LED 3, Power 3, Module 2, Audio 2,
  Adhesive 2, and one each for Appliances, Game, Nail, Plumbing, Motor, Display, Cable clip, Hook,
  Bracket, Bearing and Heatsink. Ten items are "To identify": E11, L11, M7, M6, G4, H5, A2, J3, D1
  and D0.
- **Verified:** export before (756 rows, the one taken after `Potentiometers & knobs`) and after
  (832 rows). None of the old rows changed. The 76 new rows match the planned table. Each item has
  exactly 1 photo, primary, titled `Bin <position>`. The 70 box photos and the map were
  downloaded again and are byte-identical. No EXIF in the 71 files. `inventory_stats`: 813 items,
  19 locations, 63 tags. `list_tags(detail=true)` shows the parents of the six tags added today:
  `Knob` under `Electronics`; `Guitar`, `Magnet`, `Bearing` and `Game` under `General`; `Bracket`
  under `Fastener`.

## Questions on `Potentiometers & knobs` and `Misc` (2026-12-19)

13 new questions in `questions/questions.md` (82 in all):
- `Potentiometers & knobs`, 4: the guitar tuners and the odd parts in L10, M6 (pots or encoders),
  the rotary switches E5/F6/F5, and the duplicate boxes (C3/E3/F3 B100k, G5/H5 B10k).
- `Misc`, 9: E11, L11, the ring terminal labels (M8/M7/M6), G4, H5, A2, J3, D1, and D0 with the
  loose parts in front of the grid.

Pictures in `questions/potentiometers-knobs/` (4 JPEGs) and `questions/misc/` (9 JPEGs), 1.28 MB
in all, no EXIF. README: Status count, "Drawers so far" and a note on position `D0` updated.

## Answers from Guillaume, third batch (2026-12-20)

From `questions/questions.md`: 14 answers, all applied through the MCP (legolas). New `Size from`
value `Guillaume` for sizes he gave (README, Inventory conventions).
- `Screws & nails`:
  - J5 (000-089): black plastic cylinders, Ø15 mm outside, 8 mm inside, 5 and 15 mm long.
    Renamed `Spacer, plastic, black, Ø15/8 mm, 5 and 15 mm long` ("spacer" is Claude's word).
  - J8 (000-056): couplings about 20 mm inside, "probably imperial". Read as `~1/2" BSP`
    (20.96 mm major diameter), `Thread` = `1/2" BSP`, `Size from` = `estimate`.
  - K8 (000-057): adapter from about 25 to about 19 mm. Read as a reducing nipple
    `~3/4" x 1/2" BSP` (26.44 and 20.96 mm; both measures 1.5-2 mm under), `estimate`.
  - D1 (000-126): one bag each of 2x4, 2x6, 2x8, 2x10. Kept as one item,
    `Wood screw 2x4/2x6/2x8/2x10, black, in zip bags`.
  - H5 (000-081): 4x50 or 5x50. Renamed `Wood screw 4x50 or 5x50, round head`; "(for SX 8x40
    wall plugs)" dropped, the sticker is a leftover.
  - J4 (000-102): SX 8x40 *and* SX 4x20 plugs. Split: 000-102 is now `Wall plug SX 8x40`
    (quantity 2), new item **000-864** `Wall plug SX 4x20 · J4` (quantity 2, the count on the
    photo; tags `Fastener`, `Wall plug`; `Box` 1x1), with J4's bin photo copied as its primary
    photo (byte-identical, no EXIF).
  - A3 (000-103): 3x5. A2 (000-116): Guillaume wrote "4x2"; **read as 2x4** (diameter first, a
    2 mm long screw is unlikely), noted on the item. C1 (000-136): 4x30. E1 (000-127): 3x22,
    quantity 6.
  - The loose screw hook: Guillaume put it in M1 (000-115, notes updated).
- `M screws`:
  - E9 (000-147): M4, male and female threads. Renamed `Screw M4, assorted, male and female
    thread`, `Thread` = `M4`, the `~25` length estimate cleared.
  - G9 (000-149): `Screw M6x8 countersunk`.
  - H9 (000-150): to be scrapped. Not deleted yet: renamed `... (to scrap) · H9`, and listed in
    README, Status, "For the next reorg"; delete the item once the bin is emptied.
- `Connectors` H11 (000-251): 3 pins, male and female in the box. Renamed
  `XLR connector 3-pin, metal, male and female`.
- README, Status: H5's stale sticker added to "For the next reorg".
- **Verified:** export before (832 rows) and after (833). The only new row is 000-864. The 15
  changed rows differ only in name, notes, quantity, `Thread`, `Diameter (mm)`, `Length (mm)` and
  `Size from`, each as intended; `Position`, `Box`, tags and location unchanged.
- `questions/`: the 14 questions and their pictures removed (`screws-and-nails/` is now gone);
  68 left.
