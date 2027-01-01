"""Trace all macro interfaces on actual drawing and cut layers with KLayout."""
import klayout.db as db
from pathlib import Path
import hashlib
import json

out=Path("build/integration")
info=json.loads((out/"assembly.json").read_text())
links=json.loads((out/"routes.json").read_text())
gds=Path(info["gds"])
assert info["sha256"]==hashlib.sha256(gds.read_bytes()).hexdigest()
ly=db.Layout()
ly.read(str(gds))
top=ly.top_cell()
assert top.name==info["top_cell"] and abs(ly.dbu-.001)<1e-10
trace=db.LayoutToNetlist(db.RecursiveShapeIterator(ly,top,[]))
metals={}
vias={}
for i in range(1,6):
    metals[i]=trace.make_layer(ly.layer(67+i,20),"m"+str(i))
    trace.connect(metals[i])
for i in range(1,5):
    vias[i]=trace.make_layer(ly.layer(67+i,44),"v"+str(i))
    if i==3:
        # The 70/44 cuts over capm contact the isolated upper plate.
        # Treat it as a separate conductor from the M3 bottom plate.
        capm=trace.make_layer(ly.layer(89,44),"capm")
        topcuts=vias[i].inside(capm)
        if topcuts.count()!=vias[i].interacting(capm).count(): raise ValueError("Partial MIM cut")
        regular=vias[i]-capm
        trace.connect(capm)
        trace.connect(capm,topcuts)
        trace.connect(topcuts,metals[4])
        vias[i]=regular
    trace.connect(metals[i],vias[i])
    trace.connect(vias[i],metals[i+1])
trace.extract_netlist()
def probe(port):
    k,x,y=port
    net=trace.probe_net(metals[k],db.Point(5*x,5*y))
    if net is None: raise ValueError(f"Missing metal at {port}")
    return net.qname()
paths={}
issues=[]
for n,r in links.items():
    a,b=probe(r["start"]),probe(r["end"])
    if a!=b: issues.append(f"Open {n} {a} {b}")
    paths[n]=a
pins={n:probe(p) for n,p in info["ports"].items()}
aliases={"vd":"vccd","VGND":"vssd","vp":"vdda","vn":"vssa"}
expected={}
for n,value in [*paths.items(),*pins.items()]:
    name=aliases.get(n,n)
    if expected.setdefault(name,value)!=value: issues.append("Split pin "+name)
    for other,v in expected.items():
        if v==value and other!=name: issues.append(f"Short {name} {other}")
if len(paths)!=14 or len(pins)!=59: issues.append(f"Unexpected port count {len(paths)}, {len(pins)}")
result=dict(gds_sha256=info["sha256"],layers="met1 through met5 and via1 through via4",
            routes=paths,pins=pins,issues=issues,passed=not issues)
(out/"connectivity.json").write_text(json.dumps(result,indent=2)+"\n")
print(len(paths),"interface paths,",len(pins),"pins,",len(issues),"issues",issues[:8])
if issues: raise SystemExit(1)
