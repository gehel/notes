# RC car

Home-built RC car driven from a FrSky Taranis X-Lite (S/Pro) running OpenTX 2.3, configured
with OpenTX Companion (`companion23`).

**Active work:** none. The car model is set up and was verified on the bench on 2026-11-22
(see "Checks before the first run"). On 2026-12-06 the steering was inverted and SB got three
speed modes. On 2026-12-24 the steering range was limited to ±70 in the config. Still open:
check the ±70 steering limit on the car (no buzzing or binding at full lock), and take a backup of the final configuration (see "Backups"). History is
in [`changelog.md`](changelog.md).

## Hardware

| Part | Model | Notes |
|---|---|---|
| Radio | FrSky Taranis X-Lite (S/Pro), OpenTX 2.3 | Internal ISRM module (ACCESS) |
| Receiver | FrSky Archer Plus R6 | ACCESS. Pin *n* = CH *n* by default. 3.5–10 V |
| ESC | Hobbywing Quicrun WP 10BL120 | Brushless, 120 A. BEC set to **6 V** (verified: RxBt = 6.1 V). Powers the receiver and servo. No telemetry output |
| Steering servo | — | Receiver pin 1 |

## Control layout

![X-Lite switch layout](X-Lite%20switch%20layout.jpg)

- **Left stick, vertical → throttle** (CH2, ESC on receiver pin 2).
- **Right stick, horizontal → steering** (CH1, servo on receiver pin 1).
- **SA → safety switch**: **down (pushed away from you) = safe**, which forces the throttle to
  neutral. Up (toward you) = armed.
- **SB → speed mode**: **up = 100%**, middle = 50%, **down = 20%**. This limits forward *and*
  reverse/brake (see the Inputs tab).

Up and down in these notes are the opposite of Companion's switch arrows: the safe SA
position is `SA↑` in Companion, and SB up (full speed) is `SB↓`. See "Hard-won lessons".

Companion names the sticks after airplane controls, and which physical stick is which depends
on the stick mode (**Radio Settings → Stick mode**):

| Mode | Left stick, vertical | Right stick, horizontal |
|---|---|---|
| Mode 2 | `Thr` | `Ail` |
| Mode 1 | `Ele` | `Ail` |

This radio is in **Mode 2**, which the configuration below assumes. In Mode 1, use `Ele`
instead of `Thr` as the throttle source.

## Current config and backups

`frsky-taranis-x-lite-pro.otx` is the **current config**: the file Companion edits and saves,
and the one written to the radio. Any change made on the radio itself (trims, alarms) isn't in it until you read the radio back into Companion and save
over it.

`backups/` holds `.otx` exports of the radio's models and settings, read with Companion.

- `backups/backup-22.11.2026.otx` — taken before the car model was created. It contains the
  radio settings and 3 models (`model1`–`model3`).

To take a new backup: turn the radio on with USB connected, choose **USB Storage (SD)**, then
use **Read Models and Settings from Radio** in Companion and save the file as
`backups/backup-<dd.mm.yyyy>.otx`.

## Model configuration (Companion)

Create the model in an empty slot so the existing models stay untouched.

**Setup tab**
- Internal module: **ACCESS**, channels CH1–8, Receiver 1.
- Throttle warning: **off**. Neutral is mid-stick, so the "throttle at the bottom" check
  would always fire. The SA safety switch replaces it.
- Throttle trim idle only: **off**.
- Failsafe: **Custom**, CH1 = 0, CH2 = 0. On ACCESS, this is stored in the receiver.

**Inputs tab**
- `I1 Steer`: source `Ail`, weight 100, expo 20 (softer steering near the center). The first
  version of the model had the wrong source here (a stick mix-up, something like
  `Ail`/`Ele`), which put steering on the left stick. Fixed in the model's config.
- `I2 Thr`: source `Thr`, three lines, one per SB speed mode. OpenTX uses the first line
  whose switch is on, and the input outputs **0** when no line is on.

  | Line | Weight | Switch (Companion) | Speed mode |
  |---|---|---|---|
  | 1 | 100 | `SB↓` | up: full speed |
  | 2 | 50 | `SB-` | middle |
  | 3 | 20 | `SB↑` | down: slow |

  Weight scales both stick directions, so reverse and brake are limited with forward speed.
  This can't be split: the ESC decides between brake and reverse from the same stick-down
  signal. All three lines must sit under `I2`. A line on another input (`I3`…) isn't mixed
  into CH2.

**Mixes tab**
- CH1 ← `I1 Steer`, 100%.
- CH2 ← `I2 Thr`, 100%.

**Outputs tab**
- CH1: **Invert** ticked (since 2026-12-06: right stick left turned the car right). Subtrim 0.
  **Min -70, Max +70** (since 2026-12-24) to limit the steering range. OpenTX scales the output
  to these limits, so the full stick travel stays usable. Lower them if the servo buzzes or
  binds at full lock. Use **Subtrim** to make the car drive straight. OpenTX reverses the channel *after* subtrim and Min/Max, so toggling
  Invert moves an existing subtrim to the other side. Recheck tracking after toggling it.
- CH2: leave it alone. The ESC learns its direction and range during calibration. The speed
  modes live in the input so that this range stays the one the ESC learned.

**Special Functions**
- `SF1: SA↑ → Override CH2, value 0`. `SA↑` is Companion's name for the safe position, which
  these notes call SA down (pushed away from you). **The value must be 0, not -100**: on a
  car ESC, -100 is full brake or full reverse.

**Telemetry**

