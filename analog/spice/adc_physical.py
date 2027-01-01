"""Compare the integrated ADC schematic and Magic netlists at 160 MHz."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import re
import numpy as np

name="adc_dsm3_diff_3v3"
folder=Path("build",name).resolve()
pdk=Path(os.environ["PDK_ROOT"])/"sky130A"
def simulate(mode,n=8):
    dest=Path("build/pex","adc_"+mode+("_v3" if mode=="rc" else ""))
    dest.mkdir(exist_ok=True,parents=True)
    net=folder/{"sch":"reference.spice","rc":name+".rc.spice","cap":name+".cap.spice"}[mode]
    raw=net.read_bytes()
    text=raw.decode()
    if ".subckt "+name+" vinp vinn refp refm vc bp bpc bnc gp gn tail bcm clk rst hi lo vp vn" not in text.replace("\n+ "," "):
        raise ValueError("Unexpected ADC port order")
    if mode=="rc" and not all(re.search("^"+ch+r"\d+",text,re.M) for ch in ("C","R","X")):
        raise ValueError("No extracted parasitics")
    change=12.5+6.25*n
    end=change+6.25*n
    extras=" v(xdut.phi1) v(xdut.phi2) v(xdut.eval) v(xdut.p1) v(xdut.m1) v(xdut.up) v(xdut.um) v(xdut.lp) v(xdut.lm)" if mode=="sch" else ""
    deck=f"""* Integrated switched capacitor ADC. External bias and voltage references.
.lib {pdk}/libs.tech/ngspice/sky130.lib.spice tt
.include {net}
.temp 25
Vdd vp 0 3.3
Vcm vc 0 1.65
Vrefp refp vc 0.6
Vrefm refm vc -0.6
Ip bp 0 190u
Xbp bp bp vp vp sky130_fd_pr__pfet_g5v0d10v5 w=100 nf=5 l=1
It vp tail 200u
Xbt tail tail 0 0 sky130_fd_pr__nfet_g5v0d10v5 w=30 nf=2 l=1
Vnc bnc 0 1.7
Vpc vp bpc 1.85
Vpx gp bpc -0.44
Vnx gn bnc 0.44
Vbcm bcm 0 1.05
Vip vinp vc pwl(0 0.38 {change-.35}n 0.38 {change-.15}n -0.38)
Vim vinn vc pwl(0 -0.38 {change-.35}n -0.38 {change-.15}n 0.38)
Vclk clk 0 pulse(0 3.3 0.1n 40p 40p 3.085n 6.25n)
Vreset rst 0 pwl(0 3.3 11.8n 3.3 11.9n 0)
Xdut vinp vinn refp refm vc bp bpc bnc gp gn tail bcm clk rst hi lo vp 0 {name}
Ch hi 0 12f
Cl lo 0 12f
.options method=gear reltol=5e-4 itl4=80
.save v(vinp) v(vinn) v(hi) v(lo) i(vdd){extras}
.control
set noaskquit
tran 80p {end}n
set wr_singlescale
wrdata samples.dat v(vinp,vinn) v(hi) v(lo) i(vdd){extras}
quit
.endc
.end
"""
    (dest/"test.cir").write_text(deck)
    data=dest/"samples.dat"
    data.unlink(missing_ok=True)
    result=dest/"result.json"
    result.unlink(missing_ok=True)
    with (dest/"ngspice.log").open("w") as log:
        subprocess.run(["ngspice","-b","test.cir"],cwd=dest,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=7200)
    t,vin,h,l,current,*extra=np.loadtxt(data).T
    if t[-1]<end*1e-9-1e-12 or not np.isfinite([t,vin,h,l,current]).all():
        raise RuntimeError("Truncated or invalid ADC trace")
    ts=(12.5+np.arange(2*n)*6.25+5.85)*1e-9
    a,b=[np.interp(ts,t,x) for x in (h,l)]
    codes=(a>1.65).astype(int)-(b>1.65).astype(int)
    valid=int(np.sum((a>1.65)&(b>1.65)))==0 and np.all((a<.33)|(a>2.97)) and np.all((b<.33)|(b>2.97))
    p,m=[float(np.mean(group[n//2:])) for group in np.split(codes,2)]
    record=dict(mode=mode,netlist_sha256=hashlib.sha256(raw).hexdigest(),
        cycles=2*n,corner="tt",temperature_c=25,clock_mhz=160,peak_v=.76,
        valid=bool(valid),codes=codes.tolist(),positive_mean=p,negative_mean=m,
        passed=bool(valid and p>.2 and m<-.2),screen_only=True)
    result.write_text(json.dumps(record,indent=2)+"\n")
    print(record)
    if not record["passed"]: raise SystemExit("ADC polarity or logic-level check failed")
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=("sch","cap","rc"))
    parser.add_argument("--length",type=int,default=8)
    args=parser.parse_args()
    if args.length<4: parser.error("At least four cycles per polarity are required")
    simulate(args.mode,args.length)
