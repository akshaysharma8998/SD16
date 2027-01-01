# VMware design environment

The dedicated VM is `D:\VMware\Chip-Ubuntu-24.04\Chip-Ubuntu-24.04.vmx`. Ubuntu Desktop runs in VMware Workstation. The legacy Cadence installation is separate.

| Check | Observed | Result |
|---|---|---|
| Shared folder | `/mnt/hgfs/chip/README.md` accessible from guest and container | PASS |
| Resources | 4 vCPUs, 10 GiB allocated RAM, 9.7 GiB visible, 55 GiB free at review | PASS |
| Docker | Guest user belongs to docker group. Container launches as the guest UID | PASS |
| Technology | `PDK_ROOT=/foss/pdks`, `PDK=sky130A`, `sky130_fd_sc_hd` | PASS |
| Environment checks | 44 successful, zero failed | PASS |
| X11 | OpenROAD, KLayout, Magic, Xschem and GTKWave tested in the guest X11 session | PASS |

## Launch

Run these commands in a graphical Ubuntu terminal. The launcher is at `/usr/local/bin/chip-env`. It forwards DISPLAY using a temporary Xauthority cookie. No system-wide xhost permission is required.

```bash
ls /mnt/hgfs/chip/README.md
chip-env --check
chip-env
```

Use `chip-env --headless` for batch commands. The project mount is deliberately read-only. The writable container work directory `/foss/designs/work` maps to `~/.local/share/chip-eda/work` in the guest. The launcher applies additional Python packages from the guest's `~/.local/share/chip-eda/tools` directory. It also exposes an uncompressed version of the image's TT Liberty file. Its SHA-256 matches the decompressed image copy.

Inside the container, open the existing digital design with the following command.

```bash
klayout "$CHIP_WORK/sd16/runs/digital3/final/gds/sd16_pro_dig_top.gds"
```

## Recorded tools

| Tools | Versions in the tested environment | Result |
|---|---|---|
| Icarus, vvp, Verilator, GTKWave, cocotb | 14.0 devel, 14.0 devel, 5.054, 4.0.0 prealpha, 2.1.0 | PASS |
| Yosys, OpenROAD, OpenSTA | 0.71, 26Q4-3689, 3.2.0 | PASS |
| OpenLane, LibreLane | 2.3.10, 3.1.0.dev8 | PASS |
| Xschem, ngspice | 3.4.8 RC, 47 | PASS |
| Magic, Netgen, KLayout, pya | 8.3 rev 715, 1.5.336, 0.30.14, 0.30.14 | PASS |
| Python, NumPy, SciPy, Matplotlib | 3.12.3, 2.5.5, 1.18.1, 3.11.2 | PASS |
| pandas, PyYAML, gdstk, Optuna | 3.1.2, 6.0.4, 1.0.3, 5.1.0 | PASS |
| HD Liberty, LEF, technology LEF, GDS | `libs.ref/sky130_fd_sc_hd` | PASS |
| Simulation, extraction, LVS, layout setup | `libs.tech/ngspice`, `magic`, `netgen`, `xschem`, `klayout` | PASS |
| Thick-oxide MOS, MiM cap, high-resistance poly | `libs.ref/sky130_fd_pr/spice` | PASS |
| Functional probes | RTL and synthesis, design link, SPICE corners and mismatch, DRC execution, FFT and PNG export | PASS |

[Full versions and absolute paths](../build/review-digital3/environment.log) · [Project results](DESIGN_REPORT.md)

The tests establish availability of these tools and specific probe results. Full-chip signoff and the planned set of twelve final showcase figures remain open.
