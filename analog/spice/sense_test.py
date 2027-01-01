"""Sample the R+C-extracted comparator at the end of evaluate and reset phases."""
from verify import simulate,base,Path,os,np,json

pdk=Path(os.environ["PDK_ROOT"])/"sky130A"
net=Path("build/adc_sense/adc_sense.rc.spice").resolve(strict=True)
# Alternate sign, sample twice in succession and exercise four overdrive levels.
levels=np.array([200,-200,-200,200,100,-100,50,-50,-25,25,25,-25,50,-100,100,-50])
src="Vin delta 0 PWL("
for i,mv in enumerate(levels):
    src+=f"\n+ {i*6.25:.3f}n {mv}m {i*6.25+6.15:.3f}n {mv}m"
src+=")"
data=[]
for corner,temp,vdd in [("tt",25,3.3),("ss",125,2.97),("ff",-40,3.63)]:
    deck=f"""* Sense amplifier, ideal differential drive and clock
.lib {pdk}/libs.tech/ngspice/sky130.lib.spice {corner}
.include {net}
.temp {temp}
Vdd vp 0 {vdd}
Vcm vc 0 {vdd/2}
{src}
Ep ip vc delta 0 0.5
Em im vc delta 0 -0.5
Vclk clk 0 pulse(0 {vdd} 1n 40p 40p 2.8n 6.25n)
Xq ip im clk q qb vp 0 adc_sense
Cl q 0 20f
Cr qb 0 20f
.control
tran 25p 100n
set wr_singlescale
wrdata sense.dat v(ip,im) v(clk) v(q) v(qb)
quit
.endc
.end
"""
    t,d,clk,q,qb=simulate("sense_"+corner,deck,"sense.dat").T
    if t[-1]<99.99e-9: raise ValueError("Incomplete record")
    row=dict(corner=corner,temp_c=temp,vdd=vdd,overdrive_mv=levels.tolist())
    for name,ns in [("decision",3.65),("hold",5.95)]:
        capture=(np.arange(len(levels))*6.25+ns)*1e-9
        a=np.interp(capture,t,q)
        b=np.interp(capture,t,qb)
        valid=np.where(levels>0,(a>0.8*vdd)&(b<0.2*vdd),(b>0.8*vdd)&(a<0.2*vdd))
        row[name+"_failed_cycles"]=np.flatnonzero(~valid).tolist()
    data.append(row)
    print(row,flush=True)
(base/"sense.json").write_text(json.dumps(data,indent=2)+"\n")
if any(r["decision_failed_cycles"] or r["hold_failed_cycles"] for r in data):
    raise SystemExit("Comparator capture errors")
