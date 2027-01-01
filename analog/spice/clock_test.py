"""Clock and bootstrap qualification with explicit capacitive loads and dummy sample."""
from verify import Path,os,np,here,base,json,simulate
import sys
pdk=Path(os.environ["PDK_ROOT"])/"sky130A"
cases=[("tt",25,3.3),("ss",125,2.97),("ff",-40,3.63)]
if "--nominal" in sys.argv: cases=cases[:1]
rows=[]
for corner,temp,vdd in cases:
    deck=f"""* Unloaded differential input source, reset-free clock test
.lib {pdk}/libs.tech/ngspice/sky130.lib.spice {corner}
.include {here}/cells.spice
.temp {temp}
Vdd vdd 0 {vdd}
Vclk clk 0 pulse(0 {vdd} 6.25n 40p 40p 3.085n 6.25n)
Xclock clk a ab b bb vdd 0 nonov_clk_3v3
Ca a 0 120f
Cab ab 0 120f
Cb b 0 120f
Cbb bb 0 120f
Vin ip 0 sin({vdd/2} 0.6 10meg)
Xsw ip sample a ab vdd 0 boot_sw33
Csample sample 0 500f
Rload sample 0 10G
.control
set noaskquit
tran 10p 125n
set wr_singlescale
wrdata clock.dat v(a) v(ab) v(b) v(bb) v(ip) v(sample) v(xsw.ngate) v(xsw.ctop)
quit
.endc
.end
"""
    data=simulate("clock_"+corner,deck,"clock.dat")
    if data[-1,0]<124.99e-9: raise ValueError("Incomplete clock transient")
    t,a,ab,b,bb,ip,sample,ngate,ctop=data.T
    def edges(y,fall=False):
        s=y>vdd/2
        i=np.flatnonzero((s[:-1]!=s[1:])&(s[:-1]==fall))
        u=t[i]+(t[i+1]-t[i])*(vdd/2-y[i])/(y[i+1]-y[i])
        return u[(u>25e-9)&(u<120e-9)]
    def gaps(early,late):
        rising=edges(late)
        falling=edges(early,True)
        return [min(rising,key=lambda q:abs(q-v))-v for v in falling if 31e-9<v<113e-9]
    gap=gaps(a,b)+gaps(b,a)
    if min(len(edges(v)) for v in (a,b,ab,bb))<14 or len(gap)<24:
        raise ValueError("Missing clock pulses")
    active=edges(a,True)-0.2e-9
    err=np.interp(active,t,ip-sample)
    overdrive=np.interp(active,t,ngate-ip)
    nonoverlap=(np.maximum(a,vdd-ab)>vdd/2)&(np.maximum(b,vdd-bb)>vdd/2)&(t>25e-9)
    row=dict(corner=corner,temp_c=temp,vdd=vdd,minimum_gap_ps=float(min(gap)*1e12),
             maximum_gap_ps=float(max(gap)*1e12),peak_ngate_v=float(ngate.max()),
             peak_ctop_v=float(ctop.max()),min_sample_vgs_v=float(overdrive.min()),
             max_tracking_error_mv=float(np.max(abs(err))*1000),
             complementary_overlap_points=int(nonoverlap.sum()))
    row["passed"]=bool(min(gap)>=500e-12 and not nonoverlap.any() and
                       overdrive.min()>1.3 and np.max(abs(err))<.05)
    rows.append(row)
    print(row,flush=True)
(base/("clock_tt.json" if len(rows)==1 else "clock.json")).write_text(json.dumps(rows,indent=2)+"\n")
if not all(r["passed"] for r in rows): raise SystemExit("Phase or sampling screen failed")
