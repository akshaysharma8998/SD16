"""Validate sampled SC behavior and compare the reconstructed passive network."""
import json
from pathlib import Path
import shutil
import subprocess
import numpy as np
import os

here=Path(__file__).resolve().parent
base=Path("build/analog").resolve()
base.mkdir(exist_ok=True,parents=True)

def simulate(tag,text,out,timeout=180):
    dest=base/tag
    dest.mkdir(exist_ok=True)
    (dest/"test.cir").write_text(text)
    data=dest/out
    data.unlink(missing_ok=True)
    with (dest/"ngspice.log").open("w") as f:
        subprocess.run(["ngspice","-b","test.cir"],stdout=f,stderr=subprocess.STDOUT,
                       check=True,cwd=dest,timeout=timeout)
    log=(dest/"ngspice.log").read_text().lower()
    if "aborted" in log or "error:" in log:
        raise RuntimeError(f"ngspice error in {tag}")
    a=np.loadtxt(data)
    if not np.isfinite(a).all():
        raise ValueError("invalid output")
    return a

def check_adc():
    a=simulate("adc",(here/"adc_sc.spice").read_text(),"adc.dat")
    if a[-1,0]<1.599e-6 or np.any((a[:,3]>1.65)&(a[:,4]>1.65)):
        raise RuntimeError("Incomplete transient or overlapping clock phases")
    t=(np.arange(256)+.47)*6.25e-9
    q=a[np.searchsorted(a[:,0],t),2]
    if set(q)!=set([-1,0,1]) or np.max(np.abs(a[:,5:]))>3.3:
        raise RuntimeError("SC feedback validity or swing")
    corr=float(np.corrcoef(q.reshape(-1,8).mean(1),np.cos((np.arange(32)+.5)*np.pi/8))[0,1])
    if corr<0.95 or abs(q.mean())>0.03:
        raise RuntimeError("Unexpected ADC response")
    return {"correlation":corr,"mean_code":float(q.mean()),"cycles":256,
            "model":"switched capacitor with ideal switches and linear finite-gain VCVSs"}

def check_filter():
    pdk=Path(os.environ["PDK_ROOT"])/"sky130A"
    cells=Path("build/rc").resolve()
    rows={}
    for tag,net in [("schematic","reference.spice"),("extracted","dac_rc_diff.cap.spice")]:
        deck=f"""* Differential RC response
.lib {pdk}/libs.tech/ngspice/sky130.lib.spice tt
.include {cells/net}
Vip ip 0 dc 1.65 ac 0.5
Vim im 0 dc 1.65 ac 0.5 180
Xlpf ip op im om 0 dac_rc_diff
.control
ac dec 100 1k 1G
let mag = db(v(op)-v(om))
set wr_singlescale
wrdata ac.dat mag
quit
.endc
.end
"""
        freq,mag=simulate(tag,deck,"ac.dat").T
        if abs(mag[0])>0.1 or not np.all(np.diff(mag)<1e-5) or mag[-1]>-20:
            raise RuntimeError(f"Unexpected RC response for {tag}")
        rows[tag]={"f3db_hz":float(np.interp(-3,mag[::-1],freq[::-1])),
                   "attenuation_160MHz_db":float(np.interp(160e6,freq,mag))}
    return rows

if __name__=="__main__":
    rows={"adc":check_adc(),"filter":check_filter()}
    (base/"response.json").write_text(json.dumps(rows,indent=2)+"\n")
    print(rows)
