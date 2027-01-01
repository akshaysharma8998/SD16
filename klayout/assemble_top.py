"""Floorplan study only. No electrical integration or signoff macro is produced."""
from pathlib import Path
import json
import sys
import klayout.db as db

PDK_LAYERS = {
    "nwell": (64, 20),
    "diff": (65, 20),
    "tap": (65, 44),
    "nsdm": (93, 44),
    "psdm": (94, 20),
    "li1": (67, 20),
    "met1": (68, 20),
    "met2": (69, 20),
    "met3": (70, 20),
    "met4": (71, 20),
    "met5": (72, 20),
    "prbndry": (235, 4),
    "text": (83, 44),
}


def import_gds(layout, path, target_name):
    src = db.Layout()
    src.read(str(path))
    top_src = src.top_cell()
    cell = layout.create_cell(target_name)
    cell.copy_tree(top_src)
    return cell


def add_ring(cell, layer_idx, bbox, width_nm, dbu):
    w = int(round(width_nm / (dbu * 1000.0)))
    x0, y0, x1, y1 = bbox.left, bbox.bottom, bbox.right, bbox.top
    cell.shapes(layer_idx).insert(db.Box(x0 - w, y0 - w, x1 + w, y0))
    cell.shapes(layer_idx).insert(db.Box(x0 - w, y1, x1 + w, y1 + w))
    cell.shapes(layer_idx).insert(db.Box(x0 - w, y0, x0, y1))
    cell.shapes(layer_idx).insert(db.Box(x1, y0, x1 + w, y1))


def main():
    run_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("runs/digital4")
    dig_gds = run_dir / "final/gds/sd16_pro_dig_top.gds"
    dac_gds = Path("build/dac_rtz_diff_3v3/dac_rtz_diff_3v3.gds")
    ota_gds = Path("build/ota_core/ota_core.gds")
    sense_gds = Path("build/adc_sense/adc_sense.gds")

    for p in (dig_gds, dac_gds, ota_gds, sense_gds):
        if not p.exists():
            raise FileNotFoundError(f"Required macro GDS missing: {p}")

    out_dir = Path("build/floorplan")
    out_dir.mkdir(parents=True, exist_ok=True)

    ly = db.Layout()
    ly.dbu = 0.001  # 1 nm database unit
    top = ly.create_cell("sky130_sd16_pro_floorplan")

    c_dig = import_gds(ly, dig_gds, "sd16_pro_dig_top")
    c_dac = import_gds(ly, dac_gds, "dac_rtz_diff_3v3")
    c_ota = import_gds(ly, ota_gds, "ota_core")
    c_sense = import_gds(ly, sense_gds, "adc_sense")

    um = 1000  # 1 um in dbu
    dig_bb = c_dig.bbox()
    # Place digital core at origin
    top.insert(db.CellInstArray(c_dig.cell_index(), db.Trans(-dig_bb.left, -dig_bb.bottom)))
    dig_w, dig_h = dig_bb.width(), dig_bb.height()

    # 24 um substrate isolation moat between digital (1.8 V) and analog (3.3 V) domains
    # Allow for the analog ring keepout in addition to the 24 um moat.
    moat_x = dig_w + (24 + 8 + 4 + 3) * um
    analog_y = 28 * um

    # Place DAC macro in lower analog bay
    dac_bb = c_dac.bbox()
    top.insert(db.CellInstArray(c_dac.cell_index(), db.Trans(moat_x - dac_bb.left, analog_y - dac_bb.bottom)))
    cur_y = analog_y + dac_bb.height() + 25 * um

    # Place 3x folded-cascode OTA cores + 2x StrongARM comparators in upper analog bay (ADC bay)
    ota_bb = c_ota.bbox()
    for idx in range(3):
        top.insert(db.CellInstArray(c_ota.cell_index(), db.Trans(moat_x - ota_bb.left, cur_y - ota_bb.bottom)))
        cur_y += ota_bb.height() + 18 * um

    sense_bb = c_sense.bbox()
    for idx in range(2):
        sx = moat_x + idx * (sense_bb.width() + 20 * um)
        top.insert(db.CellInstArray(c_sense.cell_index(), db.Trans(sx - sense_bb.left, cur_y - sense_bb.bottom)))

    # Double guard ring around the entire analog bay (p-tap + n-well ring)
    analog_box = db.Box(
        moat_x - 8 * um,
        analog_y - 8 * um,
        moat_x + max(dac_bb.width(), ota_bb.width(), 2*sense_bb.width()+20*um) + 8 * um,
        cur_y + sense_bb.height() + 12 * um,
    )
    # Non-fabrication annotation layer for reserved ring corridors. Bare
    # implant and well polygons would create uncontacted regions.
    guides=ly.layer(250,0)
    l_prb=ly.layer(*PDK_LAYERS["prbndry"])
    l_txt=ly.layer(*PDK_LAYERS["text"])
    add_ring(top,guides,analog_box,1500,ly.dbu)
    add_ring(top,guides,analog_box.enlarged(4*um,4*um),3000,ly.dbu)
    reserved_gap=analog_box.left-7*um-dig_w
    if reserved_gap<24*um: raise ValueError("Insufficient analog keepout")
    chip_bb = top.bbox().enlarged(10 * um, 10 * um)
    top.shapes(l_prb).insert(chip_bb)
    top.shapes(l_txt).insert(db.Text("UNROUTED FLOORPLAN ONLY / 1.8V DIGITAL / 3.3V ANALOG", db.Trans(chip_bb.left + 20 * um, chip_bb.top - 15 * um)))

    out_gds = out_dir / "sky130_sd16_pro_floorplan.gds"
    ly.write(str(out_gds))
    meta = dict(
        top_cell=top.name,
        gds=str(out_gds),
        width_um=round(chip_bb.width() / um, 3),
        height_um=round(chip_bb.height() / um, 3),
        area_mm2=round((chip_bb.width() / um) * (chip_bb.height() / um) / 1e6, 4),
        isolation_moat_um=reserved_gap/um, run=run_dir.name, electrical_integration=False,
        status="Unrouted study. Layer 250/0 denotes reserved ring corridors. Missing ADC switching network and top-level connections.",
    )
    (out_dir / "floorplan.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
