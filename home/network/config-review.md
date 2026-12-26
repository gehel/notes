# Config review — home MikroTik network

Covers every MikroTik on the network. Round 1 reviewed 2026-09-03, round 2 from 2026-09-04,
round 3 on 2026-09-08 (after the VLAN firewall went live). **Round 4: 2026-10-20**, after the
RB5009 cutover, against the 11:43-11:46 dumps: findings 37-39, S19 and S20, plus the device
rename. **2026-10-28:** log and config review of the 8 days since the cutover (`changelog.md`):
28 and 33 closed as explained, S22 opened. Later the same day: 38 closed on live counters, and
the review's minor items opened as 42, 43 and S23 (43 closed that evening). Findings keep the
device names and addresses they had when they were written. The README maps the old
`mikrotik<N>` names to the new ones.

The live firewall ruleset itself (every chain, in order) is documented separately in
[firewall.md](firewall.md).

| Device | Model | Address | Role |
|---|---|---|---|
| router (was mikrotik6) | RB5009UPr+S+IN, arm64, 4 cores | `192.168.10.1/24` (and `.10.6` until the rollback week ends); `ether1` `192.168.1.103` from the Internet-Box | edge router, firewall, DHCP, NTP, CAPsMAN manager, WireGuard |
| switch-main (was mikrotik2) | CRS125-24G-1S-2HnD | `192.168.10.2/24` on `vlan-users` | L2 bridge, 24 ports + SFP; CAPsMAN CAP (wlan1) |
| switch-office (was mikrotik3) | RB750Gr3 (hEX) | `192.168.10.3/24` on `vlan-users` | L2 bridge, 5 ports, office |
| ap-main (was mikrotik4) | RBcAPGi-5acD2nD (cAP XL ac) | `192.168.10.4/24` on `bridge` | Standalone `wifi-qcom-ac`, dual-band, not CAPsMAN-managed (`wifi.md`) |
| switch-livingroom (was mikrotik5) | RB750Gr3 (hEX) | `192.168.10.5/24` on `bridge` | L2 bridge, 5 ports, living room |

All five run RouterOS 7.24.5 (stable, 2026-10-19). The RB2011 (was mikrotik1) is off the LAN
since 2026-10-20 and is not reviewed any more.

**Open findings only.** A finding leaves this document once it has been fixed **and**
verified against device output — never when it is reported done. Closed items move to
[changelog.md](changelog.md) with the output that verified them, so they are not re-raised.

Numbering is stable and never reused. Main-router findings are numbered `<n>`, switch
findings `S<n>`, so the two sets never collide.

## Open findings

### 22. `chain=input` accepts are inconsistent about `connection-state=new` (informational)

Found 2026-09-08, the exact audit this document had planned to run. Every `chain=forward` accept
already declares `connection-state=new` consistently. On `chain=input`, only "iot: NTP from
gateway" does; the DHCP, `mgmt`, DNS and HA-API accepts don't. Not exploitable — `chain=input`
rule 1 (`accept established,related`) already intercepts non-new traffic before any of these are
reached — but worth tidying to the same standard as the forward chain, since the whole reason
this document tracks `connection-state=new` is that RouterOS's own `I - INVALID` behavior punishes
inconsistency here on other chains. Low priority; no known live impact.

**Home Assistant's MikroTik integration reports mikrotik2 as running RouterOS 7.23.3** (noted
2026-09-08, still true). Checked directly against this round's dump — mikrotik2 is actually
already on 7.24.2. Stale integration-side cached state, not a real gap; still worth investigating
why HA hasn't refreshed it, and whether the integration's upgrade-trigger feature actually works
(test on a device/moment where an unexpected reboot is low-risk).

### 25. No mechanism updates `home.ledcom.fr`'s DNS record when the public IP changes (medium, reported fixed 2026-09-22 — not yet verified/documented in full)

**Guillaume reports (2026-09-22):** the Let's Encrypt add-on's Gandi integration does update
this record, and was already configured — the record had gone stale because the API key it
uses had expired; renewed the same day, and DNS resolution is now confirmed correct externally.
This directly contradicts the "ruled out, not confirmed working" conclusion below from
2026-09-11 (that investigation found the add-on's Gandi token only used for DNS-01 ACME
domain-ownership proof, never for updating the A record) — not yet reconciled. Leaving this
finding open, and the section below as originally written, until the actual mechanism is
confirmed and documented properly; don't treat this as closed in the meantime.

**Evidence, 2026-10-30** (Gandi zone export, `changelog.md`): `home 300 IN A 178.192.223.49` is
current, with a 300 s TTL as a DDNS updater would leave it, but the apex `@ 10800 IN A
188.61.18.91` is still the address from before the 2026-09-11 box swap. So something does update
`home`, and only `home`. Not checked whether anything uses the bare `ledcom.fr`.

