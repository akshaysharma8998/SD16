"""PDK transistor simulations. No layout parasitics or idealized results substituted."""
import argparse
import json
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
OUT=Path("build/analog").resolve()

def run(name, tag, corner="tt", temp=25, vdd=3.3, win=40, lcas=1,
        vpc=1.75, vnc=1.75, seed=42, rev2=False, extracted=False):
    dest=OUT/("rev2" if rev2 else ".")/tag
    dest.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(HERE/"cells.spice",dest/"cells.spice")
    params=dict(CORNER=corner,TEMP=temp,VDD=vdd,VCM=vdd/2,WIN=win,LCAS=lcas,
                VPC=vpc,VNC=vnc,SEED=seed)
    deck=(HERE/(name+".spice")).read_text()
    if rev2:
        if name!="ota": raise ValueError("Only the OTA has a second variant")
        deck=deck.replace("Ip bp 0 300u","Ip bp 0 190u").replace(
            "Xd ip im op om bp bpc bn bnc tail vp 0 ota_fc ",
            "Vpx gp bpc -0.44\nVnx gn bnc 0.44\nXd ip im op om bp bpc bn bnc gp gn tail vp 0 ota_fc2 ")
        if "ota_fc2 " not in deck or "Ip bp 0 190u" not in deck:
            raise ValueError("Incompatible OTA bench")
        params.update(VARIANT="ota_fc2",BIAS_UA=190)
    if extracted:
        if name!="ota" or not rev2:
            raise ValueError("OTA layout requires the revision 2 bias bench")
        circuit=Path("build/ota_core/ota_core.rc.spice").resolve(strict=True)
        deck=deck.replace(".include cells.spice",".include "+str(circuit)).replace(
            "ota_fc2 win=@WIN@ lcas=@LCAS@", "ota_core")
        deck=deck.replace(" v(xd.np) v(xd.nn1) v(xd.nt)","")
        params["VARIANT"]="ota_core.rc"
    for key,val in dict(params,PDK=Path(os.environ["PDK_ROOT"])/"sky130A").items():
        deck=deck.replace("@"+key+"@",str(val))
    (dest/"test.cir").write_text(deck)
    data=dest/(name+".dat")
    data.unlink(missing_ok=True)
    p=subprocess.run(["ngspice","-b","test.cir"],cwd=dest,timeout=180,
                     text=True,stderr=subprocess.STDOUT,stdout=subprocess.PIPE)
    (dest/"ngspice.log").write_text(p.stdout)
    if p.returncode or not data.exists() or re.search(r"^Error|aborted",p.stdout,re.M|re.I):
        raise RuntimeError(f"ngspice failed, see {dest}/ngspice.log")
    arr=np.loadtxt(data)
    if not np.isfinite(arr).all():
        raise ValueError(f"Nonfinite output in {tag}")
    row=dict(tag=tag,**params)
    if name=="ota":
        f,gain,phase=arr.T
        crossings=np.where((gain[:-1]>=0)&(gain[1:]<0))[0]
        if not crossings.size:
            raise ValueError(f"No unity crossing in {tag}")
        i=crossings[0]
        a=gain[i]/(gain[i]-gain[i+1])
        ug=f[i]*(f[i+1]/f[i])**a/1e6
        pm=180+phase[i]+a*(phase[i+1]-phase[i])
        def measured(key):
            return float(re.search(re.escape(key)+r"\s*=\s*([\deE.+-]+)",p.stdout)[1])
        cm=(measured("v(op)")+measured("v(om)"))/2
        row.update(gain_db=float(gain[0]),ugb_mhz=float(ug),pm_deg=float(pm),
                   power_mw=-measured("i(vdd)")*vdd*1000,cm_v=cm,
                   meets_ac=bool(gain[0]>=80 and ug>=400 and pm>=60 and abs(cm-vdd/2)<0.1))
    elif name=="dac":
        t,op,om,pos,neg,zero,current=arr.T
        steady=t>100e-9
        out=(op-om)[steady]
        assert t[-1]>=149.9e-9 and out.max()>0.01 and out.min()< -0.01
        for wave in [pos,neg,zero]:
            assert wave.max()>0.9*vdd and wave.min()<0.1*vdd
        row.update(vpp=float(np.ptp(out)),cm_v=float(np.mean((op+om)[steady]/2)),
                   overlapping_rails=bool(np.any((pos>vdd/2)&(neg>vdd/2))))
        assert not row["overlapping_rails"]
    (dest/"result.json").write_text(json.dumps(row,indent=2)+"\n")
    return row

def characterize(full=False, rev2=False, extracted=False):
    cases=[("tt",25,3.3)]
    if full:
        cases += [(c,t,v) for c in ("tt","ss","ff") for t in (-40,25,125)
                  for v in (2.97,3.3,3.63) if (c,t,v)!=cases[0]]
    prefix="ota_ext" if extracted else "ota"
    jobs=[dict(tag=f"{prefix}_{c}_{t}_{v}",corner=c,temp=t,vdd=v) for c,t,v in cases]
    if full:
        mc_prefix="mc_ext" if extracted else "mc"
        jobs.extend(dict(tag=f"{mc_prefix}_{s}",corner="mc",seed=s) for s in range(1,6))
    if rev2 or extracted:
        for case in jobs:
            case.update(rev2=True,win=20,lcas=0.5,vpc=1.85,vnc=1.7,extracted=extracted)
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(lambda kwargs: run("ota",**kwargs),jobs))
    if rev2 or extracted:
        out_name="summary_extracted.json" if extracted else "summary.json"
        (OUT/"rev2"/out_name).write_text(json.dumps(rows,indent=2)+"\n")
        print(rows[0])
        label="Extracted OTA" if extracted else "Rev2"
        print(f"{label} AC criteria met",sum(r["meets_ac"] for r in rows),"of",len(rows))
        return rows
    rows.append(run("dac","dac_tt"))
    (OUT/"summary.json").write_text(json.dumps(rows,indent=2)+"\n")
    print(json.dumps(rows[0]),json.dumps(rows[-1]),sep="\n")
    print("AC criteria met",sum(r.get("meets_ac",False) for r in rows),"of",len(rows)-1)
    return rows

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--rev2", action="store_true")
    ap.add_argument("--extracted", action="store_true")
    args=ap.parse_args()
    if args.extracted and not args.full:
        print(run("ota","layout_tt",win=20,lcas=.5,vpc=1.85,vnc=1.7,rev2=True,extracted=True))
    else:
        characterize(args.full,args.rev2,args.extracted)
