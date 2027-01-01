"""Route the two hard blocks using actual digital DEF and analog Magic ports."""
from pathlib import Path
import sys,json,re,hashlib
import klayout.db as db
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"analog/magic"))
from active import Layout,magic
from island import v45,stack

build=Path("build")
out=build/"integration"
out.mkdir(exist_ok=True)
dig="sd16_pro_dig_top"
ana="sd16_analog"
chip="sky130_sd16_pro"
run=Path(sys.argv[1])
final=run/"final"
deffile=final/"def"/(dig+".def")
draft="--route-only" in sys.argv
if draft: deffile=next(run.glob("*-openroad-resizertimingpostgrt/"+dig+".def"))
src=deffile.read_text()
if "UNITS DISTANCE MICRONS 1000" not in src: raise ValueError("Unexpected DEF units")
def grid(s):
    v=int(s)
    if v%5: raise ValueError(v)
    return v//5
w,h=map(grid,re.search(r"DIEAREA \( 0 0 \) \( (\d+) (\d+) \)",src).groups())
dx,dy=10000,82000
ax,ay=dx+w+22000,0
pins=json.load(open(build/ana/"pins.json"))["ports"]
def pinlist():
    for p in re.split(r"\n\s*- ",src.split("\nPINS ")[1].split("END PINS")[0])[1:]:
        name=p.split()[0]
        x,y=map(grid,re.search(r"(?:FIXED|PLACED) \( (\d+) (\d+) \)",p).groups())
        for layer,a,b,c,d in re.findall(r"LAYER met(\d) \( (-?\d+) (-?\d+) \) \( (-?\d+) (-?\d+) \)",p):
            a,b,c,d=map(grid,(a,b,c,d))
            xx=dx+w-x
            yy=dy+y
            yield name,int(layer),xx-(a+c)//2,yy+(b+d)//2
dp={}
for n,k,x,y in pinlist():
    if n not in dp or k==5 and y<dp[n][2]:
        dp[n]=(k,x,y)

mapping={"d0":"dac_sym_out[0]","d1":"dac_sym_out[1]","valid":"dac_sym_valid",
         "s0":"adc_sym_in[0]","s1":"adc_sym_in[1]","vd":"VPWR"}
links={}
m=Layout()
def line(k,x,y,u,v,r):
    m.line("metal"+str(k),x,y,u,v,r)
def to4(x,y):
    for k in (3,4): line(k,x,y,x,y,60)
    m.line("via3",x,y,x,y,44)
def to3(x,y):
    for k in (2,3): line(k,x,y,x,y,55)
    m.line("via2",x,y,x,y,35)
# Route the core with a left/right reflection so the symbol inputs and
# control outputs can escape directly to the eastern routing corridor.
for j,n in enumerate(("s0","s1","pd_adc","pd_dac","rtz_en","d0","d1","clk","valid","rst_n","vd")):
    orig=mapping.get(n,n)
    k,x,y=dp[orig]
    u,v=pins[n]
    u+=ax
    v+=ay
    if n=="vd":
        assert k==5
        track=dx-1600
        line(5,x,y,track,y,160)
        v45(m,track,y)
    elif k==2:
        assert y>=dy+h-100
        track=dx+w+1400+800*j
        route_y=dy+h+1600+1000*(j-5)
        line(2,x,y,x,route_y,28)
        to3(x,route_y)
        line(3,x,route_y,track,route_y,45)
        to4(track,route_y)
        links[n]=dict(digital=orig,start=[k,x,y],end=[5,u,v])
        y=route_y
    else:
        assert k==3 and (x<dx+100 or x>dx+w-100)
        track=dx-3600-1400*(j-8) if x<dx+100 else dx+w+1400+800*j
        line(3,x,y,track,y,60)
        to4(track,y)
    line(4,track,y,track,v,130 if n=="vd" else 75)
    v45(m,track,v)
    line(5,track,v,u,v,180)
    if n not in links: links[n]=dict(digital=orig,start=[k,x,y],end=[5,u,v])

