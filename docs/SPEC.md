# sky130_sd16_pro engineering specification v1.3

The digital interface below describes the digital6 implementation. Electrical, physical and verification limits remain project targets. See [measured results](DIGITAL6.md) before using any views.

### Implemented top-level boundary

`sky130_sd16_pro` contains `sd16_pro_dig_top` and `sd16_analog`. The digital pin list in section 3 describes the inner core. At the macro boundary the ADC and DAC symbol buses, DAC valid, RTZ and both power-down requests are internal. Clock and reset are shared. The top exports 59 physical pins, grouped into 29 Verilog ports. The generated Xschem sheet and SPICE wrapper define the positional order. Use named Verilog ports.

* Supply pins are `vccd`, `vssd`, `vdda`, `vssa`. The bridge low-voltage section uses `vccd` with the analog return. Ground offsets and power sequencing still need validation.
* Analog inputs are `vinp` and `vinn`. Differential DAC outputs are `op` and `om`. External pins `refp`, `refm` and `vc` are driven at 2.25, 1.05 and 1.65 V in the TT test. Bias nodes `bp`, `bpc`, `bnc`, `gp`, `gn`, `tail` and `bcm` require external circuitry. See `analog/spice/island_test.py` for the test fixture.
* A changed CTRL write registers a one-cycle flush. The SPI frame and conversion arithmetic are unchanged. Only SPI asynchronous inputs have input timing exceptions. Reset remains synchronous at the digital core.
* The physical candidate uses three double-cascode OTA stages with switched common-mode feedback, capacitive summation, two comparators and a level-shifting interface. The folded-cascode specification below remains the original design target. Any topology change for release needs review against the electrical limits.

## 1. Process, Supplies & Clocking

- **PDK:** SkyWater 130 nm (`sky130A`)
  - Digital standard cells: `sky130_fd_sc_hd` (`1.8 V`, nominal corner `tt_025C_1v80`)
  - Analog & level-shifting devices: `sky130_fd_pr__*_g5v0d10v5` thick-oxide (`3.3 V`)
- **Power Domains (separation target):**
  - `vdda` / `vssa`: `3.3 V / 0 V` analog supply (quiet, star-routed)
  - `vccd` / `vssd`: `1.8 V / 0 V` digital core supply
- **Master Modulator Clock (`clk`):** `160 MHz` (`T_clk = 6.25 ns`, 50% duty cycle)
- **Target Modulator OSR Options (`csr_osr_sel[1:0]`):**
  - `2'b00` → `OSR = 64` (`f_s_out = 2.500 MS/s`, `f_BW ≈ 1.250 MHz`)
  - `2'b01` → `OSR = 128` (`f_s_out = 1.250 MS/s`, `f_BW ≈ 625 kHz`)
  - `2'b10` → `OSR = 256` (`f_s_out = 625 kS/s`, `f_BW ≈ 312.5 kHz`) **[default]**
  - `2'b11` → `OSR = 512` (`f_s_out = 312.5 kS/s`, `f_BW ≈ 156.25 kHz`)

---

## 2. Analog Subsystem Targets

### 2.1 ADC Analog Frontend (`adc_dsm3_diff_3v3`)
- **Topology:** Fully differential **3rd-order CIFF** (Cascade of Integrators with Feedforward) switched-capacitor ΔΣ modulator.
- **Input Range:** `vinp - vinn = ±1.2 V_diff` centered at `vcm = 1.65 V`.
- **Sampling Switches:** Constant-$V_{GS}$ **bootstrapped NMOS switches** on the input sampling network to suppress signal-dependent $R_{\text{on}}$ distortion (HD3).
- **OTAs (3×):** Fully differential **folded-cascode OTA** with switched-capacitor common-mode feedback (**SC-CMFB**):
  - DC Open-Loop Gain: `≥ 80 dB` (TT, 25°C)
  - UGBW: `≥ 400 MHz` (with nominal integrator load)
  - Phase Margin: `≥ 60°` across PVT (`tt`, `ss`, `ff`, `-40°C` to `125°C`)
- **Quantizer:** Dynamic StrongARM **1.5-bit (3-level: `-1, 0, +1`)** comparator pair driving thermometer codes `adc_bs_p`, `adc_bs_n` (after `3.3 V → 1.8 V` level shifters).
- **DAC Feedback Linearization:** On-chip **DWA (Data Weighted Averaging)** barrel shifter between quantizer and 3-level feedback capacitor array to first-order shape capacitor mismatch noise.
- **Target Post-Layout Analog Performance (`OSR = 256`, `f_in = 117.1875 kHz`):**
  - `SNDR ≥ 75 dB` (goal: `80+ dB`), `ENOB ≥ 12.2 bits` (real post-layout analog, vs. `8.70 bits` baseline)
  - `HD2 ≤ -85 dBc` (differential symmetry), `HD3 ≤ -80 dBc` (bootstrapped switches)

