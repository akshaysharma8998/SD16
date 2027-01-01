"""SKY130A switched-capacitor ADC. Generate a SPICE reference and a flat Magic layout.
All bias and reference voltages, reset and the 3.3 V clock are external pins.
"""
from pathlib import Path
from collections import defaultdict
import json
from active import Layout, magic, pcells, read_mag, lvs, extract_rc

NAME="adc_dsm3_diff_3v3"
ROOT=Path("build",NAME).resolve()
PORTS="vinp vinn refp refm vc bp bpc bnc gp gn tail bcm clk rst hi lo vp vn".split()
A="phi1 phi1b"
B="phi2 phi2b"

def circuit():
    rows=[]
    def row(name):
        nonlocal items
        items=[]
        rows.append((name,items))
    def x(cell,nodes):
        items.append((cell,nodes.split()))
    def tg(p,n,control):
        x("smalltg",f"{p} {n} {control} vp vn")
    def inv(a,b,gate="inv33"):
        x(gate,f"{a} {b} vp vn")
    def nand(a,b,c):
        x("nand33",f"{a} {b} {c} vp vn")
    def cap(a,b,w,h):
        items.append(((w,h),[a,b]))
    items=[]
    row("phase")
    # Derive the two mutually exclusive phases from a compact local pair.
    # Separate the delay paths from the heavily loaded clock trees.
    inv("clk","clkb","phase_buf")
    for j,key,other in [(1,"clk",2),(2,"clkb",1)]:
        nand(key,f"fb{other}",f"n{j}")
        inv(f"n{j}",f"dly{j}")
        inv(f"dly{j}",f"fb{j}")
        inv(f"n{j}",f"pre{j}","phase_buf")
        inv(f"pre{j}",f"preb{j}","phase_buf")
        for _ in range(3):
            inv(f"preb{j}",f"phi{j}","phase_buf")
            inv(f"pre{j}",f"phi{j}b","phase_buf")
    row("evaluate")
    inv("rst","rstb")
    # Delay the rising sense edge until the sampling network has acquired.
    for i in range(4):
        inv("phi1" if i==0 else f"d{i}", "eval" if i==3 else f"d{i+1}",
            "phase_buf" if i==3 else "inv33")
    for side,q,qb in (("u","hi","hib"),("l","lo","lob")):
        row("sense_"+side)
        x("sense33",f"{side}p {side}m eval {q} {qb} vp vn")
    # Two-element DWA. A pair of clocked latches stores a pointer. Acquire
    # the next pointer on transfer, change the selection only during sample.
    row("pointer")
    nand("hib","lob","active")
    inv("active","zero")
    tg("dirb","next","zero active")
    tg("dir","next","active zero")
    tg("next","master",B)
    inv("master","mb")
    inv("mb","m")
    tg("m","master",A)
    tg("m","slave",A)
    inv("slave","dirb")
    inv("dirb","dir")
    tg("dir","slave",B)
    x("resetn","slave rst vn vn")
    for j,bit in enumerate(("dir","dirb")):
        nand("zero",bit,f"neg{j}")
        nand("hib",f"neg{j}",f"sel{j}")
        inv(f"sel{j}",f"selb{j}")
    row("feedback")
    for j in range(2):
        for suffix,r,s in (("p","refp","refm"),("m","refm","refp")):
            tg(f"fb{j}{suffix}",r,f"sel{j} selb{j}")
            tg(f"fb{j}{suffix}",s,f"selb{j} sel{j}")
    for k in range(1,4):
        ip,im=("vinp","vinn") if k==1 else (f"p{k-1}",f"m{k-1}")
        op,om=f"p{k}",f"m{k}"
        row(f"ota{k}")
        x("ota_fc2",f"vm{k} vp{k} {op} {om} bp bpc bn{k} bnc gp gn tail vp vn")
        row(f"integrator{k}")
        for suffix,out in (("p",op),("m",om)):
            inn=f"v{suffix}{k}"
            tg(inn,out,"rst rstb")
            cap(out,inn,12,12)
        x("sc_cmfb33",f"{op} {om} vc bcm {A} {B} bn{k} vp vn")
        for j in range(2 if k==1 else 1):
            row(f"sample{k}x{j}")
            for suffix,source in (("p",ip),("m",im)):
                left,right=f"a{suffix}{k}x{j}",f"b{suffix}{k}x{j}"
                if k==1: x("boot_sw33",f"{source} {left} {A} vp vn")
                else: tg(source,left,A)
                tg(right,"vc",A)
                tg(left,f"fb{j}{suffix}" if k==1 else "vc",B)
                tg(right,f"v{suffix}{k}",B)
                cap(left,right,6,(6,10.8,8.4)[k-1])
    # Passive differential feedforward. Precharge the summing node and
    # bottom plates during transfer. Charge redistribution during sampling
    # subtracts a nominal 0.33 reference from the weighted sum.
    for group,polarity in (("u",1),("l",-1)):
        for suffix,sign in (("p",1),("m",-1)):
            row("sum_"+group+suffix)
            node=group+suffix
            tg(node,"vc",B)
            pos=polarity*sign>0
            src=["vinp","p1","p2","p3"] if pos else ["vinn","m1","m2","m3"]
            for i,(sample,dim) in enumerate(zip(src+["vc"],[10,15,12.5,9,3.3])):
                bottom=f"{node}b{i}"
                pre="vc" if i!=4 else ("refp" if sign==1 else "refm")
                tg(bottom,sample,A)
                tg(bottom,pre,B)
                cap(node,bottom,*( (4.4,3.75) if i==4 else (5,dim) ))
    return rows

