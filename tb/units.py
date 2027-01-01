"""Independent integer reference vectors for every signal-processing stage."""
from pathlib import Path
import random
import subprocess

out = Path("build/sim")
out.mkdir(parents=True, exist_ok=True)
rng = random.Random(0x5D16)
coeff = [-52,272,-933,2624,-6670,16503,-43003,128054,-43003,16503,-6670,2624,-933,272,-52]
assert sum(coeff) == 65536
stim, ref = [], []
for mode in range(4):
    R = 64 << mode
    # Reference CIC uses four running boxcar sums, no integrators or wrap.
    buffers = [[0]*R for _ in range(4)]
    sums = [0]*4
    hist, stream = [0]*15, []
    delay = {}
    stim.append([0]*11)
    ref.append([0]*10)
    y = z = dec = held = 0
    a = b = c = 0
    lfsr = 0xacf125
    noise_history = [0]*3
    for t in range(64*R):
        s = 1 if t < R*6 else -1 if t < R*12 else rng.choice([-1,0,1,2])
        fir = int((t//64)%5!=0)
        x = rng.randrange(-4194304,4194305)
        cal = rng.randrange(-12800000,12800001)
        off = rng.randrange(-32768,32768)
        gain = rng.choice([0,1,16384,65535,rng.randrange(65536)])
        v = int(t%64 == 0)
        pcm = rng.randrange(-32768,32768)
        dither = mode & 1
        stim.append([1,mode,s,fir,x,cal,v,off,gain,pcm,dither])
        w = 0 if s == 2 else s
        for stage in range(4):
            slot=t%R
            sums[stage] += w-buffers[stage][slot]
            buffers[stage][slot]=w
            w=sums[stage]
        if t%R==R-5:
            delay[t+11,"dec"] = (w*4194304+R**4//2)//R**4
        if v:
            hist=[x]+hist[:-1]
            conv=(sum(i*j for i,j in zip(hist,coeff))+32768)//65536
            delay[t+(58 if fir else 0),"fir"]=conv if fir else x
            delay[t+17,"cal"]=((cal-128*off)*gain+1048576)//2097152
            held=max(-21299,min(21299,pcm))
        # DAC reference uses the three unscaled integrals, in input-code units.
        # Input and the dither source are both delayed three clocks.
        stream.append(held)
        q=0
        if t>=3:
            u=stream[t-3]
            threshold=8000*u+6000*a+2250*b+567*c+noise_history[0]
            q=int(threshold>86507520)-int(threshold< -86507520)
            a,b,c=a+u-q*32768,b+a,c+b
        noise_history = noise_history[1:]+[(((lfsr&1023)-((lfsr>>12)&1023))*125//32) if dither else 0]
        lfsr=(lfsr>>1)^(0xe10000 if lfsr&1 else 0)
        dv,yv,zv=[int((t,k) in delay) for k in ("dec","fir","cal")]
        dec=delay.get((t,"dec"),dec)
        y=delay.get((t,"fir"),y)
        raw=delay.get((t,"cal"),z)
        z=max(-32768,min(32767,raw))
        ref.append([dv,dec,yv,y,zv,z,int(z!=raw),int(t>=3),q,int(v and held!=pcm)])

(out/"input.txt").write_text("".join(" ".join(map(str,row))+"\n" for row in stim))
subprocess.run(["vvp",str(out/"units.vvp")],check=True)
rows=(out/"output.txt").read_text().splitlines()
if len(rows)!=len(ref):
    raise SystemExit("Incomplete simulation")
fields="dec_valid dec fir_valid fir cal_valid cal cal_sat sym_valid sym dac_sat".split()
for t,(line,expected) in enumerate(zip(rows,ref)):
    actual=list(map(int,line.split()))
    if actual!=expected:
        bad=[(name,x,y) for name,x,y in zip(fields,actual,expected) if x!=y]
        raise SystemExit(f"Cycle {t} (field, actual, expected): {bad}")
print(f"PASS bit-exact CIC, FIR, calibration and CIFF on {len(ref)} clocks")
