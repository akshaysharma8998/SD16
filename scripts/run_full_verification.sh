#!/usr/bin/env bash
# Run in chip-env. Each stage keeps its log and any failed gate stays visible.
set -euo pipefail
TAG=${1:-review}
[[ $TAG =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ ]] || { echo "Invalid tag" >&2; exit 2; }
WORKDIR="${CHIP_WORK:-/foss/designs/work}/sd16_${TAG}"
PROJECT="${CHIP_PROJECT:-/foss/designs/chip}"
test -r "$PROJECT/README.md"
mkdir "$WORKDIR" || { echo "Choose a fresh tag. Existing work preserved." >&2; exit 2; }
cp -r "$PROJECT"/{Makefile,README.md,HANDOFF.md,docs,rtl,tb,openroad,analog,klayout,agent,model,scripts} "$WORKDIR/"
cd "$WORKDIR"
mkdir -p build/sim build/figures
export TAG
failed=0
stage() {
    local name=$1
    shift
    if "$@" 2>&1 | tee "build/$name.log"; then
        printf 'PASS  %s\n' "$name" >>build/stages.txt
    else
        printf 'FAIL  %s\n' "$name" >>build/stages.txt
        failed=1
    fi
}
stage check make check
stage band make band-sweep
stage pnr make pnr
if [[ -s runs/$TAG/final/nl/sd16_pro_dig_top.nl.v ]]; then
    stage gls make gls
    stage agent make agentic-ppa
fi
stage analog make analog-sim
stage pvt make pvt
stage rev2 make ota-rev2
stage cosim make cosim
stage active make active-layouts
stage converter make converter
stage interface make interface
stage island make island
stage schematics make schematics
if [[ -s runs/$TAG/final/gds/sd16_pro_dig_top.gds ]]; then
    stage assembly make integrate
    stage gallery make integrated-views
    stage top_drc python3 klayout/check.py build/integration/sky130_sd16_pro.gds
fi
stage drc make physical-checks
stage adc_physical make adc-physical
stage island_test make island-test
stage pulse make dac-transient
stage clock make clock-test
stage sense make sense-test
stage adc_devices make adc-devices
stage extracted_pvt make ota-extracted
stage dac_fft make dac-spectrum
stage adc_fft make adc-spectrum
if [[ -s runs/$TAG/final/gds/sd16_pro_dig_top.gds ]]; then
    stage figures make figures
fi
stage release make release
printf 'Independent run %s. Inspect stages.txt and release.log for the current results.\n' "$TAG" >build/PROVENANCE.md
stage export make export
cat build/stages.txt
exit "$failed"
