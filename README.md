# SD16 — 16-Bit Dual-Voltage Mixed-Signal Delta-Sigma Data Converter (130 nm CMOS)

**End-to-End RTL-to-GDS Mixed-Signal ASIC | 1.8 V Routed Digital Core + 3.3 V Extracted Analog Island | Open-Source EDA + AI-Assisted Automation**

<p align="center">
  <img src="results/screenshots/11_gds_3d_top.png" alt="SD16 3D Integrated Mixed-Signal Die" width="88%"/>
</p>

Most mixed-signal chip projects stop at behavioral plots or RTL loopback. **SD16** takes a full 16-bit Delta-Sigma ($\Delta\Sigma$) ADC and DAC all the way through synthesizable Verilog-2005 RTL, OpenROAD place-and-route, custom transistor-level Xschem schematics, Magic physical layouts, full R+C parasitic extraction, native `ngspice` and `GTKWave` verification, and unified top-level GDSII integration on an open-source 130 nm CMOS process — verified against a strict **fail-closed release gate** that reports every verified pass alongside every remaining tapeout blocker.

---

## 1. Key Verified Results

| Domain | Metric | Verified Result | Status |
| :--- | :--- | :--- | :---: |
| **Top-Level Die** | Integrated GDSII Area & I/O | **1.809 mm²** (`1250.8 µm × 1446.6 µm`), **59 external pins** | Verified |
| **Top-Level Routing** | Inter-Macro Connections | **14 / 14** routes verified (`met1`–`met5`, `via1`–`via4`) | Verified |
| **Top-Level Signoff** | Primary KLayout DRC & Macro LVS | **0** primary DRC errors (FEOL, BEOL, OFFGRID, seal); **67 / 67** nets matched in Netgen LVS | Verified |
| **1.8 V Digital Core** | Area, Instances & Power | **0.324 mm²** (`41,421` instances, `27.72 mW` nominal TT), **0** route/DRC/LVS/antenna/max-cap errors | Verified |
| **Digital Clocking** | 160 MHz Nominal & Fast Timing | `nom_tt`: **+0.038 ns** setup / **+0.108 ns** hold; `nom_ff`: **+1.879 ns** / **+0.031 ns** | Verified |
| **Digital Loopback** | Calibrated Spectral Performance | **98.101 dB SNDR / 16.0035 ENOB** (`OSR = 256`, 625 kS/s, 4096-pt FFT, Verilator/Icarus bit-exact) | Verified |
| **Gate-Level Sim** | Zero-Delay Routed GLS | **Bit-exact** across **9,220 clocks** (`73` PCM samples, 25/25 output bits) | Verified |
| **3.3 V Analog Island** | Full R+C Extracted Netlist | **766 devices**, **24,108** parasitic resistors, **14,208** parasitic capacitors; standalone Magic DRC & Netgen LVS clean on every hard block | Verified |
| **Analog Circuits** | Extracted OTA, Comparator & LPF | **80.23 dB** TT extracted OTA DC gain; **48 / 48** comparator corner decisions passed; **9.443 MHz** extracted passive RC LPF | Verified |
| **R+C Transients** | Full Extracted Island Operation | Both ADC (`+1.0 / -1.0`) and DAC (`+1.398 V / -0.643 V`) paths active; 256-symbol DAC pulse (`0` mismatches, `0.100 V` RTZ residual) | Verified |

### Remaining Tapeout Blockers (Fail-Closed Engineering Prototype)
This design is intentionally kept at **engineering prototype** status until four documented silicon closure items are resolved:
1. **Slow-Corner Digital Timing & Slew:** `nom_ss` (`-5.329 ns` setup) / `max_ss` (`-5.571 ns` setup) and `1,127` max-slew violations at 160 MHz (`0` max-cap violations).
2. **Extracted OTA Bandwidth & Phase Margin Across PVT:** Post-layout interconnect parasitics lower `ota_core` TT phase margin from `62.35°` (schematic) to `37.22°` (`30.97°–45.34°` across 32 PVT + Monte Carlo cases).
3. **Full Coherent Post-Layout ADC & DAC FFTs:** 4,096-symbol TT extracted DAC FFT currently measures `58.82 dB` SNDR (`9.478` ENOB); longer coherent post-layout ADC/DAC FFTs are required to close the 16-bit target.
4. **Secondary DRC & Flat Mixed-Signal LVS:** `80` secondary-deck precision resistor contact markers (`64 licon.1`, `16 licon.7` inside `dac_rtz_diff_3v3`) and full flat (non-black-box) device-level mixed-signal LVS.

---

## 2. System Architecture

SD16 partitions the die into two isolated voltage domains separated by a guarded isolation corridor and bridged by 14 verified inter-macro routes:

