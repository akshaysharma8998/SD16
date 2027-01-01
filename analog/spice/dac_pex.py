"""Check actual RTL symbols through the extracted transistor and passive layout."""
from pathlib import Path
import json
import os
import subprocess
import re
import numpy as np

def source(name,mask,invert=False):
    def voltage(high):
        return "1.8" if high!=invert else "0"
    lines=["V"+name+" "+name+" 0 PWL(0 "+voltage(False)]
    for idx,on in enumerate(mask):
        if on:
            guard=0.30 if name.startswith("c") else 0
            for delay,high in ((0.65-guard,False),(0.73-guard,True),(3.65+guard,True),(3.73+guard,False)):
                lines.append(f"+ {6.25*idx+delay:.4f}n {voltage(high)}")
    return "\n".join(lines)+")\n"

def transient(codes,kind="rc",corner="tt",tag="pulse"):
    name="dac_rtz_diff_3v3"
    net=Path("build",name,name+"."+kind+".spice").resolve()
    text=net.read_text()
    if len(re.findall(r"^X\d+",text,re.M))!=32:
        raise ValueError("Incomplete DAC extraction")
    if kind=="rc" and len(re.findall("^R",text,re.M))<21:
        raise ValueError("Missing interconnect")
    # Probe the switching nodes via the first resistor in each leg.
    rs=[l.split()[1:3] for l in text.splitlines() if "__res_xhigh_" in l]
    probes=[]
    for mid in ("mp.","mm."):
        candidates=[b for a,b in rs if a.startswith(mid) and not b.startswith(("op.","om."))]
        if len(candidates)!=1: raise ValueError(rs)
        probes.append("v(xdut."+candidates[0]+")")
    work=Path("build/pex",tag)
    work.mkdir(exist_ok=True,parents=True)
    library=Path(os.environ["PDK_ROOT"])/"sky130A/libs.tech/ngspice/sky130.lib.spice"
    deck=f"""* Extracted DAC signal path. Ideal pulse encoder.
.lib {library} {corner}
.include {net}
.temp 25
Vdd vp 0 3.3
Vcm vc 0 1.65
Xdut a ab b bb c cb vc vp 0 op om {name}
"""
    for key,mask in [("a",codes==1),("b",codes==-1),("c",codes!=0)]:
        for reverse in [False,True]:
            deck+=source(key+("b" if reverse else ""),mask,(key=="c")!=reverse)
    deck+=f"""
.save v(op) v(om) {' '.join(probes)} i(vdd)
.control
set noaskquit
tran 80p {len(codes)*6.25}n
set wr_singlescale
wrdata samples.dat v(op) v(om) {' '.join(probes)} i(vdd)
quit
.endc
.end
"""
    (work/"test.cir").write_text(deck)
    data=work/"samples.dat"
    data.unlink(missing_ok=True)
    with (work/"ngspice.log").open("w") as log:
        subprocess.run(["ngspice","-b","test.cir"],cwd=work,stdout=log,stderr=subprocess.STDOUT,
                       timeout=43200,check=True)
    if re.search(r"^error|aborted|singular matrix",(work/"ngspice.log").read_text(),re.I|re.M):
        raise ValueError("Simulation failed in "+str(work))
    waves=np.loadtxt(data)
    if not np.isfinite(waves).all() or waves[-1,0]<len(codes)*6.25e-9-1e-12:
        raise ValueError("Bad data or incomplete simulation")
    return waves.T

if __name__=="__main__":
    codes=np.loadtxt("build/sim/drive.txt",dtype=int)
    if len(codes)!=256 or set(codes)!={-1,0,1}: raise ValueError("Invalid drive sequence")
    t,p,m,x,y,current=transient(codes)
    phase=np.arange(len(codes))*6.25e-9
    actual=np.interp(phase+2.7e-9,t,x-y)
    drive=np.sign(actual)*(abs(actual)>1.65)
    rtz=np.interp(phase+5.7e-9,t,x-y)
    def avg(lo,hi):
        return float(np.interp(np.linspace(lo,hi,4096)*1e-9,t,p-m).mean())
    result=dict(source="R+C extracted 32-device DAC with ideal digital pulse encoder",
                code_mismatches=int(np.count_nonzero(drive!=codes)),
                peak_reset_differential_v=float(np.max(abs(rtz))),
                positive_v=avg(400,780),negative_v=avg(1200,1580),
                samples=len(codes),timepoints=len(t))
    print(result)
    result["passed"]=bool(result["code_mismatches"]==0 and result["positive_v"]>0.2
                          and result["negative_v"]< -0.2 and result["peak_reset_differential_v"]<0.3)
    Path("build/pex/dac_transient.json").write_text(json.dumps(result,indent=2)+"\n")
    if not result["passed"]: raise SystemExit("DAC transient failed")
