"""Draw, export and netlist a two-block Xschem top in extracted pin order."""
from pathlib import Path
import json
import os
import re
import subprocess
import sys
import hashlib

run=Path(sys.argv[1]).resolve()
root=Path("build").resolve()
out=root/"xschem"
out.mkdir(exist_ok=True)
physical=root/"integration"
meta=json.loads((physical/"assembly.json").read_text())
check=json.loads((physical/"connectivity.json").read_text())
assert run.name==meta["run"] and check["passed"] and meta["sha256"]==check["gds_sha256"]
assert hashlib.sha256(Path(meta["gds"]).read_bytes()).hexdigest()==meta["sha256"]
D="sd16_pro_dig_top"
A="sd16_analog"
T="sky130_sd16_pro"
def ports(path,cell):
    body=path.read_text().replace("\n+ "," ")
    return re.search("^.subckt "+cell+" (.+)",body,re.M)[1].split()
digital=ports(run/"final/spice"/(D+".spice"),D)
analog=ports(root/A/(A+".spice"),A)
cross={"clk":"clk","rst_n":"rst_n","pd_adc":"pd_adc","pd_dac":"pd_dac","rtz_en":"rtz_en",
       "d0":"dac_sym_out[0]","d1":"dac_sym_out[1]","valid":"dac_sym_valid",
       "s0":"adc_sym_in[0]","s1":"adc_sym_in[1]","vd":"VPWR"}
def rename(n):
    return {"VGND":"vssd","VPWR":"vccd","vp":"vdda","vn":"vssa"}.get(n,n)
bus=[rename(v) for v in cross.values()]
io=list(meta["ports"])
assert len(digital)==51 and len(analog)==27 and len(io)==59
header=["v {xschem version=3.4.7 file_version=1.2}","G {}","V {}","S {}","E {}"]
lines=header+["K {}","T {SD16 PRO     /     Mixed-signal interconnect} 20 -150 0 0 0.82 0.82 {layer=4}",
             "T {SKY130A     /     160 MHz design target     /     Prototype under verification} 20 -85 0 0 0.46 0.46 {layer=7}"]
expected={}
for side,(part,pins,tag,title,info) in enumerate([(D,digital,"XD","Digital core","1.8 V   /   CIC + FIR + CIFF3"),(A,analog,"XA","Analog island","3.3 V   /   ADC + DAC + bridge")]):
    cx=[410,1470][side]
    cy=620
    shape=header+['K {type=primitive format="@name @pinlist '+part+'" template="name='+tag+'"}']
    shape+=["L 4 -240 -610 240 -610 {}","L 4 -240 610 240 610 {}",
            "L 4 -240 -610 -240 610 {}","L 4 240 -610 240 610 {}","T {"+title+"} -165 -570 0 0 0.67 0.67 {layer=4}",
            "T {"+info+"} -165 -510 0 0 0.32 0.32 {layer=7}"]
    ordinary=[p for p in pins if p not in (cross if side else cross.values())]
    ordinary.sort(key=lambda n:re.sub(r"\d+",lambda v:f"{int(v[0]):03}",n))
    values=[]
    for pin in pins:
        net=rename(cross.get(pin,pin) if side else pin)
        values.append(net)
        bridge=net in bus
        sign=1 if bridge!=bool(side) else -1
        xx=sign*260
        yy=(-330+bus.index(net)*80) if bridge else (-460+ordinary.index(pin)*(26 if side==0 else 62))
        shape+= [f"B 5 {xx-2.5} {yy-2.5} {xx+2.5} {yy+2.5} {{name={pin} dir=inout}}",
                f"L 4 {xx} {yy} {sign*240} {yy} {{}}",
                f"T {{{pin}}} {sign*230} {yy-7} 0 {int(sign>0)} 0.23 0.23 {{layer=7}}"]
        x,y=cx+xx,cy+yy
        if bridge:
            if side: continue
            lines+=[f"N {x} {y} 1210 {y} {{}}"]
            if net in io:
                lines+=[f"N 940 {y} 940 {y-25} {{}}",f"C {{devices/iopin.sym}} 940 {y-25} 0 0 {{name=P{io.index(net)} lab={net}}}"]
            else:
                lines+=[f"C {{devices/lab_wire.sym}} 940 {y} 0 0 {{name=l{bus.index(net)} sig_type=std_logic lab={net}}}"]
        else:
            end=x+sign*55
            lines+=[f"N {x} {y} {end} {y} {{}}",f"C {{devices/iopin.sym}} {end} {y} 0 {int(sign<0)} {{name=P{io.index(net)} lab={net}}}"]
    expected[tag]=values
    (out/(part+".sym")).write_text("\n".join(shape)+"\n")
    lines.append(f"C {{{part}.sym}} {cx} {cy} 0 0 {{name={tag}}}")
sheet=out/(T+".sch")
sheet.write_text("\n".join(lines)+"\n")
args=["xschem","--rcfile",os.environ["PDK_ROOT"]+"/sky130A/libs.tech/xschem/xschemrc",
    "-q","-s","-o",str(out),"--tcl","append XSCHEM_LIBRARY_PATH :"+str(out)]
with (out/"top.log").open("w") as log:
    subprocess.run(args+["-n","-x",str(sheet)],cwd=out,stdout=log,stderr=subprocess.STDOUT,check=True)
    subprocess.run(["xvfb-run","-a","-s","-screen 0 3400x2400x24",*args,
        "--command",f"xschem zoom_full; xschem print png {out}/{T}.png 3200 2350",str(sheet)],
        cwd=out,stdout=log,stderr=subprocess.STDOUT,check=True)
text=(out/(T+".spice")).read_text().replace("\n+ "," ")
for tag,nets in expected.items():
    row=next(l for l in text.splitlines() if l.startswith(tag+" "))
    got=row.split()[1:-1]
    if got!=nets:raise ValueError((tag,list(zip(nets,got))[:8],len(got)))
# Join every loaded macro terminal to its traced external or inter-block net.
logical={**check["pins"],**{rename(cross.get(k,k)):v for k,v in check["routes"].items()}}
assert all(logical[n]==check["routes"][key] for key,n in zip(cross,bus))
assert len(set(logical[n] for nets in expected.values() for n in nets))==len(io)+8
(physical/"schematic.json").write_text(json.dumps(dict(ports=io,instances=expected,passed=True,
    gds_sha256=meta["sha256"],scope="macro pin correspondence, external and interface metal traces"),indent=2))
print("Xschem pin order matched. Verified",sum(map(len,expected.values())),"macro terminals.")
