"""Build flat thick-oxide circuits from MOS PCells using 5 nm grid coordinates."""
from collections import defaultdict
from pathlib import Path
import re
import os
import subprocess

PDK=Path(os.environ["PDK_ROOT"])/"sky130A"
MAGIC=["magic","-dnull","-noconsole","-rcfile",str(PDK/"libs.tech/magic/sky130A.magicrc")]

def magic(root,tag,tcl):
    p=subprocess.run(MAGIC,cwd=root,input=tcl+"\nquit -noprompt\n",text=True,
                     stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120)
    (root/(tag+".log")).write_text(p.stdout)
    if p.returncode or "invalid command name" in p.stdout or "can't read" in p.stdout:
        raise RuntimeError(root/(tag+".log"))
    return p.stdout

def unit(typ,w,l):
    return f"unit_{typ}_{int(w*100)}_{int(l*100)}"

def pcells(root,devices):
    tcl=[]
    for typ,w,l in sorted(set(d[:3] for d in devices)):
        name=unit(typ,w,l)
        (root/(name+".mag")).unlink(missing_ok=True)
        model="sky130_fd_pr__"+typ[0]+("fet_01v8" if typ.endswith("18") else "fet_g5v0d10v5")
        tcl.extend([f"load {name} -silent",f"set p [sky130::{model}_defaults]",
                    f"sky130::{model}_draw [dict merge $p {{w {w} l {l} viagl 100 botc 0 doports 0}}]",
                    f"save {name}"])
    magic(root,"pcells","\n".join(tcl))

def read_mag(path):
    layers=defaultdict(list)
    lines=path.read_text().splitlines()
    if "magscale 1 2" not in lines: raise ValueError("Unexpected technology grid")
    for line in lines:
        if line.startswith("<<"): layer=line.split()[1]
        if line.startswith("rect ") and layer!="checkpaint":
            layers[layer].append(tuple(map(int,line.split()[1:])))
    return layers

