# Homebox changelog

Newest entries at the bottom. Every change gets logged here as it happens.

## Planned on the signaire Pi, replacing InvenTree (2026-12-17)

**Request** (Guillaume): remove InvenTree ("too complex for my use case") and try Homebox
instead.

**Checked from the sandbox:** `sysadminsmedia/homebox` latest release v0.27.1
(2026-10-23) ships `homebox_Linux_arm64.tar.gz` (36 MB) and `checksums.txt`. Settings read
from the v0.27.1 sources (`conf.go`, `conf_database.go`, `setup.go`) and docs (storage, proxy).

**Plan** in `README.md`: step 0 removes InvenTree (services, user and `/opt/inventree`, Caddy
site, `caddy` out of the group); then the binary, a `homebox` system user, one systemd unit on
`127.0.0.1:7745`, a Caddy site `homebox.home.ledcom.fr` on 8443 with the same local CA and
LAN-only check, and registration closed after the first account. No router change. Not tested
yet.
