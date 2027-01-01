SHELL := /bin/bash
.SHELLFLAGS := -e -o pipefail -c
PYTHON ?= python3
PDK ?= sky130A
TAG ?= sd16
JOBS ?= 3
TOP := sd16_pro_dig_top
RTL := $(sort $(wildcard rtl/*.v))
SIM := build/sim
FLOW := librelane --manual-pdk -p $(PDK) -s sky130_fd_sc_hd --design-dir "$(CURDIR)" --condensed -j $(JOBS)
.PHONY: check model lint rtl-sim synthesis analog-sim pvt filter drc lvs pnr agentic-ppa figures release cosim export gls ota-rev2 band-sweep
.PHONY: active-layouts physical-checks dac-transient dac-spectrum adc-spectrum adc-devices clock-test sense-test ota-extracted floorplan
.PHONY: feedback showcase converter interface island adc-physical island-test integrate integrated-views schematics
check: model lint rtl-sim synthesis feedback
feedback: | $(SIM)
	iverilog -g2005 -s tb_feedback -o $(SIM)/feedback.vvp analog/interface/adc_feedback.v tb/tb_feedback.v
	vvp $(SIM)/feedback.vvp | tee $(SIM)/feedback.log
	grep -q '^PASS feedback' $(SIM)/feedback.log
	yosys -q -p 'read_verilog analog/interface/adc_feedback.v; synth -top adc_feedback; check -assert'
model:
	$(PYTHON) model/sd16_pro_model.py
	$(PYTHON) -c 'import json; r=json.load(open("build/sim/behavioral_summary.json")); assert r["gain_over_baseline_enob_bits"]>2.5, "G1 failed"'

lint:
	verilator --lint-only --top-module $(TOP) -Wall -Wno-UNUSEDSIGNAL $(RTL)

$(SIM):
	mkdir -p $@

$(SIM)/top.vvp: $(RTL) tb/tb_sd16_pro_loopback.v | $(SIM)
	iverilog -g2005 -s tb_sd16_pro_loopback -o $@ $^

$(SIM)/units.vvp: $(RTL) tb/tb_units.v | $(SIM)
	iverilog -g2005 -s tb_units -o $@ $^

build/vlt/Vtb_sd16_pro_loopback: $(RTL) tb/tb_sd16_pro_loopback.v | $(SIM)
	verilator --binary -j 2 --timing -Wno-fatal --top-module tb_sd16_pro_loopback --Mdir build/vlt $^ > build/verilator.log 2>&1 || { tail -30 build/verilator.log; exit 1; }

rtl-sim: $(SIM)/top.vvp $(SIM)/units.vvp build/vlt/Vtb_sd16_pro_loopback
	$(PYTHON) tb/units.py
	$(PYTHON) tb/regression.py

band-sweep: build/vlt/Vtb_sd16_pro_loopback
	$(PYTHON) tb/band_sweep.py

synthesis:
	test -s "$(PDK_ROOT)/$(PDK)/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
	mkdir -p build/synth
	PDK_ROOT="$(PDK_ROOT)" PDK="$(PDK)" yosys -Q -l build/synth/yosys.log -c openroad/synth.tcl > build/synth/console.log || { tail -30 build/synth/console.log; exit 1; }
	grep 'Chip area' build/synth/yosys.log | tail -1

filter:
	$(PYTHON) analog/magic/rc_layout.py
lvs: filter
cosim: filter | $(SIM)
	iverilog -g2005 -s tb_drive -o $(SIM)/drive.vvp rtl/dac_mod_ciff3.v tb/tb_drive.v
	vvp $(SIM)/drive.vvp
	$(PYTHON) analog/spice/cosim.py
drc: filter
	$(PYTHON) klayout/check.py build/rc/dac_rc_diff.gds
analog-sim: filter
	$(PYTHON) analog/spice/verify.py
	$(PYTHON) analog/spice/characterize.py
pvt:
	$(PYTHON) analog/spice/characterize.py --full
ota-rev2:
	$(PYTHON) analog/spice/characterize.py --full --rev2
active-layouts: filter
	$(PYTHON) analog/magic/active.py
	$(PYTHON) analog/magic/ota_layout.py
	$(PYTHON) analog/magic/sense_layout.py

converter:
	$(PYTHON) analog/magic/converter.py
interface:
	$(PYTHON) analog/magic/bridge.py
island:
	$(PYTHON) analog/magic/island.py
adc-physical:
	$(PYTHON) analog/spice/adc_physical.py sch --length 32
	$(PYTHON) analog/spice/adc_physical.py rc
island-test:
	$(PYTHON) analog/spice/island_test.py rc
schematics:
	$(PYTHON) analog/magic/schematics.py
integrate:
	$(PYTHON) klayout/integrate.py "runs/$(TAG)"
	$(PYTHON) klayout/connectivity.py
	$(PYTHON) klayout/sheet.py "runs/$(TAG)"
	$(PYTHON) klayout/macro_lvs.py
	$(PYTHON) klayout/abstract.py
integrated-views:
	$(PYTHON) klayout/showcase.py --integrated
	$(PYTHON) klayout/gallery.py --integrated
physical-checks:
	fail=0; for block in rc/dac_rc_diff rtz_driver/rtz_driver dac_rtz_diff_3v3/dac_rtz_diff_3v3 ota_core/ota_core adc_sense/adc_sense adc_dsm3_diff_3v3/adc_dsm3_diff_3v3 sd16_bridge/sd16_bridge sd16_analog/sd16_analog; do \
		$(PYTHON) klayout/check.py build/$$block.gds || fail=1; \
	done; for block in rc/dac_rc_diff dac_rtz_diff_3v3/dac_rtz_diff_3v3; do \
		$(PYTHON) klayout/contact_audit.py build/$$block.gds || fail=1; \
	done; exit $$fail

dac-transient: | $(SIM)
	iverilog -g2005 -s tb_drive -o $(SIM)/drive.vvp rtl/dac_mod_ciff3.v tb/tb_drive.v
	vvp $(SIM)/drive.vvp
	$(PYTHON) analog/spice/dac_pex.py
dac-spectrum: | $(SIM)
	iverilog -g2005 -s tb_dac_sine -o $(SIM)/dac_sine.vvp rtl/dac_mod_ciff3.v tb/tb_dac_sine.v
	vvp $(SIM)/dac_sine.vvp
	$(PYTHON) analog/spice/dac_spectrum.py
adc-spectrum:
	$(PYTHON) analog/spice/adc_fft.py
adc-devices:
	$(PYTHON) analog/spice/adc_devices.py
clock-test:
	$(PYTHON) analog/spice/clock_test.py
sense-test:
	$(PYTHON) analog/spice/sense_test.py
ota-extracted:
	$(PYTHON) analog/spice/characterize.py --full --extracted
floorplan:
	$(PYTHON) klayout/assemble_top.py "runs/$(TAG)"
	$(PYTHON) klayout/render_all_gds.py
showcase:
	$(PYTHON) klayout/showcase.py
	$(PYTHON) klayout/gallery.py
pnr:
	mkdir -p build
	$(FLOW) openroad/config.json --run-tag "$(TAG)" 2>&1 | tee "build/$(TAG).log"
agentic-ppa:
	$(PYTHON) agent/ppa_optimizer.py
	$(PYTHON) agent/digital.py "runs/$(TAG)"
figures:
	mkdir -p build/figures
	$(PYTHON) klayout/render.py "runs/$(TAG)"
	CHIP_ODB=$$(realpath runs/$(TAG)/*-openroad-fillinsertion/$(TOP).odb) CHIP_PNG="$(CURDIR)/build/figures/03_digital_pnr_openroad.png" openroad -gui -no_init -exit openroad/render.tcl
	$(PYTHON) scripts/report.py "runs/$(TAG)"
	$(PYTHON) scripts/review_figures.py "runs/$(TAG)"
	$(PYTHON) scripts/device_report.py
	$(PYTHON) scripts/physical_views.py
gls:
	bash scripts/routed.sh "runs/$(TAG)"
export:
	$(PYTHON) scripts/export.py "runs/$(TAG)"
release:
	$(PYTHON) scripts/release.py "runs/$(TAG)"
