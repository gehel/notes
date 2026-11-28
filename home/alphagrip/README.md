# AlphaGrip

An AlphaGrip AG-5 handheld keyboard (USB, with trackball) used for coding on `legolas`
(ThinkPad X1 Carbon, Ubuntu, Swiss French layout). [kanata](https://github.com/jtroo/kanata)
remaps it into coding layers, and [Klavaro](https://klavaro.sourceforge.io/) is used to learn them.

**Active work:** learning the layout. The mapping is installed as a system service and verified
on the device on 2026-11-28 (green, red, Space, Tab layers; Swiss French output). Still open:
check after the next reboot that `/dev/uinput` keeps `group::rw-` (see "Hard-won lessons").
History is in [`changelog.md`](changelog.md).

## Files

| Path | What |
|---|---|
| [`kanata/alphagrip.kbd`](kanata/alphagrip.kbd) | The kanata config. Installed as `/etc/kanata/alphagrip.kbd` |
| [`kanata/kanata-override.conf`](kanata/kanata-override.conf) | systemd drop-in for the packaged service |
| [`kanata/99-uinput.rules`](kanata/99-uinput.rules) | udev rule giving the `input` group access to `/dev/uinput` |
| [`keymap/keymap.html`](keymap/keymap.html) | Interactive cheat sheet (open in a browser; one button per layer) |
| [`keymap/layer-*.png`](keymap/) | The cheat sheet rendered per layer, shown below |
| [`klavaro/`](klavaro/) | Klavaro keyboard layouts for the green and red courses, plus symbol drills |
| [`scripts/agmap.sh`](scripts/agmap.sh) | Records what each green/red key sends (used to build the config) |
| [`photos/`](photos/) | Photos of this unit: back (finger keys), top (thumb keys), front panel |

## Hardware

- **AlphaGrip AG-5**, USB ID `0510:100b`, name `SEJIN AlphaGrip AG5 USB Keyboard`.
- It shows up as two devices:
  - `/dev/input/by-id/usb-SEJIN_AlphaGrip_AG5_USB_Keyboard-event-kbd`: the keys. kanata grabs only this one.
  - `...-if01-event-mouse`: the trackball and mouse buttons. Left alone.
- **Back (finger keys)**, each grip top to bottom: small key, index rocker, small key, middle
  rocker, ring rocker, pinky rocker. Rockers are horizontal: the inner end (towards the middle,
  under the fingertip) is the rest position, the outer end is the reach.
  - Left hand: `G` / `T`–`F` / `R` / `E`–`D` / `S`–`W` / `A`–`Q` (inner–outer).
  - Right hand: `M` / `N`–`U` / `H` / `I`–`,` / `O`–`.` / `P`–`B`.
- **Top (thumb keys)**: left `J V` (far reach), cluster `C Y / K L`; right `X Z` (far reach),
  cluster `Ent BkSp / Space Tab`. Each side has a white, a green and a red shift.
- **Front panel**: Win, Esc, PrtSc, Ctrl, Alt/Opt, Num Lock, Pause, Caps Lock, Del, Fn Lock.

| Back (flipped) | Top | Front |
|---|---|---|
| ![back](photos/back-finger-keys.jpg) | ![top](photos/top-thumb-keys.jpg) | ![front](photos/front-panel.jpg) |

## The layout

| Hold | Gives |
|---|---|
| **Green shift** (either thumb) | Coding symbols, below |
| **Red shift** (either thumb) | Digits and `$ # * / + - = @`, arrows on `C Y K L` |
| **Space** (right thumb) | The stock green symbols green no longer gives: G `~`, R `%`, M `^`, N `?`, P `` ` ``, B `\`, A `@` |
| **Tab** (right thumb) | Navigation, below |
| **Ent** / **BkSp** | Ctrl / Alt (tap: Enter / Backspace) |

Chords (press both within 35 ms, outer rocker ends): `D`+`W` = Esc, `,`+`.` = Ctrl+Backspace.

**Green** keeps the brackets exactly as the AlphaGrip sends them (closer at the inner end):
`E )  D (  S }  W {  A ]  Q [  O <  . >`. Six keys are changed for coding:
`G -  T ;  R :  M ->  N =  B =>`. Unchanged: `F "  U !  H _  I &  , |  P '`.

**Nav**: the right index is a d-pad, `M` ↑, `H` ↓, `N` ←, `U` →. The other right rockers go
back on the fingertip end and forward on the outer end: `I`/`,` = word left/right, `O`/`.` =
Home/End, `P`/`B` = PgUp/PgDn. The left index edits: `T` copy, `F` paste, `R` undo, `G` redo.
Left fingertips `E S A` = Shift Ctrl Alt (hold to select). `D` = Del, `W` = cut, `Q` = Super,
`J` = Esc.

Drawn as you hold it (left hand on the left). Each key shows the output, stock letter in the corner:

| Green | Red |
|---|---|
| ![green](keymap/layer-green.png) | ![red](keymap/layer-red.png) |

| Space | Nav | Base |
|---|---|---|
| ![space](keymap/layer-space.png) | ![nav](keymap/layer-nav.png) | ![base](keymap/layer-base.png) |

Colours: blue = bracket/quote, green = operator, purple = other symbol, amber = movement, cyan
= editing, grey = digit, coral = modifier or the key being held. A green border marks a
fingertip rest position.

### How it works

kanata reads and sends key *positions* (scancodes); the OS layout turns them into characters.
Three things follow from that:

- **The coloured shifts are invisible to kanata.** The green and red shifts are handled in the
  AlphaGrip's firmware and send nothing on their own. Instead, every green or red key sends a
  fixed **US** key combination (green `E` sends Shift+0, which is `)` on US). The config
  intercepts each combination with a `fork` on Shift and replaces it, which is how green and
  red become layers usable from either thumb.
- **Swiss French output.** Because the firmware assumes US, every symbol is translated to the
  Swiss French position (AltGr for `{ } [ ] | @ # \`, `unshift` where the firmware is holding
  Shift, dead keys `^`, `` ` `` and `~` followed by Space). `Y`/`Z` are swapped for QWERTZ, and undo/redo
  use the `Y` position.
- **Measured, not guessed.** The printed legends don't always match what the firmware sends
  (e.g. the inner rocker ends send closing brackets although the legend shows an opener).
  The translation table was built from [`scripts/agmap.sh`](scripts/agmap.sh) output:

| Key | Green sends | Red sends | | Key | Green sends | Red sends |
|---|---|---|---|---|---|---|
| G | S-\` | S-3 | | M | S-6 | S-4 |
| T | ' | 1 | | N | S-/ | 2 |
| F | S-' | 3 | | U | S-1 | 4 |
| R | S-5 | . | | H | S-min | , |
| E | S-0 | 5 | | I | S-7 | 6 |
| D | S-9 | S-= | | , | S-\\ | KP Enter |
| S | S-] | 7 | | O | S-, | 8 |
| W | S-[ | - | | . | S-. | S-8 |
| A | ] | 9 | | P | \` | 0 |
| Q | [ | = | | B | \\ | / |

Red also sends arrows on `C Y K L` and S-2 on `J`. Green on thumb keys sends nothing. Red `H`
and `R` send a plain `,` and `.`, indistinguishable from the normal keys, so they can't be
remapped. Side effect: white Shift + a red digit gives the green symbol with the same code.

## Install (Ubuntu)

kanata comes from apt (`kanata` 1.9.0), which ships a sandboxed system service running as
`_kanata` (already in the `input` group).

```
sudo mkdir -p /etc/kanata
sudo cp kanata/alphagrip.kbd /etc/kanata/alphagrip.kbd
sudo cp kanata/99-uinput.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
sudo setfacl -m g::rw /dev/uinput          # until the next reboot applies the rule
sudo mkdir -p /etc/systemd/system/kanata.service.d
sudo cp kanata/kanata-override.conf /etc/systemd/system/kanata.service.d/override.conf
sudo systemctl daemon-reload
sudo systemctl enable --now kanata
```

- Check: `systemctl status kanata`, `journalctl -u kanata -f`. The log should show
  `registering /dev/input/by-id/usb-SEJIN_AlphaGrip...` with no warning.
- After editing the config: copy it to `/etc/kanata/` and `sudo systemctl restart kanata`.
- Validate first with `kanata --check --cfg alphagrip.kbd`.
- Debug a key: stop the service, run `kanata --cfg /etc/kanata/alphagrip.kbd --debug` and
  read the `process recv ev` (input) and `key press` (output) lines.
- `Restart=always` retries every 3 s, so kanata picks up the AlphaGrip whenever it's plugged in.

## Learning it with Klavaro

`sudo apt install klavaro`, then copy the layouts:
`sudo cp klavaro/alphagripgreen_us.kbd klavaro/alphagripred_us.kbd /usr/share/klavaro/`.

- Klavaro's on-screen keyboard is a fixed flat grid; a layout file only sets which character
  sits on each position. The files map the AlphaGrip by finger, like the stock `alphagrip5_us`.
- Layout files are named `<name>_<country>.kbd` and listed under that country: keep **Clavier:
  USA** and pick `alphagrip5` (letters), `alphagripgreen` or `alphagripred` in the second menu.
- **Cours de base** is positional (lesson 1 = index rest keys, then middle, ring, pinky, then
  reach keys), so with the green or red layout it becomes a course for that layer. Lessons 1–20
  cover the layer; reset **Leçon** to 1 when switching layout. Hold the green/red shift
  throughout even though Klavaro doesn't ask for it.
- **Vitesse** / **Fluidité**: **Autres textes** (Ctrl+O) → **Ouvrir le fichier de textes** →
  `klavaro/alphagrip_code.words` or `alphagrip_code.paragraphs` → **Appliquer**. Klavaro keeps
  a copy, so remove and reload it after changing the file.
- `->` and `=>` are macros; Klavaro only drills single characters, so practise them in the
  words drill.

## Design notes

Ideas taken from the [AlphaGrip Google group](https://groups.google.com/g/alphagrip):

- Holding a right-thumb key while the left thumb presses another is awkward, so layers use
  finger keys only.
- The AG-5 may not register more than 2–3 keys at once depending on the keys, so chords are
  two keys and word jumps are single keys.
- AlphaGrip's own AutoHotkey script mapped Ent/BkSp to Ctrl/Alt; here that's tap-hold.
- Esc and `;` need cheap access (vim, template triggers).

## Hard-won lessons

- `/dev/uinput` on this machine is `root:input` with an ACL whose `group::` entry is `---`.
  `crw-rw----+` looks group-writable but the middle `rw` is the ACL *mask*; only the
  `user:gehel` entry (added at login) grants access. That's why kanata worked from a terminal
  but the `_kanata` service got "Permission denied" on uinput. Fixed by the udev rule plus
  `setfacl -m g::rw /dev/uinput`; `udevadm trigger` did not update the existing node.
- "Device or resource busy" when starting kanata means another kanata (usually the service
  with `Restart=always`) already grabbed the AlphaGrip.
- Matching by `linux-dev-names-include` grabs both AlphaGrip interfaces (keys and trackball);
  use the `-event-kbd` path with `linux-dev` instead.
- Don't infer what the green/red keys send from the stickers. Record each key by name with
  `scripts/agmap.sh`; one earlier version had the bracket ends backwards.
- When testing a rocker, a press near the middle can tip to the other end. The `--debug` log
  shows which code actually arrived.
- kanata's simulator (`cargo test --features simulated_output` in the kanata source, with a
  test calling `simulate(cfg, "d:lsft d:9 t:10 ...")`) is a reliable way to check what a config
  outputs without the device.