### 2.2 DAC Analog Frontend (`dac_rtz_diff_3v3`)
- **Topology:** Fully differential **3.3 V Return-to-Zero (RTZ)** driver fed by `1.8 V → 3.3 V` cross-coupled level shifters.
- **RTZ Duty Cycle:** Non-overlapping `50%` active / `50%` reset-to-`vcm` pulse shaping to reduce inter-symbol interference (ISI) from asymmetric rise/fall transitions.
- **Reconstruction Filter:** Balanced 2nd-order differential `res_xhigh_po_1p41` + `cap_mim_m3_1` passive RC LPF.
- **Target Post-Layout Performance (`OSR = 256`):** `SNDR ≥ 78 dB` (`ENOB ≥ 12.7 bits`).

---

## 3. Digital interface

The Verilog-2005 top is `sd16_pro_dig_top`. All sequential logic uses rising edges of `clk` and synchronous active-low `rst_n`. Hold reset low for at least one active clock edge. Keep chip select high and SCLK low through reset. All multi-bit ports use bit 0 as the least significant bit. PCM and symbols carry two's complement data even where the netlist declares unsigned ports.

| Direction | Ports | Contract |
|---|---|---|
| In | clk, rst_n | Target 160 MHz with a 6.25 ns period |
| In | spi_cs_n, spi_sclk, spi_mosi | Active-low select, mode 0 |
| Out | spi_miso, spi_miso_oe | External tri-state buffer, OE is the inverse of raw chip select |
| In | adc_sym_in[1:0] | One synchronous symbol per enabled clock. The external 3.3 V quantizer requires level conversion and encoding before this port |
| Out | adc_pcm_out[15:0], adc_pcm_valid | Signed PCM, one-clock valid strobe every R clocks after pipeline fill |
| In | dac_pcm_in[15:0], dac_pcm_valid | Accept whenever valid is high, otherwise hold the previous input. No interpolator or backpressure |
| Out | dac_sym_out[1:0], dac_sym_valid | One symbol per clock after a three-clock pipeline fill, except during overload recovery |
| Out | pd_adc, pd_dac, rtz_en | Active high. Core disable requests both analog power-downs. RTZ is a mode request, separate from pulse generation |

Both symbol ports encode −1 as 11, zero as 00 and +1 as 01. Input 10 maps to zero. The DAC never emits 10. Loopback bypasses both analog interfaces even if the external blocks are powered down. Changes to CTRL flush the digital pipelines. The ready flag tracks core enable and settled control, so consumers must still observe valid. Saturation flags persist until reset.

### 3.1 ADC arithmetic

* `adc_cic_sinc4` uses four running integrators and four comb differences at R = 64, 128, 256 or 512 with M = 1. All stages wrap modulo 2^38. The gain is R^4. To preserve 22 fractional bits, right shift the comb result by **2, 6, 10 or 14** respectively and round to nearest with ties toward positive infinity. The signed result is 24 bits. Shifting by the full growth would discard fractional information.
* The registered symbol and the carry or borrow pipeline between the two 19-bit halves add two clocks relative to digital3. Number the first enabled rising edge after reset as zero. With constant R, the first CIC valid is at edge R + 6, then once every R clocks. Disable before changing R. This latency excludes the FIR and calibration stages.
* `adc_fir_droop` uses 15 symmetric taps. Signed coefficients scaled by 65536 from the first tap through the center are −52, 272, −933, 2624, −6670, 16503, −43003 and 128054. Mirror the first seven. Bypass and filtered output share the signed 26-bit format with 22 fractional bits.
* `adc_cal_stage` subtracts offset in PCM codes, applies unsigned Q2.14 gain and clips to [−32768, 32767]. The exact equation is `sat16(floor(((sample - 128*offset)*gain + 2^20)/2^21))`. The shift-add multiplier needs 16 accumulation clocks. Program trims while disabled to avoid mixing settings within a record.

### 3.2 DAC and BIST

`dac_mod_ciff3` implements third-order CIFF with b = (0.50, 0.45, 0.35), c = (1.50, 1.25, 0.90). The logic computes the negative, zero and positive feedback candidates in parallel and selects the one determined by the quantizer. The transformed state scale is 8000 per code. The three input multipliers are 6000, 2250 and 567. Quantizer thresholds are ±0.33 full scale. Inputs clamp to ±21299 codes. State overload clears the feedback state and deasserts valid for recovery. This input limit is an operating assumption, with no proof of unconditional stability.

