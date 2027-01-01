"""Launch with klayout -rm klayout/open_chip.py inside the chip-env work tree."""
import os
import pya
from pathlib import Path

chip=Path("build/integration/sky130_sd16_pro.gds").resolve(strict=True)
tech=Path(os.environ["PDK_ROOT"])/"sky130A/libs.tech/klayout/tech/sky130A.lyp"
window=pya.Application.instance().main_window()
window.load_layout(str(chip),0)
view=window.current_view()
view.load_layer_props(str(tech))
view.set_config("grid-visible","false")
view.set_config("text-visible","false")
view.max_hier()
# Optional compact display for the paired schematic and layout review.
if os.environ.get("SD16_PAIRED")=="1":
    for widget in pya.QApplication.topLevelWidgets():
        if isinstance(widget,pya.QMainWindow):
            widget.showNormal()
            widget.setGeometry(0,25,944,823)
            for dock in widget.findChildren("QDockWidget"):
                dock.hide()
view.zoom_fit()
