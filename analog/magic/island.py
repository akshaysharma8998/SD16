"""Connect both converters and the interface in Magic. 5 nm integer grid."""
from pathlib import Path
from collections import defaultdict
import json
import re
from active import Layout, read_mag, lvs, extract_rc
from converter import NAME as ADC, PORTS as AP
from bridge import name as BR, ports as BP

DAC="dac_rtz_diff_3v3"
NAME="sd16_analog"
OUT=Path("build",NAME).resolve()
low="clk rst_n pd_adc pd_dac rtz_en d0 d1 valid s0 s1 vd".split()
ext="vinp vinn refp refm vc bp bpc bnc gp gn tail bcm op om vp vn".split()
ports=low+ext
bus="vp vn clk shield0 rst_n pd_adc pd_dac rtz_en d0 d1 valid s0 s1 vd hi lo shield1 ck33 shield2 rst33 a ab b bb c cb refp refm vc bp bpc bnc gp gn tail bcm op om vinp vinn".split()

def line5(cell,x,y,u):
    cell.line("metal5",x,y,u,y,180)
def v45(cell,x,y):
    cell.line("metal4",x,y,x,y,130)
    cell.line("metal5",x,y,x,y,180)
    cell.line("via4",x,y,x,y,120)
def ring(cell,x0,y0,x1,y1,kind):
    # Connect substrate/well and local interconnect every 8 um.
    tap=kind+"subdiff"
    for a,b,c,d in ((x0,y0,x1,y0),(x0,y1,x1,y1),(x0,y0,x0,y1),(x1,y0,x1,y1)):
        if kind=="n": cell.line("nwell",a,b,c,d,260)
        for layer in (tap,"locali","metal1"):
            cell.line(layer,a,b,c,d,150)
        for i in range(800,abs(c-a)+abs(d-b)-400,1600):
            x,y=(a+i,b) if a!=c else (a,b+i)
            cell.line(tap+"cont",x,y,x,y,55)
            cell.line("viali",x,y,x,y,55)
def stack(cell,x,y):
    for k in (1,2,3,4):
        cell.line("metal"+str(k),x,y,x,y,95)
    for k in (1,2,3):
        cell.line("via"+str(k),x,y,x,y,48)
    v45(cell,x,y)

def references():
    # Include each primitive subcircuit once. Rename the schematic-only DAC
    # to allow the driver plus filter to use the hard macro name.
    cells={}
    for n in (DAC,BR,ADC):
        src=Path("build",n,"reference.spice").read_text()
        for m in re.finditer(r"^\.subckt (\w+) .*?^\.ends[^\n]*",src,re.S|re.M):
            key=m[1]
            if key not in cells: cells[key]=m[0]
    return "\n\n".join(cells.values())

def main():
    OUT.mkdir(exist_ok=True,parents=True)
    layout=Layout()
    taps=defaultdict(list)
    instances=[]
    for n,x,y,pins,remap in [
        (ADC,24000,93000,AP,{"clk":"ck33","rst":"rst33"}),
        (BR,36000,39000,BP,{})]:
        loc=Path("build",n)
        layout.copy(read_mag(loc/(n+".mag")),x,y)
        labels=json.loads((loc/"rows.json").read_text())["pins"]
        for pin in pins:
            xx,yy=labels[pin]
            taps[remap.get(pin,pin)].append((x+xx,y+yy))
        instances.append(f"X{n} "+" ".join(remap.get(p,p) for p in pins)+" "+n)
    # Fan out the M3 driver pins to separate M4 tracks, away from MIM plates.
    x,y=66000,80000
    dac=Path("build",DAC,DAC+".mag")
    layout.copy(read_mag(dac),x,y)
    pins=[]
    for line in dac.read_text().splitlines():
        if not line.startswith("rlabel "): continue
        _,layer,a,b,c,d,_,net=line.split()
        xx,yy=x+(int(a)+int(c))//2,y+(int(b)+int(d))//2
        if layer=="metal3":
            tx=x+300+len(pins)*650
            layout.line("metal3",tx,yy,xx,yy,40)
            for l in ("metal3","metal4"): layout.line(l,tx,yy,tx,yy,60)
            layout.line("via3",tx,yy,tx,yy,44)
            xx=tx
        else:
            assert layer=="metal4" and net in ("op","om")
        pins.append(net)
        taps[net].append((xx,yy))
    assert pins=="a ab b bb c cb vc vp vn op om".split()
    instances.append("Xdac "+" ".join(pins)+" "+DAC)
    assert set(taps)=={n for n in bus if not n.startswith("shield")},set(taps)^set(bus)
    ring(layout,2200,2200,103800,285000,"p")
    ring(layout,1200,1200,104800,286000,"n")
    tracks={n:4800+i*800 for i,n in enumerate(bus)}
    positions={}
    for n,yy in tracks.items():
        if n.startswith("shield"):
            line5(layout,2200,yy,26000)
            stack(layout,2200,yy)
            continue
        xs=[]
        for xx,py in taps[n]:
            layout.line("metal4",xx,py,xx,yy,320 if n in ("op","om") else 80)
            v45(layout,xx,yy)
            xs.append(xx)
        if n in low or n in ("vp","vn"):
            xs.append(0)
        if n in ext and n not in ("vp","vn"):
            xs.append(106000)
        if n in ("vp","vn"):
            xx=1200 if n=="vp" else 2200
            stack(layout,xx,yy)
            xs.append(xx)
        line5(layout,min(xs),yy,max(xs))
        if n in ports: positions[n]=[min(xs) if n in low or n in ("vp","vn") else max(xs),yy]
    for n in ports:
        layout.labels.append(("metal5",*positions[n],n))
    (OUT/"pins.json").write_text(json.dumps(dict(grid_um=.005,ports=positions),indent=2))
    (OUT/"reference.spice").write_text(references()+"\n.subckt "+NAME+" "+" ".join(ports)+"\n"+
        "\n".join(instances)+"\n.ends "+NAME+"\n")
    layout.extract(OUT,NAME)
    lvs(OUT,NAME)
    print(NAME,"Magic and Netgen PASS",flush=True)
    extract_rc(OUT,NAME)
if __name__=="__main__":
    main()
