"""Four dark-field engineering views from one hierarchical GDS. Run in chip-env."""
from pathlib import Path
import hashlib
import json
import sys
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageColor, ImageChops
import klayout.db as db

OUT = Path("build/figures")
linked="--integrated" in sys.argv
PLAN = Path("build/integration" if linked else "build/floorplan")
META = json.loads((PLAN/("assembly.json" if linked else "floorplan.json")).read_text())
GDS = Path(META["gds"])
ly = db.Layout()
ly.read(str(GDS))
root = ly.top_cell()
assert root.name == META["top_cell"]
if linked: assert META["sha256"]==hashlib.sha256(GDS.read_bytes()).hexdigest()
else: assert not META["electrical_integration"]
BG = "#090c13"
LAYERS = [(64,20),(65,20),(65,44),(66,20),(66,44),(67,20),(67,44),
          (68,20),(68,44),(69,20),(69,44),(70,20),(70,44),(71,20),
          (71,44),(72,20),(89,44)]
COLORS = {
    "plan": "182032 813251 275862 a11753 ff9b6c 903577 b759ba f23559 ff93bc 334cff 8ddcfb 2458e7 75a4ff 08b79c 57f2bc ff8a28 ffad3b",
    "digital": "151912 155b38 226251 702739 a73924 8f2935 e2ac52 f12726 ff9478 414fdd 8274ff e32321 ffa521 08db54 92ef52 ef3535 ffbf3e",
    "analog": "162439 984676 176557 ed6491 ffffff d5e8ff ffffff ffd668 ffffff 45f1cf ffffff 70e6ff ffffff ffa53d ffffff fff291 fff791",
    "stack": "171c28 863c5d 275862 992041 eb8789 902b6b c267ac e82b4e b557ac 3044e6 5369fa 355dfd 5781ff 06bd9b 3ef7b7 ff942f ffb328",
}
LAYERS_3D = [0,1,1,2,3,4,5,7,9,12,15,19,23,28,33,40,26]
each = list(root.each_inst())
digital = next(i for i in each if i.cell.name == "sd16_pro_dig_top")
bay = db.Box()
for inst in each:
    if inst.cell.name != digital.cell.name:
        bay += inst.bbox()
manifest = {"input": str(GDS), "sha256":hashlib.sha256(GDS.read_bytes()).hexdigest(),
            "run":META["run"],"electrical_integration":linked, "views":{}}

def mask(cell, layer, bounds, step, size):
    region = db.Region(cell.begin_shapes_rec_touching(ly.layer(*layer),bounds))
    region.merged_semantics = False
    w,h = size
    im = Image.new("L", size)
    for start in range(0,h,256):
        rows = min(256,h-start)
        values = region.rasterize(db.Point(bounds.left,bounds.bottom+start*step),
                                  db.Vector(step,step),w,rows)
        a = np.asarray(values,dtype=np.float32)
        a = np.minimum(a/(step*step),1.0)**0.72
        im.paste(Image.fromarray(np.uint8(255*a[::-1])),(0,h-start-rows))
    return im

def project(size):
    # Orthographic camera, 28 degree azimuth and 32 degree elevation.
    c,s = math.cos(math.radians(28)), math.sin(math.radians(28))
    k = math.sin(math.radians(32))
    w,h = size
    dims = (math.ceil(c*w+s*h),math.ceil(k*(s*w+c*h))+224)
    return dims,(c,s/k,-s*h*c,-s,c/k,s*s*h)

def extrusion(canvas, m, rgb, height, depth):
    # Composite the projected vertical sides behind the top face.
    offset = 216-height
    wall = m
    span = 0
    while span < depth:
        dx = min(span+1,depth-span)
        shifted = Image.new("L",m.size)
        shifted.paste(wall,(0,dx))
        wall = ImageChops.lighter(wall,shifted)
        span += dx
    def put(color,shape):
        x,y = shape.size
        canvas.paste(color,(0,offset,x,y+offset),shape)
    put(tuple(int(v*.43) for v in rgb),wall)
    put(rgb,m)

