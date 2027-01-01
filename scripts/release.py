"""Fail closed until material required for mixed-signal signoff actually exists."""
import math
import hashlib
import sys
from pathlib import Path
import json
run=Path(sys.argv[1])
def load(name): return json.loads((Path("build")/name).read_text())
bad=[]
def at_least(value, minimum):
    return isinstance(value,(int,float)) and math.isfinite(value) and value>=minimum

record=load("sim/loopback.json")
if (not record["passed"] or not at_least(record["sndr_db"],98.08)
        or not at_least(record["enob"],16) or record["osr"]!=256
        or not record["fir"] or record["n"]<4096):
    bad.append("G2 loopback")
for label in ("icarus","verilator"):
    if load("sim/"+label+".json")!=record: bad.append(label+" record mismatch")
gls=Path("build/gls")/run.name
net=run/"final/nl/sd16_pro_dig_top.nl.v"
traces=[gls/(n+".txt") for n in ("rtl","gates")]
proof=gls/"comparison.sha256"
if (not proof.is_file() or not all(f.is_file() and f.stat().st_size for f in [net,*traces])
        or proof.read_text().splitlines()!=[hashlib.sha256(f.read_bytes()).hexdigest()+"  "+str(f)
                                            for f in [net,*traces]]
        or traces[0].read_bytes()!=traces[1].read_bytes()):
    bad.append("routed functional comparison")
rows=load("analog/rev2/summary.json")
corners={(c,t,v) for c in ("tt","ss","ff") for t in (-40,25,125) for v in (2.97,3.3,3.63)}
if not corners.issubset({(r["CORNER"],r["TEMP"],r["VDD"]) for r in rows}):
    bad.append("incomplete OTA PVT sweep")
if len({r["SEED"] for r in rows if r["CORNER"]=="mc"})<5: bad.append("OTA Monte Carlo")
if not rows or not all(r["meets_ac"] is True for r in rows):
    bad.append("OTA revision 2 AC")
for block in ("adc_sense","ota_core","rtz_driver","dac_rtz_diff_3v3","sd16_bridge","adc_dsm3_diff_3v3","sd16_analog"):
    folder=Path("build")/block
    drc=load(f"{block}/{block}.drc.json")
    if drc["errors"] or drc["secondary_markers"]: bad.append(block+" DRC")
    if "Final result: Circuits match uniquely." not in (folder/"lvs.out").read_text():
        bad.append(block+" LVS")
for report in ("analog/clock.json","analog/sense.json"):
    checks=load(report)
    if {r["corner"] for r in checks}!={"tt","ss","ff"} or any(
        r.get("passed") is False or r.get("decision_failed_cycles") or r.get("hold_failed_cycles")
        for r in checks):
        bad.append(report)
if not load("pex/dac_transient.json")["passed"]: bad.append("DAC extracted transient")
if not load("analog/adc_devices.json")["passed"]: bad.append("ADC device transient")
ext=load("analog/rev2/summary_extracted.json")
if len(ext)!=32 or any(not r["meets_ac"] or r.get("VARIANT")!="ota_core.rc" for r in ext):
    bad.append("extracted OTA AC")
co=load("analog/cosim.json")
if co["code_mismatches"] or co["overlap_samples"]: bad.append("DAC co-simulation")
if "Final result: Circuits match uniquely." not in Path("build/rc/lvs.out").read_text():
    bad.append("filter LVS")
metrics=json.loads((run/"final/metrics.json").read_text())
for key in ("design__max_slew_violation__count","design__max_cap_violation__count",
            "antenna__violating__nets","antenna__violating__pins","route__drc_errors",
            "design__xor_difference__count","magic__drc_error__count",
            "klayout__drc_error__count","design__lvs_error__count"):
    if metrics.get(key)!=0: bad.append(key+" = "+str(metrics.get(key)))
rc=load("rc/dac_rc_diff.drc.json")
if rc["errors"] or rc["secondary_markers"]: bad.append("filter DRC review")
digest=load("digital.json")
if digest["run"]!=run.name: bad.append("stale digital summary")
if digest["route_violations"]: bad.append("routing")
if len(digest["timing"])!=9 or any(not at_least(t[k],0) for t in digest["timing"].values()
                                   for k in ("setup_ns","hold_ns")):
    bad.append("post-route timing")
if load("sim/behavioral_summary.json")["gain_over_baseline_enob_bits"]<=2.5: bad.append("G1")
for block in ("digital","ota"):
    sweep=load("agent/"+block+"_pareto.json")
    if len([t for t in sweep["trials"] if "error" not in t])<20 or not sweep["front"]:
        bad.append("G5 "+block+" sweep")
for name,threshold in (("adc",75),("dac",78)):
    path=Path("build")/"pex"/(name+".json")
    data=json.loads(path.read_text()) if path.is_file() else {}
    if (data.get("screen_only",True) or data.get("extracted") is not True or
        not at_least(data.get("sndr_db"),threshold) or
        not at_least(data.get("enob"),12.2 if name=="adc" else 12.7)):
        bad.append(name.upper()+" post-layout SNDR")
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
base=Path("build")
asm=base/"integration"
meta=load("integration/assembly.json")
chip=asm/"sky130_sd16_pro.gds"
actual=sha(chip)
if meta["run"]!=run.name or not actual or actual!=meta["sha256"]:
    bad.append("assembly source mismatch")
for block,folder in [("sd16_pro_dig_top",run/"final/gds"),("sd16_analog",base/"sd16_analog"),("sd16_wires",asm)]:
    if sha(folder/(block+".gds"))!=meta["inputs"][block]: bad.append(block+" input mismatch")
for test in ("connectivity","schematic","macro_lvs"):
    data=load("integration/"+test+".json")
    if data["passed"] is not True or data["gds_sha256"]!=actual:
        bad.append(test+" check or checksum")
    if test=="macro_lvs" and data["schematic_sha256"]!=sha(base/"xschem/sky130_sd16_pro.spice"):
        bad.append("macro LVS schematic changed")
for sub,cell,key,flags in [("adc_rc_v3","adc_dsm3_diff_3v3","netlist_sha256",["passed"]),
                           ("island_rc","sd16_analog","sha256",["adc_pass","dac_pass"])]:
    screen=load(f"pex/{sub}/result.json")
    if (not screen["valid"] or screen[key]!=sha(base/cell/(cell+".rc.spice"))
            or not all(screen[k] is True for k in flags)):
        bad.append(sub+" extracted polarity screen")
report=chip.with_suffix(".drc.json")
if not report.exists():
    bad.append("combined top-level DRC report pending")
else:
    drc=json.loads(report.read_text())
    if drc.get("gds_sha256")!=actual or drc["errors"] or drc["secondary_markers"]:
        bad.append("top-level DRC or checksum")
top=Path("build/signoff")
for ext in ("gds","lef","lib","v"):
    f=top/("sky130_sd16_pro."+ext)
    if not f.is_file() or f.stat().st_size==0: bad.append("missing approved signoff/"+f.name)
for check in ("drc","lvs","connectivity"):
    report=top/(check+".json")
    if not report.is_file() or json.loads(report.read_text()).get("passed") is not True:
        bad.append("missing or failed signoff/"+report.name)
if bad:
    sys.exit("RELEASE BLOCKED\n  "+"\n  ".join(bad))
print("Prerequisite reports found. Independent release review is still required.")
