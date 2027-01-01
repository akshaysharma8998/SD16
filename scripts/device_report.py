"""Generate block-level evidence directly from the analog runs."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

base=Path("build")
read=lambda file:json.loads((base/file).read_text())
load=lambda file:np.loadtxt(base/file).T
out=base/"figures"
out.mkdir(parents=True,exist_ok=True)
rows=read("analog/rev2/summary_extracted.json")
if len(rows)!=32: raise ValueError("Missing OTA results")
stats={"ota_cases":len(rows),"passed":sum(r["meets_ac"] for r in rows)}
for name in ("gain_db","ugb_mhz","pm_deg"):
    stats[name]=[min(r[name] for r in rows),max(r[name] for r in rows)]
stats["layouts"]={}
for name in ("ota_core","adc_sense","dac_rtz_diff_3v3","rtz_driver","adc_dsm3_diff_3v3","sd16_bridge","sd16_analog"):
    folder=base/name
    record=read(name+"/"+name+".drc.json")
    net=folder/(name+".rc.spice")
    if net.is_file():
        lines=net.read_text().splitlines()
        record["element_counts"]={t:sum(l.startswith(t) for l in lines) for t in "XRC"}
    record["lvs"]="Final result: Circuits match uniquely." in (folder/"lvs.out").read_text()
    record["magic_drc_clean"]="Total DRC errors found: 0" in (folder/"layout.log").read_text()
    stats["layouts"][name]=record
(base/"physical.json").write_text(json.dumps(stats,indent=2)+"\n")
print(stats)
ink="#173249"
teal="#00786d"
blue="#4d73a3"
rust="#a84028"
plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,
                     "axes.titleweight":"bold","axes.titlecolor":ink,"font.size":10})
fig,axs=plt.subplots(2,2,figsize=(13,8))
fig.subplots_adjust(left=.08,right=.97,top=.84,bottom=.10,wspace=.24,hspace=.51)
fig.suptitle("Converter tests   /   block-level measurements",x=.08,y=.965,ha="left",
             weight="bold",color=ink,fontsize=19)
fig.text(.08,.895,"Independent experiments at 160 MHz. The switched-capacitor ADC retains ideal feedback drivers and common-mode control.",color=ink)
ax=axs[0,0]
t,a,ab,b,bb,ip,sample,ng,ct=load("analog/clock_tt/clock.dat")
for vec,c,lab in [(a,teal,"Sample"),(b,blue,"Transfer")]:
    ax.plot(t*1e9,vec,color=c,lw=1.7,label=lab)
ax.set(xlim=(35,55),xlabel="Time (ns)",ylabel="Gate drive (V)")
ax.set_title("Non-overlapping clock   /   nominal",loc="left")
ax.legend(loc="upper right",ncol=2,framealpha=.9,fontsize=8)
ax=axs[0,1]
t,vin,clk,q,qb=load("analog/sense_ff/sense.dat")
ax.plot(t*1e9,q,color=teal,lw=1.5,label="Q")
ax.plot(t*1e9,qb,color=blue,lw=1.5,label="Q complement")
ax.set(xlim=(48,81),xlabel="Time (ns)",ylabel="Latched output (V)")
ax.set_title("Extracted comparator   /   fast, −40 °C",loc="left")
ax.legend(loc="upper right",ncol=2,framealpha=.9,fontsize=8)
ax=axs[1,0]
t,x,h,l,*_=load("analog/adc_device_loop/loop.dat")
ts=(12.5+np.arange(64)*6.25+3.05)*1e-9
levels=(np.interp(ts,t,h)>1.65).astype(int)-(np.interp(ts,t,l)>1.65).astype(int)
ax.step(ts*1e9,levels,where="mid",color=blue,lw=1.1,label="Raw symbols")
ax.plot(t*1e9,x/1.2,color=teal,lw=2,label="Input / 1.2 V")
ax.set(xlabel="Time (ns)",ylabel="Normalized level",ylim=(-1.15,1.6))
ax.set_title("SC ADC   /   64-cycle device test",loc="left")
ax.legend(loc="upper right",ncol=2,framealpha=.9,fontsize=8)
ax=axs[1,1]
t,p,m,*_=load("pex/pulse/samples.dat")
ax.plot(t*1e6,p-m,color=teal,lw=1.6)
ax.set(xlabel="Time (µs)",ylabel="Differential output (V)")
ax.set_title("Extracted DAC   /   half-scale reversal",loc="left")
for ax in axs.ravel():
    ax.grid(alpha=.15)
fig.savefig(out/"block_measurements.png",dpi=180)
plt.close(fig)
fig,axs=plt.subplots(1,3,figsize=(13,4.6))
fig.subplots_adjust(left=.065,right=.97,top=.72,bottom=.17,wspace=.30)
fig.suptitle("Extracted OTA   /   AC limits",x=.065,y=.95,ha="left",
             weight="bold",color=ink,fontsize=18)
fig.text(.065,.79,"300 fF per output. Ideal common-mode servo and bias offsets. Each marker represents one simulation.",color=ink)
for ax,key,title,target in zip(axs,["gain_db","ugb_mhz","pm_deg"],["Gain (dB)","Unity gain (MHz)","Phase margin (°)"],[80,400,60]):
    for i,c in enumerate(("tt","ss","ff","mc")):
        values=[r[key] for r in rows if r["CORNER"]==c]
        ax.scatter(i+np.linspace(-.24,.24,len(values)),values,s=28,c=[teal if x>=target else rust for x in values])
    ax.set_title(title,loc="left")
    ax.set_xticks(range(4),["TT","SS","FF","MC"])
    ax.axhline(target,color=ink,lw=1,ls="--")
    ax.grid(axis="y",alpha=.18)
fig.savefig(out/"ota_extracted_ac.png",dpi=180)
