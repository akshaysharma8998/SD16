"""Transient validity screen. Quantized correlation is separate from SNDR."""
from verify import base,here,os,Path,json,np,simulate
text=(here/"adc_devices.spice").read_text().replace("@PDK@",str(Path(os.environ["PDK_ROOT"])/"sky130A"))
text=text.replace(".include cells.spice",".include "+str(here/"cells.spice"))
a=simulate("adc_device_loop",text,"loop.dat",timeout=900)
if a[-1,0]<412.49e-9:
    raise SystemExit("Incomplete transistor simulation")
t,x,h,l,s1,s2,s3,vsum,current=a.T
ts=(12.5+np.arange(64)*6.25+3.05)*1e-9
def sample(vec): return np.interp(ts,t,vec)
hi=sample(h)
lo=sample(l)
symbols=(hi>1.65).astype(int)-(lo>1.65).astype(int)
invalid=(hi>1.65)&(lo>1.65)
unsettled=((hi>0.33)&(hi<2.97))|((lo>0.33)&(lo<2.97))
# Fit the low-frequency signal after averaging non-overlapping eight-symbol blocks.
def avg(y): return y.reshape(-1,8).mean(axis=1)
corr=float(np.corrcoef(avg(sample(x)),avg(symbols))[0,1])
result=dict(cycles=64,corner="tt",input_hz=2.5e6,invalid=int(invalid.sum()),
            unsettled=int(unsettled.sum()),peak_diff_v=[float(np.max(abs(y))) for y in [s1,s2,s3]],
            correlation=corr if np.isfinite(corr) else None,mean=float(symbols.mean()),
            counts=[int((symbols==k).sum()) for k in [-1,0,1]])
result["passed"]=bool(not invalid.any() and not unsettled.any() and corr>=.90 and abs(symbols.mean())<.05 and min(result["counts"])>0)
print(result)
(base/"adc_devices.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
if not result["passed"]: raise SystemExit("Device-level ADC functional screen failed")