def label(canvas,title,note,bar,scale):
    w,h = canvas.size
    pad = int(w*.035)
    foot = int(w*.043)
    out = Image.new("RGB",(w+2*pad,h+2*pad+foot),BG)
    out.paste(canvas,(pad,pad))
    dr = ImageDraw.Draw(out)
    def font(name,sz):
        return ImageFont.truetype("/usr/share/fonts/truetype/lato/Lato-"+name+".ttf",round(w*sz))
    base = h+pad+int(.03*w)
    edge = pad+round(bar*scale)
    dr.line((pad,base,edge,base),"#cae3f5",max(2,w//1750))
    for pos in [pad,edge]:
        dr.line((pos,base-w//650,pos,base+w//650),"#cae3f5",max(2,w//1750))
    dr.text(((pad+edge)//2,base-w//280),str(bar)+" µm",font=font("Regular",.009),fill="white",anchor="mb")
    dr.text((pad+w*.16,base),title,font=font("Bold",.014),fill="#f2f6ff",anchor="ls")
    dr.text((pad+w,base),note,font=font("Regular",.011),fill="#a7bed3",anchor="rs")
    return out

def render(name,mode,cell,box,step,title,note,bar):
    size = (math.ceil(box.width()/step),math.ceil(box.height()/step))
    stacked = mode == "stack"
    dims,aff = project(size) if stacked else (size,None)
    surface = Image.new("RGB",dims,BG)
    palette = COLORS[mode].split()
    order = sorted(range(len(LAYERS)),key=lambda i:LAYERS_3D[i]) if stacked else range(len(LAYERS))
    for i in order:
        m = mask(cell,LAYERS[i],box,step,size)
        if not m.getbbox():
            continue
        rgb=ImageColor.getrgb("#"+palette[i])
        if stacked:
            m=m.transform(dims,Image.Transform.AFFINE,aff,Image.Resampling.BILINEAR)
            extrusion(surface,m,rgb,5*LAYERS_3D[i], [1,2,2,3,5,4,9,6,16,8,24,10,29,12,35,17,3][i])
        else:
            if mode != "analog" and i in (5,7,9,11,13,15):
                m=m.point(lambda v:int(v*.86))
            surface.paste(rgb,(0,0,*dims),m)
    if mode == "plan" and not linked:
        # Layer 250 is planning annotation only. Keep it visually distinct.
        m=mask(cell,(250,0),box,step,size)
        surface.paste((54,70,91),(0,0,*dims),m)
        ImageDraw.Draw(surface).rectangle((0,0,dims[0]-1,dims[1]-1),outline="#65758e",width=3)
    im = label(surface,title,note,bar,1/(step*ly.dbu))
    im.save(OUT/name,compress_level=3)
    manifest["views"][name]=dict(size_px=im.size,cell=cell.name,
        crop_um=str(box.to_dtype(ly.dbu)),pixel_pitch_um=step*ly.dbu,colors=palette)
    print(name,im.size,flush=True)

if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    if linked:
        render("view_01_floorplan.png","plan",root,root.bbox(),275,
               "SKY130A    /    SD16 PRO","Mixed-signal routing    ·    Engineering prototype",100)
        render("view_02_stack.png","stack",root,root.bbox(),275,
               "SKY130A    /    Interconnect stack","Height exaggerated    ·    Plan scale    ·    Signoff open",100)
        render("view_03_digital.png","digital",digital.cell,digital.cell.bbox(),135,
               "SKY130A    /    Digital core","Routed GDS    ·    Timing under review",50)
        island=ly.cell("sd16_analog")
        render("view_04_analog.png","analog",island,island.bbox(),220,
               "SD16    /    Analog","ADC    ·    DAC    ·    Interface",50)
        adc=ly.cell("sd16_analog")
        render("04_analog_adc_layout_magic.png","analog",adc,db.Box(15000,450000,498000,1422000),165,
               "SD16    /    ADC","Switched-capacitor layout",50)
    else:
        render("view_01_floorplan.png","plan",root,root.bbox(),200,
           "SKY130A    /    Mixed-signal floorplan","Unrouted top     ·     Grey guides reserve ring space",100)
        render("view_02_stack.png","stack",root,root.bbox(),200,
           "SKY130A    /    Interconnect stack","Unrouted top     ·     Vertical scale exaggerated     ·     Plan scale",100)
        render("view_03_digital.png","digital",digital.cell,digital.cell.bbox(),125,
           "SKY130A    /    Routed digital core","1.8 V     ·     Timing open at 160 MHz",50)
        render("view_04_analog.png","analog",root,bay,65,
           "SKY130A    /    Analog blocks","Two comparators     ·     Three OTAs     ·     RTZ DAC     ·     Unwired",25)
    manifest["layers"]=LAYERS
    manifest["stack_display_heights_px"]=[v*5 for v in LAYERS_3D]
    (PLAN/"views.json").write_text(json.dumps(manifest,indent=2)+"\n")
