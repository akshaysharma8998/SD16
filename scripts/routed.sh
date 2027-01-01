#!/bin/bash
set -euo pipefail
run=${1:?supply a run directory}
dest="build/gls/$(basename "$run")"
cells="$PDK_ROOT/${PDK:-sky130A}/libs.ref/sky130_fd_sc_hd/verilog"
net="$run/final/nl/sd16_pro_dig_top.nl.v"
mkdir -p "$dest"
simulate() {
    local name="$1"
    shift
    iverilog -g2005 -DFUNCTIONAL -DUNIT_DELAY= -s tb_routed -o "$dest/$name.vvp" tb/tb_routed.v "$@"
    vvp "$dest/$name.vvp" "+out=$dest/$name.txt" | tee "$dest/$name.log"
    grep -q '^PASS routed stimulus ' "$dest/$name.log"
}
simulate rtl rtl/*.v
simulate gates "$cells/primitives.v" "$cells/sky130_fd_sc_hd.v" "$net"
cmp "$dest/rtl.txt" "$dest/gates.txt"
sha256sum "$net" "$dest/rtl.txt" "$dest/gates.txt" | tee "$dest/comparison.sha256"
echo "PASS functional netlist comparison (zero delay)"
