#!/usr/bin/env bash
# Run inside chip-env from the completed run's writable work directory.
set -euo pipefail
test -s build/integration/sky130_sd16_pro.gds
test -s build/xschem/sky130_sd16_pro.sch
: "${DISPLAY:?Start chip-env with the Ubuntu display enabled}"
export SD16_PAIRED=1
klayout -s -rm klayout/open_chip.py >build/layout_window.log 2>&1 &
layout_pid=$!
(
    cd build/xschem
    xschem --rcfile "$PDK_ROOT/sky130A/libs.tech/xschem/xschemrc" --tcl "append XSCHEM_LIBRARY_PATH :$PWD" \
        -o "$PWD" --command 'wm geometry . 950x820+960+5; xschem zoom_full' sky130_sd16_pro.sch
) >build/sheet_window.log 2>&1 &
wait "$layout_pid"
wait
