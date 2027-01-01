"""Package the four GDS renders as a portable offline gallery."""
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
import hashlib
import json
import sys
import shutil
import zipfile

root=Path("build")
linked="--integrated" in sys.argv
metadata="integration/views.json" if linked else "floorplan/views.json"
info=json.loads((root/metadata).read_text())
assert info["sha256"] == hashlib.sha256(Path(info["input"]).read_bytes()).hexdigest()
assert sum(k.startswith("view_") for k in info["views"])==4
html=Path("klayout/layouts.html").read_text()
if linked:
    html=html.replace("Floorplan study. The digital core is routed. The grey lines reserve space for guard rings. The blocks have no top-level wiring.","Full GDS prototype. Digital core, interface, ADC, DAC and guard rings. Timing and analog signoff remain open.").replace("The top is unrouted.","Routing is included. Signoff remains open.").replace("Layout DRC and LVS passed. Timing remains open at 160 MHz.","See the run report for digital timing and verification.").replace("From top to bottom, two comparators, three amplifier cores and a differential DAC. Each block has its own internal routing.","The ADC is above the DAC and voltage interface. Metal 5 connects the blocks and the outer rings collect substrate and well current.")
(root/"layouts.html").write_text(html)
board=Image.new("RGB",(2400,1720),"#090c13")
draw=ImageDraw.Draw(board)
def font(style,size):
    return ImageFont.truetype("/usr/share/fonts/truetype/lato/Lato-"+style+".ttf",size)
draw.text((70,44),"SKY130A    /    SD16 PRO",fill="white",font=font("Bold",44))
draw.text((2330,56),info["run"]+"    /    Engineering review    /    "+("Signoff open" if linked else "Unrouted top"),anchor="ra",fill="#ffbd86",font=font("Regular",29))
draw.line((70,125,2330,125),fill="#394658",width=2)
draw.line((1200,162,1200,1650),fill="#263347",width=2)
draw.line((70,954,2330,954),fill="#263347",width=2)
labels=["01    Mixed-signal layout","02    Interconnect stack    /    Expanded height","03    Routed digital core","04    Analog blocks"]
with zipfile.ZipFile(root/("layouts-"+info["run"]+".zip"),"w") as z:
    for k,(name,data) in enumerate(info["views"].items()):
        if not name.startswith("view_"): continue
        path=root/"figures"/name
        z.write(path,"figures/"+name)
        with Image.open(path) as im:
            assert list(im.size)==data["size_px"]
            im=im.crop((0,0,im.width,im.height-round(im.width*.067)))
            im.thumbnail((1130,680),Image.Resampling.LANCZOS)
            x=600+1200*(k%2)
            y=540+770*(k//2)
            board.paste(im,(x-im.width//2,y-im.height//2))
            draw.text((x,y+351),labels[k],anchor="ma",fill="#cad8ea",font=font("Bold",28))
    board.save(root/"figures/layout_overview.png")
    for p in ["layouts.html",metadata,"figures/layout_overview.png"]:
        z.write(root/p,p)
