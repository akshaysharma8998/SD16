"""Collect the finished engineering run, preserving failing signoff reports."""
from pathlib import Path
import hashlib
import sys
import zipfile
import json

root=Path("build")
run=Path(sys.argv[1])
final=run/"final"
metrics=json.loads((final/"metrics.json").read_text())
status=json.loads((root/"digital.json").read_text())
if status["run"]!=run.name:
    raise ValueError("Regenerate the timing report for "+run.name)
files={}
def add(path,name):
    if not path.is_file():
        raise FileNotFoundError(path)
    if name in files:
        raise ValueError(name)
    files[name]=path
for ext in ["gds","lef","nl","pnl","lib","sdc","spice","spef","def","odb","sdf","vh"]:
    paths=list((final/ext).rglob("*.*"))
    if not paths: raise ValueError("Missing "+ext)
    for p in paths: add(p,"digital/"+str(p.relative_to(final)))
for f in ["metrics.json","metrics.csv"]:
    add(final/f,"digital/"+f)
for pattern in ["*-openroad-stapostpnr/*/*.rpt","*-netgen-lvs/reports/*",
                "*-klayout-drc/reports/*","*-magic-drc/reports/*",
                "*-misc-reportmanufacturability/*.rpt","error.log","warning.log","resolved.json"]:
    for p in run.glob(pattern):
        if p.is_file(): add(p,"reports/"+str(p.relative_to(run)))
for pattern in ["figures/*.png","sim/*.json","sim/*.png","sim/*.log","sim/pcm.txt","sim/drive.txt","sim/band/*.txt","sim/band/*.log",
                f"gls/{run.name}/*.log",f"gls/{run.name}/*.sha256",f"gls/{run.name}/*.txt",
                "agent/*.json","digital.json","analog/*.json","analog/*/result.json",
                "analog/*/*.dat","analog/rev2/summary.json","analog/rev2/*/result.json",
                "analog/rev2/*/ota.dat","analog/rev2/*/cells.spice","analog/rev2/*/test.cir","rev2.log","release.log","environment.log","rc/*.mag","rc/*.gds","rc/*.spice","rc/*.json","rc/*.lyrdb",
                "rc/lvs.out","rc/layout.log","check.log","synth/yosys.log","verilator.log"]:
    for p in root.glob(pattern): add(p,str(p.relative_to(root)))
for cell in ("adc_sense","rtz_driver","ota_core","dac_rtz_diff_3v3","adc_dsm3_diff_3v3","sd16_bridge","sd16_analog"):
    for pattern in (cell+".*","reference.spice","lvs.out","layout.log","pex.log","draw.tcl","rows.json","pins.json"):
        for p in (root/cell).glob(pattern):
            if p.is_file(): add(p,str(p.relative_to(root)))
for pattern in ("integration/*.gds","integration/*.mag","integration/*.lyrdb","integration/*.json",
                "integration/*.lef","integration/*.v","integration/*.out","integration/*.spice","integration/*.log","integration/*.tcl",
                "xschem/*","dac_screen/*","pex/*/result.json","floorplan/*.json","floorplan/*.gds","pex/*.json","pex/*/test.cir",
                "pex/*/samples.dat","sim/dac_sine.txt","analog/rev2/summary_extracted.json",
                "analog/adc_device_loop/test.cir","analog/sense_*/test.cir","analog/clock_*/test.cir",
                "layouts.html","stages.txt","PROVENANCE.md","physical.json"):
    for p in root.glob(pattern):
        if p.name.startswith("supplemental."): continue
        if p.is_file() and p.parent not in (root/"pex/adc_rc",root/"pex/adc_rc_wide"):
            add(p,str(p.relative_to(root)))
for pattern in ["rtl/*.v","tb/*.v","tb/*.py","model/*.py","agent/*.py","agent/*.tcl","openroad/*",
                "analog/spice/*.spice","analog/spice/*.py","analog/magic/*.py","analog/interface/*.v","klayout/*.py","klayout/*.html",
                "scripts/*.py","scripts/*.sh","scripts/Verify-Review.ps1","Makefile","docs/*.md","README.md","HANDOFF.md"]:
    for p in Path(".").glob(pattern):
        if p.is_file(): add(p,"source/"+str(p))
if not all(p in files for p in ["integration/sky130_sd16_pro.gds","xschem/sky130_sd16_pro.sch","integration/macro_lvs.json",
    "pex/island_rc/result.json","PROVENANCE.md","release.log","digital/gds/sd16_pro_dig_top.gds","rc/dac_rc_diff.gds",
    "analog/summary.json","analog/rev2/summary.json","analog/cosim.json","sim/loopback.json","agent/digital_pareto.json"]):
    raise ValueError("Incomplete build")
dest=root/("review-"+run.name+".zip")
with zipfile.ZipFile(dest,"w",zipfile.ZIP_DEFLATED,compresslevel=4) as z:
    z.writestr("STATUS.txt","Engineering review only. Check digital.json and analog/summary.json. "
               "Mixed-signal GDS is under verification. Do not use for fabrication. Read PROVENANCE.md and release.log.\n")
    hashes=[]
    for key,p in sorted(files.items()):
        content=p.read_bytes()
        z.writestr(key,content)
        hashes.append(hashlib.sha256(content).hexdigest()+"  "+key)
    z.writestr("SHA256SUMS","\n".join(hashes)+"\n")
print(dest,len(files),dest.stat().st_size,hashlib.sha256(dest.read_bytes()).hexdigest())