def library():
    text=Path("analog/spice/cells.spice").read_text()+"""
.subckt inv18 a y vp vn
Xp y a vp vp sky130_fd_pr__pfet_01v8 w=8 l=0.5
Xn y a vn vn sky130_fd_pr__nfet_01v8 w=4 l=0.5
.ends inv18
.subckt buffer18 a y vp vn
Xp y a vp vp sky130_fd_pr__pfet_01v8 w=20 l=0.5
Xn y a vn vn sky130_fd_pr__nfet_01v8 w=10 l=0.5
.ends buffer18
.subckt nand18 a b y vp vn
Xp1 y a vp vp sky130_fd_pr__pfet_01v8 w=8 l=0.5
Xp2 y b vp vp sky130_fd_pr__pfet_01v8 w=8 l=0.5
Xn1 y a mid vn sky130_fd_pr__nfet_01v8 w=8 l=0.5
Xn2 mid b vn vn sky130_fd_pr__nfet_01v8 w=8 l=0.5
.ends nand18
.subckt smalltg a b on off vp vn
Xn a on b vn sky130_fd_pr__nfet_g5v0d10v5 w=3 l=0.5
Xp a off b vp sky130_fd_pr__pfet_g5v0d10v5 w=6 l=0.5
.ends smalltg
.subckt resetn a b c d
Xn a b c d sky130_fd_pr__nfet_g5v0d10v5 w=6 l=0.5
.ends resetn
"""
    cells={}
    for line in text.splitlines():
        words=line.split()
        if not words: continue
        if words[0]==".subckt":
            pins=line.split("params:")[0].split()[2:]
            lines=[]
            cells[words[1]]=pins,lines
        elif words[0].startswith("X"): lines.append(words)
    return text,cells

def expand(rows,root=ROOT,name_top=NAME,ports=PORTS):
    text,cells=library()
    text+="\n.subckt "+name_top+" "+" ".join(ports)+"\n"
    blocks=[]
    def visit(cell,nodes,label):
        if isinstance(cell,tuple):
            caps.append((*nodes,*cell))
            return
        ports,lines=cells[cell]
        assert len(ports)==len(nodes),(cell,nodes)
        binding=dict(zip(ports,nodes))
        for line in lines:
            i=next(i for i,a in enumerate(line) if a.startswith("sky130_fd_pr__") or a in cells)
            typ=line[i]
            nets=[binding.get(n,label+"_"+n) for n in line[1:i]]
            if typ in cells:
                visit(typ,nets,label+"_"+line[0])
                continue
            params=dict(word.split("=") for word in line[i+1:])
            w=float(params["w"].replace("{win}","20"))
            l=float(params["l"].replace("{lcas}","0.5"))
            if "cap_mim" in typ:
                caps.append((*nets,w,l))
            else:
                nf=int(params.get("nf",1))
                family=typ.split("__")[1][0]+("18" if "01v8" in typ else "")
                mos.extend([(family,w/nf,l,*nets)]*nf)
    for name,items in rows:
        mos,caps=[],[]
        for index,(cell,nodes) in enumerate(items):
            label=name+"x"+str(index)
            model=cell if isinstance(cell,str) else f"sky130_fd_pr__cap_mim_m3_1 w={cell[0]} l={cell[1]}"
            text+=f"X{label} {' '.join(nodes)} {model}\n"
            visit(cell,nodes,label)
        blocks.append((name,mos,caps))
    (root/"reference.spice").write_text(text+".ends "+name_top+"\n")
    return blocks

