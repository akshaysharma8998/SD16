"""Drive transistor-level shifters and TG switches with symbols from RTL.
The pulse encoder is ideal. The passive network includes Magic capacitances.
"""
import numpy as np
import json
from verify import simulate, here, os, Path, base

codes=np.loadtxt("build/sim/drive.txt",dtype=int)
if len(codes)!=256 or set(codes)!={-1,0,1}:
    raise ValueError("Expected 256 signed DAC codes")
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
deck="""* RTL to active DAC, differential reconstruction filter with extracted caps
.lib """+os.environ["PDK_ROOT"]+"""/sky130A/libs.tech/ngspice/sky130.lib.spice tt
.include """+str(here/"cells.spice")+"""
.include """+str(Path("build/rc/dac_rc_diff.cap.spice").resolve())+"""
Vdd vp 0 3.3
Vcm vc 0 1.65
"""
for key,mask in [("a",codes==1),("b",codes==-1),("c",codes!=0)]:
    for reverse in [False,True]:
        deck+=source(key+("b" if reverse else ""),mask,(key=="c")!=reverse)
deck+="""
Xp a ab p pb vp 0 ls_lv2hv
Xn b bb n nb vp 0 ls_lv2hv
Xz c cb z zb vp 0 ls_lv2hv
Xup1 vp xp p pb vp 0 tg33
Xdn1 0 xp n nb vp 0 tg33
Xz1 vc xp z zb vp 0 tg33
Xup2 vp xm n nb vp 0 tg33
Xdn2 0 xm p pb vp 0 tg33
Xz2 vc xm z zb vp 0 tg33
Xrc xp op xm om 0 dac_rc_diff
.control
tran 75p 1.6u
set wr_singlescale
wrdata rtl_dac.dat v(op) v(om) v(p) v(n) v(z) v(xp,xm) i(vdd)
quit
.endc
.end
"""
a=simulate("cosim",deck,"rtl_dac.dat")
t,op,om,p,n,z,x,current=a.T
if t[-1]<1.599e-6:
    raise ValueError("Incomplete RTZ transient")
v=op-om
def mean(start,end):
    return float(np.interp(np.linspace(start,end,1000)*1e-9,t,v).mean())
capture=np.searchsorted(t,(np.arange(256)*6.25+2.5)*1e-9)
drive=(p[capture]>1.65).astype(int)-(n[capture]>1.65).astype(int)
result=dict(positive_v=mean(400,780),negative_v=mean(1200,1580),
            code_mismatches=int(np.count_nonzero(drive!=codes)),
            overlap_samples=int(np.count_nonzero((z>1.65)&((p>1.65)|(n>1.65)))))
print(result)
(base/"cosim.json").write_text(json.dumps(result,indent=2)+"\n")
if result["code_mismatches"] or result["positive_v"]<0.2 or result["negative_v"]> -0.2 or result["overlap_samples"]:
    raise SystemExit("RTZ waveform check failed")
