"""Coherent spectral evaluation on the R+C-extracted DAC output (HD2/HD3/HD5 in-band)."""
from pathlib import Path
import numpy as np
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from dac_pex import transient

drive=np.loadtxt("build/sim/dac_sine.txt",dtype=int)
active=16384
warmup=256
if len(drive)!=active+warmup or set(drive)!={-1,0,1}:
    raise ValueError(f"Expected {active+warmup} ternary RTL symbols, got {len(drive)}")
t,p,m,*_=transient(drive,tag="tone")
# Uniform sampling at 16x the 160 MHz symbol rate directly on differential output.
os_fac=16
n=active*os_fac
ts=(warmup+np.arange(n)/os_fac)*6.25e-9
x=np.interp(ts,t,p-m)
f=np.fft.rfftfreq(n,6.25e-9/os_fac)
power=abs(np.fft.rfft(x-x.mean()))**2
sig_bin=5
nyq_bin=32 # 312.5 kHz for OSR=256
signal=power[sig_bin]
bins=np.arange(1,nyq_bin+1)
noise=power[bins[bins!=sig_bin]].sum()
db=10*np.log10(signal/noise)
sfdr=10*np.log10(signal/max(power[bins[bins!=sig_bin]]))
hd2=10*np.log10(max(power[2*sig_bin],1e-30)/signal)
hd3=10*np.log10(max(power[3*sig_bin],1e-30)/signal)
r=dict(sndr_db=float(db),enob=float((db-1.76)/6.02),sfdr_db=float(sfdr),
       hd2_dbc=float(hd2),hd3_dbc=float(hd3),
       tone_hz=float(f[sig_bin]),bin_spacing_hz=float(f[1]),bandwidth_hz=float(f[nyq_bin]),
       active_symbols=active,warmup_symbols=warmup,vpeak=float(2*np.sqrt(signal)/n),
       corner="tt",temperature_c=25,vdda=3.3,dac_peak_code=18022,
       model="R+C DAC, ideal pulse encoder and ideal references",
       in_band_bins=int(nyq_bin),screen_only=True,extracted=True,passes_numeric_limit=bool(db>=78))
print(r)
Path("build/pex/dac.json").write_text(json.dumps(r,indent=2)+"\n")
fig,axs=plt.subplots(1,2,figsize=(12,4.5),layout="constrained")
ax=axs[0]
show=min(n,4096*os_fac)
ax.plot((ts[:show]-ts[0])*1e6,x[:show],color="#006b6a",lw=1.0)
ax.set(xlabel="Time (µs)",ylabel="Differential output (V)",title="Extracted DAC waveform (first 25.6 µs)")
ax=axs[1]
level=10*np.log10(np.maximum(power[bins]/signal,1e-18))
colors=["#00766e" if b==sig_bin else ("#c44e52" if b in (2*sig_bin,3*sig_bin) else "#597b94") for b in bins]
ax.bar(f[bins]/1e3,level+150,width=6.5,bottom=-150,color=colors)
ax.set(xlabel="Frequency (kHz)",ylabel="Amplitude (dBc)",
       title=f"SNDR {db:.2f} dB | ENOB {(db-1.76)/6.02:.2f} b | HD2 {hd2:.1f} / HD3 {hd3:.1f} dBc",
       ylim=(-150,5))
fig.suptitle("DAC R+C post-layout FFT   •   16384 symbols, 48.83 kHz, TT, 312.5 kHz BW",weight="bold")
Path("build/figures").mkdir(exist_ok=True)
fig.savefig("build/figures/09_dac_postlayout_fft.png",dpi=200)