class Layout:
    def __init__(self):
        self.boxes=defaultdict(list)
        self.labels=[]
    def via(self,n,x,y):
        r=32 if n==1 else 40
        for layer in (n,n+1):
            self.line("metal"+str(layer),x,y,x,y,r)
        self.line("via"+str(n),x,y,x,y,26 if n==1 else 28)
    def line(self,layer,x,y,u,v,r):
        if x!=u and y!=v: raise ValueError("Diagonal wire")
        self.boxes[layer].append((min(x,u)-r,min(y,v)-r,max(x,u)+r,max(y,v)+r))
    def copy(self,layers,x,y):
        for layer,rectangles in layers.items():
            self.boxes[layer].extend((x+a,y+b,x+c,y+d) for a,b,c,d in rectangles)
    def place(self,root,devices,ports):
        # Bodies use the left via strip on each guard ring. Source and drain
        # use offset tracks to allow room for the gate via on the centerline.
        taps=defaultdict(list)
        top=0
        mirrored='clk' in ports and 'qb' in ports
        center=(len(devices)-1)*600
        for i,(typ,w,l,d,g,s,b) in enumerate(devices):
            x=1200*i
            geom=read_mag(root/(unit(typ,w,l)+".mag"))
            flip=mirrored and x>center
            if flip:
                # Mirror the complete right half including the guard ring pickup.
                self.copy({layer:[(-r,b,-l,t) for l,b,r,t in rects]
                           for layer,rects in geom.items()},x,0)
            else:
                self.copy(geom,x,0)
            contacts=geom["viali"]
            gate=max((a for a in contacts if a[0]<0<a[2]),key=lambda a:a[1])
            bulk=min(contacts,key=lambda a:a[0])
            dx=int(l*100)+(40 if typ.endswith("18") else 50)
            top=max(top,gate[3]+500)
            for net,xx,yy in [(d,x+dx,-40),(s,x-dx,-40),(g,x,(gate[1]+gate[3])//2),
                              (b,x+(bulk[0]+bulk[2])//2-(12 if typ.endswith("18") else 0),-40)]:
                if flip: xx=2*x-xx
                self.via(1,xx,yy)
                taps[net].append((xx,yy))
        for j,net in enumerate(list(ports)+sorted(set(taps)-set(ports))):
            pts=taps[net]
            if not pts: raise ValueError(net)
            if mirrored:
                # Mirror critical local nodes on disjoint halves of one track.
                # Isolate the regenerative pair from the precharged input nodes.
                j={"ip":0,"im":0,"clk":1,"q":2,"qb":3,"ap":6,"am":6,
                   "tail":8,"t1":8,"t2":8,"sp":11,"sm":14,"vp":20,"vn":21}[net]
            y=top+j*180
            lo=-520 if net in ports else min(x for x,_ in pts)
            hi=max(x for x,_ in pts)
            if mirrored:
                lo=min(x for x,_ in pts)
                # Balance extracted regenerative-node capacitance. The sm
                # track runs closer to the supply bus than its sp partner.
                if net=="sp":
                    lo-=3000
                    hi+=3000
                if net in ("clk","vp","vn"):
                    lo,hi=-520,2*center+520
                elif net in ("ip","q"):
                    lo=-520
                elif net in ("im","qb"):
                    hi=2*center+520
            self.line("metal3",lo,y,hi,y,40)
            for x,start in pts:
                self.line("metal2",x,start,x,y,20)
                self.via(2,x,y)
            if net in ports:
                # Feed OTA bias and supply lines at the symmetry axis.
                pin_x=(len(devices)-1)*600 if "tail" in ports and net in ("vp","vn","tail","bp","bn","bpc","bnc","gp","gn") else lo
                if mirrored: pin_x=center if net in ("clk","vp","vn") else (hi if net in ("im","qb") else lo)
                self.labels.append(("metal3",pin_x,y,net))
    def extract(self,root,name):
        (root/(name+".mag")).unlink(missing_ok=True)
        lines=["load "+name+" -silent","units internal","snap internal","drc off"]
        for layer,boxes in self.boxes.items():
            for a,b,c,d in boxes:
                lines.extend([f"box values {a} {b} {c} {d}","paint "+layer])
        for i,(layer,x,y,p) in enumerate(self.labels,1):
            lines.extend([f"box values {x-17} {y-17} {x+17} {y+17}",f"label {p} center {layer}",f"port make {i}"])
        for net,x,y in getattr(self,"internals",[]):
            lines.extend([f"box values {x-12} {y-12} {x+12} {y+12}",f"label {net} center metal4"])
        (root/"draw.tcl").write_text("\n".join(lines)+"\n")
        result=magic(root,"layout",f"""
source draw.tcl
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
ext2spice -o {name}.cap.spice""")
        if "Total DRC errors found: 0" not in result:
            raise ValueError(result[-1000:])

def lvs(root,name):
    with (root/"netgen.log").open("w") as log:
        subprocess.run(["netgen","-batch","lvs",name+".spice "+name,"reference.spice "+name,
                        str(PDK/"libs.tech/netgen/sky130A_setup.tcl"),"lvs.out"],cwd=root,
                       stdout=log,stderr=subprocess.STDOUT,check=True)
    report=(root/"lvs.out").read_text()
    if not re.search("Final result: Circuits match (uniquely|correctly)",report) or "Property errors" in report:
        raise ValueError(report[-950:])

def build(name,ports,devices,reference):
    root=Path("build",name).resolve()
    root.mkdir(exist_ok=True,parents=True)
    pcells(root,devices)
    layout=Layout()
    layout.place(root,devices,ports)
    layout.extract(root,name)
    circuit=Path("analog/spice/cells.spice").read_text()
    (root/"reference.spice").write_text(circuit+"\n.subckt "+name+" "+" ".join(ports)+"\n"+reference+"\n.ends\n")
    lvs(root,name)
    print(name,"Magic and Netgen PASS")
    return layout

def driver():
    devices=[]
    ports="a ab b bb c cb vc xp xm vp vn".split()
    for u,v in [("a","p"),("b","n"),("c","z")]:
        devices.extend([("p",3,.5,v,v+"b","vp","vp"),("p",3,.5,v+"b",v,"vp","vp"),
                        ("n",20,.5,v+"b",u,"vn","vn"),("n",20,.5,v,u+"b","vn","vn")])
    for out,up,dn in [("xp","p","n"),("xm","n","p")]:
        for rail,en in [("vp",up),("vn",dn),("vc","z")]:
            devices.extend([("n",12,.5,rail,en,out,"vn"),("p",24,.5,rail,en+"b",out,"vp")])
    return build("rtz_driver",ports,devices,"""Xp a ab p pb vp vn ls_rtz
Xn b bb n nb vp vn ls_rtz
Xz c cb z zb vp vn ls_rtz
Xup1 vp xp p pb vp vn tg33
Xdn1 vn xp n nb vp vn tg33
Xz1 vc xp z zb vp vn tg33
Xup2 vp xm n nb vp vn tg33
Xdn2 vn xm p pb vp vn tg33
Xz2 vc xm z zb vp vn tg33""")

def dac():
    layout=driver()
    name="dac_rtz_diff_3v3"
    root=Path("build",name).resolve()
    root.mkdir(exist_ok=True,parents=True)
    # Separate the MIM structures from the switch bank, route the differential
    # nets below the MIM bottom plates, and join the substrate rail in metal3.
    filt=read_mag(Path("build/rc/dac_rc_diff.mag"))
    ox=-10700
    layout.copy(filt,ox,0)
    pins={p:(x,y) for layer,x,y,p in layout.labels}
    layout.labels=[v for v in layout.labels if v[3] not in ("xp","xm")]
    for x,key,port in ((ox,"xp","op"),(ox-10000,"xm","om")):
        end,y=pins[key]
        layout.line("metal1",x,-1300,x-650,-1300,45)
        layout.via(1,x-650,-1300)
        track=y+(-180 if key=="xp" else 180)
        layout.line("metal2",x-650,-1300,x-650,track,35)
        layout.line("metal2",x-650,track,-3200,track,35)
        layout.via(2,-3200,track)
        layout.line("metal3",-3200,track,-1100,track,40)
        layout.line("metal3",-1100,track,-1100,y,40)
        layout.line("metal3",-1100,y,end,y,40)
        layout.labels.append(("metal4",x+5000,1880,port))
    end,y=pins["vn"]
    layout.line("metal3",ox+5000,6800,-2200,6800,320)
    layout.via(2,-2200,6800)
    layout.line("metal2",-2200,6800,-2200,y,75)
    layout.via(2,-2200,y)
    layout.line("metal3",-2200,y,end,y,70)
    layout.extract(root,name)
    src=Path("analog/spice/cells.spice").read_text()
    src=src.replace(".subckt dac_rtz_diff_3v3 ",".subckt dac_core ").replace(".ends dac_rtz_diff_3v3",".ends dac_core")
    (root/"reference.spice").write_text(src+"""
.subckt dac_rtz_diff_3v3 a ab b bb c cb vc vp vn op om
Xp a ab p pb vp vn ls_rtz
Xn b bb n nb vp vn ls_rtz
Xz c cb z zb vp vn ls_rtz
Xdac p pb n nb z zb vc op om vp vn dac_core
.ends
""")
    lvs(root,name)
    print(name,"Magic and Netgen PASS")
    return root

def extract_rc(root,name):
    # Magic needs a port to trace the two R-C junctions that have no FET.
    # They are internal probe points in the extraction session only.
    probes="""units internal
snap internal
box values -10710 640 -10690 670
label mp center metal1
port make 12
box values -20710 640 -20690 670
label mm center metal1
port make 13""" if name=="dac_rtz_diff_3v3" else ""
    if name=="sd16_analog":
        probes="""units internal
snap internal
box values 55290 80640 55310 80670
label mp center metal1
port make 28
box values 45290 80640 45310 80670
label mm center metal1
port make 29"""
    report=magic(root,"pex",f"""load {name}
{probes}
select top cell
expand
extract all
ext2sim labels on
ext2sim
extresist simplify off
extresist threshold 0
extresist minresist 0
extresist mindelay 0
extresist all
ext2spice lvs
ext2spice cthresh 0
ext2spice extresist on
ext2spice -o {name}.rc.spice""")
    counts=re.findall(r"(?:Total Nets|Nets extracted|Nets output):\s*(\d+)",report)
    # Precision resistor bodies are devices in SPICE, not interconnect.
    ext=(root/(name+".ext")).read_text()
    bodies=len(re.findall(r'^node .*? xres ',ext,re.M))
    if len(counts)!=3 or int(counts[0])-bodies!=int(counts[1]) or counts[1]!=counts[2] or int(counts[2])<1:
        raise ValueError(report[-600:])
    net=(root/(name+".rc.spice")).read_text()
    if probes:
        ports=".subckt "+name+" a ab b bb c cb vc vp vn op om"
        if name=="sd16_analog": ports="+ refp refm vc bp bpc bnc gp gn tail bcm op om vp vn"
        if ports+" mp mm\n" not in net: raise ValueError("Unexpected extracted interface")
        net=net.replace(ports+" mp mm\n",ports+"\n")
        (root/(name+".rc.spice")).write_text(net)
    devices={t:len(re.findall("^"+t+"[0-9]",net,re.M)) for t in "XRC"}
    if not all(devices.values()): raise ValueError(devices)
    print(name,"R+C",counts[2],"nets",devices)

if __name__=="__main__":
    root=dac()
    extract_rc(root,root.name)