Dither uses the difference between two disjoint 10-bit slices of a right-shifting 24-bit Galois LFSR (mask E10000, seed ACF125), scaled to approximately ±0.5 input LSB. `bist_gen` selects PRBS-15 or a 256-phase sine LUT. The phase increment is per master clock. The reset step is zero, so program a nonzero step before a sine test.

### 3.3 SPI register bank

`spi_csr_regs` accepts one 24-bit MSB-first frame per selection. Bit 23 is write = 1 or read = 0, bits 22 through 16 are the address, and bits 15 through 0 are the payload. The synchronized eighth rising edge snapshots a read. MISO shifts on falling edges for sampling on the next rising edge. Writes commit on the synchronized 24th rising edge. Incomplete writes are discarded. Deselect before sending another header. Unknown addresses read zero and ignore writes.

The internal clock oversamples CS, SCLK and MOSI through two flip-flops each. Allow at least eight core clocks per SCLK half period (10 MHz maximum at target clock) and at least six core clocks for select setup, hold after the final falling edge and deselected time. Change MOSI on falling edges. These are interface requirements pending timing closure.

| Addr | Name | Default | Fields |
| :--- | :--- | :--- | :--- |
| `0x00` | `CTRL` | `0x000D` | `[0] core_en`, `[2:1] osr_sel (10=256)`, `[3] dither_en`, `[4] fir_en`, `[5] loopback_en`, `[6] rtz_en`, `[7] bist_en`, `[8] pd_adc`, `[9] pd_dac` |
| `0x01` | `ADC_OFFSET` | `0x0000` | `[15:0]` signed DC offset correction |
| `0x02` | `ADC_GAIN` | `0x4000` | `[15:0]` unsigned Q2.14 gain multiplier (`0x4000 = 1.0x`) |
| `0x03` | `BIST_CFG` | `0x0001` | `[0] mode (0=PRBS, 1=sine LUT)`, `[15:8] sine_step` |
| `0x04` | `STATUS` | `RO` | `[0] ready`, `[1] adc_sat_sticky`, `[2] dac_sat_sticky`, `[3] bist_active`, `[15:8] version (0x10)` |
| `0x05` | `ID_REG` | `0x5D16` | Read-only macro ID (`0x5D16`) |

---

## 4. Target Physical Isolation & Hard-Macro Integration

- **Outer Double Guard Ring:** Inner `1.5 µm` p+ substrate tap (`vssa`) + outer `2.6 µm` nwell / `1.5 µm` n+ tap (`vdda`).
- **Digital–Analog Moat:** `24 µm` wide triple-stripe barrier (digital p+ collector → center `vdda` nwell wall → analog p+ collector).
- **Shielded Clock & Bitstream:** `160 MHz` `clk` routed on `met5` flanked by coplanar `vssa` shields; differential `vinp`/`vinn` kept strictly on the opposite edge from digital outputs.
- **Target Signoff:** `0` DRC violations (KLayout full feol/beol/offgrid), `0` LVS property errors (Netgen), `WNS ≥ 0.00 ns` at `160 MHz` (OpenROAD).

---

## 5. Verification Gates

| Gate | Owner | Pass Criterion |
| :--- | :--- | :--- |
| G1 Behavioral Model | Codex | `python3 model/sd16_pro_model.py` shows `ENOB_pro > ENOB_baseline + 2.5 bits` under non-ideal analog effects |
| G2 Digital RTL Sim | Codex | All unit tests + digital loopback `SNDR ≥ 98 dB` (`ENOB ≥ 16.0 b` at `OSR=256`, Sinc4 + droop FIR) |
| G3 Analog SPICE + PVT | Codex | Folded-cascode OTA gain `≥ 80 dB`, PM `≥ 60°`; UGBW ≥ 400 MHz, post-layout ADC ≥ 75 dB and DAC ≥ 78 dB SNDR, plus the limits in section 2 |
| G4 Physical Signoff | Codex | OpenROAD `WNS ≥ 0 ns`, Netgen `0` LVS errors, KLayout `0` DRC violations |
| G5 Agentic PPA Report | Codex | Pareto frontier JSON + trade-off report across ≥ 20 automated design points |

For G2, evaluate unrounded ENOB = (SNDR − 1.76) / 6.02. Meeting both limits therefore requires **98.08 dB**. Report the drive level, gain, frequency, noise bandwidth, saturation and any failing sensitivity runs alongside the result. Synthesis and extracted physical timing are independent checks. G4 requires setup and hold closure across all analyzed corners and integrated mixed-signal signoff.
