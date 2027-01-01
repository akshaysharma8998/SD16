"""Cross-reference each secondary deck marker with original GDS contacts. No waiver."""
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
import json
import re
import sys
import klayout.db as k

path=Path(sys.argv[1])
layout=k.Layout()
layout.read(str(path))
cell=layout.top_cell()
def layer(n,d):
    return k.Region(cell.begin_shapes_rec(layout.layer(n,d)))
contacts=layer(66,44)
urpm=layer(79,20)
rpm=layer(86,20)
def shape(box):
    return (box.left,box.bottom,box.right,box.top)
def dimensions(box):
    return tuple(sorted((box.width(),box.height())))
def grid(u): return round(float(u)/layout.dbu)
expected=(grid(.19),grid(2.0))
squares=(grid(.17),grid(.17))
special=contacts.inside(urpm)
slots={shape(p.bbox()) for p in special.each() if p.is_box() and dimensions(p.bbox())==expected}
other=Counter(dimensions(p.bbox()) for p in (contacts-special).each())
if not slots or set(other)!={squares} or len(slots)!=special.count():
    raise ValueError("Unrecognized contact geometry")
def edges(slot):
    x,y,u,v=slot
    return [(x,y,x,v),(x,y,u,y),(x,v,u,v),(u,y,u,v)]
wanted=Counter([("licon.1",edge) for s in slots for edge in edges(s)]+
               [("licon.7",s) for s in slots])
observed=Counter()
for marker in ET.parse(path.with_suffix(".lyrdb")).findall("items/item"):
    code=marker.findtext("category").strip("'")
    value=marker.findtext("values/value")
    xy=[(grid(x),grid(y)) for x,y in re.findall(r"(-?[.0-9]+),(-?[.0-9]+)",value)]
    if not xy: raise ValueError(value)
    x,y=zip(*xy)
    observed[code,(min(x),min(y),max(x),max(y))]+=1
result=dict(layout=path.name,dbu_um=layout.dbu,urpm_polygons=urpm.count(),rpm_polygons=rpm.count(),
            contacts=contacts.count(),ordinary_contacts=sum(other.values()),resistor_slots=len(slots),
            slot_size_um=[0.19,2.0],secondary_markers=sum(observed.values()),
            matched_markers=sum((wanted&observed).values()),unexpected_markers=sum((observed-wanted).values()),
            all_markers_accounted_for=observed==wanted,waiver=False,
            disposition="Open. Validate precision-resistor contact rules against the qualified deck.")
path.with_suffix(".audit.json").write_text(json.dumps(result,indent=2)+"\n")
print(result)
if wanted!=observed: raise SystemExit("Unexplained marker set")
