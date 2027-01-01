"""Run all three groups in the installed sky130A deck. Keep the PDK immutable."""
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter

def check(gds):
    gds=Path(gds).resolve(strict=True)
    root=gds.parent
    deck=Path(os.environ["PDK_ROOT"])/"sky130A/libs.tech/klayout/drc/sky130A.lydrc"
    text=deck.read_text()
    for group in ("FEOL","BEOL","OFFGRID"):
        text,n=re.subn(r"^"+group+r"\s*=\s*(true|false)",group+" = true",text,flags=re.M)
        if n!=1:
            raise ValueError("Review changed deck setting for "+group)
    local=root/"full.lydrc"
    local.write_text(text)
    rpt=gds.with_suffix(".lyrdb")
    rpt.unlink(missing_ok=True)
    with gds.with_suffix(".drc.log").open("w") as log:
        subprocess.run(["klayout","-b","-r",str(local),"-rd","input="+str(gds),"-rd","report="+str(rpt)],
                       stdout=log,stderr=subprocess.STDOUT,check=True)
    tree=ET.parse(rpt)
    if not tree.findall("categories/category") or tree.find("items") is None:
        raise RuntimeError("No DRC database")
    counts=Counter(it.findtext("category") for it in tree.findall("items/item"))
    mr=deck.with_name("sky130A_mr.drc")
    primary=gds.with_suffix(".mr.lyrdb")
    primary.unlink(missing_ok=True)
    with gds.with_suffix(".mr.log").open("w") as log:
        subprocess.run(["klayout","-b","-zz","-r",str(mr),"-rd","input="+str(gds),
                        "-rd","topcell="+gds.stem,"-rd","report="+str(primary),
                        "-rd","feol=1","-rd","beol=1","-rd","offgrid=1","-rd","seal=1",
                        "-rd","floating_metal=0","-rd","thr=2","-rd","threads=2"],
                       stdout=log,stderr=subprocess.STDOUT,check=True)
    tree=ET.parse(primary)
    if not tree.findall("categories/category") or tree.find("items") is None:
        raise RuntimeError("Empty MR rule database")
    issues=Counter(it.findtext("category") for it in tree.findall("items/item"))
    result={"layout":gds.name,"gds_sha256":hashlib.sha256(gds.read_bytes()).hexdigest(),"groups":["FEOL","BEOL","OFFGRID"],"primary":mr.name,
            "errors":sum(issues.values()),"categories":dict(issues),
            "secondary":deck.name,"secondary_markers":sum(counts.values()),"review":dict(counts)}
    gds.with_suffix(".drc.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result)
    return not issues and not counts

if __name__=="__main__":
    sys.exit(0 if check(sys.argv[1]) else 1)