def capname(w,h):
    return f"mim_{round(w*200)}_{round(h*200)}"

def paint(blocks,root=ROOT,name_top=NAME,ports=PORTS,strap=False):
    pcells(root,[d for _,mos,_ in blocks for d in mos])
    cmds=[]
    for w,h in sorted({(w,h) for _,_,caps in blocks for _,_,w,h in caps}):
        n=capname(w,h)
        (root/(n+".mag")).unlink(missing_ok=True)
        cmds.extend([f"load {n} -silent","set p [sky130::sky130_fd_pr__cap_mim_m3_1_defaults]",
            f"sky130::sky130_fd_pr__cap_mim_m3_1_draw [dict merge $p {{w {w} l {h} doports 0}}]",f"save {n}"])
    magic(root,"mim","\n".join(cmds))
    full=Layout()
    full.internals=[]
    tracks=defaultdict(list)
    extents={}
    y0=0
    for name,mos,caps in blocks:
        row=Layout()
        nets=sorted({n for d in mos for n in d[3:]}|{n for c in caps for n in c[:2]})
        row.place(root,mos,nets)
        wires={n:y for _,x,y,n in row.labels}
        x0=len(mos)*1200+300
        for a,b,w,h in caps:
            unit=read_mag(root/(capname(w,h)+".mag"))
            cx=x0+int(w*100)+320
            cy=-round(h*100)-650
            row.copy(unit,cx,cy)
            x0=cx+int(w*100)+480
            # Contact top plate below the capacitor. Pick up bottom above.
            xt,xb=cx-300,cx+200
            yt,yb=cy-round(h*100)-410,cy+round(h*100)+410
            row.line("metal4",xt,cy,xt,yt,320)
            row.line("metal3",xb,cy,xb,yb,320)
            for level in ("metal3","metal4"): row.line(level,xt,yt,xt,yt,85)
            row.line("via3",xt,yt,xt,yt,50)
            for x,y,n in [(xt,yt,a),(xb,yb,b)]:
                row.via(2,x,y)
                row.line("metal2",x,y,x,wires[n],30)
                row.via(2,x,wires[n])
                row.line("metal3",-520,wires[n],x,wires[n],40)
        yy=[v for boxes in row.boxes.values() for x,y,u,z in boxes for v in (y,z)]
        offset=y0-min(yy)
        full.copy(row.boxes,0,offset)
        for n,y in wires.items(): tracks[n].append(y+offset)
        y0=max(yy)+offset
        extents[name]=[offset+min(yy),y0]
        y0+=1400
    pins={}
    # M4 trunks connect M3 row rails. Contact every branch with its own cut.
    for i,n in enumerate(ports+sorted(n for n,v in tracks.items() if len(v)>1 and n not in ports)):
        ys=tracks[n]
        x=-1200-340*i
        r=120 if n in ("vp","vn") else 62
        for y in ys:
            full.line("metal3",x,y,-520,y,40)
            for layer in ("metal3","metal4"): full.line(layer,x,y,x,y,60)
            full.line("via3",x,y,x,y,44)
        low=min(ys) if n not in ports else -600
        full.line("metal4",x,low,x,max(ys),r)
        if n in ports:
            full.labels.append(("metal4",x,low,n))
            pins[n]=[x,low]
        else: full.internals.append((n,x,low))
    if strap:
        # Place wide M5 spines directly over the bank. Every row has a
        # second supply injection point in addition to the M4 perimeter.
        for net,x,base in [("vp",2000,300),("vn",5000,-600)]:
            px,_=pins[net]
            full.line("metal5",px,base,x,base,220)
            full.line("metal5",x,base,x,max(tracks[net]),220)
            for xx,yy in [(px,base)]+[(x,yy) for yy in tracks[net]]:
                full.line("metal4",xx,yy,xx,yy,130)
                full.line("via4",xx,yy,xx,yy,120)
                if xx==x:
                    full.line("metal3",-520,yy,x,yy,40)
                    full.line("metal3",x,yy,x,yy,60)
                    full.line("via3",x,yy,x,yy,44)
    (root/"rows.json").write_text(json.dumps(dict(grid_um=.005,pins=pins,rows=extents,
          fingers=sum(len(m) for _,m,c in blocks),capacitors=sum(len(c) for _,m,c in blocks)),indent=2))
    full.extract(root,name_top)
    lvs(root,name_top)
    print(name_top,"Magic and Netgen PASS",flush=True)
    extract_rc(root,name_top)

if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    paint(expand(circuit()))
