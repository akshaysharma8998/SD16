"""
sky130_sd16_pro - First-Principles Behavioral Sigma-Delta Simulator
=================================================================
Compares:
  1. Baseline: Single-ended 2nd-order 1-bit SC-DSM + Sinc3 CIC
     (65.8 dB OTA gain, single-ended HD2 asymmetry, non-bootstrapped HD3)
  2. Flagship: Fully differential 3rd-order CIFF 1.5-bit SC-DSM + DWA + Sinc4 CIC
     (84.0 dB folded-cascode OTA, differential HD2 suppression, bootstrapped switches)
  3. DAC Digital Modulator: 2nd-order EFM2 vs. 3rd-order CIFF + statistical TPDF dither

Outputs:
  - build/sim/behavioral_summary.json
  - build/sim/psd_comparison.png
"""

import json
import math
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def compute_dynamic_metrics(signal, fs, f_in, bw):
    """Measure a coherent record without removing adjacent noise bins."""
    x = np.asarray(signal, dtype=np.float64)
    x = x - np.mean(x)
    n = len(x)

    if abs(n*f_in/fs-round(n*f_in/fs)) > 1e-8:
        raise ValueError("Noncoherent FFT record")
    psd = np.abs(np.fft.rfft(x))**2/n
    if n % 2 == 0:
        psd[-1] *= 0.5
    freqs = np.fft.rfftfreq(n, d=1.0 / fs)

    in_band_idx = np.where((freqs > 0) & (freqs <= bw))[0]
    fund_bin = int(np.argmin(np.abs(freqs - f_in)))

    lo = hi = fund_bin
    sig_power = np.sum(psd[lo : hi + 1])

    # Identify harmonics HD2..HD5 inside band
    harm_bins = set()
    harm_power = 0.0
    hd_levels = {}
    for h in range(2, 6):
        fh = h * f_in
        if fh < bw:
            hb = int(np.argmin(np.abs(freqs - fh)))
            hlo = hhi = hb
            hp = float(np.sum(psd[hlo : hhi + 1]))
            harm_power += hp
            hd_levels[f"HD{h}_dBc"] = float(10.0 * np.log10((hp + 1e-30) / (sig_power + 1e-30)))
            for b in range(hlo, hhi + 1):
                harm_bins.add(b)

    noise_dist_power = max(float(np.sum(psd[in_band_idx[in_band_idx != fund_bin]])), 1e-30)
    noise_only_power = max(noise_dist_power - harm_power, 1e-30)

    sndr = 10.0 * np.log10((sig_power + 1e-30) / noise_dist_power)
    snr = 10.0 * np.log10((sig_power + 1e-30) / noise_only_power)
    thd = 10.0 * np.log10((harm_power + 1e-30) / (sig_power + 1e-30))
    enob = (sndr - 1.76) / 6.02

    # SFDR against largest non-fundamental spur in band
    spur_candidates = []
    for b in in_band_idx:
        if b < lo or b > hi:
            spur_candidates.append(psd[b])
    max_spur = max(spur_candidates) if spur_candidates else 1e-30
    sfdr = 10.0 * np.log10((sig_power + 1e-30) / (max_spur + 1e-30))

    # Peak-relative spectrum for plotting
    psd_db = 10.0 * np.log10((psd + 1e-30) / (np.max(psd) + 1e-30))

    return {
        "SNDR_dB": round(float(sndr), 2),
        "SNR_dB": round(float(snr), 2),
        "SFDR_dB": round(float(sfdr), 2),
        "THD_dB": round(float(thd), 2),
        "ENOB_bits": round(float(enob), 2),
        "enob_raw": float(enob),
        "harmonics": {k: round(v, 2) for k, v in hd_levels.items()},
        "freqs": freqs,
        "psd_db": psd_db,
    }


