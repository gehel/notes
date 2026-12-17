# InvenTree

Self-hosting [InvenTree](https://inventree.org) (parts and stock inventory) on the **signaire
Raspberry Pi** (`192.168.20.70`, VLAN `services`; see `home/network/vlan.md` and the signaire
entries of `home/network/changelog.md`). Started 2026-12-17. Read this first: it holds the
status, the decisions and their reasons, and the install procedure. Every change gets logged in
[changelog.md](changelog.md) as it happens.

## Status

**2026-12-17: planned, nothing installed.** DNS done (Pi-hole). The packaged install failed
(no `arm64` package, see the changelog), so the plan is now a manual install. Step 1
done (reported, output not pasted). Step 2 done and checked. Step 3 done (reported, checked through its files in step 4). Step 4 done and verified,
memory fine at idle (swap 561 Mi used but `si`/`so` near 0). Step 5 done and verified.
**Step 6 (root certificate on the devices) deferred by Guillaume**: browsers warn until then.
Next: step 7, with `curl -k` and a click-through in the browser.

## Decisions (Guillaume, 2026-12-17)

- **Same Pi as signaire.** Raspberry Pi 3 Model B Plus, Debian 13 (trixie), `arm64`,
  Python 3.13.5, 904 MiB RAM (311 MiB available with Signaire running), 50 GB free on the SD
  card.
- **LAN and WireGuard only, no public DNS.** URL `https://inventree.home.ledcom.fr:8443`. The
  name exists only in Pi-hole (`→ 192.168.20.70`).
- **TLS from Caddy's own CA** (`tls internal`). Let's Encrypt cannot issue a certificate
  without a public name. Each device trusts Caddy's root certificate once (step 6).
- **Manual install** (Python venv from the release tag), not Docker: Docker would cost
  memory the Pi does not have. The official Debian package exists for `amd64` only.
- **SQLite. No backup for now.** The Pi is still "temporary, may crash" (signaire notes). The
  data is lost if the SD card dies.

## Design

**The router needs no change.** `users2services` already accepts TCP 8443 to `.20.70`, for
every `users` host and the WireGuard peers. The Pi's outbound HTTPS (GitHub, PyPI) and HTTP
(apt) are already open (`services2internet`, `http-outbound`). Port 80 on `.20.70` is not open
from `users`, so this site needs no HTTP→HTTPS redirect.

**Caddy, second site on 8443.** The Pi's Caddy already serves signaire on 8443 (Let's Encrypt).
The new site uses the requested host name (SNI) and gets a certificate from Caddy's local CA.
**WAN 8443 is forwarded to the Pi for signaire**, so the internet can also reach this site.
The router's dst-nat keeps the client's real source address (no masquerade on the way in), so
Caddy closes every connection that does not come from a private address
(`remote_ip private_ranges`).

