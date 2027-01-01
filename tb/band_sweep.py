"""Additional coherent Verilator records at fixed trims, isolated from G2 files."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import numpy as np
from fft import measure

binary=Path("build/vlt/Vtb_sd16_pro_loopback").resolve()
directory=Path("build/sim/band")
directory.mkdir(exist_ok=True,parents=True)
records=[]
n=4096
for gain in (26112,26211):
    for tone in (13,137,409,767,769,1009,1459,1801):
        name=f"g{gain}_bin{tone}"
        with TemporaryDirectory() as tmp:
            sim=Path(tmp)/"build/sim"
            sim.mkdir(parents=True)
            proc=subprocess.run([binary,"+fft",f"+n={n}",f"+cycles={tone}",f"+gain={gain}"],
                                cwd=tmp,capture_output=True,text=True,timeout=90,check=True)
            log=proc.stdout+proc.stderr
            (directory/(name+".log")).write_text(log)
            if "PASS CSR" not in log:
                raise ValueError(log)
            r=dict(tone_bin=tone,tone_hz=tone*625000/n,gain_code=gain,dac_peak_code=20480)
            if "FAIL loopback saturation" in " ".join(log.split()):
                r.update(passed=False,saturation=True)
            elif "PASS loopback capture" in log and "FAIL" not in log:
                y=np.loadtxt(sim/"pcm.txt")
                if y.shape!=(n,): raise ValueError("Incomplete FFT record")
                r.update(measure(y,tone)[0])
                r.update(saturation=False)
                (directory/(name+".txt")).write_bytes((sim/"pcm.txt").read_bytes())
            else:
                raise ValueError(log)
            print(r,flush=True)
            records.append(r)
main_path=Path("build/sim/loopback.json")
reference=next(r for r in records if r["tone_bin"]==137 and r["gain_code"]==26211)
if main_path.exists() and reference.get("sndr_db")!=json.loads(main_path.read_text())["sndr_db"]:
    raise ValueError("Reference G2 capture changed")
Path("build/sim/band.json").write_text(json.dumps(records,indent=2)+"\n")
print("Passing operating points",sum(r["passed"] for r in records),"of",len(records))
