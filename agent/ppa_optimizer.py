"""Evaluate real OTA operating points. Digital signoff is tracked separately."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from analog.spice.characterize import run

def evaluate(pair):
    i,(w,l,vpc)=pair
    try:
        return run("ota",f"candidate_{i:02d}",win=w,lcas=l,vpc=vpc)
    except (RuntimeError,ValueError) as e:
        return {"tag":str(i),"error":str(e),"WIN":w,"LCAS":l,"VPC":vpc}

def dominates(a,b):
    cost=lambda r:(-r["gain_db"],-r["ugb_mhz"],-r["pm_deg"],r["power_mw"])
    x,y=cost(a),cost(b)
    return all(i<=j for i,j in zip(x,y)) and any(i<j for i,j in zip(x,y))

if __name__=="__main__":
    configs=list(product([32,48],[0.8,1,1.2,1.5,2],[1.9,2.05]))
    with ThreadPoolExecutor(2) as pool:
        rows=list(pool.map(evaluate,enumerate(configs)))
    valid=[r for r in rows if "error" not in r and abs(r["cm_v"]-1.65)<0.1]
    front=[r for r in valid if not any(dominates(b,r) for b in valid)]
    out=Path("build/agent")
    out.mkdir(parents=True,exist_ok=True)
    (out/"ota_pareto.json").write_text(json.dumps({"trials":rows,"front":front},indent=2)+"\n")
    print(f"{len(valid)}/{len(rows)} valid points, {len(front)} nondominated")
    if len(valid)<20:
        raise SystemExit("Incomplete sweep")
