"""Netgen comparison of top interconnect. Internal devices have separate block LVS."""
from connectivity import out,info,ly,top,probe,issues
import os
import re
from pathlib import Path
import json
import subprocess
import hashlib

if issues: raise ValueError(issues)
folder=out.resolve()
schematic=Path("build/xschem/sky130_sd16_pro.spice")
schem=schematic.read_text().replace("\n*+ "," ").replace("\n+ "," ")
topname=info["top_cell"]
pinorder=re.search(r"^\*\*\.subckt "+topname+r" (.*)",schem,re.M)[1].split()
names={}
count=0
def labels(cell,transform=None):
    global count
    pins={}
    for k in range(1,6):
        for shape in cell.shapes(ly.layer(67+k,5)).each(ly_shapes.STexts):
            name=shape.text.string
            point=shape.text.trans.disp
            x,y=point.x,point.y
            if transform:
                pt=transform*point_db(x,y)
                x,y=pt.x,pt.y
            if x%5 or y%5: raise ValueError((x,y))
            node=probe([k,x//5,y//5])
            if pins.setdefault(name,node)!=node: raise ValueError("Split macro pin "+name)
            count+=1
    return pins
from klayout.db import Shapes as ly_shapes, Point as point_db
pins=labels(top)
if set(pins)!=set(pinorder) or len(set(pins.values()))!=59: raise ValueError("External terminal mismatch")
for name,node in pins.items(): names[node]=name
defs=["* Hard blocks are black boxes for the routing-only comparison."]
header=".subckt "+topname+" "+" ".join(pinorder)
reference=[header]
extracted=[header]
touches={}
for inst in top.each_inst():
    name=inst.cell.name
    if name=="sd16_wires": continue
    analog=name=="sd16_analog"
    net=Path("build",name,name+".spice") if analog else Path("runs",info["run"],"final/spice",name+".spice")
    order=re.search(r"^\.subckt "+name+" (.*)",net.read_text().replace("\n+ "," "),re.M)[1].split()
    a=labels(inst.cell,inst.trans)
    if set(order)!=set(a):raise ValueError((name,set(order)^set(a)))
    defs+=[f".subckt {name} "+" ".join(order),".ends "+name]
    tag="XA" if analog else "XD"
    row=next(l for l in schem.splitlines() if l.startswith(tag+" "))
    reference.append(row)
    physical=[]
    for p in order:
        netid=a[p]
        wire=names.setdefault(netid,"internal_"+str(len(names)))
        physical.append(wire)
        touches.setdefault(wire,[]).append(name+"."+p)
    extracted.append(tag+" "+" ".join(physical)+" "+name)
    if len(physical)!=len(row.split())-2: raise ValueError(tag)
if len(touches)!=67: raise ValueError("Unexpected net count")
for tag,lines in [("reference",reference),("extracted",extracted)]:
    (folder/(tag+".spice")).write_text("\n".join(defs+lines+[".ends "+topname,""]))
report=folder/"macro_lvs.out"
report.unlink(missing_ok=True)
with (folder/"macro_lvs.log").open("w") as log:
    subprocess.run(["netgen","-batch","lvs","extracted.spice "+topname,"reference.spice "+topname,
        os.environ["PDK_ROOT"]+"/sky130A/libs.tech/netgen/sky130A_setup.tcl",report.name],
        cwd=folder,stdout=log,stderr=subprocess.STDOUT,check=True)
text=report.read_text()
passed="Final result: Circuits match uniquely." in text and "Property errors" not in text and "Netlists do not match" not in text
result=dict(scope="Macro interconnect only. Digital core and analog island treated as black boxes.",
            contacts=count,nets=touches,passed=passed,gds_sha256=info["sha256"],
            schematic_sha256=hashlib.sha256(schematic.read_bytes()).hexdigest())
(folder/"macro_lvs.json").write_text(json.dumps(result,indent=2)+"\n")
print(count,"pin labels,",len(touches),"traced nets.",text[-180:])
if not passed: raise SystemExit(1)
