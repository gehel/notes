# Homebox

Self-hosting [Homebox](https://homebox.software) (home inventory: items, locations, labels,
warranties) on the **signaire Raspberry Pi** (`192.168.20.70`, VLAN `services`; see
`home/network/vlan.md` and the signaire entries of `home/network/changelog.md`). Started
2026-12-17. Read this first: it holds the status, the decisions and
their reasons, and the install procedure. Every change gets logged in
[changelog.md](changelog.md) as it happens.

## Status

**2026-12-17: Homebox v0.27.1 runs at `https://homebox.home.ledcom.fr:8443`** (LAN and
WireGuard). Install done and verified (steps 1-4): account created, registration closed.

**Photo upload broken (2026-12-17): fix in step 5, to run (Guillaume).** Every upload fails
with a 500 error, `invalid cross-device link` (see the hard-won lessons).

**Claude access through the MCP works** (verified 2026-12-17, section below): user `claude`,
read tools checked, writes not tested yet.

**Later (Guillaume):** move TLS to Let's Encrypt. Without a public name, that means DNS-01
(a Gandi token on the Pi, rejected for signaire because it can change the whole `ledcom.fr`
zone) or a public name like `homebox.ledcom.fr` with HTTP-01 over WAN 80. To decide then. Until
then, browsers warn (Caddy's local CA).

**Not done, by choice:** the test from outside the LAN (Caddy's `remote_ip` check).

## Decisions (Guillaume, 2026-12-17)

- **Same Pi as signaire.** Raspberry Pi 3 Model B Plus, Debian 13, `arm64`, 904 MiB RAM.
- **LAN and WireGuard only, no public DNS.** URL `https://homebox.home.ledcom.fr:8443`, name in
  Pi-hole only.
- **TLS from Caddy's local CA** (`tls internal`). Browsers warn, since no device trusts the
  CA. Moving to Let's Encrypt is planned for later (Status).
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

**Caddy.** One site, `homebox.home.ledcom.fr`, `tls internal`, the same LAN-only check as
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

### Step 5: temporary directory on the data filesystem (photo upload fix)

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
- **TLS:** `httpx` honours `SSL_CERT_FILE`, set to `home/homebox/caddy-root.crt`, Caddy's local
  root certificate. So this MCP trusts it, without adding it to the desktop's trust store. A
  CA certificate is public; its key (`root.key`) never leaves the Pi. The file is in the repo
  because the sandbox cannot read `~/.config`. Drop it when Homebox moves to Let's Encrypt.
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
4. **Root certificate**, from the desktop, into the repo:
   ```
   ssh -t 192.168.20.70 sudo install -m 644 /var/lib/caddy/.local/share/caddy/pki/authorities/local/root.crt /tmp/caddy-root.crt
   scp 192.168.20.70:/tmp/caddy-root.crt ~/wikimedia/notes-home/home/homebox/caddy-root.crt
   ssh -t 192.168.20.70 sudo rm /tmp/caddy-root.crt
   openssl x509 -in ~/wikimedia/notes-home/home/homebox/caddy-root.crt -noout -subject -enddate -fingerprint -sha256
   ```
   Done 2026-12-17: `CN = Caddy Local Authority - 2026 ECC Root`, valid until 2036-10-25,
   SHA-256 `0A:C4:FB:E3:2A:92:D4:8B:48:30:63:62:79:EA:3D:73:BF:E8:C4:7C:1D:C7:3B:82:BF:11:43:25:13:2A:BC:A9`.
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
           "HOMEBOX_URL": "https://homebox.home.ledcom.fr:8443",
           "SSL_CERT_FILE": "/home/gehel/wikimedia/notes-home/home/homebox/caddy-root.crt"
         }
       }
     }
   }
   ```
7. **Restart Claude Code** (new nono profile and env), approve the project MCP server
   `homebox` when asked, then `/mcp` must show it connected.

**Check (Claude):** `curl --cacert home/homebox/caddy-root.crt -s -H "Authorization:
$HOMEBOX_TOKEN" https://homebox.home.ledcom.fr:8443/api/v1/users/self`, then a read tool of the
MCP (list locations).

### On the laptop legolas

No nono and no `uv` there, and the checkout is `~/notes`. `.mcp.json` is the same; what differs
is handled by `~/.local/bin/homebox-mcp`, which on this machine is a launcher script: token
from the keyring, `SSL_CERT_FILE` to this checkout, then the real binary in the venv
`~/.local/share/homebox-mcp`.

- **Token:** an API key of the user `claude`, stored from a normal terminal, not the IDE's:
  `secret-tool store --label="homebox claude" service homebox username claude`.
- **Status:** works, verified 2026-12-17 (`list_locations` from Claude Code on legolas).

**Upgrade the MCP:** read the new release first, then
`uv tool install --force homebox-mcp==<version>` and update the pin here. On legolas:
`~/.local/share/homebox-mcp/bin/pip install homebox-mcp==<version>`.

## Inventory conventions

Decided 2026-12-17 (first inventory: the workshop parts cupboard).

- **Parts drawers: row and column are their own levels** (Guillaume, 2026-12-17). Path
  `Workshop / Parts cupboard / Drawer <n> / Row <r> / Column <c>`; a Gridfinity bin is a
  `Column` location. Rows and columns are created only when something goes in them
  (`import_csv` creates missing path levels by itself).
- **`Row 1`, `Column 3`, ... repeat across drawers, so always give the full path** to the
  MCP (`Workshop/Parts cupboard/Drawer 2/Row 1/Column 3`). The MCP refuses a name that
  matches more than one location, so a short name fails loudly instead of picking a wrong
  bin.
- **Drawers so far:** 1 = metric screws (one row per thread size), 2 = ICs, 3 = electrolytic
  capacitors. The first positions were made up by Claude (2026-12-17) and must be corrected to
  the real ones.
- **Quantity** = count in the bin.
- **Tags:** `Electronics` > `Op-amp`, `Capacitor`; `Fastener` > `Screw`. Add a child tag per
  new kind of part rather than a new top-level tag.
- **Custom fields:** `Package` (`DIP-8`, `Radial`, ...), `Rating` (capacitors: voltage, e.g.
  `50V`), `Thread` (`M3`) and `Length (mm)` for screws. The model number field holds the part
  number (`TL072`).
- **Item names:** what you would search for: `TL072 dual op-amp`,
  `Electrolytic capacitor 10µF 25V`, `Screw M3x10 socket head`.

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

- **`secret-tool search` prints the secret in clear.** Pasting its output leaks the token
  (2026-12-17: the first `homebox_token` leaked into a Claude session and had to be replaced).
  Check only the path line (setup step 2).
- **A file `sudo install`ed into `/tmp` on the Pi is root's**: `/tmp` is sticky, so the plain
  `ssh ... rm` fails ("Operation not permitted"). Remove it with `sudo` (setup step 4).

- **Homebox v0.27.1 does not start without `HBOX_AUTH_API_KEY_PEPPER`** (32 bytes or more):
  `panic: auth.api_key_pepper must be set to at least 32 bytes`, and systemd gives up after 5
  quick restarts ("Start request repeated too quickly"). The install docs do not mention it;
  the check is in `backend/app/api/main.go` (2026-12-17).