Sensors can only be discovered on the radio, with the receiver bound and powered (TELEMETRY
page → Discover new sensors). Discovered on 2026-11-22:

| # | Sensor | Reading | Meaning |
|---|---|---|---|
| 1 | RSSI | 100 | Signal strength. Default alarms: low 45, critical 42 |
| 2 | A2 | 0 V | Receiver analog input. Nothing is connected to it |
| 3 | RxBt | 6.1 V | Receiver supply, which is the ESC's BEC voltage |
| 4 | VFR | 100 % | Share of valid frames received |

Low-BEC alarm (to do):
- Logical Switch `L1: a<x RxBt 5.5V`, Duration 2 s.
- `SF2: L1 → Play Value RxBt, repeat 10s`. Optionally `SF3: L1 → Haptic`.
- Telemetry Screen 1: Values, showing `RSSI`, `RxBt`, `VFR`.

There's no main battery voltage, because the ESC sends no telemetry. RxBt stays at about 6 V
until the pack is nearly empty, so the ESC's low-voltage cutoff is what protects the LiPo.

Before writing to the radio, check the model in Companion's **Simulator**: steering moves CH1
only (±70 at full stick), throttle moves CH2 only, SA holds CH2 at 0, and full throttle up/down gives CH2 ±100,
±50 and ±20 in SB's three positions. Then use **Write Models and Settings to Radio**.

## Registering and binding the receiver (on the radio)

1. **Register (once per receiver).** Model Setup → Internal RF → **[Register]**. Hold the
   receiver's **F/S button** while you power it on. When its name appears on the radio, select
   it and confirm. Then unpower the receiver.
2. **Bind.** Receiver 1 → **[Bind]**. Power the receiver on without pressing the button, pick
   it from the list, then power-cycle the receiver.

If registration fails, check that the receiver is running ACCESS firmware and not ACCST D16.
Archer Plus receivers can be flashed with either.

## ESC throttle calibration

Do this after the model is set up and bound, **with the wheels off the ground**. This is the
usual Hobbywing Quicrun procedure; check it against the ESC manual.

1. Turn the radio on, put **SB up (full speed)**, and put the throttle stick at
   **mid-travel** (neutral). In a reduced speed mode the ESC would learn 50% or 20% as full
   throttle.
2. Hold **SET**, switch the ESC on, and release SET when the red LED starts flashing.
3. Neutral: press SET. The green LED flashes once.
4. Full forward (stick up): press SET. Green flashes twice.
5. Full reverse/brake (stick down): press SET. Green flashes three times.
6. The motor becomes active after about 3 seconds.

Run the calibration again after any change to CH2: direction, limits or trim.

**Running mode:** in forward/brake/reverse mode, reverse needs a double push: stick down to
brake, back to neutral, then down again.

**BEC voltage:** only choose 7.4 V if the steering servo is rated for it.

## Checks before the first run

With the wheels off the ground. All passed on 2026-11-22, after the ESC calibration:

- [x] Steering goes the right way and the car tracks straight (subtrim).
- [x] Throttle up = forward, down = brake/reverse.
- [x] SA down (safe) keeps the motor stopped whatever the throttle stick does.
- [x] Failsafe: turn the radio off with throttle applied. The motor must stop.

Added on 2026-12-06:

- [x] SB speed modes: up = full speed, middle = half, down = slow.

## Hard-won lessons

- Double-check each input's stick source in the Simulator or Channel Monitor before writing the
  model. A mixed-up source (`Ail`/`Ele`/`Rud`) put steering on the left stick here.
- Check in the Channel Monitor which receiver pin each device is on. With the ESC and servo
  swapped, the SA override and the failsafe protected the servo instead of the motor.

- In OpenTX, a channel at **0** is neutral (1500 µs) for a car ESC. **-100** is full brake or
  reverse, so never use -100 for a throttle cut or failsafe on the car.
- On Mode 2, the left vertical axis usually has no centering spring, so neutral is wherever you
  leave the stick at mid-travel. It's worth checking whether the gimbal can be made
  self-centering on that axis.
- Companion's switch arrows are the opposite of how these notes say up and down: the safe SA
  position ("down", pushed away from you) is `SA↑`, and SB up (full speed) is `SB↓`. Don't
  trust the arrow. On the radio's MODEL → INPUTS page, the active line is shown in **bold**,
  so move the switch through its positions and watch which line lights up.
- An input with no active line outputs 0. A first attempt at the SB speed modes gave 100% in
  one position and nothing in the other two, because `I2` had only one line that could turn
  on. Check that all of an input's lines sit under the same `I<n>` label.
- The `.otx` file is a zip of raw OpenTX 2.3 structs, so you can check a change by
  `unzip`-ing it and diffing `xxd` dumps of the model file. The car is `MODELS/model3.bin`
  (named `car`). Offsets in that file: mixes at `0x39` (20 bytes each), outputs at `0x539`
  (11 bytes per channel: the 32-bit little-endian word at +0 holds Min in bits 0–10 and Max in
  bits 11–21, both signed, in 0.1% steps, as offsets from -100 and +100; Invert = bit 12 of the
  16-bit word at +4), inputs at `0x699`
  (17 bytes per line), logical switches at `0xD59`, special functions at `0xF99`.
- To run Companion in English on this French system:
  `env LC_ALL=C.UTF-8 LANGUAGE=en companion23`. No `en_*` locale is installed, but `C.UTF-8`
  is enough. You can also set it permanently in **Paramètres → Paramètres de l'application →
  Langue**.