# Three separately contacted stripes. The centre wall uses an n-well.
# The outer collectors terminate on the return of their own domain.
ground=dp["VGND"]
assert ground[0]==5
for i,net in enumerate(("VGND","vp","vn")):
    xx=ax-8200+i*2400
    kind="n" if i==1 else "p"
    if i==1:m.line("nwell",xx,3400,xx,284000,260)
    for layer in (kind+"subdiff","locali","metal1"):m.line(layer,xx,3400,xx,284000,150)
    for yy in range(4000,284000,1600):
        m.line(kind+"subdiffcont",xx,yy,xx,yy,55)
        m.line("viali",xx,yy,xx,yy,55)
    u,v=ground[1:] if net=="VGND" else (ax,pins[net][1])
    line(5,xx,v,u,v,160)
    stack(m,xx,v)
    links[net]=dict(start=[5,u,v],end=[1,xx,v])
    if net=="vn":
        line(5,dx+w+7000,7200,xx,7200,160)
        stack(m,xx,7200)
        line(5,dx+w+7000,v,xx,v,160)
# Verify the physical routes separately before adding them to the block GDS.
lines=["load sd16_wires -silent","units internal","snap internal","drc off"]
for layer,boxes in m.boxes.items():
    for a,b,c,d in boxes:lines.extend([f"box values {a} {b} {c} {d}","paint "+layer])
(out/"sd16_wires.mag").unlink(missing_ok=True)
(out/"draw.tcl").write_text("\n".join(lines)+"\n")
log=magic(out.resolve(),"wires","""source draw.tcl
save sd16_wires
drc on
drc style drc(full)
select top cell
expand
drc check
drc catchup
drc count total
puts [drc listall why]
gds write sd16_wires.gds""")
if "Total DRC errors found: 0" not in log: raise ValueError(log[-750:])
(out/"routes.json").write_text(json.dumps(links,indent=2))
print("Magic routing DRC PASS")
if draft: sys.exit(0)
ly=db.Layout()
ly.dbu=.001
top=ly.create_cell(chip)
inputs={}
def place(file,name,trans):
    src=db.Layout()
    src.read(str(file))
    if src.dbu!=ly.dbu or src.top_cell().name!=name:raise ValueError(file)
    blk=ly.create_cell(name)
    blk.copy_tree(src.top_cell())
    top.insert(db.CellInstArray(blk.cell_index(),trans))
    inputs[name]=hashlib.sha256(file.read_bytes()).hexdigest()
place(final/"gds"/(dig+".gds"),dig,db.Trans(2,True,(dx+w)*5,dy*5))
place(build/ana/(ana+".gds"),ana,db.Trans(ax*5,ay*5))
place(out/"sd16_wires.gds","sd16_wires",db.Trans())
bb=top.bbox().enlarged(10000)
top.shapes(ly.layer(235,4)).insert(bb)
export={}
internal={mapping.get(n,n) for n in ("d0","d1","s0","s1","valid","pd_adc","pd_dac","rtz_en")}
for n,port in dp.items():
    if n not in internal:export[{"VPWR":"vccd","VGND":"vssd"}.get(n,n)]=port
for n,(x,y) in pins.items():
    if n not in links or n in ("vp","vn"): export[{"vp":"vdda","vn":"vssa"}.get(n,n)]=(5,x+ax,y+ay)
for n,(k,x,y) in export.items():
    top.shapes(ly.layer(67+k,5)).insert(db.Text(n,db.Trans(x*5,y*5)))
    r=100 if k==2 else 200
    top.shapes(ly.layer(67+k,16)).insert(db.Box(x*5-r,y*5-r,x*5+r,y*5+r))
gds=out/(chip+".gds")
ly.write(str(gds))
info=dict(run=run.name,top_cell=chip,gds=str(gds),inputs=inputs,
    sha256=hashlib.sha256(gds.read_bytes()).hexdigest(),width_um=bb.width()/1000,height_um=bb.height()/1000,
    area_mm2=bb.area()/1e12,grid_um=.005,ports=export,status="connected prototype, signoff pending")
(out/"assembly.json").write_text(json.dumps(info,indent=2)+"\n")
print(gds,info["width_um"],info["height_um"],len(export),"external pins")
