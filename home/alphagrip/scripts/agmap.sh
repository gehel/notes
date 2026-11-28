#!/bin/bash
# Records exactly which key codes each AlphaGrip key sends with the green and
# red shifts. Run with: sudo bash agmap.sh   (it stops kanata while it runs)
set -u
DEV=/dev/input/by-id/usb-SEJIN_AlphaGrip_AG5_USB_Keyboard-event-kbd
LOG=$(mktemp)
RESULT=agmap-result.txt
: > "$RESULT"

systemctl stop kanata 2>/dev/null
# --grab: the AlphaGrip's keys don't reach the terminal while recording
stdbuf -oL evtest --grab "$DEV" > "$LOG" 2>&1 &
EVPID=$!
trap 'kill $EVPID 2>/dev/null; rm -f "$LOG"; systemctl start kanata 2>/dev/null' EXIT
sleep 1

KEYS="G T F R E D S W A Q M N U H I , O . P B C Y K L J V X Z"
echo "For each prompt: hold the shift on the AlphaGrip, press the key, release both,"
echo "then press Enter on the LAPTOP keyboard. Press Enter without anything to skip."
echo
for layer in green red; do
  for k in $KEYS; do
    start=$(wc -l < "$LOG")
    read -r -p "$layer shift + $k  -> then Enter: " _
    codes=$(tail -n +"$((start + 1))" "$LOG" | grep "EV_KEY" | grep "value 1" \
            | sed -n 's/.*(\(KEY_[A-Z0-9_]*\)).*/\1/p' | tr '\n' ' ')
    echo "$layer $k: ${codes:-nothing}" | tee -a "$RESULT"
  done
done
echo
echo "Done. Results are in $(pwd)/$RESULT"
