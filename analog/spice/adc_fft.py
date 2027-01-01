"""Coherent in-band spectral evaluation for the transistor-level 3rd-order SC-DSM ADC."""
from pathlib import Path
import json
import os
import re
import subprocess
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
PDK = Path(os.environ.get("PDK_ROOT", "/foss/pdks")) / "sky130A"


def build_deck(cycles=4096, warmup=64, sig_bin=3):
    total_cycles = cycles + warmup
    t_stop_ns = 12.5 + total_cycles * 6.25
    fin_hz = sig_bin * 160e6 / cycles
    return f"""* Transistor-level 3rd-order CIFF SC-DSM ADC (bootstrapped input, non-overlapping clock, ota_fc2, sense33)
.lib {PDK}/libs.tech/ngspice/sky130.lib.spice tt
.include {HERE / 'cells.spice'}
.temp 25
.model reset_sw sw(ron=10 roff=1e14 vt=1.65 vh=0.1)
.global vdd cm phi1 phi1b phi2 phi2b rst bp bpc bnc gp gn tail

.subckt scbranch_in ip im rp rm op om params: k=0.5
* Bootstrapped input switches for low-HD3 sampling
Xs1 ip p1 phi1 phi1b vdd 0 boot_sw33
Xs2 im p2 phi1 phi1b vdd 0 boot_sw33
Xs3 m1 cm phi1 phi1b vdd 0 tg33
Xs4 m2 cm phi1 phi1b vdd 0 tg33
Xt1 p1 rp phi2 phi2b vdd 0 tg33
Xt2 p2 rm phi2 phi2b vdd 0 tg33
Xt3 m1 vp phi2 phi2b vdd 0 tg33
Xt4 m2 vm phi2 phi2b vdd 0 tg33
C1 p1 m1 {{k*1p}}
C2 p2 m2 {{k*1p}}
Cfp op vp 1p
Cfm om vm 1p
Srp op vp rst 0 reset_sw
Srm om vm rst 0 reset_sw
Rgp vp cm 1G
Rgm vm cm 1G
Xcmfb op om cm vcm_ref phi1 phi1b phi2 phi2b bn vdd 0 sc_cmfb33
Vcmref vcm_ref 0 1.05
Xa vm vp op om bp bpc bn bnc gp gn tail vdd 0 ota_fc2
.ends scbranch_in

.subckt scbranch ip im rp rm op om params: k=0.45
Xs1 p1 ip phi1 phi1b vdd 0 tg33
Xs2 p2 im phi1 phi1b vdd 0 tg33
Xs3 m1 cm phi1 phi1b vdd 0 tg33
Xs4 m2 cm phi1 phi1b vdd 0 tg33
Xt1 p1 rp phi2 phi2b vdd 0 tg33
Xt2 p2 rm phi2 phi2b vdd 0 tg33
Xt3 m1 vp phi2 phi2b vdd 0 tg33
Xt4 m2 vm phi2 phi2b vdd 0 tg33
C1 p1 m1 {{k*1p}}
C2 p2 m2 {{k*1p}}
Cfp op vp 1p
Cfm om vm 1p
Srp op vp rst 0 reset_sw
Srm om vm rst 0 reset_sw
Rgp vp cm 1G
Rgm vm cm 1G
Xcmfb op om cm vcm_ref phi1 phi1b phi2 phi2b bn vdd 0 sc_cmfb33
Vcmref vcm_ref 0 1.05
Xa vm vp op om bp bpc bn bnc gp gn tail vdd 0 ota_fc2
.ends scbranch

Vdd vdd 0 3.3
Vcm cm 0 1.65
Ip bp 0 190u
Xbp bp bp vdd vdd sky130_fd_pr__pfet_g5v0d10v5 w=100 nf=5 l=1
It vdd tail 200u
Xbt tail tail 0 0 sky130_fd_pr__nfet_g5v0d10v5 w=30 nf=2 l=1
Vnc bnc 0 1.70
Vpc vdd bpc 1.85
Vpx gp bpc -0.44
Vnx gn bnc 0.44
Vrst rst 0 pwl(0 3.3 10n 3.3 10.1n 0)
Vclk clk 0 pulse(0 3.3 12.5n 40p 40p 3.085n 6.25n)
Xclkgen clk phi1 phi1b phi2 phi2b vdd 0 nonov_clk_3v3
Ve eval 0 pulse(0 3.3 12.75n 40p 40p 3.6n 6.25n)

* Coherent differential sine input (0.55 FS around vcm=1.65V -> +-0.66V diff peak)
Vip ip cm sin(0 0.33 {fin_hz:.6f} 12.5n 0 0)
Vim im cm sin(0 0.33 {fin_hz:.6f} 12.5n 0 180)

X1 ip im dp dm p1 m1 scbranch_in k=0.50
X2 p1 m1 cm cm p2 m2 scbranch k=0.45
X3 p2 m2 cm cm p3 m3 scbranch k=0.35

Bsum sum 0 v=v(ip,im)+1.5*v(p1,m1)+1.25*v(p2,m2)+0.9*v(p3,m3)
Bhp hp cm v=0.5*min(1.2,max(-1.2,v(sum)-0.396))
Bhm hm cm v=-v(hp,cm)
Blp lp cm v=0.5*min(1.2,max(-1.2,-v(sum)-0.396))
Blm lm cm v=-v(lp,cm)
Xh hp hm eval hi hib vdd 0 sense33
Xl lp lm eval lo lob vdd 0 sense33
Bdp dp cm v=0.6*v(hi,lo)/3.3
Bdm dm cm v=-0.6*v(hi,lo)/3.3

.options method=gear reltol=5e-4
.control
set noaskquit
tran 120p {t_stop_ns:.3f}n
set wr_singlescale
wrdata adc_fft.dat v(ip,im) v(hi) v(lo)
quit
.endc
.end
"""


