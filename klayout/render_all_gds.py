"""Render publication-grade KLayout PNGs for top-level chip, DAC macro, and OTA/ADC blocks."""
from pathlib import Path
import subprocess
import sys

RENDER_TARGETS = [
    ("build/floorplan/sky130_sd16_pro_floorplan.gds", "build/figures/02_unrouted_floorplan.png"),
    ("build/adc_sense/adc_sense.gds", "build/figures/adc_sense.png"),
    ("build/ota_core/ota_core.gds", "build/figures/04_ota_core.png"),
    ("build/dac_rtz_diff_3v3/dac_rtz_diff_3v3.gds", "build/figures/05_analog_dac_layout_magic.png"),
]

PYA_SNIPPET = """
import pya, sys
gds_path, png_path, lyp_path = sys.argv[1], sys.argv[2], sys.argv[3]
view = pya.LayoutView()
view.load_layout(gds_path, 0)
if lyp_path:
    view.load_layer_props(lyp_path)
view.set_config("grid-visible","false")
view.set_config("text-visible","false")
view.max_hier()
view.zoom_fit()
view.save_image(png_path, 1920, 1080)
"""


def main():
    Path("build/figures").mkdir(parents=True, exist_ok=True)
    lyp = Path("/foss/pdks/sky130A/libs.tech/klayout/tech/sky130A.lyp")
    lyp_arg = str(lyp) if lyp.exists() else ""
    script = Path("build/_klayout_snap.py")
    script.write_text(PYA_SNIPPET)
    for gds, png in RENDER_TARGETS:
        if not Path(gds).exists():
            raise FileNotFoundError(gds)
        subprocess.run([sys.executable, str(script), gds, png, lyp_arg], check=True)
        print(f"Rendered {png}")


if __name__ == "__main__":
    main()
