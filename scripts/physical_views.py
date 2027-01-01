"""Render the routed DAC and plot actual analog polarity screens in chip-env."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"klayout"))
sys.argv.append("--integrated")
from showcase import db, render, ly, OUT, META

build=Path("build")
def read(p):
    return json.loads(p.read_text())

def screen(folder, block, key):
    path=build/"pex"/folder
    record=read(path/"result.json")
    net=build/block/(block+".rc.spice")
    if record[key]!=hashlib.sha256(net.read_bytes()).hexdigest():
        raise ValueError(f"Extraction changed for {folder}")
    raw=np.loadtxt(path/"samples.dat").T
    if not np.isfinite(raw).all() or raw[0,-1]<112.49e-9:
        raise ValueError(f"Incomplete transient for {folder}")
    return record,raw

def plot(name,title,signals):
    fig,axes=plt.subplots(len(signals),1,figsize=(13,7.4),sharex=True,layout="constrained")
    fig.patch.set_facecolor("#0c1420")
    fig.suptitle(title+"\nSKY130A    /    R+C extraction    ·    TT    ·    160 MHz    ·    16-cycle polarity screen",
                 color="#f4f7fc",fontsize=16,ha="left",x=.052,linespacing=1.6)
    for ax,(label,lines) in zip(axes,signals):
        ax.set_facecolor("#101f30")
        ax.tick_params(colors="#c7d4df")
        ax.set_ylabel(label,color="#d7e2e9",fontsize=11)
        for (t,y,key),color in zip(lines,("#5fdfc3","#f7b66d")):
            ax.plot(t*1e9,y,color=color,lw=1.6,label=key)
        ax.axvline(62.5,lw=1,ls="--",color="#889fb5")
        ax.grid(alpha=.15)
        ax.spines[:].set_visible(False)
        ax.set_xlim(0,112.5)
        ax.legend(loc="upper right",ncol=2,facecolor="#101f30",labelcolor="#fff",framealpha=.85)
    axes[-1].set_xlabel("Time (ns)",color="#d7e2e9")
    fig.savefig(OUT/name,dpi=220)
    plt.close(fig)

if read(build/"integration/views.json")["sha256"]!=META["sha256"]:
    raise ValueError("Regenerate the integrated views")
render("05_analog_dac_layout_magic.png","analog",ly.cell("sd16_analog"),
       db.Box(205000,380000,480000,442000),75,"SKY130A    /    DAC",
       "RTZ driver and reconstruction filter",25)
for src,dest in [(OUT/"view_01_floorplan.png","02_top_level_gds_chip.png"),
                 (build/"xschem/sky130_sd16_pro.png","06_xschem_schematics.png"),
                 (build/"sim/10_digital_loopback_fft.png","10_digital_loopback_fft.png")]:
    shutil.copyfile(src,OUT/dest)
adc,(t,vin,hi,lo,ivdd)=screen("adc_rc_v3","adc_dsm3_diff_3v3","netlist_sha256")
plot("08_adc_extracted_transient.png","ADC    /    Differential input reversal",[
    ("Input (V)",[(t,vin,"VIN+ − VIN−")]),
    ("Decision (V)",[(t,hi,"High"),(t,lo,"Low")]),
    ("Supply (mA)",[(t,-ivdd*1e3,"3.3 V rail")])])
island,(t,clk,sign,vin,a,b,vout,ia,idig)=screen("island_rc","sd16_analog","sha256")
plot("island_transient.png","Analog island    /    ADC, voltage interface and DAC",[
    ("Stimuli (V)",[(t,vin,"Differential input"),(t,sign,"DAC sign")]),
    ("Logic (V)",[(t,a,"ADC bit 0"),(t,b,"ADC bit 1")]),
    ("Output (V)",[(t,vout,"DAC+ − DAC−")])])
print("ADC polarity",adc["passed"],"island ADC",island["adc_pass"],"island DAC",island["dac_pass"])