**`vpn.ledcom.fr` (x1's WireGuard endpoint, 2026-10-30) is a plain A record kept by hand.** A
CNAME to `home` would have followed the updater, but Pi-hole's stale answers turn it into HA's
LAN address (`vpn.md`). So if the home address changes, `vpn` goes stale and x1's tunnel stops,
while the phone (on `home.ledcom.fr`) keeps working. Two ways to keep `vpn` current, not
decided: add `vpn` to whatever updates `home`, once that is identified (Home Assistant, by the
2026-09-22 report); or a router script calling Gandi's LiveDNS API with `/tool/fetch`. The router
runs `device-mode` `home`, which already refuses `/tool/sniffer`: check that `fetch` is allowed
before designing that.

**Happened again, 2026-12-26: nothing updates `home`.** A power cut on 2026-12-25 changed the
public IP to `178.198.149.142`. The next morning `home` and `vpn` still had `178.192.223.49` at
Gandi, so WireGuard was down until Guillaume changed `home`, `vpn` and `signaire` by hand. This
contradicts the 2026-09-22 report and the 2026-10-30 inference above. Whatever fixes this must
cover all three names. Proposal, not decided: a small script on signaire calling Gandi's
LiveDNS API, on a timer.

Found 2026-09-11, during the Internet-Box replacement (see `changelog.md`). The record is a
plain A record at Gandi, manually maintained — nothing watches for the ISP-assigned public IP
changing and updates it. The box swap changed the public IP *twice* in one day (once from the
new box's own DHCP lease, confirmed via `/ip/cloud/print` at the time, and again later to
`178.192.223.49`), and both times `home.ledcom.fr` silently kept pointing at a stale address
until manually corrected. Not caught sooner because nothing alerts on this — external HTTPS to
Home Assistant just times out, indistinguishable at first glance from a NAT/firewall problem
(and this file's own investigation initially chased exactly that before finding the real
cause).

**A plausible mechanism was ruled out, not confirmed working.** Home Assistant runs the Let's
Encrypt add-on with the Gandi DNS-01 plugin (`dns-gandi`) — this uses the same Gandi API and
domain, but only to prove domain ownership for certificate renewal, never to update the A
record's IP. Its log (`Using Gandi personal access token` → cert type detected → "not yet due
for renewal") confirms the credential itself works fine; it was never a candidate for the DDNS
job in the first place, a misconception this finding also corrects.

**Options discussed, not yet decided:**
- Point `home.ledcom.fr` at mikrotik1's already-working MikroTik Cloud DDNS hostname
  (`<serial>.sn.mynetname.net`) via a CNAME at Gandi — no new credentials or scripts, but
  `/ip/cloud`'s `ddns-update-interval: none` means it may not refresh promptly on a mid-session
  IP change; `/ip/cloud force-update` could be scheduled periodically to close that gap.
- A mikrotik1 script calling Gandi's LiveDNS API directly via `/tool/fetch` on a schedule —
  keeps a plain A record, more moving parts, a Gandi API key to manage on the router.

### 39. Migration and naming leftovers on the router (low, partly fixed 2026-10-20)

Found 2026-10-20 in the post-cutover review of mikrotik6. None of these break anything. They
make the config say things that are no longer true.
- Comments that name devices by their old numbers: the `mgmt` and `ha-mikrotik-targets`
  entries call `.10.1` "mikrotik1" (it is now mikrotik6), the bridge is "mikrotik6 LAN", the
  bridge ports say "trunk to mikrotik2" and "mikrotik4", and the TV reservation says "wired to
  mikrotik5 ether2". `HA API access (post-renumber)` still carries the 2026-09 renumber in its
  name.
- `Drop all other forward traffic` has `log-prefix=dropped` without `log=yes`, so the prefix
  does nothing.
- CAPsMAN channel `ch6` is not used by any configuration.
- VLAN 30 is still tagged on `ether3` (mikrotik4). mikrotik4 cannot serve `LEDCOM-IoT`
  (`wifi.md`), so nothing uses it.
- DHCP reservations for `.10.3` and `.10.4`: both switches have static addresses outside
  the pool, so these reservations do nothing. `.10.90` and `.10.92` have no comment.
- A static DNS name `router` → `192.168.10.1` (no domain). A factory leftover. Clients resolve
  through Pi-hole.

**Fixed 2026-10-20** with the device rename, verified (`changelog.md`, "Device rename and review
clean-up applied"). What keeps this finding open is the deferred part below.

Deferred to the end of the rollback week (not before 2026-10-27, after mikrotik1 is wiped),
because `rollback` matches on them: the `cutover`/`rollback` scripts, the `production, enabled
by cutover` comments on the 4 IPv4 and 3 IPv6 gateway addresses, and the staging address
`192.168.10.6` with its `mgmt` entries (decision 2026-10-20: remove it, the router is reached
at `.10.1` only). The commands are in `rb5009-migration.md`'s Phase 4.

Checked and deliberately left as they are:
- The second CAPsMAN provisioning rule (no `radio-mac`, `caps_config` on `ch1`). It was
  mikrotik1's own radio, which is gone, but it is also the catch-all for any new legacy CAP.
- CAPsMAN `manager interface` on `bridge-main` as well as `vlan-users`. The CAP's traffic
  arrives on `vlan-users` only. Removing the entry gains nothing and risks a CAP re-join
  (2026-10-20: IotaWatt needed a power cycle after the last one).
Also removed with the rename:
- `.10.91` (`F6:42:66:E4:55:03`, a locally administered MAC, so a phone or laptop with MAC
  randomization) has a reservation and no comment. Decision 2026-10-20: remove the
  reservation now, and review all DHCP leases later.

**2026-10-28:** the deferred part is due (the rollback week ended 2026-10-27). Not started:
`cutover`, `rollback`, `.10.6` (comment `mikrotik6 management`) and its `mgmt` entries are still
there. First step is physical: wipe the RB2011.

### 42. The router retries WireGuard handshakes after the phone has gone (low, found 2026-10-28, fix applied 2026-10-28, to verify)

Found in the 2026-10-28 log review. `peer1` (`MrG Galaxy S24`) has `persistent-keepalive=25s`
on the router as well as on the phone (`vpn.md`). The router has no `endpoint-address` for the
peer: it learns the phone's address from the phone's handshakes. After the phone goes (network
change, VPN off), the router keeps sending to the last address: 10 rounds of `Handshake for
peer did not complete after 20 attempts, giving up` from 2026-10-22 to 10-28, 143 log lines.
Only the phone, behind carrier-grade NAT, needs the keepalive. The phone always starts the
tunnel, so the router has no reason to start a handshake. Log noise only.

**Fix prepared 2026-10-28:**
```
/interface/wireguard/peers/set [find name=peer1] persistent-keepalive=0 responder=yes
/interface/wireguard/peers/print detail where name=peer1
```
`responder=yes` makes the router answer the phone's handshakes but never start one (MikroTik's
WireGuard page: "Specifies if peer is intended to be connection initiator or only responder").
`persistent-keepalive=0` is the default, off. The phone keeps its own 25 s keepalive. If the
phone is on the tunnel during the change, the session may restart (MikroTik's docs do not say);
the phone handshakes again by itself.

**Check:** the print shows `responder=yes` and `persistent-keepalive` at 0 or absent. Then the
tunnel still comes up from mobile data (HA through the tunnel, or `ping 192.168.50.1`), and the
router log of the next days has no `giving up` round. Rollback: `set [find name=peer1]
persistent-keepalive=25s responder=no`.

**Applied 2026-10-28** (`changelog.md`): the print shows `responder=yes` and no
`persistent-keepalive` (the default, off). It also shows `current-endpoint-address=""` with
`last-handshake=52s`: the change probably cleared the address learned from the phone, which
the phone's next handshake sets again. Guillaume confirmed the tunnel still works from the
phone, the same evening. **To verify:** no `giving up` round in the router log over the next
days. The router rebooted that evening (43), so its log starts then.

### 44. The router's `device-mode` is `home`, which turns off the scheduler, fetch and the sniffer (medium, found 2026-10-30, proposal, not decided)

Found 2026-10-30: `/tool/sniffer` on the router answered `failure: not allowed by device-mode`
(`changelog.md`). The router runs `mode: home` (2026-10-28 print), the default for home routers
on RouterOS 7.17 and later. MikroTik's Device-mode page (help.mikrotik.com, 2026-10-30), for the
features that matter here:

| Feature | home | basic | advanced |
|---|---|---|---|
| Scheduler | no | yes | yes |
| Fetch | no | yes | yes |
| Sniffer | no | yes | yes |
| RoMON | no | yes | yes |
| Email | no | yes | yes |
| Bandwidth test | no | no | yes |
| Hotspot, proxy, SOCKS, ZeroTier | no | no | yes |
| Containers, traffic generator | no | no | no |

IPsec, L2TP, PPTP and SMB are on in all three. No mode has everything on; single features can
be set with `update`, for example `bandwidth-test=yes`.

What `home` costs here:
- **No scheduler** (from the docs; not tried on the router). The README's pattern for changes
  that can cut management, a scheduled auto-rollback, does not work on the router: the device
  where it matters most. It has not been used there yet: the RB5009 cutover used plain
  `/system/script`. Also no periodic job, such as a DDNS update.
- **No fetch:** no router-side updater for `vpn.ledcom.fr` (finding 25), which also needs the
  scheduler.
- **No sniffer:** no capture on the router (2026-10-30, the x1 WireGuard debugging).
- **No RoMON:** a management path over L2, independent of IP configuration, in addition to
  MAC-Telnet. Useful only with RoMON on every device.

What `home` protects: someone with the router's admin password but no physical access cannot
turn these on. Without that protection, they could use the sniffer to capture traffic, the
scheduler to keep a foothold, and fetch to download tools. The admin login is already limited
to `mgmt` sources and to the `admin` user's own `address=` list.

**Proposal: `basic` on the router.** It turns on exactly the useful set (scheduler, fetch,
sniffer, RoMON, plus email) and keeps proxy, SOCKS, ZeroTier, hotspot, bandwidth test and
containers off. `advanced` would add mostly attack surface here.

**Procedure** (from the docs; physical access needed):
`/system/device-mode/update mode=basic`, then within the activation timeout (5 min default)
press the router's button briefly, or cold-boot it (unplug the power). The router reboots
either way, so internet is down for the whole house for a minute or two: pick a quiet time. A
`mode=` update replaces the whole device-mode config. After three `update` attempts, further
attempts are blocked until a power cycle. Check afterwards: `/system/device-mode/print`, then
`/system/scheduler/print` and `/tool/sniffer/quick` no longer refused.

**First, read-only:** the switches' and ap-main's modes are not known. They were installed
before 7.17, when every device was on `advanced` (formerly `enterprise`), and ap-main ran
sniffer captures on the night of 2026-10-06 (`changelog.md`, S17). `/system/device-mode/print` was added to `dump-configs.sh` on 2026-10-30,
so the next dump shows all five.

### 45. Pi-hole sends forward lookups under `home.ledcom.fr` to public DNS, not to the router (low, found 2026-12-18)

Found 2026-12-18, while checking the `homebox` `local=` line (`changelog.md`). From legolas
(`192.168.10.94`):
- `dig -x 192.168.10.94 @192.168.20.40` -> `legolas.home.ledcom.fr.`, so reverse lookups do
  reach the router.
- `dig A legolas.home.ledcom.fr @192.168.20.40` -> `NXDOMAIN`, authority `ledcom.fr SOA
  ns1.gandi.net`, so the forward lookup went to public DNS.
- `dig A legolas.home.ledcom.fr @192.168.10.1` -> `192.168.10.94`: the router has the lease name.
- Names kept as Pi-hole local records (`router`, `switch-main`, `tv`) resolve.

So the lease-script names can be reached only by reverse lookup, or by asking the router. The
README's "DNS and NTP are self-contained" paragraph says otherwise, and so does its lesson on
WireGuard endpoints ("forwards everything under it to the router, never to Gandi"). The likely
cause is that Pi-hole's conditional forwarding (`dns.revServers`, v6 format
`<enabled>,<cidr>,<server>[,<domain>]`) has no domain: only the domain part forwards names, the
CIDR covers only reverse lookups. Not confirmed, since Pi-hole's config is not readable from
here (`sudo pihole-FTL --config dns.revServers` on its host shows it). Side effect: every lookup
of a lease name also goes out to Gandi.

**Before adding the domain:** check the router's own upstream (`/ip/dns/print`, `servers=`). It
was repointed to Pi-hole in Phase 3 (2026-09-08). If it is still Pi-hole, a name that neither
knows would loop between the two. Nothing seems to rely on forward lookups of lease names, so
this is not urgent.

### S22. ap-main's log reaches back less than a day (low, found 2026-10-28, fix applied 2026-10-28, to verify)

ap-main's log uses the default 1000-line buffer. On 2026-10-28 at 17:40 it reached back only to
2026-10-27 22:18, 19 hours. 866 of its 1004 lines are one client, `EA:84:28:98:BF:6A` (the phone
`EA:84:28` in `vlan.md`), roaming between `wifi1` (2.4 GHz, about -66 dBm) and `wifi2` (5 GHz,
about -88 dBm) every 1-2 minutes, mostly 22:00-08:00. At -88 dBm, 5 GHz is barely usable, so the
phone falls back to 2.4 GHz, then tries 5 GHz again. A wifi problem reported the next day has no
log left to look at: the same problem as finding 40 on the router.

**Fix prepared** (log only, no wifi impact). ap-main has 29.5 MiB free of 128 MiB, so 10000
lines (roughly 1-2 MiB) is safe. Same command as finding 40's:
```
/system/logging/action/set [find name=memory] memory-lines=10000
/system/logging/action/print
```
Check: `name="memory" target=memory memory-lines=10000`. Closes when a later `dump-logs.sh`
shows more than 1000 lines on ap-main.

**Applied 2026-10-28** (`changelog.md`): the print shows `name="memory" target=memory
memory-lines=10000 memory-stop-on-full=no`. To verify with a later `dump-logs.sh`.

The ping-pong itself is S23.

### S23. Clients ping-pong between 2.4 and 5 GHz at the edge of ap-main's 5 GHz coverage (low, found 2026-10-28, fix applied 2026-10-28, to verify)

Found with S22. In ap-main's 19 h of log (2026-10-27 22:18 to 10-28 17:42), clients roamed
from `wifi1` (2.4 GHz) to `wifi2` (5 GHz) 472 times, 453 of them at -81 dBm or weaker:
- `EA:84:28:98:BF:6A` (the phone `EA:84:28` in `vlan.md`, lease `.10.103`, no hostname): 433
  times, all at -87 to -90 dBm, between 22:18 and 08:00. It stays about 50 s on `wifi1` at
  -65 to -67 dBm, roams to `wifi2` at -88, and is back on `wifi1` 10-20 s later. One cycle a
  minute, all night.
- `0C:32:3A:0F:4D:41` (Galaxy S24 Ultra): 37 times, 18 of them at -81 dBm or weaker (down to
  -99).
- `BE:94:BF:4C:4B:12` (a random MAC, not in the inventory): twice, both weaker than -80.

The signal in the log is what ap-main receives from the client. At -88 dBm, 5 GHz barely works.
A likely reason the phone keeps trying: it hears the AP better than the AP hears it (an AP
transmits with more power than a phone), so its own roaming logic rates 5 GHz as usable. Each
roam is a short interruption for the phone, and the cycle fills ap-main's log (S22). Decision
2026-10-28 (Guillaume): "The phone switching network every 2 minutes needs to be fixed."

**Fix prepared 2026-10-28,** on ap-main: refuse new 5 GHz connections below -80 dBm.
```
/interface/wifi/access-list/add interface=wifi2 signal-range=-120..-81 action=reject comment="5 GHz below -80 dBm: stay on 2.4 GHz"
/interface/wifi/access-list/print detail
```
How it works, from MikroTik's `wifi` page (read 2026-10-28): rules are checked in order and the
first match applies. There is no implicit reject, so a client that matches no rule is accepted.
Only connections accepted *by a rule* are checked again later against `signal-range` and
disconnected when out of range. So this rule only refuses a client that tries to join or roam to
5 GHz below -80 dBm. A client already on 5 GHz that moves away is not disconnected: it roams to
2.4 GHz by itself, as it does today, and cannot return to 5 GHz until it is above -80 dBm. 2.4
GHz from the same AP always reaches further, so a refused client still has `wifi1`. Every 5 GHz
connection in the log at -80 dBm or better is unaffected. Android normally avoids an access point
that refused it for a few minutes, and longer after repeated refusals (not verified on these
phones).

**Check:** the morning after, with S22's buffer in place: `dump-logs.sh`, then count the night's
`EA:84:28` lines on ap-main. Few or no `roamed to ...@wifi2` lines closes this finding. A refusal
logged every minute instead means the phone ignores refusals, and this approach does not work
for it. Rollback: `/interface/wifi/access-list/remove [find comment~"stay on 2.4 GHz"]`.

**Applied 2026-10-28** (`changelog.md`): ap-main's access list has one rule, `0 ;;; 5 GHz below
-80 dBm: stay on 2.4 GHz`, `interface=wifi2 signal-range=-120..-81 action=reject`. **To
verify:** the night of 2026-10-28 to 10-29, with the check above.

### Device rename (decided 2026-10-20)

Each device gets a role-location name, used for the RouterOS identity, the Pi-hole hostname
(`<name>.home.ledcom.fr`, with the old `router<N>` names kept as aliases until 2026-10-27), the
scripts and dump files, config comments and the live docs. `changelog.md` history keeps the old
names, and the README maps old to new.

| Old | New | Hostname |
|---|---|---|
| mikrotik6 (RB5009) | `router` | `router.home.ledcom.fr` → `.10.1` |
| mikrotik2 (CRS125) | `switch-main` | `switch-main.home.ledcom.fr` → `.10.2` |
| mikrotik3 (hEX) | `switch-office` | `switch-office.home.ledcom.fr` → `.10.3` |
| mikrotik4 (cAP XL ac) | `ap-main` | `ap-main.home.ledcom.fr` → `.10.4` |
| mikrotik5 (hEX) | `switch-livingroom` | `switch-livingroom.home.ledcom.fr` → `.10.5` |
| mikrotik1 (RB2011) | named when redeployed | — |

Apart from 39, 42, S22 and S23 above, nothing is open on any device as of 2026-10-28. The text below is from 2026-10-08:
mikrotik4's full baseline-hardening pass (firewall, `admin`/`mgmt` access control, services,
`ha` account, SSH hardening, DNS, NTP, IPv6 disabled) closed 2026-10-07, see `changelog.md`'s
2026-10-07 entries; mikrotik5's build included the same baseline hardening from the start and
closed 2026-10-08, see `changelog.md`'s "mikrotik5 build" entry. mikrotik2/mikrotik3 reviewed
against the same fresh dump set and confirmed to still match the established baseline. **IPv6
is explicitly disabled on all four non-edge devices** (`disable-ipv6=yes`) — confirmed as the
deliberate, wanted state: switches and standalone APs on this network don't need it.

**Two minor things noticed 2026-09-10 while regenerating `firewall.md` against a fresh
dump, not investigated further — neither looked urgent enough to chase down mid-pass:**
`cpu-load: 100%` in that snapshot (vs. the ~30-50% this document has previously measured under
real load) — most likely just the dump script's own burst of SSH commands rather than a
sustained condition, but worth a second look if it recurs on a quieter dump. And `route_BFD`
reappearing in `/ip/service/print` as a dynamic listener — **explained and closed, see
`changelog.md`'s 2026-10-07 entry**: BFD was genuinely configured and enabled, left over from
defconf, not a dump-collection artifact; now disabled.

## The architectural item: VLAN segmentation

See [vlan.md](vlan.md) for the design, decisions and migration plan, and
[changelog.md](changelog.md) for the full history. What follows is future hardware work the
VLAN migration didn't need and hasn't touched.

### Hardware for the edge role

**Done 2026-10-20: the RB5009UPr+S+IN is the edge router (`router`)**, see
[rb5009-migration.md](rb5009-migration.md). Outcome against the reasoning below: download went
from 181 to 865 Mbps on the same path (the RB2011 was the limit after all, see
[performance.md](performance.md)), and ap-main gets PoE and 1 Gbps on `ether3`. Point 4 did not
happen: the box still has no bridge mode, so NAT66 stays. QoS is still not needed until the
bufferbloat re-measurement says otherwise. The text below is the decision record as written.

**Recommendation (2026-09-04): RB5009UG+S+IN. Corrected 2026-10-07: ordered
RB5009UPr+S+IN instead — the PoE-out variant.** The original recommendation missed that
mikrotik4 needs PoE from whatever occupies the edge role (it's currently powered from
mikrotik1's `ether10`, which is also the box's only PoE-out port). `UPr` adds PoE-out across
its ports (its own power budget, not relying on an injector) without changing anything else
below — same CPU, same port count/speed, same passive cooling. This also cleanly resolves the
100M-link trade-off already recorded in `wifi.md`: mikrotik4 was stuck choosing between
mikrotik1's one Fast-Ethernet-only PoE port or a genuinely Gigabit port with no PoE. Every
`RB5009UPr+S+IN` port is Gigabit, so once it lands, mikrotik4 can get both PoE and full
Gigabit from the same cable, no separate injector needed.

Quad-core ARM64 Cortex-A72 at 1.4 GHz, 1 GB RAM, 7x gigabit plus a 2.5G SFP+ cage,
passively cooled.

Reasoning, in the order the constraints actually bind:

1. **QoS is the binding constraint, not raw throughput.** Shaped traffic cannot be
   fasttracked (see [qos.md](qos.md)), so it must be forwarded in the CPU path. The RB2011
   already sits at 30-50% CPU for 111 Mbps *with* fasttrack. The RB5009 has headroom to run
   CAKE at gigabit without it. Nothing cheaper does.
2. **Silent.** Passive cooling. CCR2004-class hardware has fans, and this lives in a home.
3. **Right-sized uplink.** Measured reality is 842 Mbps up on gigabit ports; the whole LAN
   is gigabit and no known device has a faster NIC. 2.5G is 2.5x headroom over anything
   currently usable, and the SFP+ cage takes an ONT module if the handoff is fibre.
4. **Fixes IPv6 properly.** At the edge the full /56 is delegated directly, NAT66 disappears,
   and the measured ~25% IPv6 penalty goes with it.
5. **No onboard WiFi, correctly.** Wireless is CAPsMAN-managed from separate APs.

**Accepted limitation:** if the replacement Swisscom box delivers genuine 10 Gbps and more
than 2.5 Gbps is ever wanted, this caps it. That would mean CCR2004 class — roughly double
the price plus fan noise. Judged a good trade given current usage is under 1 Gbps.

**Two-box plan confirmed over consolidation (2026-09-22).** Considered replacing mikrotik1 and
mikrotik2 (currently co-located, both provide 2.4 GHz wifi) with a single ~16-port router+switch
box, on the reasoning that mikrotik2 only has 8 of its 24 ports actually in use. No clean
MikroTik SKU was found for this: high port count with a real switch chip (CRS family) and real
routing CPU with wifi (nothing above the low-port "hAP" tier) don't show up together: the
closest fit for port count plus a 10G-capable SFP+, something like a CCR2004-16G-2S+, is the
same CCR2004 class already rejected above for fan noise, and still has no onboard wifi either
way. mikrotik2 (CRS125) is already owned and already does the job wanted of it (real hardware
VLAN offload) — the two-box plan needs no additional switch purchase, consolidation would need
a new switch-capable router *and* a new home (or retirement) for CRS125. Guillaume's call:
stay with the two-box plan below. Wifi for either box's onboard radios is unaffected by this —
already covered by target B3 in `wifi.md` (RB5009 as CAPsMAN manager only, cAP XL ac as the
actual radio) regardless of how many boxes carry the router/switch role.

A future 10G-capable SFP+ for a possible direct-fiber-into-the-router setup, if the Swisscom
handoff is ever fibre, is already satisfied by the RB5009's SFP+ cage (reasoning point 3 above)
— no additional requirement.

### Redeployment: nothing is retired

| Device | Role (2026-10-20) |
|---|---|
| RB5009UPr+S+IN (`router`) | edge router |
| CRS125-24G (`switch-main`) | main switch: real switch chip, carries the tagged VLANs |
| RB750Gr3 (`switch-office`) | office switch |
| RB750Gr3 (`switch-livingroom`) | living-room switch (bought 2026-10-07; this took the "media switch by the TV" role planned for the RB2011) |
| RB2011UiAS (old mikrotik1) | open: rollback path until about 2026-10-27, then wiped. Options are a workshop switch or a spare, see `rb5009-migration.md` Phase 5. Its 2.4 GHz radio was flapping, so not a CAP without investigation |

### Physical wiring: patch panel and room runs

Recorded 2026-09-06, not yet acted on. mikrotik1 and mikrotik2 are co-located. A patch panel
routes the cable run to each room in the house, and every room currently lands on mikrotik2.
Rewiring at the patch panel is trivial — it is just re-terminating which room lands on which
switch port — so a room could be moved to land on mikrotik1 directly instead, removing one hop
(mikrotik2) for that room's traffic.

Worth revisiting once the edge role moves to the RB5009 and mikrotik2 becomes the main switch
(see redeployment table above) — the right answer depends on which device ends up carrying the
switch chip with hardware VLAN offload, not on which one happens to be reachable from the
patch panel today.

### Office switch: PoE requirements — dropped, no purchase needed

**Revisited 2026-10-20, same outcome.** Goal: switch off the office while switch-office and the
garden SXTsq stay up. Neither the hEX (passive 8-30 V) nor the SXTsq Lite2 (passive 10-30 V)
can take the router's 48 V PoE. A PoE-only chain would be a hEX S (2025) (802.3af/at in, passive
out on `ether5`) plus a MikroTik RBGPOE-CON-HP (42-57 V in, 24 V out) at the garden end. Running
the router on 24 V was rejected (no 802.3af, and a 48 V brick plugged back in would kill the hEX).
**Decision: switch-office and the SXT's injector go on their own power strip**, separate from
the other office equipment. No purchase.

Recorded 2026-09-05, **dropped 2026-10-06**. mikrotik3 (RB750Gr3) has no PoE-out, and both
planned access points — the cAP XL ac and the SXTsq Lite2 — hang off it. The original plan was
to replace mikrotik3 with a PoE-capable switch so injectors wouldn't be needed. Guillaume has a
PoE injector that covers the SXTsq from the office, so the injector-in-the-interim case is now
just the permanent case — no replacement switch is needed here, and mikrotik3 stays in the
office unchanged. This also means mikrotik3 does **not** free up to move to the living room
(see the living room switch item below, and `vlan.md`'s "Living room and workshop" section).

Requirements record kept for reference, in case this is revisited (e.g. if a second PoE device
shows up in the office):

1. **Passive PoE-out, not only 802.3af/at.** The SXTsq Lite2 is passive-only, 10-30 V, with
   no 802.3af/at support. A switch that negotiates 802.3at and nothing else will not power
   it, which defeats the purpose. This rules out the otherwise attractive CSS610-8P-2S+IN.
2. **It must not put voltage on ports serving non-PoE devices.** A desktop and two laptops
   share this switch with two APs. Passive PoE energises the pairs unconditionally — there is
   no negotiation and no detection — so a laptop in a passive-PoE port can have its NIC
   damaged. PoE-out must be per-port controllable, set explicitly rather than left at a
   default, and the AP ports labelled physically:

   ```
   /interface/ethernet/poe/set [find] poe-out=off
   /interface/ethernet/poe/set [find name=etherX] poe-out=auto-on   # AP ports only
   /interface/ethernet/poe/print
   ```

3. **At least 8 ports.** Six are already spoken for — uplink to mikrotik2, desktop, two
   laptops, two APs. A switch with no spare ports acquires an unmanaged switch hanging off it
   within a year.

Candidate that was under consideration: CRS112-8P-4S-IN (8×GE with PoE-out on every port,
4×SFP, own PSU, fanless, RouterOS, passive as well as 802.3af/at). No longer needed.

### Living room switch

Recorded 2026-10-06. TV, Nintendo Switch and amplifier are all wireless today and all live on
`users` (see `vlan.md`) — no VLAN-awareness or PoE strictly needed, just a handful of wired
ports to get them off wifi. Port count: uplink + 3 devices + a spare = 5.

**Recommendation: a second RB750Gr3 (hEX)** — same model as mikrotik3, full RouterOS, exactly
the port count needed. Keeps the fleet uniform (one management model, one set of known
quirks/lessons already documented in `README.md`) rather than introducing CSS610-8G-2S+IN,
which was the earlier candidate for this role but runs **SwOS**, not RouterOS — a different,
lighter management model (web/WinBox-lite only, no scripting, no CAPsMAN) than everything else
on this network. The SFP+ headroom CSS610 offers isn't needed for three gigabit media devices.

**Received 2026-10-07, built and fully configured 2026-10-08, moved to the living room and
connected the same day.** Assigned mikrotik5, `192.168.10.5`, uplink confirmed and live as
mikrotik2 `ether12-slave-local`. Despite the "no VLAN-awareness needed" framing above,
Guillaume's call was to build it VLAN-aware anyway (trunk uplink tagged 20/30, matching
mikrotik3) for fleet consistency and to avoid re-cabling later if a services/iot device ever
lands on the spare port — see `vlan.md`'s "Living room and workshop" section for the full
breakdown and `changelog.md`'s "mikrotik5 build" entry for the build account, including two
real RouterOS scripting bugs found and fixed along the way. Config build (mikrotik1-5, all
verified) is done. TV is plugged into `ether2`, confirmed working via a verified `vlan-users`
DHCP lease; Nintendo Switch and amp aren't connected yet.

**Root-caused 2026-10-08: the mikrotik2-mikrotik5 trunk's 100Mbps cap was a bad patch cable at
the living-room end**, not the in-wall run or either device's port — config, a scripted
interface bounce, and a genuine physical unplug/replug of the original cable all ruled out
first, then a spare cable immediately negotiated full Gigabit. **Still open: a permanent
replacement cable needs to be bought** — the spare currently in place isn't meant to stay.
Full diagnostic trail in `changelog.md`'s "mikrotik5 build" entry.

### Probably a bigger constraint than the router: the wireless

Both APs are **2.4 GHz 802.11n only**, there is no 5 GHz anywhere on this network, and as of
2026-09-05 both radios were found sitting on the **same channel** (2452, 40 MHz). That is
very likely a larger day-to-day limitation than anything about the router.

A cAP XL ac is already available and unused, which supersedes the earlier suggestion here to
buy cAP ax or hAP ax³ units.

Full analysis, the channel plan, the cAP XL ac build (now mikrotik4), and the still-unbuilt
garden AP (SXTsq Lite2, no device number assigned yet) are all in [wifi.md](wifi.md).

### Replacement Swisscom box — arrived and installed 2026-09-11

Ordered 2026-09-04, 10G-capable per spec. Of the three things flagged to check when it
arrived:

- **Port speeds it actually offers. Confirmed 2026-10-21: 2.5G.** The router's log shows
  `ether1 link up (speed 2.5G, full duplex)` after a 63 s WAN flap (`changelog.md`, 2026-10-28
  review). Throughput was re-baselined after the cutover: 865/858 Mbps (`performance.md`).
  The original note: mikrotik1 (RB2011, GigE ports) capped WAN throughput near 1 Gbps
  regardless of what the box offers.
- **Whether it supports bridge or modem mode — no.** Checked directly in the box's admin UI.
  mikrotik1 is configured as its DMZ host instead (full port-forwarding to one LAN device),
  which is why the edge migration below still needs its own WAN-facing DHCP client rather than
  inheriting a public IP directly.
- **Whether it can forward port 80 inward.** Not yet directly tested, but plausible now: DMZ
  hosting forwards every port to mikrotik1, port 80 included. Worth testing explicitly before
  revisiting the TLS question below — DMZ and "forwards port 80 specifically" aren't quite the
  same claim.

The swap itself broke two things — a hardcoded WAN IP in the HA HTTPS NAT rule, and the
IPv6 delegation needing to be re-established with the box's PD setting explicitly enabled and
mikrotik1's DHCPv6 client force-released — both found and fixed the same day; full account in
`changelog.md`.

### The TLS question, deliberately parked

Guillaume prefers Let's Encrypt certificates over self-signed, and wants a solution the
router sustains on its own with no dependency on another host. RouterOS's built-in ACME
(`/certificate/enable-ssl-certificate`) supports **HTTP-01 only**, which needs port 80
reachable from the internet through the Internet-Box — the exposure closed in finding 5.
DNS-01 would avoid that but requires an external ACME client, which conflicts with the
self-contained requirement. `ledcom.fr` is at an EU registrar (Gandi/OVH class).

**Accepted in the meantime:** plaintext management traffic *within the LAN* is an accepted
risk. `www` on 80 stays enabled and in use, and the API on 8728 stays plaintext. Do not
re-raise either as a finding.

If the edge role moves to an RB5009 and the Internet-Box goes to bridge mode, HTTP-01
becomes available on the router itself and this unblocks without an external host — worth
revisiting then, not before.

## Closed findings

In [changelog.md](changelog.md), with the verifying output for each.
