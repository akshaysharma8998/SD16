"""Folded cascode OTA core. Bias, common-mode feedback and loads are external."""
from active import build,extract_rc,Path

# Each entry holds a mirror pair. Place identical fingers in ABBA groups
# within each bank and mirror the half arrays around the tail pair.
ports="ip im op om bp bpc bn bnc gp gn tail vp vn".split()
banks=[
    ("n",5,.5,4,"np ip nt vn","nm im nt vn"),
    ("p",20,1,5,"np bp vp vp","nm bp vp vp"),
    ("p",10,.5,4,"px1 bpc np vp","px2 bpc nm vp"),
    ("p",10,.5,4,"om gp px1 vp","op gp px2 vp"),
    ("n",10,.5,2,"om gn nx1 vn","op gn nx2 vn"),
    ("n",10,.5,2,"nx1 bnc nn1 vn","nx2 bnc nn2 vn"),
    ("n",20,1,1,"nn1 bn vn vn","nn2 bn vn vn"),
]

def generate():
    half=[]
    for typ,w,l,fingers,a,b in reversed(banks):
        for j in range(fingers):
            half.append((typ,w,l,*(b if j%2 else a).split()))
    mirror={"op":"om","ip":"im","np":"nm","px1":"px2","nx1":"nx2","nn1":"nn2"}
    mirror.update({b:a for a,b in mirror.items()})
    right=[(t,w,l,*(mirror.get(n,n) for n in nodes)) for t,w,l,*nodes in reversed(half)]
    devices=half+[("n",15,1,"nt","tail","vn","vn")]*2+right
    name="ota_core"
    build(name,ports,devices,"Xamp "+" ".join(ports)+" ota_fc2 win=20 lcas=0.5")
    extract_rc(Path("build",name).resolve(),name)

if __name__=="__main__":
    generate()
