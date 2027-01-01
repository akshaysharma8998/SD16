"""Keep an independent capture for each simulator and a second gain setting."""
from pathlib import Path
import json
import shutil
import subprocess
import sys

sim=Path("build/sim")
sim.mkdir(parents=True,exist_ok=True)
def capture(cmd,label,gain):
    pcm=sim/"pcm.txt"
    pcm.unlink(missing_ok=True)
    log=sim/(label+".log")
    with log.open("w") as f:
        subprocess.run(cmd+["+fft",f"+gain={gain}"],check=True,stdout=f,stderr=subprocess.STDOUT)
    body=log.read_text()
    if "FAIL" in body or "PASS loopback capture" not in body or "PASS CSR" not in body:
        raise RuntimeError(log.read_text())
    subprocess.run([sys.executable,"tb/fft.py","--gain",str(gain),"--report-only"],check=True)
    shutil.copyfile(pcm,sim/(label+".txt"))
    shutil.copyfile(sim/"loopback.json",sim/(label+".json"))
    return json.loads((sim/"loopback.json").read_text())

vlt=["build/vlt/Vtb_sd16_pro_loopback"]
capture(vlt,"headroom",26112)
a=capture(vlt,"verilator",26211)
b=capture(["vvp","build/sim/top.vvp"],"icarus",26211)
if (sim/"icarus.txt").read_bytes()!=(sim/"verilator.txt").read_bytes():
    raise SystemExit("Simulator sample mismatch")
if not a["passed"] or not b["passed"]:
    raise SystemExit("G2 failed")
print("PASS G2 calibrated full scale. Both simulators agree on all output codes.")
