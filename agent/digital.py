"""Post-CTS repair sweep, TT placement parasitics and vectorless power."""
from pathlib import Path
import itertools
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

def trial(params):
    wire,margin=params
    name=f"wire{wire}_margin{margin}"
    p=subprocess.run(["openroad-librelane","-threads","1","-exit","-no_splash",
                      str(Path(__file__).with_name("repair.tcl"))],
                     env=dict(os.environ,BASE=str(base),WIRE=str(wire),MARGIN=str(margin)),
                     stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=300)
    (out/(name+".log")).write_text(p.stdout)
    if p.returncode or "CANDIDATE" not in p.stdout:
        raise RuntimeError(name)
    data=p.stdout.split("CANDIDATE")[-1]
    def value(pattern):
        return float(re.search(pattern,data,re.M|re.I)[1])
    return dict(wire_um=wire,margin_pct=margin,
                area_um2=value(r"Design area\s+([0-9.]+)"),
                setup_ns=value(r"worst slack max\s+([-0-9.]+)"),
                hold_ns=value(r"worst slack min\s+([-0-9.]+)"),
                power_mw=1000*value(r"^Total\s+\S+\s+\S+\s+\S+\s+(\S+)"))

def dominates(a,b):
    def cost(r): return r["area_um2"],r["power_mw"],-r["setup_ns"],-r["hold_ns"]
    return all(i<=j for i,j in zip(cost(a),cost(b))) and cost(a)!=cost(b)

if __name__=="__main__":
    run=Path(sys.argv[1])
    base=next(run.glob("*-openroad-cts/sd16_pro_dig_top.odb")).resolve().with_suffix("")
    out=Path("build/agent")
    out.mkdir(parents=True,exist_ok=True)
    points=list(itertools.product([80,120,160,200,240],[5,10,15,20]))
    rows=[trial(points[0])]
    with ThreadPoolExecutor(2) as pool:
        rows.extend(pool.map(trial,points[1:]))
    front=[r for r in rows if not any(dominates(b,r) for b in rows)]
    result={"source":str(base),"corner":"TT 25 C 1.8 V","clock_ns":6.25,
            "estimator":"placement RC, vectorless activity","trials":rows,"front":front}
    (out/"digital_pareto.json").write_text(json.dumps(result,indent=2)+"\n")
    print(f"{len(rows)} trials, {len(front)} Pareto candidates")
