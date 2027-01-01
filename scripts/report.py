"""Create engineering figures from real run files. Never infer chip signoff from a block."""
import json
from pathlib import Path
import sys
import re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

run=Path(sys.argv[1])
build=Path("build")
out=build/"figures"
out.mkdir(exist_ok=True,parents=True)
def load(p): return json.loads((build/p).read_text())
def one(pattern):
    paths=list(run.glob(pattern))
    if len(paths)!=1: raise ValueError(pattern)
    return paths[0]
sta=one("*-openroad-stapostpnr")
def slack(p):
    return float(p.read_text().strip().splitlines()[-1].split()[-1])
timing={}
for path in sorted(sta.glob("*/ws.max.rpt")):
    folder=path.parent
    row={"setup_ns":slack(path),"hold_ns":slack(folder/"ws.min.rpt")}
    row["power_mw"]=1000*float(re.search(r"^Total\s+\S+\s+\S+\s+\S+\s+(\S+)",
                                         (folder/"power.rpt").read_text(),re.M)[1])
    timing[folder.name]=row
if len(timing)!=9: raise ValueError("Expected nine post-route timing analyses")
die=json.loads(one("*-openroad-fillinsertion/or_metrics_out.json").read_text())
route=one("*-openroad-detailedrouting/openroad-detailedrouting.log").read_text()
results=dict(run=run.name,timing=timing,die_area_um2=die["design__die__area"],
             instances=die["design__instance__count"],
             route_violations=int(re.findall(r"Number of violations\s*=\s*(\d+)",route)[-1]))
(build/"digital.json").write_text(json.dumps(results,indent=2)+"\n")
c="#006e74"; accent="#d68027"; failed="#b43347"
plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,
    "axes.titleweight":"bold","font.size":10,"axes.grid":True,"grid.alpha":0.16,"axes.axisbelow":True})
def save(fig,title,subtitle,file):
    fig.suptitle(title,ha="left",x=.075,y=.96,fontsize=17,weight="bold",color="#163250")
    fig.text(.075,.865,subtitle,fontsize=10,color="#475f74")
    fig.subplots_adjust(top=.76,bottom=.17,left=.08,right=.97,wspace=.27)
    fig.savefig(out/(file+".png"),dpi=200)
    plt.close(fig)

fig,axs=plt.subplots(1,2,figsize=(12,5))
rows=load("analog/summary.json")
for row in rows[:-1]:
    f,g,phase=np.loadtxt(build/"analog"/row["tag"]/"ota.dat").T
    tt=row["tag"]=="ota_tt_25_3.3"
    for ax,y in zip(axs,[g,phase]):
        ax.semilogx(f,y,color=c if tt else (accent if row["CORNER"]=="mc" else "#8598aa"),
                    lw=2.1 if tt else .7,alpha=1 if tt else .52,zorder=4 if tt else 1)
        ax.set(xlabel="Frequency (Hz)",xlim=(10,5e10))
axs[0].set_ylabel("Differential gain (dB)")
axs[1].set_ylabel("Phase (degrees)")
axs[0].axhline(80,ls="--",color=failed,lw=1)
axs[1].axhline(-120,ls="--",color=failed,lw=1)
save(fig,"Folded-cascode OTA  /  AC characterization",
     "Original OTA with ideal CM control, 300 fF per side. Teal shows nominal, gray other PVT cases and amber five MC samples.",
     "07_ota_bode_pvt_mc")
fig,axs=plt.subplots(1,2,figsize=(12,5))
a=np.loadtxt(build/"analog/adc/adc.dat")
axs[0].plot(a[:,0]*1e6,a[:,2],color="#91abbf",lw=.9,label="Quantizer code")
axs[0].plot(a[:,0]*1e6,a[:,1]/1.2,color=c,lw=1.5,label="Normalized input")
axs[0].set(xlabel="Time (µs)",ylabel="ADC level",xlim=(0,1.6))
axs[0].legend(loc="lower left",fontsize=8,ncol=2)
d=np.loadtxt(build/"analog/dac_tt/dac.dat")
axs[1].plot(d[:,0]*1e9,d[:,1]-d[:,2],color=c,lw=1.6)
axs[1].set(xlabel="Time (ns)",ylabel="Differential DAC voltage (V)",xlim=(0,150))
save(fig,"Converter transients  /  independent experiments",
     "Left, switched-capacitor reference with finite-gain VCVSs. Right, SKY130 driver with alternating RTZ pulses.",
     "analog_transients")
data=load("agent/digital_pareto.json")
fig,axs=plt.subplots(1,2,figsize=(12,5))
for ax,info,keys,labels in [(axs[0],data,("area_um2","setup_ns"),("Placed area (µm²)","Setup slack (ns)")),
                (axs[1],load("agent/ota_pareto.json"),("ugb_mhz","gain_db"),("Unity gain (MHz)","Gain (dB)"))]:
    for layer,color,sz in [("trials","#a9bed0",62),("front",c,35)]:
        points=[(p[keys[0]],p[keys[1]]) for p in info[layer] if "error" not in p]
        ax.scatter(*zip(*points),s=sz,c=color)
    ax.set(xlabel=labels[0],ylabel=labels[1])
save(fig,"Design exploration  /  20 digital and 20 analog trials",
     "OpenROAD post-CTS placement estimates at 160 MHz and TT OTA simulations. Teal marks nondominated candidates.",
     "11_agentic_ppa_pareto")
fig,axs=plt.subplots(1,2,figsize=(12,5))
for ax,metric in zip(axs,["setup_ns","hold_ns"]):
    matrix=np.array([[timing[f"{rc}_{p}"][metric] for rc in ("min","nom","max")]
                      for p in ("ff_n40C_1v95","tt_025C_1v80","ss_100C_1v60")])
    ax.imshow(np.where(matrix<0,0,1),cmap=matplotlib.colors.ListedColormap(["#ffdee1","#dcf4ed"]),aspect="auto")
    for (i,j),val in np.ndenumerate(matrix):
        ax.text(j,i,f"{val:+.4f}",ha="center",va="center",color=failed if val<0 else c,weight="bold")
    ax.grid(False)
    ax.set_xticks(range(3),["Min RC","Nominal RC","Max RC"])
    ax.set_yticks(range(3),["FF","TT","SS"])
    ax.set_title(metric.split("_")[0].title()+" slack (ns)",loc="left")
save(fig,"Post-route STA  /  160 MHz target",
     "OpenSTA with extracted interconnect. Red entries violate timing. The digital layout is for engineering review only.",
     "digital_timing")
print(json.dumps(results,indent=2))
