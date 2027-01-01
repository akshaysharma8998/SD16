v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {SKY130A   /   SD16 PRO} 30 -100 0 0 0.5 0.5 {layer=4}
T {Differential DAC    /    One RTZ leg} 30 -46 0 0 0.65 0.65 {layer=7}
L 4 30 14 1675 14 {}
C {devices/iopin.sym} 65 35 0 0 {name=P0 lab=high}
C {devices/iopin.sym} 170 35 0 0 {name=P1 lab=highb}
C {devices/iopin.sym} 275 35 0 0 {name=P2 lab=low}
C {devices/iopin.sym} 380 35 0 0 {name=P3 lab=lowb}
C {devices/iopin.sym} 485 35 0 0 {name=P4 lab=zero}
C {devices/iopin.sym} 590 35 0 0 {name=P5 lab=zerob}
C {devices/iopin.sym} 695 35 0 0 {name=P6 lab=vc}
C {devices/iopin.sym} 800 35 0 0 {name=P7 lab=out}
C {devices/iopin.sym} 905 35 0 0 {name=P8 lab=vp}
C {devices/iopin.sym} 1010 35 0 0 {name=P9 lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 146 130 0 0 {name=Mup_n W=12 L=0.5 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 166 100 166 55 {}
C {devices/lab_pin.sym} 166 55 0 0 {name=l1 sig_type=std_logic lab=vp}
N 126 130 86 130 {}
C {devices/lab_pin.sym} 86 130 0 0 {name=l2 sig_type=std_logic lab=high}
N 166 160 166 205 {}
C {devices/lab_pin.sym} 166 205 0 0 {name=l3 sig_type=std_logic lab=n}
N 166 130 201 175 {}
C {devices/lab_pin.sym} 201 175 0 1 {name=l4 sig_type=std_logic lab=vn}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 481 130 0 0 {name=Mup_p W=24 L=0.5 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 501 100 501 55 {}
C {devices/lab_pin.sym} 501 55 0 0 {name=l5 sig_type=std_logic lab=n}
N 461 130 421 130 {}
C {devices/lab_pin.sym} 421 130 0 0 {name=l6 sig_type=std_logic lab=highb}
N 501 160 501 205 {}
C {devices/lab_pin.sym} 501 205 0 0 {name=l7 sig_type=std_logic lab=vp}
N 501 130 536 175 {}
C {devices/lab_pin.sym} 536 175 0 1 {name=l8 sig_type=std_logic lab=vp}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 816 130 0 0 {name=Mdn_n W=12 L=0.5 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 836 100 836 55 {}
C {devices/lab_pin.sym} 836 55 0 0 {name=l9 sig_type=std_logic lab=vn}
N 796 130 756 130 {}
C {devices/lab_pin.sym} 756 130 0 0 {name=l10 sig_type=std_logic lab=low}
N 836 160 836 205 {}
C {devices/lab_pin.sym} 836 205 0 0 {name=l11 sig_type=std_logic lab=n}
N 836 130 871 175 {}
C {devices/lab_pin.sym} 871 175 0 1 {name=l12 sig_type=std_logic lab=vn}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 1151 130 0 0 {name=Mdn_p W=24 L=0.5 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 1171 100 1171 55 {}
C {devices/lab_pin.sym} 1171 55 0 0 {name=l13 sig_type=std_logic lab=n}
N 1131 130 1091 130 {}
C {devices/lab_pin.sym} 1091 130 0 0 {name=l14 sig_type=std_logic lab=lowb}
N 1171 160 1171 205 {}
C {devices/lab_pin.sym} 1171 205 0 0 {name=l15 sig_type=std_logic lab=vn}
N 1171 130 1206 175 {}
C {devices/lab_pin.sym} 1206 175 0 1 {name=l16 sig_type=std_logic lab=vp}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 1486 130 0 0 {name=Mz_n W=12 L=0.5 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 1506 100 1506 55 {}
C {devices/lab_pin.sym} 1506 55 0 0 {name=l17 sig_type=std_logic lab=vc}
N 1466 130 1426 130 {}
C {devices/lab_pin.sym} 1426 130 0 0 {name=l18 sig_type=std_logic lab=zero}
N 1506 160 1506 205 {}
C {devices/lab_pin.sym} 1506 205 0 0 {name=l19 sig_type=std_logic lab=n}
N 1506 130 1541 175 {}
C {devices/lab_pin.sym} 1541 175 0 1 {name=l20 sig_type=std_logic lab=vn}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 146 340 0 0 {name=Mz_p W=24 L=0.5 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 166 310 166 265 {}
C {devices/lab_pin.sym} 166 265 0 0 {name=l21 sig_type=std_logic lab=n}
N 126 340 86 340 {}
C {devices/lab_pin.sym} 86 340 0 0 {name=l22 sig_type=std_logic lab=zerob}
N 166 370 166 415 {}
C {devices/lab_pin.sym} 166 415 0 0 {name=l23 sig_type=std_logic lab=vc}
N 166 340 201 385 {}
C {devices/lab_pin.sym} 201 385 0 1 {name=l24 sig_type=std_logic lab=vp}
C {sky130_fd_pr/res_xhigh_po_1p41.sym} 481 340 0 0 {name=Rr1 W=1.41 L=5 nf=1 mult=1 model=res_xhigh_po_1p41 spiceprefix=X}
N 481 370 481 415 {}
C {devices/lab_pin.sym} 481 415 0 0 {name=l25 sig_type=std_logic lab=n}
N 481 310 481 265 {}
C {devices/lab_pin.sym} 481 265 0 0 {name=l26 sig_type=std_logic lab=mid}
N 461 340 421 340 {}
C {devices/lab_pin.sym} 421 340 0 0 {name=l27 sig_type=std_logic lab=vn}
C {sky130_fd_pr/res_xhigh_po_1p41.sym} 816 340 0 0 {name=Rr2 W=1.41 L=5 nf=1 mult=1 model=res_xhigh_po_1p41 spiceprefix=X}
N 816 370 816 415 {}
C {devices/lab_pin.sym} 816 415 0 0 {name=l28 sig_type=std_logic lab=mid}
N 816 310 816 265 {}
C {devices/lab_pin.sym} 816 265 0 0 {name=l29 sig_type=std_logic lab=out}
N 796 340 756 340 {}
C {devices/lab_pin.sym} 756 340 0 0 {name=l30 sig_type=std_logic lab=vn}
C {sky130_fd_pr/cap_mim_m3_1.sym} 1151 340 0 0 {name=Cc1 W=20 L=20 nf=1 mult=1 model=cap_mim_m3_1 spiceprefix=X}
N 1151 310 1151 265 {}
C {devices/lab_pin.sym} 1151 265 0 0 {name=l31 sig_type=std_logic lab=mid}
N 1151 370 1151 415 {}
C {devices/lab_pin.sym} 1151 415 0 0 {name=l32 sig_type=std_logic lab=vn}
C {sky130_fd_pr/cap_mim_m3_1.sym} 1486 340 0 0 {name=Cc2 W=20 L=20 nf=1 mult=1 model=cap_mim_m3_1 spiceprefix=X}
N 1486 310 1486 265 {}
C {devices/lab_pin.sym} 1486 265 0 0 {name=l33 sig_type=std_logic lab=out}
N 1486 370 1486 415 {}
C {devices/lab_pin.sym} 1486 415 0 0 {name=l34 sig_type=std_logic lab=vn}
