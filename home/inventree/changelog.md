# InvenTree changelog

Newest entries at the bottom. Every change gets logged here as it happens.

## Planned on the signaire Pi (2026-12-17)

**Request** (Guillaume): install InvenTree on the signaire Raspberry Pi.

**Pi state** (Guillaume, on the Pi): Raspberry Pi 3 Model B Plus Rev 1.3, `arm64`/`aarch64`,
Debian 13 (trixie), Python 3.13.5. `free -h`: 904 Mi total, 593 Mi used, 311 Mi available,
swap 903 Mi (6.6 Mi used). `/`: 57 G, 50 G free. `signaire.service` active since
2026-12-08 17:21:40.

**Decided** (Guillaume): LAN only, SQLite, no backup for now.

**Plan** in `README.md` (design and steps 0-5). In short: the official Debian package, nginx
masked before the install because port 80 belongs to Caddy, a second Caddy site
`inventree.ledcom.fr` on 8443 that closes non-private sources, gunicorn reduced to 1 worker.
The router needs no change. Read from InvenTree's `stable` sources (1.7.7), not tested yet.
**Not checked:** whether packager.io publishes an `arm64` build for Debian 13 (step 1's
`apt-cache policy` tells). The sandbox cannot reach packager.io.

## Packaged install fails on `arm64`; plan changed to a manual install with Caddy's CA (2026-12-17)

**DNS** (Guillaume): no public record, LAN and WireGuard only. Pi-hole local record
`inventree.home.ledcom.fr`; `dig +short inventree.home.ledcom.fr @192.168.20.40` ->
`192.168.20.70`. So the name is `inventree.home.ledcom.fr`, not `inventree.ledcom.fr`.

**Step 1 of the packaged plan** (Guillaume, on the Pi):
- `systemctl mask nginx`: "Unit nginx.service does not exist, proceeding anyway", symlink
  `/etc/systemd/system/nginx.service` -> `/dev/null` created. nginx is not installed.
- `/etc/apt/sources.list.d/inventree.list`:
  `deb [signed-by=/usr/share/keyrings/InvenTree.gpg] https://go.packager.io/srv/deb/inventree/InvenTree/stable/debian/ 13 main`.
- `apt-get update`: "Skipping acquire of configured file 'main/binary-arm64/Packages' as
  repository ... doesn't support architecture 'arm64'" (same for `armhf`).
  `apt-cache policy inventree`: "Unable to locate package inventree".
- Confirmed from the sandbox: the 1.7.7 GitHub release ships only `amd64` `.deb` files, plus
  `frontend-build.zip`. InvenTree's `docker.yaml` builds `linux/amd64,linux/arm64`.

**Decided** (Guillaume): **manual install** (venv from the tag, ready-built frontend, two
systemd units), not Docker. **TLS from Caddy's local CA** (`tls internal`) on 8443, not plain
HTTP on a new port. Still no router change.

**Plan** rewritten in `README.md` (steps 1-7). Step 1 removes the packager.io repository and the
nginx mask. Without public DNS, the Let's Encrypt part of the first plan is gone. So is the
explicit `http://` redirect site: port 80 on `.20.70` is not open from `users`.

## Step 1 done (2026-12-17)

Guillaume reported step 1 of `README.md` done: the packager.io repository and key removed,
the nginx mask removed, the build packages installed. **Output not pasted**, so the result is
as reported. Not seen: the `apt-get install` result and the last check (nginx not installed).
Step 3's `invoke install` uses these packages, so a missing one shows up there.

## Step 2 done (2026-12-17)

Guillaume, on the Pi (pasted output):
- `git clone --branch 1.7.7 --depth 1`: 2642 objects, 60.75 MiB, HEAD detached at
  `49b7e8e7e005035307ce2aa4876d49f9483a3656`. That is the commit in the 1.7.7 release's `.deb`
  names (`...49b7e8e...`). `git describe --tags` -> `1.7.7`.
- `inventree.env` written with the 14 settings of the README, mode `640`.
- **Not certain: `/opt/inventree/.profile`.** In the paste, the `.profile` heredoc is missing and
  its end marker sits glued to the `git describe` line (`... describe --tags'PROFILE'`). The
  terminal copy may have mangled it, or the file may be missing or wrong. To check with
  `sudo cat /opt/inventree/.profile` before step 3: step 3 needs it to load the venv and the
  settings.

**`.profile` verified** (Guillaume, `sudo cat /opt/inventree/.profile`): the 3 lines of the
README, exactly. So the paste glitch was in the terminal copy only. Step 2 is complete.

## Step 3 done (2026-12-17)

Guillaume reported step 3 done: `pip install invoke`, `invoke install`,
`invoke frontend-download --tag 1.7.7`, `invoke update --skip-backup --no-frontend`,
`invoke superuser`. **Output not pasted**, so the result is as reported. Not seen: the
`which`/`echo` check, whether `invoke install` compiled anything, the frontend download, the
migrations, the static collection. Step 4's `curl` to gunicorn and the browser login of step 7
check the result: a missing frontend or failed migration shows up there.

## Step 4 done and verified (2026-12-17 ~11:27)

