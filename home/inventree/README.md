# InvenTree

Self-hosting [InvenTree](https://inventree.org) (parts and stock inventory) on the **signaire
Raspberry Pi** (`192.168.20.70`, VLAN `services`; see `home/network/vlan.md` and the signaire
entries of `home/network/changelog.md`). Started 2026-12-17. Read this first: it holds the
status, the decisions and their reasons, and the install procedure. Every change gets logged in
[changelog.md](changelog.md) as it happens.

## Status

**2026-12-17: planned, nothing installed.** Next: step 0 (DNS), then step 1 on the Pi.

## Decisions (Guillaume, 2026-12-17)

- **Same Pi as signaire.** Raspberry Pi 3 Model B Plus, Debian 13 (trixie), `arm64`,
  Python 3.13.5, 904 MiB RAM (311 MiB available with Signaire running), 50 GB free on the SD
  card.
- **LAN only.** No access from the internet. The WireGuard phones are on the LAN too
  (`192.168.50.0/24`).
- **SQLite.** This is the package's default, so it needs no setting.
- **No backup for now.** The Pi is still "temporary, may crash" (signaire notes). The data is
  lost if the SD card dies.
- **Install with the official Debian package** (packager.io), not Docker and not a manual install.
  InvenTree supports Debian 13 (`.pkgr.yml` targets `debian-13`).

## Design

**URL: `https://inventree.ledcom.fr:8443`.** The Pi's Caddy already serves signaire on 8443. It
adds a second site for this name and picks the site from the requested host name (SNI). So the
**router needs no change:**
- `users2services` already accepts TCP 8443 to `.20.70`, for every `users` host and the
  WireGuard peers.
- WAN 80 already goes to the Pi (`signaire - ACME HTTP-01 (80)`). So Caddy gets a Let's
  Encrypt certificate for the new name with HTTP-01, like signaire. This needs a **public**
  A record. The name becomes public, but the service does not.
- The Pi's outbound HTTPS (packager.io, PyPI) and HTTP (apt) are already open
  (`services2internet`, `http-outbound`).

**LAN only, enforced in Caddy.** WAN 8443 is forwarded to the Pi for signaire, so the internet
also reaches the `inventree.ledcom.fr` site. The router's dst-nat keeps the client's real source
address (no masquerade on the way in), so Caddy closes every connection that does not come from
a private address (`remote_ip private_ranges`).

**No nginx.** The package depends on `nginx`. Its install script writes
`/etc/nginx/sites-enabled/inventree.conf` (`listen 80`) and starts nginx on every install and
upgrade. Port 80 belongs to Caddy, so the nginx start would fail. Worse, the `nginx` package's
own postinst would fail and leave apt in an error state. So **nginx is masked before the
install**: the package is installed but never runs. Caddy does nginx's work:
- `/` goes to gunicorn on `127.0.0.1:6000`. The package runs gunicorn with
  `-b 0.0.0.0:$PORT`, so it also listens on the LAN address. Only `mgmt` hosts can reach that
  port (the firewall allows nothing else to `.20.70` but 8443).
- `/static/` is served by Django itself (WhiteNoise middleware), so Caddy needs nothing.
- `/media/` (uploaded images and files) is not served by Django when `debug` is off. Caddy
  serves it from `/opt/inventree/data/media`, but first checks the user's session against
  InvenTree's `/auth/` endpoint (`forward_auth`), as the package's nginx config does with
  `auth_request`.

**Memory.** By default gunicorn starts `2 × CPUs + 1` = 9 workers (`gunicorn.conf.py`),
far too many for 311 MiB free. `GUNICORN_CMD_ARGS="--workers 1 --threads 4"` overrides the
config file. The background worker (django-q2) runs 1 process: without a global cache
InvenTree forces 1 (`InvenTree/setting/worker.py`).

**Reverse-proxy settings.** The site URL `https://inventree.ledcom.fr:8443` sets
`ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` (with the port, which the Origin header carries).
`INVENTREE_USE_X_FORWARDED_PROTO=true`, so Django sees HTTPS through Caddy's
`X-Forwarded-Proto`. `INVENTREE_SESSION_COOKIE_SECURE=true`. Caddy sends the `Host` header
unchanged (`inventree.ledcom.fr:8443`), so Django's absolute URLs keep the port.

Sources, read 2026-12-17 from the `stable` branch (version 1.7.7): `.pkgr.yml`,
`contrib/packager.io/{postinstall,functions}.sh`, `contrib/packager.io/nginx.prod.conf`,
`contrib/install.sh`, `Procfile`, `src/backend/InvenTree/gunicorn.conf.py`,
`InvenTree/settings.py`, `InvenTree/urls.py`; https://docs.inventree.org/en/stable/start/installer/
and `.../start/config/`.

## Install procedure

Guillaume runs every step and pastes the output back. Each result goes in `changelog.md`.

### Step 0: DNS (Guillaume)

- Gandi: A record `inventree.ledcom.fr` with the same address as `signaire.ledcom.fr`.
- Pi-hole: local DNS record `inventree.ledcom.fr` → `192.168.20.70`.

Check from the desktop:
```
dig +short inventree.ledcom.fr @1.1.1.1
dig +short inventree.ledcom.fr @192.168.20.40
```
Expected: the WAN address, then `192.168.20.70`.

### Step 1: mask nginx, add the repository (on the Pi)

```
sudo systemctl mask nginx
curl -fsSL https://go.packager.io/srv/deb/inventree/InvenTree/gpg-key.gpg | sudo tee /usr/share/keyrings/InvenTree.gpg >/dev/null
curl -fsSL https://go.packager.io/srv/inventree/InvenTree/stable/installer/debian/13.list | sudo tee /etc/apt/sources.list.d/inventree.list
sudo apt-get update
apt-cache policy inventree
```
Expected: `apt-cache policy` shows a candidate version (1.7.x). **If it shows `Candidate:
(none)`, packager.io has no `arm64` build:** stop there. Do not try `install.sh`, because it does
the same thing.

### Step 2: install the package (on the Pi, takes a long time on a Pi 3)

`env` puts the variables in apt's environment, where the package's postinstall script reads
them. `SETUP_NO_CALLS=true` stops the script from asking `checkip.amazonaws.com` for the public
address.
```
sudo env SETUP_NO_CALLS=true INVENTREE_SITE_URL=https://inventree.ledcom.fr:8443 apt-get install -y inventree
```
Expected: it ends with the `POI16` banner and the admin user data (user `admin`, with a
generated password, also saved in `/etc/inventree/admin_password.txt`). A failed `start nginx`
line earlier in the output is expected (nginx is masked).

### Step 3: settings for the Pi and for Caddy (on the Pi)

```
sudo inventree config:set GUNICORN_CMD_ARGS="--workers 1 --threads 4"
sudo inventree config:set INVENTREE_USE_X_FORWARDED_PROTO=true
sudo inventree config:set INVENTREE_SESSION_COOKIE_SECURE=true
sudo inventree config:get INVENTREE_SITE_URL
sudo inventree config:get GUNICORN_CMD_ARGS
sudo inventree restart
sleep 60
systemctl --no-pager status 'inventree*' | grep -E '●|Active'
sudo ss -tlnp | grep -E ':(80|6000|8080|8443)\b'
curl -sI -H 'Host: inventree.ledcom.fr:8443' -H 'X-Forwarded-Proto: https' http://127.0.0.1:6000/ | head -5
free -h
```
Expected: the site URL `https://inventree.ledcom.fr:8443`; `gunicorn` on `0.0.0.0:6000`; `java`
still on `127.0.0.1:8080`, `caddy` on 80 and 8443, no nginx; a `200` or `302` from gunicorn.
Check `free -h` for how much memory is left: if `available` is close to 0 and swap fills,
Signaire and InvenTree are too much for this Pi.

### Step 4: Caddy site (on the Pi)

Appends two sites to the existing Caddyfile (signaire's sites stay as they are). `route` keeps
the directives in the written order, so the LAN check runs first.
```
sudo cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.before-inventree
sudo tee -a /etc/caddy/Caddyfile >/dev/null <<'CADDY'

inventree.ledcom.fr {
	tls {
		issuer acme {
			disable_tlsalpn_challenge
		}
	}
	route {
		@outside not remote_ip private_ranges
		abort @outside
		handle /media/* {
			forward_auth 127.0.0.1:6000 {
				uri /auth/
			}
			header Content-Disposition attachment
			root * /opt/inventree/data
			file_server
		}
		reverse_proxy 127.0.0.1:6000
	}
}

http://inventree.ledcom.fr {
	redir https://inventree.ledcom.fr:8443{uri}
}
CADDY
sudo caddy fmt --overwrite /etc/caddy/Caddyfile
sudo caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
sudo systemctl reload caddy
sleep 30
sudo journalctl -u caddy --since "-5 min" --no-pager | grep -iE 'inventree|obtained|error'
namei -l /opt/inventree/data/media
```
Expected: `certificate obtained successfully` for `inventree.ledcom.fr`. In `namei`, every
directory is readable and searchable by others (`r-x` in the last triplet), so the `caddy` user
can read media. The `media` directory can still be missing before the first upload.

The explicit `http://` site is the signaire lesson: Caddy's automatic HTTP→HTTPS redirect drops
the `:8443` and sends browsers to WAN 443 (HA). InvenTree's `settings.py` sets no
`SECURE_HSTS_*`, so Django sends no HSTS header and no `header_down` is needed (unlike Signaire).
Step 5 checks this.

### Step 5: checks

From the desktop:
```
curl -sI https://inventree.ledcom.fr:8443/ | grep -iE '^HTTP|^location|strict-transport'
curl -sI http://inventree.ledcom.fr/ | grep -iE '^HTTP|^location'
curl -sI https://signaire.ledcom.fr:8443/ | head -1
```
Expected: `200` (or a redirect to `https://inventree.ledcom.fr:8443/...`) with no
`strict-transport-security`; `302` to `https://inventree.ledcom.fr:8443/`; signaire still `200`.

Then in a browser: log in as `admin` (password from step 2), change the password, upload a
part image and open it (checks `/media/` through `forward_auth`). Log out and open the image URL
again: it must answer `403`.

From the phone on mobile data, **without** WireGuard: `https://inventree.ledcom.fr:8443` must
fail (connection closed). `https://signaire.ledcom.fr:8443` must still work.

## Operations

- Logs: `sudo inventree logs --tail`, `journalctl -u caddy`.
- Restart: `sudo inventree restart`.
- Upgrade: `sudo apt-get update && sudo apt-get install --only-upgrade inventree`. nginx stays
  masked, so the script's nginx config file is rewritten but never loaded. The site URL and the
  settings of step 3 are stored by `inventree config` and are kept.
- Undo: `sudo apt-get purge inventree`, remove the two sites from the Caddyfile (or restore
  `Caddyfile.before-inventree`), `sudo systemctl unmask nginx && sudo apt-get purge nginx`, and
  remove the DNS records.

## Hard-won lessons

(none yet)
