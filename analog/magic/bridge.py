"""Mixed-voltage converter interface with thick-oxide receiver gates.
vd is the low-voltage rail. All bodies in this island use the analog return.
"""
from converter import Path,expand,paint

name="sd16_bridge"
root=Path("build",name).resolve()
ports="clk rst_n pd_adc pd_dac rtz_en d0 d1 valid hi lo s0 s1 ck33 rst33 a ab b bb c cb vd vp vn".split()
def interface():
    rows=[]
    def row(tag):
        nonlocal cells
        cells=[]
        rows.append((tag,cells))
    def gate(kind,words):
        cells.append((kind,words.split()))
    def inv(a,b,p="vd"):
        gate("inv33" if a in ("hi","lo") else ("buffer18" if b in ("a","b","c","s1","ckb") else "inv18"),f"{a} {b} {p} vn")
    def nand(a,b,o):
        gate("nand18",f"{a} {b} {o} vd vn")
    def both(a,b,o):
        nand(a,b,o+"_n")
        inv(o+"_n",o)
    cells=[]
    row("rx")
    # Input gates tolerate the high-side decision levels. Encode +1 as
    # 01, -1 as 11 and both invalid and idle decision pairs as 00.
    inv("hi","nh")
    inv("lo","nl")
    inv("nh","h")
    inv("nl","l")
    nand("h","nl","nplus")
    nand("l","nh","nminus")
    nand("nplus","nminus","s0")
    inv("nminus","s1")
    row("tx")
    inv("pd_dac","ena")
    both("valid","ena","enabled")
    inv("d1","signb")
    nand("clk","rtz_en","window")
    both("enabled","d0","nz")
    both("nz","window","go")
    both("go","signb","pos")
    both("go","d1","neg")
    inv("go","idle")
    row("break")
    # Delayed assertion and immediate release on each of the three requests.
    for data,dest in [("pos","a"),("neg","b"),("idle","c")]:
        inv(data,data+"n")
        inv(data+"n",data+"d")
        nand(data,data+"d",dest+"raw")
        inv(dest+"raw",dest+"drv")
        gate("buffer18",f"{dest}drv {dest}b vd vn")
        inv(dest+"b",dest)
    row("clkshift")
    inv("pd_adc","run_adc")
    both("run_adc","rst_n","run")
    inv("run","reset")
    inv("clk","ckb")
    gate("ls_rtz","clk ckb raw rawb vp vn")
    gate("ls_rtz","reset run rst33 rstb vp vn")
    gate("phase_buf","rawb ck33 vp vn")
    return rows
if __name__=="__main__":
    root.mkdir(exist_ok=True,parents=True)
    paint(expand(interface(),root,name,ports),root,name,ports)
