"""Run a polarity and logic-level test on the combined physical analog island."""
from pathlib import Path
from hashlib import sha256
import os
import numpy as np
import subprocess
import json
import sys

def run(kind):
    assert kind in ("rc","cap")
    name="sd16_analog"
    net=Path("build",name,name+"."+kind+".spice").resolve(strict=True)
    dest=Path("build/pex","island_"+kind)
    dest.mkdir(exist_ok=True,parents=True)
    digest=sha256(net.read_bytes()).hexdigest()
    channels="v(clk) v(d1) v(vinp,vinn) v(s0) v(s1) v(op,om) i(vdd) i(vdigital)"
    deck=f"""* SD16 full analog layout with ideal external reference and bias pins
.lib {os.environ['PDK_ROOT']}/sky130A/libs.tech/ngspice/sky130.lib.spice tt
.include {net}
.temp 25
Vdd vp 0 3.3
Vdigital vd 0 1.8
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
Vip vinp vc pwl(0 0.38 62.4n 0.38 62.6n -0.38)
Vim vinn vc pwl(0 -0.38 62.4n -0.38 62.6n 0.38)
Vclk clk 0 pulse(0 1.8 0.1n 60p 60p 3.065n 6.25n)
Vreset rst_n 0 pwl(0 0 11.8n 0 11.9n 1.8)
Vsign d1 0 pwl(0 0 62.8n 0 62.9n 1.8)
Xdut clk rst_n 0 0 vd vd d1 rst_n s0 s1 vd vinp vinn refp refm vc bp bpc bnc gp gn tail bcm op om vp 0 {name}
Cs0 s0 0 50f
Cs1 s1 0 50f
Cp op 0 100f
Cm om 0 100f
.options method=gear reltol=0.0005 itl4=80
.save v(clk) v(d1) v(vinp) v(vinn) v(s0) v(s1) v(op) v(om) i(vdd) i(vdigital)
.control
set noaskquit
tran 80p 112.5n
set wr_singlescale
wrdata samples.dat {channels}
quit
.endc
.end
"""
    (dest/"test.cir").write_text(deck)
    for f in ("result.json","samples.dat"): (dest/f).unlink(missing_ok=True)
    with (dest/"ngspice.log").open("w") as log:
        subprocess.run(["ngspice","-b","test.cir"],cwd=dest,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=7200)
    raw=np.loadtxt(dest/"samples.dat")
    t,clk,d1,vin,a,b,vout,ia,idig=raw.T
    if t[-1]<112.49e-9 or not np.isfinite(raw).all(): raise ValueError("Incomplete run")
    ts=(12.5+np.arange(16)*6.25+6.15)*1e-9
    x,y=[np.interp(ts,t,w) for w in (a,b)]
    sym=(x>.9).astype(int)-2*(y>.9).astype(int)
    valid=bool(np.all((x<.36)|(x>1.44)) and np.all((y<.36)|(y>1.44)) and -2 not in sym)
    p,m=[float(np.mean(group[-4:])) for group in np.split(sym,2)]
    pos,neg=[float(np.mean(np.interp(np.linspace(lo,hi,1024)*1e-9,t,vout))) for lo,hi in [(45,62),(96,112)]]
    report=dict(extraction=kind,sha256=digest,corner="tt",clock_mhz=160,cycles=16,
        adc_codes=sym.tolist(),valid=valid,positive_mean=p,negative_mean=m,
        dac_positive_v=pos,dac_negative_v=neg,screen_only=True,
        adc_pass=valid and p>.2 and m<-.2,dac_pass=pos>.2 and neg<-.2)
    (dest/"result.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report)
    if not report["adc_pass"] or not report["dac_pass"]: raise SystemExit("Island screen failed")
if __name__=="__main__":
    run(sys.argv[1])
