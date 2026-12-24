# RC car changelog

## 2026-11-22

- Backed up the radio before any change: `backups/backup-22.11.2026.otx` (radio settings + 3
  existing models).
- Created the car model in Companion (steering on CH1 from `Ail`, throttle on CH2 from `Thr`,
  SA override of CH2 to 0, custom failsafe at neutral) and wrote it to the radio.
- Registered and bound the Archer Plus R6 over ACCESS.
- Discovered the telemetry sensors: RSSI 100, A2 0 V, RxBt 6.1 V, VFR 100 %. RxBt confirms the
  ESC's BEC is at 6 V and powers the receiver.
- Set up the low-BEC alarm and the telemetry screen on the radio.
- First tests: the left stick's horizontal axis drove the ESC and its vertical axis drove the
  steering servo. Cause found: the ESC was plugged into receiver pin 1 and the servo into pin 2,
  the opposite of the plan. Swapping them back fixes the channel order. Steering still sits on
  the left stick, which suggests the radio is in stick Mode 3, not Mode 2 (not yet checked).
  While the plugs were swapped, the SA safety override and the failsafe acted on the servo,
  not the ESC.
- Swapped the plugs back to the plan (servo on pin 1, ESC on pin 2) and corrected the car
  model's steering input so steering is on the right stick's horizontal axis.
- Calibrated the ESC (neutral, full forward, full reverse). Bench checks with the wheels off the
  ground all passed: steering direction and trim, forward/brake/reverse, SA safety override,
  and failsafe (radio off → motor stops).
- Correction to the stick-mode guess above: the radio was already in Mode 2. The steering
  problem was a wrong input source in the car model (a stick mix-up), fixed in the model's
  config.
- Recorded the SA positions: down (pushed away from you) = safe, up (toward you) = armed.
- Still to do: back up the final configuration into `backups/`.
- Committed `frsky-taranis-x-lite-pro.otx` as the current config: the file saved by Companion,
  not read back from the radio.

## 2026-12-06

- Steering was reversed: right stick left turned the car right. Ticked **Invert** on CH1 in the
  Outputs tab. CH1 has no subtrim, so inverting didn't move the center.
- Added three speed modes on SB as three lines on input `I2 Thr`. Each line has a switch and a
  weight, and OpenTX uses the first line whose switch is on. SB up = 100%, middle = 50%,
  down = 20% (10% was the first idea). The weight also limits reverse and brake, as intended:
  the radio can't limit reverse without brake, because the ESC tells them apart from the
  same stick-down signal.
- First attempt: 100% in one SB position and 0 in the other two. An input with no active line
  outputs 0, so `I2` had only one line that could turn on. In the saved config all three
  lines now sit under `I2`. Reported working on the car.
- Saved the new config over `frsky-taranis-x-lite-pro.otx`. Diffing the decoded files
  against the 2026-11-22 version: only the car model (`model3.bin`) and one radio-settings
  field changed. The car model diff is the CH1 Invert bit plus the two new `I2` lines.
- Found while decoding: Companion's arrows are the opposite of the notes' up/down.
  `SF1` (the SA safety override) is on `SA↑`, and SB full speed is on `SB↓`. Recorded both in
  the README.
- Documented in the README how to decode the `.otx` model file to check a change.

## 2026-12-24

- Limited the steering range: CH1 Min -70 / Max +70 in the Outputs tab (was ±100). Saved over
  `frsky-taranis-x-lite-pro.otx`. Checked by decoding the file: Min -70.0, Max +70.0, Invert
  still on, Subtrim 0. Nothing else changed in the car model, and `model1`/`model2` are
  untouched. Two adjacent bytes also changed in the radio settings (`radio.bin`, offset
  `0x56`), not identified.
- Still to do: confirm on the car that full lock is right on both sides.
