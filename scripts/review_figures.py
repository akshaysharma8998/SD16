"""Engineering review figures, generated from the PVT, layout and loopback records."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

build=Path("build")
out=build/"figures"
out.mkdir(exist_ok=True,parents=True)
def read(name):
    return json.loads((build/name).read_text())

navy="#132e43"
text="#354f63"
green="#006d68"
rust="#a7432d"
muted="#617583"
def page(title,sub):
    fig=plt.figure(figsize=(14,8),facecolor="#f6f8fa")
    ax=fig.add_axes([0,0,1,1])
    ax.set_xlim(0,14)
    ax.set_ylim(0,8)
    ax.axis("off")
    ax.text(.62,7.48,"SKY130  /  SD16 PRO     +     ENGINEERING REVIEW",fontsize=11,weight="bold",color=green)
    ax.text(.6,6.87,title,fontsize=24,weight="bold",color=navy)
    ax.text(.62,6.45,sub,fontsize=12,color=text)
    return fig,ax

def save(fig,name):
    fig.savefig(out/(name+".png"),dpi=200)
    plt.close(fig)

fig,ax=page("Signal paths and voltage domains",
            "Digital core and analog island share a voltage interface. Reference voltages and biases are external.")
def block(x,y,title,detail,color,planned=False):
    ax.add_patch(FancyBboxPatch((x,y),2.68,1.02,boxstyle="round,pad=0.04,rounding_size=.08",
                      facecolor="white",edgecolor=color,lw=1.6,linestyle="--" if planned else "-"))
    ax.text(x+.14,y+.61,title,color=color,weight="bold",fontsize=12)
    ax.text(x+.14,y+.23,detail,color=text,fontsize=10)
def arrow(a,b,color=muted):
    ax.annotate("",xy=b,xytext=a,arrowprops=dict(arrowstyle="-|>",color=color,lw=1.7,mutation_scale=15))
xs=[.65,4.0,7.35,10.7]
ax.text(.65,5.8,"3.3 V   /   ANALOG",weight="bold",color=rust)
ax.text(4,5.8,"DOMAIN CROSSING",weight="bold",color=muted)
ax.text(7.35,5.8,"1.8 V   /   DIGITAL",weight="bold",color=green)
for x,t,s,c in zip(xs,["SC ADC + DWA","Encode + shift","Sinc⁴ CIC","FIR + calibration"],
                    ["3 OTAs, 2 comparators","3.3 V to 1.8 V","64× to 512×","16-bit PCM output"],[rust,muted,green,green]):
    block(x,4.37,t,s,c,False)
for x,t,s,c in zip(xs,["RTZ DAC + filter","Pulse controls","CIFF DAC","PCM / BIST"],
                    ["R+C extraction","Break-before-make","Three levels, dither","PRBS-15 or sine"],[rust,muted,green,green]):
    block(x,2.08,t,s,c,False)
for a,b in zip(xs,xs[1:]):
    arrow((a+2.73,4.88),(b-.06,4.88))
    arrow((b-.05,2.59),(a+2.74,2.59))
arrow((8.69,3.16),(8.69,4.31),green)
ax.text(8.88,3.65,"Digital loopback",color=green,weight="bold",fontsize=11)
ax.text(.65,.97,"SPI mode 0    /    24-bit control and status",color=navy,weight="bold",fontsize=13)
ax.text(.65,.55,"Target clock 160 MHz    •    Default OSR 256    •    Electrical verification remains open.",color=text,fontsize=11)
save(fig,"01_system_architecture")

rev=read("analog/rev2/summary.json")
nom=next(r for r in rev if r["tag"]=="ota_tt_25_3.3")
pvt=[r for r in rev if r["CORNER"]!="mc"]
if len(pvt)!=27 or len(rev)!=32:
    raise ValueError("Incomplete second OTA characterization")
fig,axes=plt.subplots(1,3,figsize=(14,5),facecolor="#f6f8fa")
fig.subplots_adjust(top=.70,bottom=.18,left=.06,right=.97,wspace=.28)
fig.suptitle("Double-cascode OTA   /   AC results across corners",x=.06,y=.94,ha="left",
             color=navy,fontsize=19,weight="bold")
fig.text(.06,.78,"300 fF per output, ideal common-mode servo and bias offsets. Each point is one PVT case. Dashed lines show targets.",color=text,fontsize=11)
for ax,k,title,goal in zip(axes,["gain_db","ugb_mhz","pm_deg"],["Gain (dB)","Unity gain (MHz)","Phase margin (°)"],[80,400,60]):
    for i,corner in enumerate(("tt","ss","ff")):
        vals=[r[k] for r in pvt if r["CORNER"]==corner]
        ax.scatter(i+np.linspace(-.2,.2,9),vals,color=[green if v>=goal else rust for v in vals],s=42)
    ax.axhline(goal,color=muted,lw=1,ls="--")
    ax.set_xticks([0,1,2],["TT","SS","FF"])
    ax.set_xlim(-.55,2.55)
    ax.set_title(title,loc="left",color=navy,weight="bold")
    ax.spines[["right","top"]].set_visible(False)
    ax.grid(axis="y",alpha=.16)
save(fig,"ota_rev2_corners")
dig=read("digital.json")
if dig["run"]!=Path(sys.argv[1]).name:
    raise ValueError("Run tag mismatch")
metrics=json.loads((Path(sys.argv[1])/"final/metrics.json").read_text())
loop=read("sim/loopback.json")
drc=read("rc/dac_rc_diff.drc.json")
setup=min(t["setup_ns"] for t in dig["timing"].values())
hold=min(t["hold_ns"] for t in dig["timing"].values())
n=sum(r["meets_ac"] for r in rev)
fig,ax=page("Verification summary   /   "+dig["run"],
            "Engineering results. The extracted ADC reversal test does not establish converter resolution.")
band=read("sim/band.json")
passed=sum(r["passed"] for r in band)
data=read("analog/rev2/layout_tt/result.json")
dac=read("pex/dac.json")
rows=[
    ("Loopback reference",f"{loop['sndr_db']:.3f} dB SNDR   /   {loop['enob']:.4f} ENOB at gain {loop['gain_code']}",loop["passed"]),
    ("Digital DRC and LVS",f"Magic {metrics['magic__drc_error__count']}   /   KLayout {metrics['klayout__drc_error__count']}   /   LVS {metrics['design__lvs_error__count']} errors",all(metrics[k]==0 for k in ("magic__drc_error__count","klayout__drc_error__count","design__lvs_error__count"))),
    ("Extracted timing",f"Worst setup {setup:+.3f} ns   /   hold {hold:+.3f} ns",setup>=0 and hold>=0),
    ("Extracted OTA",f"TT   /   {data['gain_db']:.2f} dB   /   {data['ugb_mhz']:.1f} MHz   /   PM {data['pm_deg']:.2f}°",data["meets_ac"]),
    ("Passive filter DRC",f"{drc['errors']} primary errors   /   {drc['secondary_markers']} secondary markers",not (drc["errors"] or drc["secondary_markers"])),
    ("DAC R+C screen",f"{dac['sndr_db']:.2f} dB SNDR   /   {dac['tone_hz']/1000:.4f} kHz   /   ideal encoder",dac["passes_numeric_limit"])]
for j,(key,val,ok) in enumerate(rows):
    y=5.62-j*.86
    ax.plot([.65,13.3],[y-.41]*2,lw=1,color="#d9e1e5")
    ax.text(.65,y,key,va="center",fontsize=13,weight="bold",color=navy)
    ax.text(4.0,y,val,va="center",fontsize=12,color=text)
    ax.text(13.3,y,"OPEN" if ok is None else ("PASS" if ok else "FAIL"),va="center",
            ha="right",fontsize=12,weight="bold",color=green if ok else rust)
ax.text(.65,.44,f"Digital sweep passed {passed} of {len(band)} points. OTA simulations include ideal bias and common-mode control.",color=muted,fontsize=11)
save(fig,"12_signoff_summary_card")
