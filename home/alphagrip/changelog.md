# AlphaGrip changelog

## 2026-11-28

- Started a kanata config for coding on the AlphaGrip AG-5 (Linux, kanata 1.9.0 from apt).
  First versions used Space/Tab layers with mnemonic symbol placement and a US output layout.
- Photographed the unit (back, top, front) and redrew the cheat sheet from the photos as a
  schematic: one row per finger, rockers as joined inner/outer pairs, thumb clusters around the
  trackball.
- Reviewed the AlphaGrip Google group for coding layouts. Applied: finger-only layers (no
  right-thumb hold + left-thumb press), Nav arrows under the right fingertips, single-key word
  jumps, Ent/BkSp tap-hold as Ctrl/Alt, `;` and `:` on a layer.
- Switched the output to the Swiss French layout (no more switching to US): every symbol
  translated with `fork`/`unshift`/AltGr, Y/Z swapped, dead keys followed by Space.
- Found the green/red shifts send no key of their own (evtest). Moved the coding symbols onto
  the green layer by remapping each green key's US combination; red keeps digits and arithmetic;
  Space holds the displaced stock green symbols.
- Measured every green/red key with `scripts/agmap.sh` after green `E` gave `)`: the firmware
  sends closing brackets on the inner rocker ends, and T/P, O/. differ from the assumed
  legends. Rebuilt the translation table from the measurements; kept the brackets in firmware
  order (v8). All 47 green/red/Space keys checked in kanata 1.9.0's simulator.
- Installed as the packaged system service: config in `/etc/kanata/alphagrip.kbd`, drop-in
  override (`ExecStart`, `Restart=always`). Fixed uinput "Permission denied" for `_kanata`
  with a udev rule and `setfacl -m g::rw /dev/uinput`. Verified on the device: service running,
  Y/Z correct, green brackets correct.
- Added Klavaro layouts `alphagripgreen_us` / `alphagripred_us` (basic courses for the green
  and red layers) and symbol drills (`.words`, `.paragraphs`).
- Rearranged Nav (config v9). Right index is now a d-pad (`M` ↑, `H` ↓, `N` ←, `U` →); the
  other right rockers go back on the fingertip end and forward on the outer end (`I`/`,`
  word, `O`/`.` Home/End, `P`/`B` PgUp/PgDn). Left index edits (`T` copy, `F` paste, `R`
  undo, `G` redo). Modifiers moved one finger out (`E S A` = Shift Ctrl Alt, `Q` Super) so
  Shift and Ctrl stay on separate rockers; `D` = Del. `kanata --check` passes; cheat sheet
  and `layer-nav.png` updated (re-rendered with headless Chromium). Installed to
  `/etc/kanata/` and checked on the device: works.