### 2.1 3.3 V Custom Analog Island (`analog/`, `xschem/`)
- **ADC Modulator (`adc_dsm3_diff_3v3`, 607 extracted devices):** Third-order fully differential switched-capacitor CIFF modulator clocked at `160 MHz`, using double-cascode folded-cascode OTAs with switched-capacitor common-mode feedback (SC-CMFB), constant-$V_{GS}$ bootstrapped input switches, non-overlapping clock generation, and StrongARM clocked comparators (`adc_sense`).
- **Dual-Voltage Bridge (`sd16_bridge`, 127 devices):** Cross-coupled `1.8 V ↔ 3.3 V` level shifters isolating digital switching noise from analog nodes.
- **DAC Output Path (`dac_rtz_diff_3v3`, 32 devices):** Differential 3.3 V return-to-zero (RTZ) driver reducing intersymbol interference, followed by a balanced 2nd-order passive RC reconstruction filter (`9.443 MHz` extracted cutoff).

### 2.2 1.8 V Synthesized & Routed Digital Core (`rtl/`, `openroad/`)
Seven synthesizable Verilog-2005 modules operating at `160 MHz` (`6.25 ns` period):
- **`adc_cic_sinc4.v`:** Fourth-order Sinc4 CIC decimator supporting selectable `OSR = 64 / 128 / 256 / 512`, built with **19-bit limb-pipelined 38-bit modulo arithmetic** to break wide carry chains at 160 MHz.
- **`adc_fir_droop.v`:** 15-tap symmetric linear-phase FIR filter compensating Sinc4 passband droop.
- **`adc_cal_stage.v`:** Signed 16-bit DC offset trim + unsigned Q2.14 gain multiplier (`0x4000 = 1.0x`) with saturation flags.
- **`dac_mod_ciff3.v`:** Third-order parallel-precompute CIFF modulator (`b = [0.50, 0.45, 0.35]`, `c = [1.50, 1.25, 0.90]`, `±21299` clamp) with **24-bit Galois LFSR TPDF dither** precomputing all three feedback branches in parallel so the quantizer drives only the final mux select.
- **`bist_gen.v`:** On-chip PRBS-15 and programmable sine-LUT built-in self-test generator.
- **`spi_csr_regs.v`:** 24-bit SPI Mode-0 slave register bank (`0x00–0x05`, silicon ID `0x5D16`, 2-FF CDC).
- **`sd16_pro_dig_top.v`:** Top-level digital wrapper integrating ADC/DAC DSP paths, loopback mux, BIST, and SPI CSRs.

#### SPI Control & Status Register Map (`spi_csr_regs.v`)
| Addr | Register | Default | Description |
| :--- | :--- | :--- | :--- |
| `0x00` | `CTRL` | `0x000D` | `core_en`, `osr_sel[1:0]`, `dither_en`, `fir_en`, `loopback_en`, `rtz_en`, `bist_en`, `pd_adc`, `pd_dac` |
| `0x01` | `ADC_OFFSET` | `0x0000` | Signed 16-bit DC offset trim |
| `0x02` | `ADC_GAIN` | `0x4000` | Unsigned Q2.14 gain calibration (`0x4000 = 1.0x`) |
| `0x03` | `BIST_CFG` | `0x0001` | BIST mode (`0 = PRBS-15`, `1 = sine LUT`) and frequency step |
| `0x04` | `STATUS` | `RO` | `ready`, `adc_sat_sticky`, `dac_sat_sticky`, `bist_active`, `rev (0x10)` |
| `0x05` | `ID_REG` | `0x5D16` | Read-only silicon ID register |

---

## 3. Repository Structure (Ordered by Design Flow)

| Folder / File | Stage | Contents |
| :--- | :--- | :--- |
| `docs/` | **1. Specification** | System architecture specification (`SPEC.md`) and open-source EDA setup (`ENVIRONMENT.md`) |
| `model/` | **2. Behavioral Model** | Python $\Delta\Sigma$ modulator benchmark (`sd16_pro_model.py`, +3.461 ENOB flagship gain) |
| `rtl/` | **3. Digital RTL** | 7 synthesizable Verilog-2005 modules for the 160 MHz digital core |
| `tb/` | **4. Digital Verification** | Verilator/Icarus loopback, unit, SPI, routed GLS testbenches & FFT scripts |
| `analog/` | **5. Custom Analog** | Parametric Magic layout scripts (`magic/`), ngspice testbenches (`spice/`), interface model |
| `xschem/` | **6. Schematics** | Transistor-level & top-level Xschem schematics (`.sch`), symbols (`.sym`) & netlists |
| `openroad/` | **7. Digital P&R** | LibreLane/OpenROAD floorplan, SDC timing constraints (`160 MHz`) & synthesis scripts |
| `klayout/` | **8. Top-Level Integration** | GDSII top-level assembly, inter-macro routing, DRC, macro LVS & rendering scripts |
| `agent/` | **9. AI-Assisted EDA** | 20-point digital/analog PPA Pareto optimizer & automated repair scripts |
| `scripts/` | **10. Verification & Release** | Full regression runner, fail-closed release gating & SHA-256 verification scripts |
| `integration/` | **11. Verified GDSII** | Integrated top-level `sky130_sd16_pro.gds`, `.lef`, netlists, DRC & Netgen LVS logs |
| `viewer_3d/` | **12. Interactive 3D Viewer** | Offline browser-based 3D GDSII metal-stack viewer (`sd16_3d.html`) |
| `results/` | **13. Visual Evidence** | Native `ngspice`/`GTKWave`/3D screenshots, 2D physical layouts, schematics & FFT/Bode/PPA plots |