Guillaume, on the Pi (pasted output):
- `inventree-web` and `inventree-worker` enabled, both `active (running)` since 11:25:54.
- `ss -tlnp`: `gunicorn` (2 processes, master and the one worker) on `127.0.0.1:8000` only;
  `caddy` on `*:80` and `*:8443`; `java` (Signaire) still on `[::ffff:127.0.0.1]:8080`.
- `curl` to `127.0.0.1:8000` with `Host: inventree.home.ledcom.fr:8443` -> `HTTP/1.1 302 Found`,
  `Server: gunicorn`. So the host is allowed (a bad `ALLOWED_HOSTS` gives `400`).
- Step 3 checked through its files: `data/` holds `config.yaml`, `secret_key.txt`, `oidc.pem`,
  `plugins.txt`, `database.sqlite3` (2 MB at 11:23, with `-wal`/`-shm`, so migrated),
  `media/`, `static/`, `backup/`. `static/web/` holds the frontend (`index.html`, `assets/`,
  pre-compressed `.br`/`.gz`). So the frontend download and the static collection worked.
- **Memory:** `free -h`: 748 Mi used, 156 Mi available (311 Mi before InvenTree), **swap 549 Mi
  used** of 903 Mi (6.6 Mi before). Part of that may be left over from step 3's `pip` and
  `invoke` runs. Swap in use is not a problem by itself; constant swapping in and out is. To
  check with `vmstat 5 6` once things are idle (`si`/`so` columns near 0).

**Memory checked at idle** (Guillaume, `vmstat 5 6`): swap 561 Mi used, free 46 Mi, cache
209 Mi. `si` 0-10 and `so` 0-1 (KiB/s), CPU 99-100 % idle, `wa` 0. So the swapped pages are
idle ones (left over from step 3, or unused parts of the JVM and Python processes). The Pi is
not thrashing. To check again under load (logins, uploads, Signaire in use): `si`/`so` that
stay in the hundreds would mean the Pi is too small for both.

## Step 5 done and verified (2026-12-17 ~11:30)

Guillaume, on the Pi (pasted output):
- `caddy` added to the group `inventree`; Caddyfile saved as `Caddyfile.before-inventree`;
  the `inventree.home.ledcom.fr` site appended; `caddy validate` -> `Valid configuration`.
- Restart at 11:30:25. `pki.ca.local`: "failed to install root certificate ... failed to
  execute sudo": expected, Caddy runs without root rights (see the README).
- Automatic TLS for `inventree.home.ledcom.fr` and `signaire.ledcom.fr`;
  `certificate obtained successfully` for `inventree.home.ledcom.fr` at once (local CA). The
  OCSP stapling warnings are the same harmless ones as for signaire.
- `sudo -u caddy ls /opt/inventree/data` lists the directory: the group access works.
- Local CA directory: `root.crt`, `root.key`, `intermediate.crt`, `intermediate.key`, all
  `-rw------- caddy caddy`. The keys are readable by `caddy` only.

**Seen, not changed:** the validate output shows `enabling automatic HTTP->HTTPS redirects`
for `srv1`. So on port 80, `http://inventree.home.ledcom.fr` redirects to
`https://inventree.home.ledcom.fr/` without `:8443`, where nothing listens on the Pi. Only
`mgmt` hosts reach port 80 on `.20.70`, and the redirect leads to "connection refused", not to
another service (unlike signaire's case, where 443 was HA). Accepted: use the full
`https://...:8443` URL.

**Step 6 changed** in the README: `ssh host sudo cat ... > file` fails, because `sudo` asks
for a password with no terminal. Now: copy the root certificate to `/tmp` with mode `644` on
the Pi (`ssh -t`), then `scp` it.

## Step 6 deferred (Guillaume, 2026-12-17)

Caddy's root certificate is not installed on any device for now. Until it is, browsers warn on
`https://inventree.home.ledcom.fr:8443` (click through), and `curl` needs `-k`. Step 7 runs that
way.

## Step 7: InvenTree works on the LAN (2026-12-17)

Guillaume, from the desktop (pasted output):
- `curl -skI https://inventree.home.ledcom.fr:8443/` -> `HTTP/2 302`,
  `location: /accounts/login/?next=/` (relative, so it stays on the host and port of the
  request), no `strict-transport-security`.
- `curl -sI https://signaire.ledcom.fr:8443/` -> `HTTP/2 200`: signaire is unaffected by the
  second site.
- Browser: "browser works" (Guillaume).

**Still open:**
- Not reported: the `/media/` check (image upload, opening it, `403` after logout). It is the
  only test of the Caddy `forward_auth` block.
- Not done: the test from outside the LAN (Caddy's `remote_ip` check). Until then the site's
  closure to the internet rests on no public DNS name plus an untested Caddy rule.
- Step 6 (root certificate on the devices), deferred.

## Retired, removal planned (2026-12-17)

Guillaume: InvenTree is too complex for the use case; remove it and try Homebox. The removal
procedure is step 0 of `home/homebox/README.md`. Not run yet. The open items of step 7 are
dropped.

## Removed from the Pi (2026-12-17 ~15:21)

Step 0 of `home/homebox/README.md`, verified: units disabled and removed, `caddy` out of the
`inventree` group, user `inventree` and `/opt/inventree` deleted (`id: 'inventree': no such
user`), Caddyfile back to signaire only (`Caddyfile.with-inventree` kept on the Pi), nothing on
port 8000. Available memory back to 544 Mi. Details in `home/homebox/changelog.md`.
