"""Render the actual digital GDS and RC block using PDK layer colors."""
from pathlib import Path
import subprocess
import os
import sys
import librelane

out=Path("build/figures").resolve()
out.mkdir(parents=True,exist_ok=True)
tech=Path(os.environ["PDK_ROOT"])/"sky130A/libs.tech/klayout/tech"
script=Path(librelane.__path__[0])/"scripts/klayout/render.py"
run=Path(sys.argv[1])
for path,name in [(next(run.glob("*-magic-streamout/sd16_pro_dig_top.gds")),"digital_gds"),
                  (Path("build/rc/dac_rc_diff.gds"),"dac_filter")]:
    subprocess.run([sys.executable,str(script),str(path.resolve()),"--output",str(out/(name+".png")),
                    "--grid-visible","False","--grid-show-ruler","False","--text-visible","False",
                    "--background-color","#111929","--resolution","2600","--oversampling","0",
                    "--lyp",str(tech/"sky130A.lyp"),"--lyt",str(tech/"sky130A.lyt"),
                    "--lym",str(tech/"sky130A.map")],check=True)