---

## 4. Layout & Verification Gallery

### Physical Layouts (2D & 3D GDSII)
| Top-Level Integrated GDSII (`1.809 mm²`) | Routed 1.8 V Digital Core (`0.324 mm²`, OpenROAD) |
| :---: | :---: |
| <img src="results/layouts/02_top_level_gds_chip.png" width="100%"/> | <img src="results/layouts/03_digital_pnr_openroad.png" width="100%"/> |

| 3D Analog Island (`766 Devices`, R+C Extracted) | Custom Magic ADC Layout (`adc_dsm3_diff_3v3`) |
| :---: | :---: |
| <img src="results/screenshots/08_gds_3d_island.png" width="100%"/> | <img src="results/layouts/04_analog_adc_layout_magic.png" width="100%"/> |

### Verified Spectral, Analog & Native Software Captures
| Calibrated Loopback FFT (`98.101 dB / 16.0035 ENOB`) | Extracted OTA Bode Across PVT & Monte Carlo (`80.23 dB`) |
| :---: | :---: |
| <img src="results/plots/10_digital_loopback_fft.png" width="100%"/> | <img src="results/plots/07_ota_bode_pvt_mc.png" width="100%"/> |

| Native `ngspice` Full R+C Island Transient | Native `GTKWave` Calibrated Digital Loopback |
| :---: | :---: |
| <img src="results/screenshots/01_ngspice_island.png" width="100%"/> | <img src="results/screenshots/05_gtkwave_loopback.png" width="100%"/> |

| Xschem Folded-Cascode OTA Schematic | AI-Assisted 20-Point PPA Pareto Exploration |
| :---: | :---: |
| <img src="results/schematics/ota_fc2.png" width="100%"/> | <img src="results/plots/11_agentic_ppa_pareto.png" width="100%"/> |

---

## 5. AI-Assisted EDA Automation Loop

Architecture, transistor topologies, pipelining strategies, and the signoff bar remained strictly engineer-owned, while AI agents (**Gemini** and **Codex**) accelerated four bounded physical-design workflows (`agent/`, `scripts/`, `analog/magic/`, `klayout/`):
- **Parametric EDA Scripting:** Generating and refactoring deterministic Magic, KLayout, and ngspice layout/extraction scripts.
- **20-Point PPA Exploration:** Running 20 post-CTS digital floorplan/sizing trials (8 Pareto-optimal points) and 20 analog OTA bias/sizing trials.
- **Report Triage:** Parsing multi-corner STA, DRC, and LVS logs to isolate critical paths and layout markers rapidly.
- **Fail-Closed Regression Gating:** Maintaining automated verification scripts that immediately block release on any open silicon violation.

---

## 6. Toolchain & Reproduction

- **Process:** Open-Source 130 nm Dual-Oxide CMOS PDK (`sky130A`)
- **EDA Flow:** `Yosys` · `Verilator` · `Icarus Verilog` · `GTKWave` · `LibreLane` · `OpenROAD` · `Xschem` · `ngspice` · `Magic` · `Netgen` · `KLayout`

```bash
# 1. Run behavioral Delta-Sigma benchmark
python3 model/sd16_pro_model.py

# 2. Run RTL unit & calibrated 16-bit digital loopback verification
python3 tb/regression.py

# 3. Run full end-to-end verification pipeline (requires IIC-OSIC-TOOLS + SKY130A)
bash scripts/run_full_verification.sh run1
```

To inspect the die interactively in 3D, open `viewer_3d/sd16_3d.html` in any modern browser via a local HTTP server (`python3 -m http.server` inside `viewer_3d/`).

---

## 7. Author

**Akshay Sharma**  
Department of Electronics and Communication Engineering, Vellore Institute of Technology (VIT), Chennai, India
