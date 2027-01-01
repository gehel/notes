# WireGuard road-warrior VPN

**Status: applied and verified end-to-end, 2026-09-22.** Working road-warrior tunnel for
Guillaume's Android phone (`MrG Galaxy S24`). **x1 (work laptop) added and verified
2026-10-30**, see "x1" below. **France's iPhone added and verified 2026-12-09**, see
"France's iPhone" below. Full history and verifying evidence in
[changelog.md](changelog.md); `scripts/wireguard-road-warrior.rsc` has been deleted per this
repo's one-shot-script convention.

**Moved to the RB5009 (`router`) on 2026-10-20** with the same private key, listen port, peer
and firewall rules, so the phone needed no change. Verified after the cutover: from mobile data
the tunnel connects and reaches `192.168.10.2` (`changelog.md`, Phase 3 check 9). The Internet-Box
DMZ now points at `192.168.1.103`. The text below keeps the old name mikrotik1.

## Decisions

Recorded so they are not re-litigated:

| Decision | Choice |
|---|---|
| Tunnel scope | **Full tunnel** — all phone traffic, including general internet browsing, routes through home. Deliberate: benefits from Pi-hole ad-blocking and makes the phone appear to originate from the home IP on untrusted networks. |
| LAN-side access | **Same as `vlan-users`** — the phone gets exactly the access a `vlan-users` host has, nothing more, nothing less. Reuses the existing `users2internet`/`users2services`/`users2iot` jump chains from [firewall.md](firewall.md) via new `in-interface=wireguard1` dispatch rules in `chain=forward` — no separate policy to write or maintain. **Extended 2026-09-28** with a fourth dispatch, `wireguard2users` (see [firewall.md](firewall.md#mikrotik1--jump-chains-phase-5-reorg)), needed once the phone was added to the `mgmt` address-list — reaching mikrotik2/mikrotik3's own management requires an actual forwarded path to `vlan-users`, which the original three dispatches never provided (mikrotik1's own management already worked over the tunnel via `chain=input`, interface-blind). |
| Endpoint | **`home.ledcom.fr`** (Guillaume's call, 2026-09-22). Originally designed against mikrotik1's MikroTik Cloud DDNS hostname instead, specifically to route around `config-review.md` finding 25 (nothing kept `home.ledcom.fr` current, so it had gone silently stale twice) — but `/ip/cloud`'s `dns-name` came back **empty** when the script ran, so that hostname isn't actually usable as-is anyway. Finding 25 is now understood to be fixed by the Home Assistant Let's Encrypt add-on's Gandi DDNS update (a previously-expired API key, renewed 2026-09-22) — see `config-review.md` finding 25 and `changelog.md`'s 2026-09-11 entry, which will need a correction once that mechanism is fully confirmed and documented. **x1 uses `vpn.ledcom.fr` instead** (Guillaume's call, 2026-10-30): a **plain A record at Gandi, `178.198.149.142`, kept by hand** (no updater yet, see `config-review.md` finding 25). Pi-hole has a local record `home.ledcom.fr` → `192.168.20.60` (HA, split horizon), and NetworkManager looks the endpoint up again after activation, from inside the tunnel, so with `home.ledcom.fr` x1 ends up sending to HA's LAN address over the internet. A CNAME to `home.ledcom.fr` was tried first and fails the same way, now and then: when its TTL has expired, Pi-hole serves the stale answer and fills in the CNAME's target from its local record. The phone's app resolves once, at tunnel start, so the phone stays on `home.ledcom.fr`. **If the home address changes, update `vpn` at Gandi by hand.** |
| IPv6 | **Not tunneled yet** — see Known gap below. |

## Design

| Item | Value |
|---|---|
| Interface | `wireguard1` on the router (mikrotik1 until 2026-10-20) |
| Listen port | UDP 51820 (WireGuard default — left as-is; it doesn't respond to unauthenticated probes either way, so port obscurity buys little. Easy to bump later.) |
| Tunnel subnet | `192.168.50.0/24` — not a VLAN, no bridge/tag; a standalone L3 interface like the router's other addresses. Free: `vlan.md` only uses the `.10`/`.20`/`.30` third octet. |
| Router tunnel address | `192.168.50.1/24` |
| Phone tunnel address | `192.168.50.2/32` |
| x1 (laptop) tunnel address | `192.168.50.3/32`, router peer `peer2`, endpoint `vpn.ledcom.fr` (see "x1" below) |
| France's iPhone tunnel address | `192.168.50.4/32`, router peer `peer3`, endpoint `vpn.ledcom.fr`, **not in `mgmt`** (see "France's iPhone" below) |
| legolas (laptop) tunnel address | `192.168.50.5/32`, router peer `peer4`, endpoint `vpn.ledcom.fr` (see "legolas" below) |
| Persistent keepalive | 25s on the phone (it is usually behind carrier-grade NAT). Phone side only since 2026-10-28: the router's `peer1` has no keepalive and `responder=yes`, so it never starts a handshake (`config-review.md` finding 42) |
| NAT | **None needed.** The existing `chain=srcnat action=masquerade out-interface-list=WAN` rule (`firewall.md`'s NAT table, rule 0) has no source restriction, so `wireguard1`-sourced traffic already gets masqueraded on its way out. |
| `chain=input` | One new accept, `protocol=udp dst-port=51820 in-interface-list=WAN connection-state=new`, placed **before** rule 6 (`defconf: drop all from WAN`) — anything after that rule never sees WAN-sourced packets at all. |
| `chain=forward` dispatch | Three new jump rules, `in-interface=wireguard1` -> the existing `users2internet`/`users2services`/`users2iot` targets, placed before rule 36 (`Drop all other forward traffic`) |

## Known gap: IPv6

`AllowedIPs` on the phone is IPv4-only (`0.0.0.0/0`). The phone's own IPv6 internet traffic
will **not** route over the tunnel — it goes out directly over whatever network the phone is
on, bypassing both Pi-hole and the home-IP-masking intent for anything reached over IPv6.
Two ways to close this later, not scoped yet:
- Disable IPv6 on the phone while the VPN is active (simplest, phone-side only).
- Extend `AllowedIPs` to `::/0` and build the matching IPv6 side: a delegated `/64` for the
  tunnel, NAT66, and a `wireguard1`-sourced dispatch into the IPv6 jump chains in
  [firewall.md](firewall.md#mikrotik1--ipv6-firewall). Meaningfully more work than the IPv4
  side — the IPv6 firewall doesn't have `services2iot`/full parity with IPv4 yet either.

## Phone's tunnel config (for reference — e.g. re-adding the tunnel after a phone reset)

| Field | Value |
|---|---|
| Address | `192.168.50.2/32` |
| DNS | `192.168.20.40` |
| Peer public key | `QReTsWFSjYwkQ7Tm5l6KekxmA6sfvl+P1V0J67+NTXI=` (mikrotik1's) |
| Endpoint | `home.ledcom.fr:51820` |
| Allowed IPs | `0.0.0.0/0` |
| Persistent keepalive | `25` |

Full procedure and verification evidence: [changelog.md](changelog.md)'s 2026-09-22 entry.

**Added to `mgmt` 2026-09-28** (`192.168.50.2`, this same tunnel address) — the phone now has
full router-management access on all three reachable devices, same as the desktop and x1 (then gimli).
Needed a new `wireguard2users` forward-chain dispatch (see [firewall.md](firewall.md)) and
widening the `admin` user account's own `address=` restriction (a separate gate from the
firewall — see `README.md`'s hard-won lessons) to include `192.168.50.0/24`. Full account and
verification in [changelog.md](changelog.md)'s 2026-09-28 entry.

## x1 (work laptop, Ubuntu)

**Status, 2026-10-30: `vpn.ledcom.fr` being changed from a CNAME to a plain A record.** With
the CNAME, x1 worked from the phone's hotspot (ping to the router, the home address seen from
outside, SSH to switch-main), then failed again about 15 minutes later. Next: the A record at
Gandi, a Pi-hole check including a stale answer, then x1 tested over a longer period. Also left:
`192.168.50.3` in switch-livingroom's `mgmt` (TV off so far).

The first try used `home.ledcom.fr` as the endpoint, like the phone. The tunnel came up, then
stopped a minute later: NetworkManager looks the endpoint up again, by then through the tunnel,
and Pi-hole's local record sends it to `192.168.20.60`. The same goes for any name under
`home.ledcom.fr` (Pi-hole forwards them to the router, never to Gandi) and for a CNAME to it (the
stale answer, above). Full trail in `changelog.md`.

Same decisions as the phone: **full tunnel** (IPv4 and all DNS through home), `vlan-users`
access through the same `wireguard1` dispatch rules, and `192.168.50.3` in `mgmt` on every
device (switch-livingroom still to do, it was off). The same IPv6 gap applies: x1's IPv6 goes
out directly on a network that has it.

Router side, one peer, `responder=yes` and no keepalive, like `peer1` since finding 42:
```
/interface/wireguard/peers/add interface=wireguard1 name=peer2 comment="x1, work laptop" allowed-address=192.168.50.3/32 responder=yes public-key="<x1's public key>"
```

Laptop side, a NetworkManager keyfile, written directly rather than with `nmcli connection
import`: an imported WireGuard profile has `autoconnect=yes`, so it comes up at once, at home
too. `autoconnect=false` means it is brought up by hand when away
(`nmcli connection up wg-home`). At home it stays off: reaching the home public address from the
LAN would need hairpin NAT on the Internet-Box. The private key was generated on x1 and never left
it; x1's public key is `sudo nmcli -s -g wireguard.private-key connection show wg-home | wg
pubkey`. To rebuild after a reimage, generate a new key (`wg genkey`), write this file, and
replace `peer2`'s `public-key`.

`/etc/NetworkManager/system-connections/wg-home.nmconnection`, mode 600:
```
[connection]
id=wg-home
type=wireguard
interface-name=wg-home
autoconnect=false

[wireguard]
private-key=<x1's private key>

[wireguard-peer.QReTsWFSjYwkQ7Tm5l6KekxmA6sfvl+P1V0J67+NTXI=]
endpoint=vpn.ledcom.fr:51820
allowed-ips=0.0.0.0/0;
persistent-keepalive=25

[ipv4]
method=manual
address1=192.168.50.3/32
dns=192.168.20.40;
dns-search=~.;
dns-priority=-50

[ipv6]
method=disabled
```
`dns-search=~.` with a negative `dns-priority` makes systemd-resolved send every query to
Pi-hole while the tunnel is up, and none to the local network's resolver.

## France's iPhone

**Status, 2026-12-09: working and verified** (`peer3` handshake from an outside address,
2.4 MiB in, 13.2 MiB out; `changelog.md`). Still open: the negative test below (not in
`mgmt`). Step 5 (On-Demand): not known whether it was set. France's public key:
`sLo/hOpF8MNbN3QJBdvcqLl9xbPJipj9j5XaIk4Vtyo=`.

Decided (Guillaume, 2026-12-09):
- **Full tunnel**, like the other two: all IPv4 traffic and all DNS through home. The same IPv6
  gap applies: her IPv6 traffic goes out directly on networks that have it.
- **The key pair is generated on the iPhone**, like x1: the private key never leaves the phone.
  Only public keys are exchanged, over any channel.
- **Not in `mgmt`.** Through the `wireguard1` dispatch rules she gets what a `vlan-users` host
  outside `mgmt` gets: internet, Pi-hole DNS, and the named services in `users2services` (HA
  web, Mealie, signaire). She gets nothing in `iot`, no device management, and no `vlan-users`
  host, since `wireguard2users` is `mgmt` only. So no firewall change and no `mgmt` change on
  any device. The `admin` users' `address=` covers all of `192.168.50.0/24`, so her address is
  inside it; the `mgmt` list is the gate that keeps her out (see "Open" below).
- **Endpoint `vpn.ledcom.fr`**, the plain A record, not `home.ledcom.fr`. The phone's Android
  app resolves the name once, but the WireGuard iOS app is designed to look endpoints up again
  when the phone changes network (unverified here). With `home.ledcom.fr`, a lookup through
  the tunnel would get HA's LAN address from Pi-hole, the trap x1 fell into.

### Steps

1. **Send France the router's public key**, by message (it is public):
   `QReTsWFSjYwkQ7Tm5l6KekxmA6sfvl+P1V0J67+NTXI=`.
2. **On the iPhone:** install WireGuard (App Store, by WireGuard Development Team), then
   **+ → Create from scratch**. The app fills in a new private key. Enter:

   | Field | Value |
   |---|---|
   | Name | `home` |
   | Addresses | `192.168.50.4/32` |
   | Listen port, MTU | empty (automatic) |
   | DNS servers | `192.168.20.40` |
   | **Add peer** → Public key | the router's key from step 1 (paste it) |
   | Pre-shared key | empty |
   | Endpoint | `vpn.ledcom.fr:51820` |
   | Allowed IPs | `0.0.0.0/0` |
   | Exclude private IPs | **off**: on, it would route `192.168.0.0/16` outside the tunnel, and Pi-hole would be out of reach |
   | Persistent keepalive | `25` |

   **Save**, and accept iOS's "Add VPN configuration" prompt.
3. **She sends you her public key**: tunnel details → Interface → Public key (tap to copy).
4. **On the router** (your terminal). Check that only `peer1` and `peer2` exist, then add
   `peer3` the same way as `peer2` (`responder=yes`, no keepalive, finding 42):
   ```
   /interface/wireguard/peers/print detail
   /interface/wireguard/peers/add interface=wireguard1 name=peer3 comment="France, iPhone" allowed-address=192.168.50.4/32 responder=yes public-key="<France's public key>"
   /interface/wireguard/peers/print detail
   ```
5. **Optional, recommended: On-Demand** (edit the tunnel → On-Demand Activation): Cellular on,
   Wi-Fi on with **Any SSID except `LEDCOM`**. The tunnel then comes up by itself away from
   home and stays off at home, where it cannot connect anyway (the Internet-Box has no
   hairpin NAT). Turning the tunnel off by hand also turns On-Demand off.

### Verification (from mobile data, wifi off on the iPhone)

- **Router:** `/interface/wireguard/peers/print detail`. `peer3` must show a recent
  `last-handshake`, a `current-endpoint-address` that is her carrier's (not `178.198.149.142`),
  and `rx`/`tx` growing well past handshake size. x1's first failure showed `rx=1092`: a
  handshake, then nothing.
- **Public address:** a "what is my IP" page in Safari gives `178.198.149.142`.
- **DNS and the LAN path:** `https://home.ledcom.fr` opens HA. Pi-hole answers it with
  `192.168.20.60`, reached through `users2services` (HA web).
- **Not in `mgmt` (negative test):** `http://192.168.20.40/admin` (Pi-hole's web UI) must time
  out. Then `scripts/dump-logs.sh`: `logs/router.txt` must show the `users2services` deny-all
  dropping it from `192.168.50.4`.
- **Optional, closes the signaire item in `README.md`:** `https://signaire.ledcom.fr:8443`
  opens. Pi-hole answers `192.168.20.70`, so this goes through
  `users2services: signaire HTTPS (8443)` from a source outside `mgmt`, the check that rule
  still lacks.

## legolas (kid's laptop, Ubuntu)

**Status, 2027-01-01: working and verified** from an outside wifi (`changelog.md`). Same
NetworkManager profile as x1 (`wg-home`, above, full tunnel, `autoconnect=false`, endpoint
`vpn.ledcom.fr:51820`), with `address1=192.168.50.5/32`. The endpoint stays a name, no hardcoded
IP (Guillaume's call, 2027-01-01).

If the tunnel comes up but `ping` says `sendmsg: Destination address required`, the lookup of
`vpn.ledcom.fr` failed during activation (seen once, on a train). DNS then goes into a tunnel that
has no endpoint. Take `wg-home` down and up again.

The private key was generated on legolas and is only in that profile. legolas's public key:
`gje3Pj8b6H0PFi1iC6Dq5Cwj+bO9rY7KfRBNrZc2cXA=`.

Router side, from the phone over its own tunnel (SSH to `192.168.10.1`, not a name):
```
/interface/wireguard/peers/add interface=wireguard1 name=peer4 comment="legolas, kid's laptop" allowed-address=192.168.50.5/32 responder=yes public-key="gje3Pj8b6H0PFi1iC6Dq5Cwj+bO9rY7KfRBNrZc2cXA="
```
Management access, as legolas has at home (`.10.94`). Applied on the router 2027-01-01:
```
/ip/firewall/address-list/add list=mgmt address=192.168.50.5 comment="legolas, via wireguard1"
```
The switches and ap-main have their own `mgmt` lists and need the same line to be managed from
legolas over the tunnel.

## Open / not yet decided

- A pre-shared key (PSK) per peer, layered on top of the public-key exchange, is a documented
  WireGuard hardening option — not added here, to keep the first pass simple. Would need a
  second secret exchanged out-of-band (router `/interface wireguard generate-key` or `wg
  genpsk` from any WireGuard install) and entered on both sides.
- IPv6, per the gap above.
- The `admin` users' `address=` covers all of `192.168.50.0/24`, which now includes a tunnel
  peer outside `mgmt` (France's iPhone, `.50.4`). The `mgmt` firewall list keeps her out of
  management. Narrowing `address=` to `.50.2` and `.50.3` would add a second gate. Not done:
  it touches the login restriction on all five devices, with the lockout risk that carries.
- mikrotik1 (RB2011UiAS) has no hardware crypto acceleration for WireGuard, and
  `performance.md` already shows this router working harder than ideal on plain firewalling.
  Full-tunnel means *all* the phone's internet traffic now also pays a software-crypto cost on
  this CPU. Not expected to be a problem at one phone's worth of traffic, but worth checking
  `/system resource/print` CPU load with the tunnel active under real use. **Since 2026-10-20 the
  tunnel runs on the RB5009** (4 × Cortex-A72). Checked 2026-10-20 with a speed test on the
  phone through the tunnel: `/tool/profile` showed the WireGuard crypto (`chacha_neon`,
  `poly1305_neon`) at 0% and 9.7% total, 7% of it the profiler itself. The tunnel costs nothing
  measurable.
