"""Coherent full-Nyquist measurement of actual 16-bit output, including harmonics."""
import argparse
import json
from pathlib import Path
import numpy as np

def measure(samples, tone):
    n = len(samples)
    if n < 256 or n % 2 or not 0 < tone < n // 2 or np.gcd(n, tone) != 1:
        raise ValueError("Use an even length and a coprime, in-band tone bin")
    power = np.abs(np.fft.rfft(samples - np.mean(samples)))**2
    power[-1] *= 0.5
    signal = power[tone]
    noise = power.copy()
    noise[[0, tone]] = 0
    if not np.isfinite(power).all() or signal <= 0 or noise.sum() <= 0:
        raise ValueError("Invalid signal or missing noise")
    sndr = float(10*np.log10(signal/noise.sum()))
    enob = (sndr - 1.76)/6.02
    return dict(sndr_db=sndr, enob=enob, n=n, tone_bin=tone,
                tone_hz=tone*625000/n, bandwidth_hz=312500,
                peak_code=int(np.max(abs(samples))),
                passed=bool(sndr >= 98 and enob >= 16)), power

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cycles", type=int, default=137)
    parser.add_argument("--n", type=int, default=4096)
    parser.add_argument("--report-only", action="store_true")
    parser.add_argument("--gain", type=int, default=26211)
    parser.add_argument("--peak", type=int, default=20480)
    opts = parser.parse_args()
    out = Path("build/sim")
    samples = np.loadtxt(out/"pcm.txt")
    if samples.shape != (opts.n,):
        raise SystemExit("Wrong sample count")
    result, power = measure(samples, opts.cycles)
    result.update(gain_code=opts.gain, dac_peak_code=opts.peak, dither=True, fir=True, osr=256)
    (out/"loopback.json").write_text(json.dumps(result, indent=2)+"\n")
    print(result)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(11, 4.8), layout="constrained")
    freq = np.fft.rfftfreq(opts.n, 1/625000)/1000
    ax.plot(freq[1:], 10*np.log10(np.maximum(power[1:]/power.max(), 1e-20)),
            linewidth=.7, color="#176e80")
    ax.set(xlabel="Frequency (kHz)", ylabel="Power relative to tone (dBc)",
           xlim=(0,312.5), ylim=(-166,5),
           title=f"RTL digital loopback   |   OSR 256   |   {result['sndr_db']:.3f} dB SNDR   |   {result['enob']:.3f} ENOB")
    ax.grid(alpha=.25)
    fig.savefig(out/"10_digital_loopback_fft.png", dpi=200)
    if not (opts.report_only or result["passed"]):
        raise SystemExit("G2 spectral target missed")
