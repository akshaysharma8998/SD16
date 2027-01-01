"""Generate engineering macro views from checked GDS pin polygons and Xschem ports."""
from pathlib import Path
import hashlib
import json
import subprocess
import klayout.db as db

out=Path("build/integration")
meta=json.loads((out/"assembly.json").read_text())
sheet=json.loads((out/"schematic.json").read_text())
top=meta["top_cell"]
gds=Path(meta["gds"])
assert meta["sha256"]==hashlib.sha256(gds.read_bytes()).hexdigest()==sheet["gds_sha256"]
assert sheet["passed"] and sheet["ports"]==list(meta["ports"])
ly=db.Layout()
ly.read(str(gds))
cell=ly.top_cell()
bb=cell.bbox()
assert ly.dbu==.001 and cell.name==top
def rect(b):
    return " ".join(f"{z/1000:.3f}" for z in
                    (b.left,b.bottom,b.right,b.top))
def info(name):
    if name in ("vssa","vssd"): return "INOUT","GROUND"
    if name in ("vdda","vccd"): return "INOUT","POWER"
    if name in ("clk","spi_sclk"): return "INPUT","CLOCK"
    if name.startswith("adc_pcm") or name in ("spi_miso","spi_miso_oe","op","om"):
        return "OUTPUT","SIGNAL"
    return "INPUT","SIGNAL"

lef=['VERSION 5.8 ;','BUSBITCHARS "[]" ;','DIVIDERCHAR "/" ;',
     'MACRO '+top,'  CLASS BLOCK ;',f'  ORIGIN {-bb.left/1000:.3f} {-bb.bottom/1000:.3f} ;',
     f'  SIZE {bb.width()/1000:.3f} BY {bb.height()/1000:.3f} ;']
obs={k:db.Region(bb) for k in range(1,6)}
vports={}
for n,(k,x,y) in meta["ports"].items():
    pt=db.Point(x*5,y*5)
    markers=[s.box for s in cell.shapes(ly.layer(67+k,16)).each() if s.is_box() and s.box.contains(pt)]
    assert len(markers)==1,n
    box=markers[0]
    metal=db.Region(cell.begin_shapes_rec_touching(ly.layer(67+k,20),box))
    if not (db.Region(box)-metal).is_empty(): raise ValueError("Incomplete metal for "+n)
    obs[k]-=db.Region(box)
    direction,use=info(n)
    lef.extend([f"  PIN {n}",f"    DIRECTION {direction} ;",f"    USE {use} ;",
                "    PORT",f"      LAYER met{k} ;",f"      RECT {rect(box)} ;","    END","  END "+n])
    group=n.split("[")[0]
    vports.setdefault(group,[]).append(n)
lef.append("  OBS")
for k,region in obs.items():
    lef.append(f"    LAYER met{k} ;")
    for poly in region.decompose_trapezoids_to_region().each():
        assert poly.is_box()
        lef.append("      RECT "+rect(poly.bbox())+" ;")
lef.extend(["  END","END "+top,"END LIBRARY"])
(out/(top+".lef")).write_text("\n".join(lef)+"\n")
ports=[]
for name,group in vports.items():
    width=""
    if len(group)>1:
        assert set(group)=={f"{name}[{i}]" for i in range(len(group))}
        width=f"[{len(group)-1}:0] "
    ports.append("    "+info(name)[0].lower()+" wire "+width+name)
v=out/(top+".v")
v.write_text("// Port declaration only. No simulation behavior.\n(* blackbox *) module "+top+"(\n"+
             ",\n".join(ports)+"\n);\nendmodule\n")
subprocess.run(["iverilog","-g2005","-tnull",str(v)],check=True)
# Place once at (0,0) and compare all physical pin centers to the GDS.
tcl=["read_lef $::env(PDK_ROOT)/sky130A/libs.ref/sky130_fd_sc_hd/techlef/sky130_fd_sc_hd__nom.tlef",
     f"read_lef {out}/{top}.lef",f"set m [[ord::get_db] findMaster {top}]",
     "set ch [odb::dbChip_create [ord::get_db] [ord::get_db_tech]]",
     "set blk [odb::dbBlock_create $ch demo]","set inst [odb::dbInst_create $blk $m ASIC]",
     "$inst setLocation 0 0", "puts [list ORIGIN {*}[$inst getOrigin]]"]
expected=[f"ORIGIN {-bb.left} {-bb.bottom}"]
for name,(k,x,y) in meta["ports"].items():
    tcl.append("puts [list PIN {*}[[ $inst findITerm {"+name+"}] getAvgXY]]")
    expected.append(f"PIN 1 {5*x-bb.left} {5*y-bb.bottom}")
(out/"lef_test.tcl").write_text("\n".join(tcl)+"\n")
with (out/"lef_test.log").open("w") as log:
    subprocess.run(["openroad","-exit","-no_init",str(out/"lef_test.tcl")],
                   stdout=log,stderr=subprocess.STDOUT,check=True)
assert [s for s in (out/"lef_test.log").read_text().splitlines() if s.startswith(("ORIGIN ","PIN "))]==expected
# Bind these instances to the extracted analog and digital SPICE subcircuits.
# Digital SPICE from the route uses black-box standard cells.
sp=["* Structural review. Digital standard cells are abstract.",
    ".subckt "+top+" "+" ".join(sheet["ports"])]
for inst,block in (("XD","sd16_pro_dig_top"),("XA","sd16_analog")):
    sp.append(inst+" "+" ".join(sheet["instances"][inst])+" "+block)
sp.append(".ends "+top)
(out/(top+".spice")).write_text("\n".join(sp)+"\n")
print("Verified",len(meta["ports"]),"pin rectangles against GDS metal.",len(vports),"Verilog ports.")
