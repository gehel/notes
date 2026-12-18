# Homebox

Self-hosting [Homebox](https://homebox.software) (home inventory: items, locations, labels,
warranties) on the **signaire Raspberry Pi** (`192.168.20.70`, VLAN `services`; see
`home/network/vlan.md` and the signaire entries of `home/network/changelog.md`). Started
2026-12-17. Read this first: it holds the status, the decisions and
their reasons, and the install procedure. Every change gets logged in
[changelog.md](changelog.md) as it happens.

## Status

**2026-12-17: Homebox v0.27.1 runs at `https://homebox.home.ledcom.fr:8443`** (LAN and
WireGuard). Install done and verified (steps 1-5): account created, registration closed,
photo upload works (fixed in step 5, verified 2026-12-17).

**Claude access through the MCP works** (verified 2026-12-17, section below): user `claude`,
read, write and photo upload all used.

**To check (Guillaume):** `sudo grep -E 'TMPDIR|no_tmp_dir' /etc/homebox/homebox.env`. Step 5
expects the `TMPDIR` line only; a legolas session wrote down `?no_tmp_dir=true` on the storage
string without checking the Pi (changelog, "Photos attached"). Either works; record which is there.

**Open: `Screws & nails` drawer, to check on site** (positions: see "Inventory conventions"; each
item's photo in Homebox shows its bin). When one is answered, update the item, log it in
`changelog.md`, and remove it here:
- What is it: J7 (black plastic cylinders), F11 (thin pins with a round head), E10 (PC fan
  screws?). G10: threaded at both ends (double-ended dowel screws)?
- Thread size: J3, K3. Sticker hard to read: F8 (3x12 or 3x18?), bag in D11 (2x8?).
- Sticker that does not match: H6 (says SX 8x40, holds 2 screws; are the plugs the ones in J8?).
- No size at all: A9, A10, C11, E11.
- A loose hook lies on the drawer front, outside the bins: probably from M9.
- Sizes marked `~` are estimates.

**2026-12-18: TLS is Let's Encrypt** (step 6, verified): no more browser warning, and the MCP
works without a pinned CA on the desktop. `caddy-root.crt` removed from the repo. **Open
(Guillaume):** legolas's launcher still sets `SSL_CERT_FILE` (step 6d), so the MCP fails there.

**Open (Guillaume): on the LAN, the name can resolve to Home Assistant** (found 2026-12-18,
changelog "legolas: two things block the MCP"). Pi-hole answers A locally (`.20.70`) but forwards
AAAA, which gets the public CNAME to `home.ledcom.fr`. systemd-resolved then follows the CNAME
for the whole lookup and returns HA's `.20.60`. On legolas this blocks the MCP, even after the
launcher fix. Options:
- **Pi-hole answers this name's AAAA locally, with an empty answer** (proposed). The public
  CNAME then never reaches the LAN, which is what the 2026-12-18 decision assumed. The exact
  Pi-hole/dnsmasq setting is to be checked for the installed version.
- **A plain A record at Gandi instead of the CNAME**, as done for `vpn.ledcom.fr` on 2026-10-30
  (`home/network/changelog.md`). Proven, but kept by hand when the WAN address changes.
After either change, the CNAME stays cached up to 3 h (TTL 10800): flush Pi-hole, then check
from legolas that `getent hosts homebox.home.ledcom.fr` returns `192.168.20.70`.

**Open: `M screws` drawer, questions** (2026-12-18; one image with a tile per box:
`ask-sheet-m-screws.jpg`, not committed). When one is answered, update the item, log it in
`changelog.md`, and remove it here:
- No sticker, what is it: E3 (pan heads, one reddish button head; leftovers?), G3 (domed screw,
  two small brass screws), H3 (self-tapping for plastic? size), I3 (large bolts, M8-M12?), L6
  (black wide flat heads), L8 (computer-case screws: 6-32 or M3?).
- No sticker, size only: C7, D5 (nuts, M6?), B6 (nylock, M4?), K5 (thumb screws, M3?), L7 (M3?),
  L9 (M3x40?), M8 (brass standoffs, M3x50?), M10 (length).
- A7: sticker hidden in every photo.
- K3, L3, M4, L5, M11: the stickers give only the length; thread assumed M3.
- H5 read as `M5x60` (the 6 is odd; the screws look about as long as the M4x50 next to them).

**Open: `Connectors` drawer, questions** (2026-12-18; `ask-sheet-connectors.jpg`, not committed).
Same rule as above:
- What is it: A2 to D2 (single-row strips, stickers 12, 8, 10, 15: kind, pin count?), B3 (black
  right-angle blocks with gold blades: Deans?), H1 (XLR? male or female, pins), H10 (grey clips),
  C7 (chrome rings and nuts).
- Three boxes say DIP 28 (B4, D3, E3): what differs?
- I4, H5 to I7: 2.5 mm model railway plugs and sockets, or 2 mm banana?
- L7: the 2x4 and 2x5 female headers of M7 (nearly empty)?
- Sizes: A7 and D7 (2 or 4 mm sockets), F11 and G11 (insulated 4 mm?), F2 and L5 (5x20 and
  6.3x32 fuses?).
- E4 and G9 panel connectors: which types (USB-A, HDMI, USB-C?).
- E2 is empty but labelled `15`, like D2.

**Not done, by choice:** the test from outside the LAN (Caddy's `remote_ip` check).

## Decisions (Guillaume, 2026-12-17)

- **Same Pi as signaire.** Raspberry Pi 3 Model B Plus, Debian 13, `arm64`, 904 MiB RAM.
- **LAN and WireGuard only, no public DNS.** URL `https://homebox.home.ledcom.fr:8443`, name in
  Pi-hole only.
- **TLS from Caddy's local CA** (`tls internal`). Browsers warn, since no device trusts the
  CA. Replaced by Let's Encrypt, see below.

## Decisions (Guillaume, 2026-12-18): Let's Encrypt

- **HTTP-01 over WAN 80**, as for signaire, with **the same name**,
  `homebox.home.ledcom.fr`: URLs, `.mcp.json`'s URL and the nono allowlist stay the same.
  DNS-01 stays rejected (a Gandi token on the Pi can change the whole `ledcom.fr` zone).
- **Public record: a CNAME `homebox.home.ledcom.fr` -> `home.ledcom.fr`** (Claude's
  proposal), so it follows the WAN address with nothing more to update by hand. Pi-hole's
  local record (`192.168.20.70`) stays, so the LAN never uses the public answer.
- **Still LAN and WireGuard only.** The name is now public (it is in Certificate Transparency
  logs anyway); Caddy's `remote_ip` check still closes the site to the internet. The challenge
  comes in on port 80, which that check does not cover, so it does not block it.
- **Dependencies:** renewal (every ~60 days, by Caddy) needs signaire's WAN 80 dst-nat
  (`signaire - ACME HTTP-01 (80)`) and a correct `home.ledcom.fr` (finding 25 of
  `home/network/config-review.md`). Removing the WAN 80 forward breaks renewal, and the
  certificate expires up to 30 days later.
- **SQLite** (Homebox's default). **No backup for now.**

## Design

**Homebox** is the maintained fork, `sysadminsmedia/homebox` (the original `hay-kot/homebox`
is archived). Version **v0.27.1** (2026-10-23). The release ships a `homebox_Linux_arm64.tar.gz`:
one Go binary, with the web UI built in. No Python, no worker process, no build.

**The router needs no change**: `users2services` already
accepts TCP 8443 to `.20.70`, and the Pi's outbound HTTPS is open (for the download).

**Layout.**

| Path | What |
|---|---|
| `/usr/local/bin/homebox` | the binary |
| `/etc/homebox/homebox.env` | settings (environment variables, prefix `HBOX_`) |
| `/var/lib/homebox/data/` | `homebox.db` (SQLite) and the attachments |

System user and group `homebox`, home `/var/lib/homebox`. One systemd unit, `homebox`.

**Settings** (names from `backend/internal/sys/config/conf.go` at v0.27.1, prefix `HBOX`):
- `HBOX_WEB_HOST=127.0.0.1`, `HBOX_WEB_PORT=7745`: loopback only; Caddy is the only way in.
- `HBOX_MODE=production` (the default is `development`).
- `HBOX_STORAGE_CONN_STRING=file:///var/lib/homebox`, `HBOX_STORAGE_PREFIX_PATH=data`:
  attachments under `/var/lib/homebox/data`. The default (`file:///./` + `.data`) is relative
  to the working directory.
- `HBOX_DATABASE_SQLITE_PATH=/var/lib/homebox/data/homebox.db?...`: the default's pragmas
  (`busy_timeout`, WAL, foreign keys, time format), with an absolute path.
- `HBOX_OPTIONS_TRUST_PROXY=true`: required behind a reverse proxy (Homebox's proxy docs:
  "labels and some other functionality may not work properly" without it).
- `HBOX_AUTH_API_KEY_PEPPER`: a secret of at least 32 bytes, keyed into the stored API key
  hashes. **Homebox refuses to start without it** (`main.go`, `run()`). It must stay the same
  across restarts: changing it invalidates every API key. Generated on the Pi
  (`openssl rand -base64 48`), never copied anywhere else.
- `TMPDIR=/var/lib/homebox/tmp` (not an `HBOX_` setting: Go's `os.TempDir()` reads it):
  the storage library writes each upload to a temporary file, then renames it into `data/`. The
  rename works only on the same filesystem, and the default `/tmp` is a tmpfs on Debian 13.
- `HBOX_OPTIONS_ALLOW_REGISTRATION`: `true` (the default) until the account is created in
  step 4, then `false`. Without that, anyone who reaches the page can create an account.

**Caddy.** One site, `homebox.home.ledcom.fr`, Let's Encrypt over HTTP-01 since step 6 (TLS-ALPN
off as for signaire: WAN 443 is HA's; `tls internal` before), the same LAN-only check as
before (`remote_ip private_ranges`, because WAN 8443 reaches the Pi for signaire), then a plain
`reverse_proxy`. Caddy passes WebSocket upgrades and sets `X-Forwarded-*` by itself, which is
all Homebox's nginx example does. Homebox serves its attachments itself, behind its own login,
so Caddy needs nothing more.

Sources, read 2026-12-17 at tag v0.27.1: `backend/internal/sys/config/conf.go`,
`conf_database.go`, `backend/app/api/setup.go`, `docs/.../quick-start/configure/storage.mdx`,
`.../configure/proxy.mdx`, `.../install.mdx`; the release assets of
https://github.com/sysadminsmedia/homebox/releases/tag/v0.27.1.

## Procedure

Guillaume runs every step on the Pi and pastes the output back. Each result goes in
`changelog.md`.

### Step 1: binary — done 2026-12-17 (rerun only to upgrade, see Operations)

```
cd /tmp
curl -fLO https://github.com/sysadminsmedia/homebox/releases/download/v0.27.1/homebox_Linux_arm64.tar.gz
curl -fLO https://github.com/sysadminsmedia/homebox/releases/download/v0.27.1/checksums.txt
sha256sum --check --ignore-missing checksums.txt
tar -tzf homebox_Linux_arm64.tar.gz
```
Expected: `homebox_Linux_arm64.tar.gz: OK`, and the archive list. Paste it: the next commands
assume the binary is at the top level and named `homebox`.
```
mkdir homebox-v0.27.1 && tar -xzf homebox_Linux_arm64.tar.gz -C homebox-v0.27.1
sudo install -m 755 homebox-v0.27.1/homebox /usr/local/bin/homebox
rm -r homebox-v0.27.1 homebox_Linux_arm64.tar.gz checksums.txt
```

### Step 2: user, settings, service — done 2026-12-17, do not run again

Running it again would overwrite the settings and append a second pepper (the later line wins,
which invalidates every API key). Kept as the record of the install.

```
sudo adduser --system --group --home /var/lib/homebox homebox
sudo chmod 750 /var/lib/homebox
sudo mkdir -p /etc/homebox
sudo tee /etc/homebox/homebox.env >/dev/null <<'ENV'
HBOX_MODE=production
HBOX_WEB_HOST=127.0.0.1
HBOX_WEB_PORT=7745
HBOX_STORAGE_CONN_STRING=file:///var/lib/homebox
HBOX_STORAGE_PREFIX_PATH=data
HBOX_DATABASE_SQLITE_PATH="/var/lib/homebox/data/homebox.db?_pragma=busy_timeout=999&_pragma=journal_mode=WAL&_fk=1&_time_format=sqlite"
HBOX_OPTIONS_TRUST_PROXY=true
HBOX_OPTIONS_ALLOW_REGISTRATION=true
ENV
echo "HBOX_AUTH_API_KEY_PEPPER=$(openssl rand -base64 48)" | sudo tee -a /etc/homebox/homebox.env >/dev/null
sudo chmod 640 /etc/homebox/homebox.env
sudo chgrp homebox /etc/homebox/homebox.env
sudo tee /etc/systemd/system/homebox.service >/dev/null <<'UNIT'
[Unit]
Description=Homebox home inventory
After=network.target

[Service]
User=homebox
Group=homebox
EnvironmentFile=/etc/homebox/homebox.env
WorkingDirectory=/var/lib/homebox
ExecStart=/usr/local/bin/homebox
Restart=on-failure

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now homebox
sleep 10
systemctl --no-pager status homebox | grep -E '●|Active|Memory'
sudo ss -tlnp | grep 7745
curl -sI http://127.0.0.1:7745/ | head -3
sudo ls -l /var/lib/homebox/data
sudo journalctl -u homebox --since "-2 min" --no-pager | tail -20
```
Expected: `active (running)`; `homebox` on `127.0.0.1:7745` only; a `200`; `homebox.db` (plus
`-wal`/`-shm`) in `data/`; no error in the log.

### Step 2 fix: add the pepper, start again — done 2026-12-17, do not run again

Running it again appends a second pepper (see above).

The first run of step 2 created everything but the pepper. The value is never printed: the
`grep -c` only counts the line.
```
echo "HBOX_AUTH_API_KEY_PEPPER=$(openssl rand -base64 48)" | sudo tee -a /etc/homebox/homebox.env >/dev/null
sudo grep -c '^HBOX_AUTH_API_KEY_PEPPER=.\{64\}$' /etc/homebox/homebox.env
systemctl cat homebox --no-pager | grep -E 'ExecStart|EnvironmentFile|User'
sudo systemctl reset-failed homebox
sudo systemctl restart homebox
sleep 10
systemctl --no-pager status homebox | grep -E '●|Active|Memory'
sudo ss -tlnp | grep 7745
curl -sI http://127.0.0.1:7745/ | head -3
sudo ls -l /var/lib/homebox/data
sudo journalctl -u homebox --since "-2 min" --no-pager | tail -20
```
Expected: the `grep -c` prints `1`; the unit shows the `ExecStart`, `EnvironmentFile` and `User`
lines of step 2; then the same as step 2.

### Step 3: Caddy site — done 2026-12-17, do not run again

Running it again would append the site a second time.

```
sudo cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.before-homebox
sudo tee -a /etc/caddy/Caddyfile >/dev/null <<'CADDY'

homebox.home.ledcom.fr {
	tls internal
	route {
		@outside not remote_ip private_ranges
		abort @outside
		reverse_proxy 127.0.0.1:7745
	}
}
CADDY
sudo caddy fmt --overwrite /etc/caddy/Caddyfile
sudo caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
sudo systemctl reload caddy
sleep 5
sudo journalctl -u caddy --since "-2 min" --no-pager | grep -iE 'homebox|error'
```
Expected: `certificate obtained successfully` for `homebox.home.ledcom.fr`. The "failed to
install root certificate" error is expected: Caddy runs without root rights, so it cannot add
its CA to the Pi's own trust store. Only clients would need it.

### Step 4: account, then close registration

1. From the desktop: `curl -skI https://homebox.home.ledcom.fr:8443/ | head -1` -> `200`.
   `curl -sI https://signaire.ledcom.fr:8443/ | head -1` -> still `200`.
2. In a browser on `https://homebox.home.ledcom.fr:8443` (accept the certificate warning): register Guillaume's account. Other household members: invite them
   from Homebox (group invitation), or register them now, before 3. below closes registration.
3. Close registration on the Pi:
   ```
   sudo sed -i 's/^HBOX_OPTIONS_ALLOW_REGISTRATION=true$/HBOX_OPTIONS_ALLOW_REGISTRATION=false/' /etc/homebox/homebox.env
   sudo grep REGISTRATION /etc/homebox/homebox.env
   sudo systemctl restart homebox
   ```
   Then log out in the browser: the login page must no longer offer "Register".
4. Add an item with a photo, and open the photo: checks the attachments under
   `/var/lib/homebox/data`.

The test from outside the LAN (Caddy's `remote_ip` check), if ever wanted: from a laptop on the
phone's hotspot, WireGuard off,
`curl -skI --resolve homebox.home.ledcom.fr:8443:<WAN address> https://homebox.home.ledcom.fr:8443/`
must fail.

### Step 5: temporary directory on the data filesystem (photo upload fix) — done 2026-12-17

The `grep -c` guard makes it safe to run again.

```
findmnt -T /tmp; findmnt -T /var/lib/homebox
sudo install -d -o homebox -g homebox -m 700 /var/lib/homebox/tmp
sudo grep -c '^TMPDIR=' /etc/homebox/homebox.env
```
Continue only if the `grep -c` prints `0` (otherwise the line is already there):
```
echo "TMPDIR=/var/lib/homebox/tmp" | sudo tee -a /etc/homebox/homebox.env >/dev/null
sudo systemctl restart homebox
sleep 10
systemctl is-active homebox
sudo cat /proc/$(systemctl show -p MainPID --value homebox)/environ | tr '\0' '\n' | grep '^TMPDIR='
ls /tmp/*.tmp 2>/dev/null
```
Expected: `/tmp` is a `tmpfs` and `/var/lib/homebox` is on `/` (the cause); `active`; the
process has `TMPDIR=/var/lib/homebox/tmp`; no leftover `*.tmp` in `/tmp` (remove any).
Then add a photo to an item in the browser, and check:
```
sudo journalctl -u homebox --since "-5 min" --no-pager | grep -E 'attachments|ERR'
sudo ls -la /var/lib/homebox/tmp
```
Expected: the `POST .../attachments` finishes with `status=200` (or `201`), no `ERR`, and
`tmp/` is empty.

### Step 6: Let's Encrypt certificate — done 2026-12-18 (6d: legolas still to do)

No router change: WAN 80 already goes to the Pi's Caddy (signaire), and the Pi's outbound HTTPS
is open.

**6a. Public DNS (Guillaume, Gandi).** In the `ledcom.fr` zone: `homebox.home` `CNAME`
`home.ledcom.fr.` (TTL 300 is enough). Check from the desktop, on a public resolver (Pi-hole
gives the LAN answer):
```
dig +short homebox.home.ledcom.fr @1.1.1.1
dig +short home.ledcom.fr @1.1.1.1
dig +short signaire.ledcom.fr @1.1.1.1
dig +short CAA ledcom.fr @1.1.1.1
```
Expected: the first prints `home.ledcom.fr.` and then the WAN address; the second and third
print that same address. CAA: nothing, or a list that has `letsencrypt.org` (signaire's
certificate shows it does). Wait for this before 6b: a failed challenge counts against the Let's
Encrypt limits (5 failures per name per hour).

**6b. Caddy (Guillaume, on the Pi).** Replace `tls internal` with the same `tls` block as
signaire's site. The `grep -c` must print `1` before the `sed`.
```
sudo cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.before-letsencrypt
sudo grep -c 'tls internal' /etc/caddy/Caddyfile
sudo sed -i 's/^\ttls internal$/\ttls {\n\t\tissuer acme {\n\t\t\tdisable_tlsalpn_challenge\n\t\t}\n\t}/' /etc/caddy/Caddyfile
sudo caddy fmt --overwrite /etc/caddy/Caddyfile
sudo caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
sudo grep -A12 '^homebox' /etc/caddy/Caddyfile
sudo systemctl reload caddy
sleep 30
sudo journalctl -u caddy --since "-2 min" --no-pager | grep -iE 'homebox|error'
```
Expected: the config is valid; the `homebox.home.ledcom.fr` site has `tls { issuer acme {
disable_tlsalpn_challenge } }`, then the `route` as before; the log has `certificate obtained
successfully` for `homebox.home.ledcom.fr`, from `acme-v02.api.letsencrypt.org`.
If it fails, paste the log, and go back with
`sudo cp /etc/caddy/Caddyfile.before-letsencrypt /etc/caddy/Caddyfile && sudo systemctl reload caddy`.

**6c. Checks (from the desktop).**
```
curl -sI https://homebox.home.ledcom.fr:8443/ | head -1
echo | openssl s_client -connect homebox.home.ledcom.fr:8443 -servername homebox.home.ledcom.fr 2>/dev/null | openssl x509 -noout -issuer -enddate
curl -sI https://signaire.ledcom.fr:8443/ | head -1
```
Expected: `200` without `-k`; issuer `C = US, O = Let's Encrypt, CN = ...`; signaire still
`200`. If the issuer is still `Caddy Local Authority`, `sudo systemctl restart caddy` on the Pi
and check again. Then a browser on the desktop and on a phone (wifi): no warning.

**6d. MCP: stop pinning the local CA.** With `SSL_CERT_FILE` set to `caddy-root.crt`, `httpx`
trusts only Caddy's local CA, so the MCP fails until this is done.
- Desktop (Guillaume, Claude may not edit it): remove the `"SSL_CERT_FILE"` line from
  `~/wikimedia/notes-home/.mcp.json` (and the comma after `HOMEBOX_URL`'s line).
- legolas: remove the `SSL_CERT_FILE` lines from the launcher `~/.local/bin/homebox-mcp`.
- Restart Claude Code on both, `/mcp` must show `homebox` connected. Claude then checks
  `curl -s -H "Authorization: $HOMEBOX_TOKEN" https://homebox.home.ledcom.fr:8443/api/v1/users/self`
  (no `--cacert`) and a read tool, and removes `caddy-root.crt` from the repo.

**Optional, more useful now that the name is public:** the outside test of step 4 (WireGuard
off, phone hotspot) must fail.

## Claude access (MCP)

Decided 2026-12-17 (Guillaume): Claude reaches Homebox through the community MCP server
[dgahagan/homebox-mcp](https://github.com/dgahagan/homebox-mcp), **pinned to 1.5.1** (read
2026-12-17: one module, `httpx` client, ~39 tools, deletes gated by the exact target name;
needs Homebox >= 0.26). There is no official one.

**Pieces.**
- **Config:** `.mcp.json` at the repo root (project scope), written by Guillaume: Claude may
  not register its own MCP servers. No secret in it: the MCP process inherits `HOMEBOX_TOKEN`
  from the sandbox environment.
- **Token:** a Homebox API key (`hb_...`) of a user `claude`, in the keyring as
  `service nono username homebox_token`, exposed as `HOMEBOX_TOKEN` (the Mealie pattern).
- **TLS:** Let's Encrypt since 2026-12-18 (step 6), trusted by `httpx`'s default bundle, so no
  `SSL_CERT_FILE`. Until then it pointed to Caddy's local root certificate, kept in the repo as
  `caddy-root.crt` (removed 2026-12-18, see git history).
- **Binary:** installed with `uv tool install` outside the sandbox
  (`~/.local/bin/homebox-mcp`), because the sandbox cannot reach PyPI.

### Setup (Guillaume)

1. **User `claude`.** In Homebox, logged in as Guillaume: create an invitation for the group
   and open it in a private window to register `claude`. Registration is closed, but an
   invitation still works (`v1_ctrl_user.go`: the check is skipped when a group token is
   given). Its edits then show as `claude`'s.
2. **API key.** Logged in as `claude`: Profile → API Keys → create. **In a normal terminal,
   not the IDE's** (Mealie lesson):
   ```
   secret-tool store --label="nono homebox_token" service nono username homebox_token
   secret-tool search --all service nono
   ```
   The `homebox_token` entry must show a path like `[/20]`, not `[no path]`. **Never paste the
   `search` output anywhere:** it prints the secret in clear. To check only the path:
   `secret-tool search --all service nono username homebox_token 2>&1 | grep -E '^\[|label'`.
3. **nono profile:** expose the keyring entry `homebox_token` as `HOMEBOX_TOKEN`, as for
   `mealie_token`. Allow `homebox.home.ledcom.fr` port 8443, with GET *and*
   POST/PUT/PATCH/DELETE (the write tools).
4. **Root certificate:** not needed since Let's Encrypt (step 6). Done 2026-12-17 for Caddy's
   local CA, removed 2026-12-18.
5. **Binary**, outside the sandbox:
   ```
   uv tool install homebox-mcp==1.5.1
   ls -l ~/.local/bin/homebox-mcp
   ```
6. **MCP config:** create `~/wikimedia/notes-home/.mcp.json`:
   ```json
   {
     "mcpServers": {
       "homebox": {
         "command": "/home/gehel/.local/bin/homebox-mcp",
         "args": [],
         "env": {
           "HOMEBOX_URL": "https://homebox.home.ledcom.fr:8443"
         }
       }
     }
   }
   ```
7. **Restart Claude Code** (new nono profile and env), approve the project MCP server
   `homebox` when asked, then `/mcp` must show it connected.

**Check (Claude):** `curl -s -H "Authorization:
$HOMEBOX_TOKEN" https://homebox.home.ledcom.fr:8443/api/v1/users/self`, then a read tool of the
MCP (list locations).

### On the laptop legolas

No nono and no `uv` there, and the checkout is `~/notes`. `.mcp.json` is the same; what differs
is handled by `~/.local/bin/homebox-mcp`, which on this machine is a launcher script: token
from the keyring, then the real binary in the venv `~/.local/share/homebox-mcp`. It also sets
`SSL_CERT_FILE` to `caddy-root.crt` until Guillaume removes those lines (step 6d); the file is
gone from the repo, so the MCP fails there until then.

- **Token:** an API key of the user `claude`, stored from a normal terminal, not the IDE's:
  `secret-tool store --label="homebox claude" service homebox username claude`.
- **Status:** works, verified 2026-12-17 (`list_locations` from Claude Code on legolas).

**Upgrade the MCP:** read the new release first, then
`uv tool install --force homebox-mcp==<version>` and update the pin here. On legolas:
`~/.local/share/homebox-mcp/bin/pip install homebox-mcp==<version>`.

## Inventory conventions

Decided 2026-12-17 (first inventory: the workshop parts cupboard).

- **The drawer is the last location level** (Guillaume, 2026-12-17): items sit directly in
  `Workshop / Parts cupboard / <drawer>`. Rows and columns as locations were tried the same day
  and dropped: too many clicks to browse.
- **The position is the end of the item name:** `Wood screw 4x16 countersunk · D4`. In the name
  because the name shows in both the card and the table views; the description shows only on cards,
  and custom fields in neither (v0.27.1). The same code is also in the `Position` field
  (Guillaume, 2026-12-17). Moving a part to another bin means changing both.
- **Position code:** letter = column, from left to right; number = row, from back to front, seen
  from the front. `Screws & nails`: A to M, 1 to 11 (Gridfinity units of 42 mm). A large bin has
  the code of its back-left cell.
- **`Box` field = size of the Gridfinity box**, in cells, columns x rows (`1x1` = 42x42 mm, `2x2`,
  `1x3`...), on every item, for reorganizing the boxes later (Guillaume, 2026-12-17). With the
  position, it also gives the box's span (`E1` + `2x2` = E1 to F2). An empty box has no item: list
  it in the drawer's description.
- **Names start with the kind, then the size**, so that similar parts sort together:
  `Wood screw 3x12 pan head`, `Nail 1.2x20`, `Wall plug ~6x30, grey`.
- **In the MCP, use the asset ID or the full name with its position**: the same part can be in two
  bins.
- **Drawers so far:** `Screws & nails`, the lowest one (inventoried from photos, 2026-12-17),
  `M screws` just above it (metric screws, nuts, washers, standoffs, inserts; 2026-12-18), and
  `Connectors` (2026-12-18). All three are 13 x 11. Use the drawer's name, not a number.
- **Photos shot from the side:** both later drawers were photographed with the front (the drawer's
  label) on the left of the frame. Turn the photos 90° counter-clockwise so that the front is at
  the bottom, then grid them.
- **One item per kind of part:** where a box's compartments hold different parts, each part is
  its own item, with the same position and box (`M screws` M2, M5, B8, I11).
- **Quantity** = count in the bin, only when it was counted. `1` means **not counted**, unless
  the notes or name say otherwise.
- **Sizes:** from the bin's sticker, or estimated from the photo: then `~` in the name
  (`Wood screw ~4x40 countersunk`) and `Size from` = `estimate`.
- **Tags:** `Electronics` > `Op-amp`, `Capacitor`, `Connector`, `IC socket`, `Fuse holder`,
  `LED holder`; `Fastener` > `Screw` (metric machine screws),
  `Wood screw` (also self-tapping), `Nail`, `Wall plug`, `Dowel`, `Hook`, `Cable clip`, `Nut`,
  `Washer`, `Standoff`, `Threaded insert`; `Plumbing`; `General`. Add a child tag per new kind of
  part rather than a new top-level tag.
- **Custom fields:** `Package` (`DIP-8`, `Radial`, ...), `Rating` (capacitors: voltage, e.g.
  `50V`), `Thread` (`M3`, also on nuts, washers, standoffs and inserts) and `Length (mm)` for
  screws and standoffs, `Diameter (mm)` for wood screws, nails, plugs and dowels,
  `Size from` (`sticker` or `estimate`), `Position` (`F8`), `Box` (box size). All are **text**
  fields, numbers included (see Hard-won lessons). The model number field holds the part
  number (`TL072`).
- **Other name examples** (before the position): `Op-amp TL072 dual`,
  `Capacitor electrolytic 10µF 25V`, `Screw M3x10 socket head`.

## Operations

- Logs: `journalctl -u homebox`. Restart: `sudo systemctl restart homebox`.
- Upgrade to version `X`: steps 1 with `X`, then `sudo systemctl restart homebox`. The database
  migrations run at start (`goose.Up` in `setup.go`). Read the release notes first.
- Undo: `sudo systemctl disable --now homebox`, remove the unit, `/usr/local/bin/homebox` and
  `/etc/homebox`, `sudo deluser --remove-home homebox`, restore `Caddyfile.before-homebox`, and
  remove the Pi-hole record.

## Hard-won lessons

- **Uploads fail with `invalid cross-device link` when the temporary directory is on another
  filesystem** (2026-12-17). Homebox's file storage (Go CDK `fileblob`) writes to
  `os.TempDir()`, then renames into the bucket. On Debian 13, `/tmp` is a tmpfs, so the rename
  fails and every upload returns a 500 error. Fix: `TMPDIR` on the data filesystem (step 5).
  Untested alternative: `?no_tmp_dir=true` on an absolute `HBOX_STORAGE_CONN_STRING` (Homebox adds
  it only to its default relative path: `GetConnString`, `repo_item_attachments.go`, v0.27.1).

- **`secret-tool search` prints the secret in clear.** Pasting its output leaks the token
  (2026-12-17: the first `homebox_token` leaked into a Claude session and had to be replaced).
  Check only the path line (setup step 2).
- **A file `sudo install`ed into `/tmp` on the Pi is root's**: `/tmp` is sticky, so the plain
  `ssh ... rm` fails ("Operation not permitted"). Remove it with `sudo` (setup step 4).

- **Homebox v0.27.1 does not start without `HBOX_AUTH_API_KEY_PEPPER`** (32 bytes or more):
  `panic: auth.api_key_pepper must be set to at least 32 bytes`, and systemd gives up after 5
  quick restarts ("Start request repeated too quickly"). The install docs do not mention it;
  the check is in `backend/app/api/main.go` (2026-12-17).
- **`delete_location` does not delete sub-locations**, whatever the MCP says (1.5.1, Homebox
  0.27.1): they move to the top level, where `Row 1`, `Column 1`, ... become ambiguous and the MCP
  cannot target them any more. Delete from the bottom up: items, columns, rows, then the drawer.
  Compare `inventory_stats` before and after.
- **Pass custom-field values as strings in the MCP** (2026-12-18). `create_item` and `set_fields`
  pick the field type from the JSON type, so `{"Length (mm)": 16}` makes a *number* field, while
  the existing ones are text. The CSV export then shows an empty cell. Use `"16"`.
- **Pi-hole's local record covers A only; AAAA goes upstream** (2026-12-18). With a public CNAME on
  the same name, systemd-resolved follows it and lands on Pi-hole's local `home.ledcom.fr` (HA,
  `.20.60`). `dig A` looks right, while `getent hosts` shows the address clients really use. This
  is the second time (see `vpn.ledcom.fr`, `home/network/changelog.md` 2026-10-30). Status has the
  open item.
- **When the MCP cannot connect, its functions still work from a script** (2026-12-18): import
  `homebox_mcp` from `~/.local/share/homebox-mcp` (legolas) with `HOMEBOX_URL` and `HOMEBOX_TOKEN`
  set, and call `create_item`, `attach_document`, `export_csv`... as plain functions. The API in
  v0.27 is `/api/v1/entities` (`/locations/tree` is a 404; it is `/entities/tree`).
