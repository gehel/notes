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