**Layout** (the bare-metal layout of InvenTree's docs, with the home in `/opt`):

| Path | What |
|---|---|
| `/opt/inventree/src` | git checkout of the release tag (`1.7.7`) |
| `/opt/inventree/env` | Python venv |
| `/opt/inventree/data` | `config.yaml`, `secret_key.txt`, `oidc.pem`, `database.sqlite3`, `media/`, `static/`, `backup/` |
| `/opt/inventree/inventree.env` | every setting, as environment variables. Read by the systemd units and by the `inventree` user's `.profile` (for `invoke`) |

User and group `inventree` (system user). The `caddy` user joins the `inventree` group to
read `media/`.

**Processes.** Two systemd services, with the same commands as InvenTree's `Procfile`:
- `inventree-web`: gunicorn on **`127.0.0.1:8000`** (loopback only), `--workers 1
  --threads 4`. The default in `gunicorn.conf.py` is `2 × CPUs + 1` = 9 workers, far too many
  for 311 MiB free.
- `inventree-worker`: `manage.py qcluster` (django-q2). It runs 1 process: without a global
  cache InvenTree forces 1 (`InvenTree/setting/worker.py`).

**What Caddy serves.**
- `/static/` (and the frontend under it) is served by Django itself (WhiteNoise middleware).
- `/media/` (uploaded images and files) is not served by Django when `debug` is off. Caddy
  serves it from `/opt/inventree/data/media`, but first checks the user's session against
  InvenTree's `/auth/` endpoint (`forward_auth`), as InvenTree's nginx config does with
  `auth_request`.
- Everything else goes to gunicorn.

**Settings** (`inventree.env`, step 2):
- `INVENTREE_SITE_URL=https://inventree.home.ledcom.fr:8443` sets `ALLOWED_HOSTS` and
  `CSRF_TRUSTED_ORIGINS` (with the port, which the browser's Origin header carries).
- `INVENTREE_USE_X_FORWARDED_PROTO=true`: Django sees HTTPS through Caddy's
  `X-Forwarded-Proto`. `INVENTREE_SESSION_COOKIE_SECURE=true`. Caddy passes the `Host` header
  unchanged (`inventree.home.ledcom.fr:8443`), so Django's absolute URLs keep the port.
- `INVENTREE_PLUGINS_ENABLED=false`, to save memory. Turn it on if a plugin is needed.
- InvenTree sets no `SECURE_HSTS_*`, so no HSTS header (unlike Signaire, whose header Caddy
  strips).

**Frontend.** InvenTree's web UI is a JavaScript build. Building it needs Node.js, so it comes
ready-built from the release (`frontend-build.zip`, through `invoke frontend-download --tag`).
`invoke update` would try to fetch it by commit and fail (GitHub refuses anonymous artifact
downloads), so it runs with `--no-frontend`.

**Differences from InvenTree's bare-metal docs**
(https://docs.inventree.org/en/latest/start/install/ and `.../start/bare_prod/`, checked
2026-12-17). The steps are the docs' steps (packages, user, `git clone` into `src`, venv,
`invoke install`, `invoke update`, `invoke superuser`, gunicorn on `127.0.0.1:8000`), except:
- Home in `/opt/inventree`, not `/home/inventree`. Debian 13 creates home directories `0700`,
  and the `caddy` user must read `data/media`.
- The release tag (`--branch 1.7.7`), not the `stable` branch, so `frontend-download --tag` has
  a matching release.
- No `python3-invoke` from apt: `invoke` comes from the venv. The docs warn that Debian's
  `/usr/bin/invoke` causes "No module named 'django'".
- systemd units instead of supervisor (the docs' `contrib/deploy/supervisord.conf`): the Pi
  already runs everything under systemd, and supervisor would be one more daemon.
- The docs do not cover the frontend or the proxy. Those parts come from `tasks.py` and the
  package's nginx config (below).

Sources, read 2026-12-17 from the `stable` branch (1.7.7): `tasks.py`, `Procfile`,
`src/backend/InvenTree/gunicorn.conf.py`, `InvenTree/settings.py`, `InvenTree/config.py`,
`InvenTree/urls.py`, `InvenTree/setting/worker.py`, `contrib/packager.io/*`; docs
https://docs.inventree.org/en/stable/start/install/ and `.../start/config/`.

## Install procedure

Guillaume runs every step on the Pi and pastes the output back. Each result goes in
`changelog.md`. Steps marked "as `inventree`" run in `sudo -iu inventree`, which loads the
venv and `inventree.env` through `.profile`.

### Step 0: DNS — done 2026-12-17

Pi-hole: `inventree.home.ledcom.fr` → `192.168.20.70`. No Gandi record.

### Step 1: clean up the packaged-install attempt, install the build dependencies

```
sudo rm /etc/apt/sources.list.d/inventree.list /usr/share/keyrings/InvenTree.gpg
sudo systemctl unmask nginx
sudo apt-get update
sudo apt-get install -y python3-dev python3-pip python3-venv git gcc g++ gettext gnupg poppler-utils libpango-1.0-0 libpangoft2-1.0-0 libjpeg-dev webp
systemctl is-enabled nginx; dpkg -l nginx 2>/dev/null | tail -1
```
Expected: `nginx` is not installed (it was never installed: the mask said "Unit nginx.service
does not exist"), so the last line prints only a `not-found`-style answer.

### Step 2: user, source, venv, settings

```
sudo adduser --system --group --home /opt/inventree --shell /bin/bash inventree
sudo chmod 750 /opt/inventree
sudo -u inventree git clone --branch 1.7.7 --depth 1 https://github.com/inventree/InvenTree.git /opt/inventree/src
sudo -u inventree python3 -m venv /opt/inventree/env
sudo -u inventree mkdir -p -m 750 /opt/inventree/data
sudo -u inventree tee /opt/inventree/inventree.env >/dev/null <<'ENV'
INVENTREE_CONFIG_FILE=/opt/inventree/data/config.yaml
INVENTREE_SECRET_KEY_FILE=/opt/inventree/data/secret_key.txt
INVENTREE_OIDC_PRIVATE_KEY_FILE=/opt/inventree/data/oidc.pem
INVENTREE_DB_ENGINE=sqlite3
INVENTREE_DB_NAME=/opt/inventree/data/database.sqlite3
INVENTREE_MEDIA_ROOT=/opt/inventree/data/media
INVENTREE_STATIC_ROOT=/opt/inventree/data/static
INVENTREE_BACKUP_DIR=/opt/inventree/data/backup
INVENTREE_SITE_URL=https://inventree.home.ledcom.fr:8443
INVENTREE_USE_X_FORWARDED_PROTO=true
INVENTREE_SESSION_COOKIE_SECURE=true
INVENTREE_PLUGINS_ENABLED=false
INVENTREE_DEBUG=false
INVENTREE_TIMEZONE=Europe/Zurich
ENV
sudo chmod 640 /opt/inventree/inventree.env
sudo -u inventree tee /opt/inventree/.profile >/dev/null <<'PROFILE'
set -a; . /opt/inventree/inventree.env; set +a
. /opt/inventree/env/bin/activate
cd /opt/inventree/src
PROFILE
sudo -u inventree git -C /opt/inventree/src describe --tags
```
Expected: `1.7.7`.

### Step 3: Python packages, frontend, database (as `inventree`, takes a long time on a Pi 3)

```
sudo -iu inventree
pip install --upgrade pip invoke wheel
invoke install
invoke frontend-download --tag 1.7.7
invoke update --skip-backup --no-frontend
invoke superuser
exit
```
`invoke install` compiles any package that has no `aarch64` wheel for Python 3.13: if it fails,
paste the end of the output. `invoke superuser` asks for the admin user name, email and
password.

### Step 4: systemd services

```
sudo tee /etc/systemd/system/inventree-web.service >/dev/null <<'UNIT'
[Unit]
Description=InvenTree web server (gunicorn)
After=network.target

[Service]
User=inventree
Group=inventree
EnvironmentFile=/opt/inventree/inventree.env
WorkingDirectory=/opt/inventree/src/src/backend/InvenTree
ExecStart=/opt/inventree/env/bin/gunicorn -c gunicorn.conf.py InvenTree.wsgi -b 127.0.0.1:8000 --workers 1 --threads 4
Restart=on-failure

[Install]
WantedBy=multi-user.target
UNIT
sudo tee /etc/systemd/system/inventree-worker.service >/dev/null <<'UNIT'
[Unit]
Description=InvenTree background worker (django-q2)
After=network.target

[Service]
User=inventree
Group=inventree
EnvironmentFile=/opt/inventree/inventree.env
WorkingDirectory=/opt/inventree/src/src/backend/InvenTree
ExecStart=/opt/inventree/env/bin/python manage.py qcluster
Restart=on-failure

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now inventree-web inventree-worker
sleep 90
systemctl --no-pager status inventree-web inventree-worker | grep -E '●|Active|Memory'
sudo ss -tlnp | grep -E ':(80|8000|8080|8443)\b'
curl -sI -H 'Host: inventree.home.ledcom.fr:8443' -H 'X-Forwarded-Proto: https' http://127.0.0.1:8000/ | head -5
free -h
```
Expected: both `active (running)`; `gunicorn` on `127.0.0.1:8000`, `java` still on
`127.0.0.1:8080`, `caddy` on 80 and 8443; a `200` or `302` from gunicorn. Watch `free -h`: if
`available` is close to 0 and swap keeps filling, Signaire and InvenTree are too much for this
Pi.

### Step 5: Caddy site

Appends one site to the existing Caddyfile (signaire's sites stay as they are). `route` keeps
the directives in the written order, so the LAN check runs first.
```
sudo usermod -aG inventree caddy
sudo cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.before-inventree
sudo tee -a /etc/caddy/Caddyfile >/dev/null <<'CADDY'

inventree.home.ledcom.fr {
	tls internal
	route {
		@outside not remote_ip private_ranges
		abort @outside
		handle /media/* {
			forward_auth 127.0.0.1:8000 {
				uri /auth/
			}
			header Content-Disposition attachment
			root * /opt/inventree/data
			file_server
		}
		reverse_proxy 127.0.0.1:8000
	}
}
CADDY
sudo caddy fmt --overwrite /etc/caddy/Caddyfile
sudo caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
sudo systemctl restart caddy
sleep 10
sudo journalctl -u caddy --since "-2 min" --no-pager | grep -iE 'inventree|internal|error'
sudo -u caddy ls /opt/inventree/data
sudo ls -l /var/lib/caddy/.local/share/caddy/pki/authorities/local/
```
`restart`, not `reload`: the new group of the `caddy` user only applies to a new process.
Expected: no error; `ls` as `caddy` works (group access); the local CA directory holds
`root.crt`. A log line saying Caddy could not install its root in the Pi's trust store is
harmless: Caddy runs without root rights, and only the clients need the root.

### Step 6: trust Caddy's root certificate on each device

Root certificate: `/var/lib/caddy/.local/share/caddy/pki/authorities/local/root.crt` on the Pi.
It is valid 10 years. Caddy renews the intermediate and the site certificates by itself. Copy it
to the desktop. Only `caddy` can read it on the Pi (mode `600`), and `sudo` needs a terminal for
its password, hence the copy to `/tmp` first. The certificate is public; `root.key` never
leaves the Pi.
```
ssh -t 192.168.20.70 sudo install -m 644 /var/lib/caddy/.local/share/caddy/pki/authorities/local/root.crt /tmp/caddy-root.crt
scp 192.168.20.70:/tmp/caddy-root.crt ~/caddy-signaire-root.crt
ssh 192.168.20.70 rm /tmp/caddy-root.crt
openssl x509 -in ~/caddy-signaire-root.crt -noout -subject -enddate -fingerprint -sha256
```
- **Desktop (Linux):** `sudo cp ~/caddy-signaire-root.crt /usr/local/share/ca-certificates/ &&
  sudo update-ca-certificates`. Firefox does not use the system store by default: Settings →
  Privacy & Security → Certificates → View Certificates → Authorities → Import.
- **iPhone:** send the file over AirDrop or by mail, install the profile (Settings → Profile
  Downloaded), then Settings → General → About → Certificate Trust Settings → turn on full
  trust for it.
- **Android:** Settings → Security → Encryption & credentials → Install a certificate → CA
  certificate. Chrome trusts user CAs.

Compare the SHA-256 fingerprint on each device with the one `openssl` prints. Anyone who holds
the CA's private key (on the Pi only) can sign a certificate for **any** site, and every device
that trusts this root accepts it. That is the cost of a local CA.

### Step 7: checks

From the desktop, after step 6:
```
curl -sI https://inventree.home.ledcom.fr:8443/ | grep -iE '^HTTP|^location|strict-transport'
curl -sI https://signaire.ledcom.fr:8443/ | head -1
```
Expected: `200` or a redirect within `https://inventree.home.ledcom.fr:8443/`, with no
`strict-transport-security`; signaire still `200`.

In a browser: log in as the admin of step 3, upload a part image and open it (checks `/media/`
through `forward_auth`). Log out and open the image URL again: it must answer `403`.

From the phone **on WireGuard**: the site opens. From the phone on mobile data **without**
WireGuard, the name does not resolve (no public DNS). That is the first layer. The Caddy
`remote_ip` check is the second, and is tested from outside with the WAN address:
`curl -skI --resolve inventree.home.ledcom.fr:8443:<WAN address> https://inventree.home.ledcom.fr:8443/`
must fail (connection closed), while the same command for `signaire.ledcom.fr` answers.

## Operations

- Logs: `journalctl -u inventree-web -u inventree-worker`, `journalctl -u caddy`.
- Restart: `sudo systemctl restart inventree-web inventree-worker`.
- Upgrade to tag `X` (read InvenTree's release notes first; versions before 1.0 need extra
  steps, which do not apply here):
  ```
  sudo systemctl stop inventree-web inventree-worker
  sudo -iu inventree
  git fetch --depth 1 origin tag X && git checkout X
  invoke frontend-download --tag X
  invoke update --no-frontend
  exit
  sudo systemctl start inventree-web inventree-worker
  ```
  `invoke update` takes a backup into `data/backup` first, on the same SD card.
- Undo: stop and disable both services, remove the units, the Caddy site (or restore
  `Caddyfile.before-inventree`), `sudo gpasswd -d caddy inventree`,
  `sudo deluser --remove-home inventree`, and the Pi-hole record. Remove Caddy's root from the
  devices if signaire does not use it (it does not: signaire uses Let's Encrypt).

## Hard-won lessons

- **The official Debian package (packager.io) is `amd64` only**, even though `.pkgr.yml`
  targets Debian 13. On the Pi, `apt-get update` says the repository "doesn't support
  architecture 'arm64'". The GitHub release ships `amd64` `.deb` files only (2026-12-17,
  1.7.7). The Docker images are `linux/amd64,linux/arm64`.