def main():
    cycles, warmup, sig_bin = 4096, 64, 3
    work = Path("build/analog/adc_fft").resolve()
    work.mkdir(parents=True, exist_ok=True)
    (work / "test.cir").write_text(build_deck(cycles, warmup, sig_bin))
    out_dat = work / "adc_fft.dat"
    out_dat.unlink(missing_ok=True)
    with (work / "ngspice.log").open("w") as log:
        subprocess.run(
            ["ngspice", "-b", "test.cir"],
            cwd=work,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=32400,
            check=True,
        )
    if re.search(r"^error|aborted|singular matrix", (work / "ngspice.log").read_text(), re.I | re.M):
        raise RuntimeError(f"ngspice failed in {work}")
    raw = np.loadtxt(out_dat)
    t, vin, hi, lo = raw.T
    ts = (12.5 + (warmup + np.arange(cycles)) * 6.25 + 3.05) * 1e-9
    h_s = np.interp(ts, t, hi)
    l_s = np.interp(ts, t, lo)
    sym = (h_s > 1.65).astype(float) - (l_s > 1.65).astype(float)

    f = np.fft.rfftfreq(cycles, 6.25e-9)
    # A coherent record allows single-bin measurement. Include every other
    # in-band bin, including HD2, and never extend the specified bandwidth.
    if not np.isfinite(raw).all() or t[-1] < ts[-1] or np.any((h_s>1.65)&(l_s>1.65)):
        raise ValueError("Invalid or incomplete ADC capture")
    if set(sym)!={-1.0,0.0,1.0}: raise ValueError("Missing ADC symbols")
    spec = np.abs(np.fft.rfft(sym - sym.mean())) ** 2
    nyq_bin = int(np.searchsorted(f,312.5e3,side="right")-1)
    if not (0<sig_bin<nyq_bin): raise ValueError("Tone outside signal band")
    sig_bins = np.array([sig_bin])
    noise_bins = np.setdiff1d(np.arange(1,nyq_bin+1),sig_bins)
    sig_pow = float(spec[sig_bins].sum())
    noise_pow = float(spec[noise_bins].sum())
    if min(sig_pow,noise_pow)<=0: raise ValueError("Signal or residual missing")
    sndr = 10 * np.log10(sig_pow / max(noise_pow, 1e-30))
    enob = (sndr - 1.76) / 6.02
    sfdr = 10 * np.log10(sig_pow / max(float(spec[noise_bins].max()), 1e-30))

    res = dict(
        sndr_db=float(sndr),
        enob=float(enob),
        sfdr_db=float(sfdr),
        tone_hz=float(f[sig_bin]),
        bandwidth_hz=float(f[nyq_bin]),
        cycles=cycles,
        warmup=warmup,
        corner="tt",
        model="Transistor SC-DSM (boot_sw33, nonov_clk_3v3, sc_cmfb33, ota_fc2, sense33; behavioral Bsum/feedback)",
        screen_only=True, extracted=False,
        passes_numeric_limit=bool(sndr >= 75.0),
    )
    print(res)
    Path("build/analog/adc_schematic.json").write_text(json.dumps(res, indent=2) + "\n")

    fig, ax = plt.subplots(figsize=(10, 4.5), layout="constrained")
    psd_db = 10 * np.log10(np.maximum(spec[1:] / sig_pow, 1e-18))
    ax.semilogx(f[1:] / 1e3, psd_db, color="#0b5394", lw=1.1, label="Transistor SC-DSM Output")
    ax.axvline(312.5, color="#c44e52", ls="--", lw=1.0, label="Signal BW (312.5 kHz, OSR=256)")
    ax.set(
        xlabel="Frequency (kHz)",
        ylabel="Magnitude (dBc)",
        title=f"ADC Transistor-Level Coherent FFT  |  SNDR {sndr:.2f} dB  |  ENOB {enob:.2f} b  |  SFDR {sfdr:.1f} dB",
        ylim=(-140, 5),
    )
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(loc="lower right")
    Path("build/figures").mkdir(parents=True, exist_ok=True)
    fig.savefig("build/figures/adc_schematic_screen.png", dpi=200)


if __name__ == "__main__":
    main()
