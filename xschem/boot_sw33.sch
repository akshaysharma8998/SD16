v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {SKY130A   /   SD16 PRO} 30 -100 0 0 0.5 0.5 {layer=4}
T {Bootstrapped input sampling switch} 30 -46 0 0 0.65 0.65 {layer=7}
L 4 30 14 1005 14 {}
C {devices/iopin.sym} 65 35 0 0 {name=P0 lab=in}
C {devices/iopin.sym} 170 35 0 0 {name=P1 lab=out}
C {devices/iopin.sym} 275 35 0 0 {name=P2 lab=clk}
C {devices/iopin.sym} 380 35 0 0 {name=P3 lab=clkb}
C {devices/iopin.sym} 485 35 0 0 {name=P4 lab=vp}
C {devices/iopin.sym} 590 35 0 0 {name=P5 lab=vn}
C {sky130_fd_pr/cap_mim_m3_1.sym} 146 130 0 0 {name=Ccboot W=12 L=12 nf=1 mult=1 model=cap_mim_m3_1 spiceprefix=X}
N 146 100 146 55 {}
C {devices/lab_pin.sym} 146 55 0 0 {name=l1 sig_type=std_logic lab=ctop}
N 146 160 146 205 {}
C {devices/lab_pin.sym} 146 205 0 0 {name=l2 sig_type=std_logic lab=cbot}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 481 130 0 0 {name=Mchg W=6 L=0.5 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 501 100 501 55 {}
C {devices/lab_pin.sym} 501 55 0 0 {name=l3 sig_type=std_logic lab=ctop}
N 461 130 421 130 {}
C {devices/lab_pin.sym} 421 130 0 0 {name=l4 sig_type=std_logic lab=ngate}
N 501 160 501 205 {}
C {devices/lab_pin.sym} 501 205 0 0 {name=l5 sig_type=std_logic lab=vp}
N 501 130 536 175 {}
C {devices/lab_pin.sym} 536 175 0 1 {name=l6 sig_type=std_logic lab=ctop}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 816 130 0 0 {name=Mdis W=6 L=0.5 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 836 100 836 55 {}
C {devices/lab_pin.sym} 836 55 0 0 {name=l7 sig_type=std_logic lab=cbot}
N 796 130 756 130 {}
C {devices/lab_pin.sym} 756 130 0 0 {name=l8 sig_type=std_logic lab=clkb}
N 836 160 836 205 {}
C {devices/lab_pin.sym} 836 205 0 0 {name=l9 sig_type=std_logic lab=vn}
N 836 130 871 175 {}
C {devices/lab_pin.sym} 871 175 0 1 {name=l10 sig_type=std_logic lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 146 340 0 0 {name=Moff W=6 L=0.5 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 166 310 166 265 {}
C {devices/lab_pin.sym} 166 265 0 0 {name=l11 sig_type=std_logic lab=ngate}
N 126 340 86 340 {}
C {devices/lab_pin.sym} 86 340 0 0 {name=l12 sig_type=std_logic lab=clkb}
N 166 370 166 415 {}
C {devices/lab_pin.sym} 166 415 0 0 {name=l13 sig_type=std_logic lab=vn}
N 166 340 201 385 {}
C {devices/lab_pin.sym} 201 385 0 1 {name=l14 sig_type=std_logic lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 481 340 0 0 {name=Mbot W=8 L=0.5 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 501 310 501 265 {}
C {devices/lab_pin.sym} 501 265 0 0 {name=l15 sig_type=std_logic lab=in}
N 461 340 421 340 {}
C {devices/lab_pin.sym} 421 340 0 0 {name=l16 sig_type=std_logic lab=ngate}
N 501 370 501 415 {}
C {devices/lab_pin.sym} 501 415 0 0 {name=l17 sig_type=std_logic lab=cbot}
N 501 340 536 385 {}
C {devices/lab_pin.sym} 536 385 0 1 {name=l18 sig_type=std_logic lab=vn}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 816 340 0 0 {name=Mpass W=8 L=0.5 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 836 310 836 265 {}
C {devices/lab_pin.sym} 836 265 0 0 {name=l19 sig_type=std_logic lab=ctop}
N 796 340 756 340 {}
C {devices/lab_pin.sym} 756 340 0 0 {name=l20 sig_type=std_logic lab=gpass}
N 836 370 836 415 {}
C {devices/lab_pin.sym} 836 415 0 0 {name=l21 sig_type=std_logic lab=ngate}
N 836 340 871 385 {}
C {devices/lab_pin.sym} 871 385 0 1 {name=l22 sig_type=std_logic lab=ctop}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 146 550 0 0 {name=Mgdn W=4 L=0.5 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 166 520 166 475 {}
C {devices/lab_pin.sym} 166 475 0 0 {name=l23 sig_type=std_logic lab=gpass}
N 126 550 86 550 {}
C {devices/lab_pin.sym} 86 550 0 0 {name=l24 sig_type=std_logic lab=clk}
N 166 580 166 625 {}
C {devices/lab_pin.sym} 166 625 0 0 {name=l25 sig_type=std_logic lab=vn}
N 166 550 201 595 {}
C {devices/lab_pin.sym} 201 595 0 1 {name=l26 sig_type=std_logic lab=vn}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 481 550 0 0 {name=Mgup W=4 L=0.5 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 501 520 501 475 {}
C {devices/lab_pin.sym} 501 475 0 0 {name=l27 sig_type=std_logic lab=ctop}
N 461 550 421 550 {}
C {devices/lab_pin.sym} 421 550 0 0 {name=l28 sig_type=std_logic lab=ngate}
N 501 580 501 625 {}
C {devices/lab_pin.sym} 501 625 0 0 {name=l29 sig_type=std_logic lab=gpass}
N 501 550 536 595 {}
C {devices/lab_pin.sym} 536 595 0 1 {name=l30 sig_type=std_logic lab=ctop}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 816 550 0 0 {name=Msw W=24 L=0.5 nf=2 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 836 520 836 475 {}
C {devices/lab_pin.sym} 836 475 0 0 {name=l31 sig_type=std_logic lab=in}
N 796 550 756 550 {}
C {devices/lab_pin.sym} 756 550 0 0 {name=l32 sig_type=std_logic lab=ngate}
N 836 580 836 625 {}
C {devices/lab_pin.sym} 836 625 0 0 {name=l33 sig_type=std_logic lab=out}
N 836 550 871 595 {}
C {devices/lab_pin.sym} 871 595 0 1 {name=l34 sig_type=std_logic lab=vn}