def simulate_baseline_adc_2nd_order(vin, ota_gain_db=65.8, kt_c_rms=120e-6, hd2_coeff=0.0020, hd3_coeff=0.0028, rng=None):
    """
    Single-ended 2nd-order 1-bit SC-DSM (models baseline real analog bottlenecks):
      - Finite OTA DC gain leak: alpha = A / (A + 1)
      - Single-ended even-order distortion (HD2) + non-bootstrapped switch HD3
      - Thermal kT/C sampling noise
    """
    if rng is None:
        rng = np.random.default_rng(42)

    a_dc = 10.0 ** (ota_gain_db / 20.0)
    alpha = a_dc / (a_dc + 1.0)
    n = len(vin)
    y = np.zeros(n, dtype=np.float64)

    x1 = 0.0
    x2 = 0.0
    q_prev = 0.0

    for i in range(n):
        # Single-ended sampling nonlinearity + kT/C noise
        u = vin[i]
        u_dist = u + hd2_coeff * (u ** 2) + hd3_coeff * (u ** 3) + rng.normal(0.0, kt_c_rms)

        # Standard 2nd-order CIFB switched-capacitor integrator recursion
        x1_next = alpha * x1 + 0.5 * (u_dist - q_prev)
        x2_next = alpha * x2 + 0.5 * (x1_next - q_prev)

        # 1-bit quantizer
        q = 1.0 if x2_next >= 0.0 else -1.0
        y[i] = q
        q_prev = q
        x1 = x1_next
        x2 = x2_next

    return y


def simulate_flagship_adc_3rd_order_ciff(vin, ota_gain_db=84.0, kt_c_rms=35e-6, hd2_coeff=0.00004, hd3_coeff=0.00012, dac_mismatch=0.003, rng=None):
    """
    Fully differential 3rd-order CIFF 1.5-bit SC-DSM with:
      - Folded-cascode OTA + SC-CMFB (>=80 dB DC gain)
      - Differential symmetry suppressing HD2 by ~34 dB
      - Constant-Vgs bootstrapped sampling switches suppressing HD3
      - 1.5-bit (3-level) quantizer + first-order DWA element rotation
    """
    if rng is None:
        rng = np.random.default_rng(42)

    a_dc = 10.0 ** (ota_gain_db / 20.0)
    alpha = a_dc / (a_dc + 1.0)
    n = len(vin)
    y = np.zeros(n, dtype=np.float64)

    # 2 unit DAC elements for 1.5-bit feedback with mismatch
    # Both units point the same way at either rail. At midscale one is
    # positive and one negative. Swap their roles at each midscale code.
    dwa_ptr = 0

    # Conservative stable 3rd-order CIFF coefficients (Schreier-style low-swing integrators)
    b1 = 0.50
    b2 = 0.45
    b3 = 0.35
    c1 = 1.50
    c2 = 1.25
    c3 = 0.90

    x1 = 0.0
    x2 = 0.0
    x3 = 0.0

    for i in range(n):
        u = vin[i]
        u_dist = u + hd2_coeff * (u ** 2) + hd3_coeff * (u ** 3) + rng.normal(0.0, kt_c_rms)

        # Feedforward summing node + 1.5-bit quantizer (-1, 0, +1)
        v_sum = u_dist + c1 * x1 + c2 * x2 + c3 * x3
        if v_sum > 0.33:
            q_code = 1
        elif v_sum < -0.33:
            q_code = -1
        else:
            q_code = 0

        # First-order DWA barrel rotation for 3-level feedback capacitor mismatch shaping
        if q_code == 0:
            fb_actual = dac_mismatch if dwa_ptr == 0 else -dac_mismatch
            dwa_ptr = (dwa_ptr + 1) % 2
        else:
            fb_actual = float(q_code)

        # 3-stage leaky integrator updates (executed with current error)
        x1_next = alpha * x1 + b1 * (u_dist - fb_actual)
        x2_next = alpha * x2 + b2 * x1
        x3_next = alpha * x3 + b3 * x2

        y[i] = float(q_code)
        x1 = x1_next
        x2 = x2_next
        x3 = x3_next

    return y


def cic_decimate(bitstream, osr, order):
    """Equivalent cascaded moving sums avoid cancellation of huge float integrals."""
    x = np.asarray(bitstream, dtype=np.float64)
    for _ in range(order):
        prefix = np.cumsum(np.pad(x, (osr, 0)))
        x = (prefix[osr:] - prefix[:-osr]) / osr
    return x[osr - 1::osr]


