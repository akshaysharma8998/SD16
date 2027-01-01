"""Emit Xschem transistor sheets, then check terminals against the input cells."""
import re
import os
import math
from pathlib import Path
import subprocess
from converter import library
from PIL import Image

dest=Path("build/xschem").resolve()
dest.mkdir(exist_ok=True,parents=True)
rc=Path(os.environ["PDK_ROOT"])/"sky130A/libs.tech/xschem/xschemrc"
_,models=library()

def flatten(name):
    entries=[]
    def recurse(cell,nets,prefix):
        pins,devices=models[cell]
        bound=dict(zip(pins,nets))
        for item in devices:
            i=next(j for j,x in enumerate(item) if x in models or x.startswith("sky130_fd_pr__"))
            nodes=[bound.get(n,prefix+n) for n in item[1:i]]
            kind=item[i]
            label=prefix+item[0][1:]
            if kind in models: recurse(kind,nodes,label+"_")
            else:
                params=dict(t.split("=") for t in item[i+1:])
                w=params.get("w","1.41").replace("{win}","20")
                l=params["l"].replace("{lcas}","0.5")
                entries.append((label,nodes,kind.split("__")[1],w,l,params.get("nf","1")))
    recurse(name,models[name][0],"")
    return entries

def draw(cell,title,cols):
    entries=flatten(cell)
    lines=["v {xschem version=3.4.7 file_version=1.2}","G {}","K {}","V {}","S {}","E {}",
        "T {SKY130A   /   SD16 PRO} 30 -100 0 0 0.5 0.5 {layer=4}",
        "T {"+title+"} 30 -46 0 0 0.65 0.65 {layer=7}",
        f"L 4 30 14 {cols*335} 14 {{}}"]
    for idx,net in enumerate(models[cell][0]):
        x=65+105*(idx%(cols*3))
        y=35+25*(idx//(cols*3))
        lines.append(f"C {{devices/iopin.sym}} {x} {y} 0 0 {{name=P{idx} lab={net}}}")
    count=0
    def stub(x,y,x1,y1,net):
        nonlocal count
        count+=1
        lines.append(f"N {x} {y} {x1} {y1} {{}}")
        lines.append(f"C {{devices/lab_pin.sym}} {x1} {y1} 0 {int(x1>x)} {{name=l{count} sig_type=std_logic lab={net}}}")
    for j,(tag,nodes,model,w,l,nf) in enumerate(entries):
        x=146+335*(j%cols)
        y=130+210*(j//cols)
        cap="cap_mim" in model
        label=("C" if cap else ("R" if model.startswith("res_") else "M"))+tag
        lines.append(f"C {{sky130_fd_pr/{model}.sym}} {x} {y} 0 0 {{name={label} W={w} L={l} nf={nf} mult=1 model={model} spiceprefix=X}}")
        if model.startswith("res_"):
            stub(x,y+30,x,y+75,nodes[0])
            stub(x,y-30,x,y-75,nodes[1])
            stub(x-20,y,x-60,y,nodes[2])
        elif cap:
            stub(x,y-30,x,y-75,nodes[0])
            stub(x,y+30,x,y+75,nodes[1])
        else:
            d,g,s,b=nodes
            if model.startswith("p"): d,s=s,d
            stub(x+20,y-30,x+20,y-75,d)
            stub(x-20,y,x-60,y,g)
            stub(x+20,y+30,x+20,y+75,s)
            stub(x+20,y,x+55,y+45,b)
    path=dest/(cell+".sch")
    path.write_text("\n".join(lines)+"\n")
    args=["xschem","--rcfile",str(rc),"-q","-s","-o",str(dest)]
    net=dest/(cell+".spice")
    net.unlink(missing_ok=True)
    with (dest/(cell+".log")).open("w") as out:
        subprocess.run(args+["-n","-x",str(path)],stdout=out,stderr=subprocess.STDOUT,check=True)
        picture=dest/(cell+".png")
        picture.unlink(missing_ok=True)
        subprocess.run(["xvfb-run","-a","-s","-screen 0 3400x2400x24",*args,
            "--command",f"xschem zoom_full; xschem print png {picture} 3000 {round(3000*(170+210*math.ceil(len(entries)/cols))/(335*cols))}",str(path)],
            stdout=out,stderr=subprocess.STDOUT,check=True,timeout=60)
    text=net.read_text().lower()
    for tag,nodes,model,w,l,nf in entries:
        expr=" ".join(nodes+["sky130_fd_pr__"+model]).lower()
        if not any(expr in line for line in text.splitlines()): raise ValueError((cell,tag,expr))
    print(cell,len(entries),"terminal lists found",Image.open(picture).size)

if __name__=="__main__":
    for args in [("ota_fc2","Folded cascode    /    Double-cascode OTA",5),
                 ("sense33","Dynamic comparator    /    NAND latch",5),
                 ("boot_sw33","Bootstrapped input sampling switch",3),
                 ("rtz_leg","Differential DAC    /    One RTZ leg",5)]:
        draw(*args)
    (dest.parent/"figures").mkdir(exist_ok=True)
    (dest.parent/"figures/06_xschem_schematics.png").write_bytes((dest/"ota_fc2.png").read_bytes())
