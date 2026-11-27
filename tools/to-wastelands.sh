#!/bin/sh
set -eu
# Drive a running re-nova.exe, loaded from the start-of-game save (build/saves/new-game-nova/ in slot 1),
# through the training quests into Steel Wastelands 1's first field. Each lesson's moves are the ones
# that cleared it by hand (2026-11-25/26); to-quest.py carries the dialogue, help panels, speakers'
# messages and loading between lessons, so a lesson starts only once the player has control.
# usage: sh tools/to-wastelands.sh <folder with re-nova.exe> [screenshot dir]
# Requires a local build/screens/wastelands.png of the first field at spawn.
B=${1:?folder with re-nova.exe}
O=${2:-build/to-wastelands}
D="python -X utf8 -I third_party/recomp/tools/v3kdrive.py"
Q="python -X utf8 -I tools/to-quest.py"
mkdir -p "$O"
if [ ! -f build/screens/wastelands.png ]; then
    echo 'Capture a Steel Wastelands 1 spawn reference with tools/to-quest.py --capture wastelands <png>' >&2
    exit 1
fi
step() { echo "== $1"; }
run() { $D "$B" --exe re-nova.exe run "$1" > /dev/null; }
# until the player has control: no dialogue, panel, speaker's message or loading screen
field() { $Q "$B" --here --until field --timeout 300 --shots "$O/$1"; }

step "boot, load, story, training room"
$Q "$B" --until field --timeout 600 --shots "$O/training"
step "movement: over the crates to the arrows, then step out and back in (the quest counts entering)"
run "wait 3000,hold:ls_up:3500,hold:ls_up+cross:900,hold:ls_up:300,hold:ls_up+cross:900,hold:ls_up:300,hold:ls_up+cross:900,hold:ls_up:300,wait 1500,hold:ls_down:350,wait 2500,shot:$O/1-movement.png"
run "wait 5000"
field attack-ready
step "attack"
run "wait 3000,hold:ls_up:1800,wait 2500,square*6,triangle,wait 600,square*6,triangle*2,wait 1500,square*6,wait 2500,shot:$O/2-attack.png"
run "wait 6000"
field guard-ready
step "guard: until the timer runs out"
run "wait 2000,hold:ls_up:1800,wait 2500,hold:triangle:4000,wait 300,hold:triangle:4000,wait 300,hold:triangle:4000,wait 300,hold:triangle:4000,wait 300,hold:triangle:4000,wait 300,hold:triangle:4000,wait 300,hold:triangle:4000,wait 2500,shot:$O/3-guard.png"
run "wait 6000"
field annihilate-ready
step "annihilate: four enemies, locking on and turning to the next"
run "wait 2000,hold:ls_up:1800,wait 2000"
for i in 1 2 3 4 5 6; do
    run "l,square*6,triangle,square*6,triangle,hold:ls_down:500,wait 500"
done
run "wait 1500,shot:$O/4-annihilate.png"
step "cutscenes, chapter card, story, the field quest"
run "wait 8000"
$Q "$B" --here --until wastelands --timeout 600 --shots "$O/wastelands-ready"
run "wait 2000,frame:$O/5-wastelands.png"
test -s "$O/5-wastelands.png"
echo "to-wastelands: final field capture at $O/5-wastelands.png"