def simulate_dac_efm(pcm_stream, order=3, dither_amp=0.0, rng=None):
    """
    2nd-order EFM2 (baseline, 1-bit) or 3rd-order stabilized CIFF (flagship, 1.5-bit + TPDF dither).
    Exact error-feedback convention for EFM2:
      err = q - v,   v = x - (2*e1 - e2)   ==>   Y(z) = X(z) + (1 - z^-1)^2 * E(z)
    The CIFF input range is a design target. A finite simulation cannot prove stability.
    """
    if rng is None:
        rng = np.random.default_rng(7)
    n = len(pcm_stream)
    y = np.zeros(n, dtype=np.float64)
    if order == 2:
        e1 = 0.0
        e2 = 0.0
        for i in range(n):
            dither = dither_amp * (rng.uniform(-0.5, 0.5) + rng.uniform(-0.5, 0.5)) if dither_amp > 0.0 else 0.0
            v = pcm_stream[i] - 2.0 * e1 + e2 + dither
            q = 1.0 if v >= 0.0 else -1.0
            err = q - v
            e2 = e1
            e1 = err
            y[i] = q
    else:
        # 3rd-order stabilized CIFF with 1.5-bit (-1, 0, +1) output & TPDF dither
        x1 = 0.0
        x2 = 0.0
        x3 = 0.0
        b1, b2, b3 = 0.50, 0.45, 0.35
        c1, c2, c3 = 1.50, 1.25, 0.90
        for i in range(n):
            dither = dither_amp * (rng.uniform(-0.5, 0.5) + rng.uniform(-0.5, 0.5)) if dither_amp > 0.0 else 0.0
            u = pcm_stream[i]
            v_sum = u + c1 * x1 + c2 * x2 + c3 * x3 + dither
            if v_sum > 0.33:
                q = 1.0
            elif v_sum < -0.33:
                q = -1.0
            else:
                q = 0.0
            x1_next = x1 + b1 * (u - q)
            x2_next = x2 + b2 * x1
            x3_next = x3 + b3 * x2
            x1, x2, x3 = x1_next, x2_next, x3_next
            y[i] = q
    return y


