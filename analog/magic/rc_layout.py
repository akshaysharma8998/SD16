"""Build and extract the differential DAC reconstruction filter using SKY130 PCells."""
from pathlib import Path
import os
import subprocess
import re
from collections import defaultdict

pdk=Path(os.environ["PDK_ROOT"])/"sky130A"
work=Path("build/rc").resolve()
work.mkdir(parents=True,exist_ok=True)
os.chdir(work)
name="dac_rc_diff"
for cell_name in ("mim_unit","res_unit",name):
    Path(cell_name+".mag").unlink(missing_ok=True)

def magic(commands,tag):
    p=subprocess.run(["magic","-dnull","-noconsole","-rcfile",str(pdk/"libs.tech/magic/sky130A.magicrc")],
                     input=commands+"\nquit -noprompt\n",text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    Path(tag+".log").write_text(p.stdout)
    if p.returncode or "invalid command name" in p.stdout:
        raise RuntimeError(tag+".log")
    return p.stdout

magic("""
load mim_unit -silent
set p [sky130::sky130_fd_pr__cap_mim_m3_1_defaults]
sky130::sky130_fd_pr__cap_mim_m3_1_draw [dict merge $p {w 20 l 20 doports 0}]
save mim_unit
load res_unit -silent
set p [sky130::sky130_fd_pr__res_xhigh_po_1p41_defaults]
sky130::sky130_fd_pr__res_xhigh_po_1p41_draw [dict merge $p {l 5 doports 0}]
save res_unit
""","pcells")
# All coordinates are 5 nm grid units. Ground both substrate contacts and
# MIM bottom plates. Route the two legs with the same lengths and via counts.
layers=defaultdict(list)
pins=[]
def cell(unit,x,y):
    lines=Path(unit+".mag").read_text().splitlines()
    assert "magscale 1 2" in lines
    for line in lines:
        if line.startswith("<<"): layer=line.split()[1]
        if line.startswith("rect ") and layer!="checkpaint":
            a,b,c,d=map(int,line.split()[1:])
            layers[layer].append((a+x,b+y,c+x,d+y))
def rect(layer,x,y,r=60):
    layers[layer].append((x-r,y-r,x+r,y+r))
def wire(layer,x,y,x2,y2,r=45):
    assert x==x2 or y==y2
    layers[layer].append((min(x,x2)-r,min(y,y2)-r,max(x,x2)+r,max(y,y2)+r))
def via(n,x,y):
    rect("metal"+str(n),x,y,80)
    rect("metal"+str(n+1),x,y,80)
    rect("via"+str(n),x,y,47)
def pin(layer,x,y,p):
    pins.append((layer,x,y,p))

for x0,suffix in [(0,"p"),(-10000,"m")]:
    for x in [x0,x0+5000]:
        cell("res_unit",x,0)
        cell("mim_unit",x,4200)
        wire("metal1",x,680,x,1580)
        for n in [1,2,3]:
            via(n,x,1580)
        wire("metal4",x,1580,x,2600,320)
        # Substrate ring to MIM bottom.
        rect("locali",x+254,0,48)
        rect("viali",x+254,0,23)
        wire("metal1",x+254,0,x+550,0)
        via(1,x+550,0)
        wire("metal2",x+550,0,x+550,1950)
        via(2,x+550,1950)
        wire("metal3",x+550,1950,x+550,2400,320)
        wire("metal3",x,5900,x,6800,320)
    wire("metal1",x0,680,x0+1100,680)
    wire("metal1",x0+1100,680,x0+1100,-680)
    wire("metal1",x0+1100,-680,x0+5000,-680)
    wire("metal1",x0,-680,x0,-1400)
    pin("metal1",x0,-1300,"in"+suffix)
    pin("metal4",x0+5000,1880,"out"+suffix)
wire("metal3",-10000,6800,5000,6800,320)
pin("metal3",-2500,6800,"vssa")
with open("routes.tcl","w") as f:
    print("load "+name+" -silent\nunits internal\nsnap internal\ndrc off",file=f)
    for layer,boxes in layers.items():
        for box in boxes:
            print("box values",*box,"\npaint",layer,file=f)
    for i,(layer,x,y,p) in enumerate(pins,1):
        print(f"box values {x-20} {y-20} {x+20} {y+20}\nlabel {p} center {layer}\nport make {i}",file=f)
report=magic(f"""
source routes.tcl
save {name}
drc on
drc style drc(full)
select top cell
expand
drc check
drc catchup
drc count total
puts [drc listall why]
gds write {name}.gds
extract all
ext2spice lvs
ext2spice -o {name}.spice
ext2spice cthresh 0
ext2spice -o {name}.cap.spice
""","layout")
print(report[-1600:])
print(Path(name+".spice").read_text()[:1200])
if "Total DRC errors found: 0" not in report:
    raise SystemExit("Magic DRC not clean")
Path("reference.spice").write_text("""* Two matched passive legs
.subckt dac_rc_diff inp outp inm outm vssa
Xr1 inp mp vssa sky130_fd_pr__res_xhigh_po_1p41 l=5
Xr2 mp outp vssa sky130_fd_pr__res_xhigh_po_1p41 l=5
Xr3 inm mm vssa sky130_fd_pr__res_xhigh_po_1p41 l=5
Xr4 mm outm vssa sky130_fd_pr__res_xhigh_po_1p41 l=5
Xc1 mp vssa sky130_fd_pr__cap_mim_m3_1 l=20 w=20
Xc2 outp vssa sky130_fd_pr__cap_mim_m3_1 l=20 w=20
Xc3 mm vssa sky130_fd_pr__cap_mim_m3_1 l=20 w=20
Xc4 outm vssa sky130_fd_pr__cap_mim_m3_1 l=20 w=20
.ends
""")
with open("netgen.log","w") as out:
    subprocess.run(["netgen","-batch","lvs",name+".spice "+name,"reference.spice "+name,
                    str(pdk/"libs.tech/netgen/sky130A_setup.tcl"),"lvs.out"],stdout=out,stderr=subprocess.STDOUT,check=True)
lvs=Path("lvs.out").read_text()
print(lvs[-600:])
if not re.search(r"Circuits match (uniquely|correctly)",lvs) or "Property errors were found" in lvs:
    raise SystemExit("Netgen LVS failed")