def main():
    os.makedirs("build/sim", exist_ok=True)

    fs = 160e6          # 160 MHz modulator clock
    osr = 256           # default OSR
    bw = fs / (2 * osr) # 312.5 kHz Nyquist baseband
    warm = 32 * osr
    n_samples = 131072
    m_cycles = 19       # prime integer number of cycles for coherent FFT
    f_in = (m_cycles / n_samples) * fs  # ~23.19 kHz in-band tone (shows HD2..HD5 inside 312.5 kHz)
    amp = 0.55          # -5.2 dBFS (safe headroom for both 2nd & 3rd order)

    t = np.arange(-warm, n_samples, dtype=np.float64) / fs
    vin = amp * np.sin(2.0 * np.pi * f_in * t)

    # 1. Run ADC simulations
    bs_base = simulate_baseline_adc_2nd_order(vin, rng=np.random.default_rng(101))
    bs_pro = simulate_flagship_adc_3rd_order_ciff(vin, rng=np.random.default_rng(101))

    m_base = compute_dynamic_metrics(bs_base[warm:], fs, f_in, bw)
    m_pro = compute_dynamic_metrics(bs_pro[warm:], fs, f_in, bw)

    # 2. Verify CIC decimation SNR preservation (Sinc3 vs Sinc4)
    decim_base = cic_decimate(bs_base, osr=osr, order=3)
    decim_pro = cic_decimate(bs_pro, osr=osr, order=4)
    m_decim_base = compute_dynamic_metrics(decim_base[warm//osr:], fs / osr, f_in, bw)
    m_decim_pro = compute_dynamic_metrics(decim_pro[warm//osr:], fs / osr, f_in, bw)

    # 3. Statistical model. RTL dither and rounding are tested in tb/units.py.
    dac_base = simulate_dac_efm(vin, order=2, dither_amp=0.0, rng=np.random.default_rng(202))
    dac_pro = simulate_dac_efm(vin, order=3, dither_amp=0.5/32768, rng=np.random.default_rng(202))
    m_dac_base = compute_dynamic_metrics(dac_base[warm:], fs, f_in, bw)
    m_dac_pro = compute_dynamic_metrics(dac_pro[warm:], fs, f_in, bw)

    # Strip numpy arrays for JSON dump
    def clean(d):
        return {k: v for k, v in d.items() if k not in ("freqs", "psd_db")}

    summary = {
        "config": {
            "fs_MHz": fs / 1e6,
            "osr": osr,
            "bw_kHz": bw / 1e3,
            "f_in_kHz": round(f_in / 1e3, 3),
            "n_samples": n_samples,
            "amplitude_fs": amp,
        },
        "adc_baseline_2nd_single_ended": clean(m_base),
        "adc_flagship_3rd_diff_ciff_dwa": clean(m_pro),
        "adc_decimated_sinc3_baseline": clean(m_decim_base),
        "adc_decimated_sinc4_flagship": clean(m_decim_pro),
        "dac_baseline_efm2": clean(m_dac_base),
        "dac_flagship_ciff3_dither": clean(m_dac_pro),
        "gain_over_baseline_adc_dB": round(m_pro["SNDR_dB"] - m_base["SNDR_dB"], 2),
        "gain_over_baseline_enob_bits": m_pro["enob_raw"] - m_base["enob_raw"],
    }

    with open("build/sim/behavioral_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    # Generate comparison PSD plot
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    f_khz = m_base["freqs"] / 1e3
    mask = (f_khz >= 1.0) & (f_khz <= 5000.0)

    axes[0].semilogx(f_khz[mask], m_base["psd_db"][mask], color="#c0392b", lw=0.9, label=f"Baseline 2nd SE (SNDR {m_base['SNDR_dB']} dB, {m_base['ENOB_bits']} b)")
    axes[0].semilogx(f_khz[mask], m_pro["psd_db"][mask], color="#1f77b4", lw=0.9, alpha=0.9, label=f"Flagship 3rd Diff+DWA (SNDR {m_pro['SNDR_dB']} dB, {m_pro['ENOB_bits']} b)")
    axes[0].axvline(bw / 1e3, color="#555", ls="--", lw=1.0, label="Signal BW (312.5 kHz)")
    axes[0].set_title("ADC Modulator Output PSD (160 MHz, Non-Ideal Analog Model)")
    axes[0].set_xlabel("Frequency (kHz)")
    axes[0].set_ylabel("Power relative to peak (dB)")
    axes[0].set_ylim(-145, 5)
    axes[0].grid(True, which="both", alpha=0.3)
    axes[0].legend(fontsize=8, loc="lower right")

    axes[1].semilogx(f_khz[mask], m_dac_base["psd_db"][mask], color="#e67e22", lw=0.9, label=f"Baseline EFM2 (SNDR {m_dac_base['SNDR_dB']} dB, {m_dac_base['ENOB_bits']} b)")
    axes[1].semilogx(f_khz[mask], m_dac_pro["psd_db"][mask], color="#27ae60", lw=0.9, alpha=0.9, label=f"Flagship CIFF3+Dither (SNDR {m_dac_pro['SNDR_dB']} dB, {m_dac_pro['ENOB_bits']} b)")
    axes[1].axvline(bw / 1e3, color="#555", ls="--", lw=1.0, label="Signal BW (312.5 kHz)")
    axes[1].set_title("DAC Digital Modulator PSD (160 MHz, OSR = 256)")
    axes[1].set_xlabel("Frequency (kHz)")
    axes[1].grid(True, which="both", alpha=0.3)
    axes[1].legend(fontsize=8, loc="lower right")

    plt.tight_layout()
    plt.savefig("build/sim/psd_comparison.png", dpi=180)
    plt.close(fig)

    print("=== sky130_sd16_pro Behavioral Verification ===")
    print(f"ADC Baseline (2nd SE, 65.8 dB OTA)   : SNDR={m_base['SNDR_dB']:6.2f} dB | SFDR={m_base['SFDR_dB']:6.2f} dB | ENOB={m_base['ENOB_bits']:5.2f} bits")
    print(f"ADC Flagship (3rd Diff+CIFF+DWA)     : SNDR={m_pro['SNDR_dB']:6.2f} dB | SFDR={m_pro['SFDR_dB']:6.2f} dB | ENOB={m_pro['ENOB_bits']:5.2f} bits")
    print(f"ADC Improvement (Flagship - Baseline): +{summary['gain_over_baseline_adc_dB']:.2f} dB SNDR (+{summary['gain_over_baseline_enob_bits']:.2f} ENOB)")
    print(f"ADC Decimated Sinc3 (Baseline)       : SNDR={m_decim_base['SNDR_dB']:6.2f} dB | ENOB={m_decim_base['ENOB_bits']:5.2f} bits")
    print(f"ADC Decimated Sinc4 (Flagship)       : SNDR={m_decim_pro['SNDR_dB']:6.2f} dB | ENOB={m_decim_pro['ENOB_bits']:5.2f} bits")
    print(f"DAC Baseline (EFM2)                  : SNDR={m_dac_base['SNDR_dB']:6.2f} dB | SFDR={m_dac_base['SFDR_dB']:6.2f} dB | ENOB={m_dac_base['ENOB_bits']:5.2f} bits")
    print(f"DAC Flagship (CIFF3 + TPDF Dither)    : SNDR={m_dac_pro['SNDR_dB']:6.2f} dB | SFDR={m_dac_pro['SFDR_dB']:6.2f} dB | ENOB={m_dac_pro['ENOB_bits']:5.2f} bits")
    print("Saved build/sim/behavioral_summary.json and build/sim/psd_comparison.png")


if __name__ == "__main__":
    main()
