v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {SKY130A   /   SD16 PRO} 30 -100 0 0 0.5 0.5 {layer=4}
T {Dynamic comparator    /    NAND latch} 30 -46 0 0 0.65 0.65 {layer=7}
L 4 30 14 1675 14 {}
C {devices/iopin.sym} 65 35 0 0 {name=P0 lab=ip}
C {devices/iopin.sym} 170 35 0 0 {name=P1 lab=im}
C {devices/iopin.sym} 275 35 0 0 {name=P2 lab=clk}
C {devices/iopin.sym} 380 35 0 0 {name=P3 lab=q}
C {devices/iopin.sym} 485 35 0 0 {name=P4 lab=qb}
C {devices/iopin.sym} 590 35 0 0 {name=P5 lab=vp}
C {devices/iopin.sym} 695 35 0 0 {name=P6 lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 146 130 0 0 {name=Mt W=15 L=0.5 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 166 100 166 55 {}
C {devices/lab_pin.sym} 166 55 0 0 {name=l1 sig_type=std_logic lab=tail}
N 126 130 86 130 {}
C {devices/lab_pin.sym} 86 130 0 0 {name=l2 sig_type=std_logic lab=clk}
N 166 160 166 205 {}
C {devices/lab_pin.sym} 166 205 0 0 {name=l3 sig_type=std_logic lab=vn}
N 166 130 201 175 {}
C {devices/lab_pin.sym} 201 175 0 1 {name=l4 sig_type=std_logic lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 481 130 0 0 {name=Mi1 W=10 L=0.5 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 501 100 501 55 {}
C {devices/lab_pin.sym} 501 55 0 0 {name=l5 sig_type=std_logic lab=ap}
N 461 130 421 130 {}
C {devices/lab_pin.sym} 421 130 0 0 {name=l6 sig_type=std_logic lab=ip}
N 501 160 501 205 {}
C {devices/lab_pin.sym} 501 205 0 0 {name=l7 sig_type=std_logic lab=tail}
N 501 130 536 175 {}
C {devices/lab_pin.sym} 536 175 0 1 {name=l8 sig_type=std_logic lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 816 130 0 0 {name=Mi2 W=10 L=0.5 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 836 100 836 55 {}
C {devices/lab_pin.sym} 836 55 0 0 {name=l9 sig_type=std_logic lab=am}
N 796 130 756 130 {}
C {devices/lab_pin.sym} 756 130 0 0 {name=l10 sig_type=std_logic lab=im}
N 836 160 836 205 {}
C {devices/lab_pin.sym} 836 205 0 0 {name=l11 sig_type=std_logic lab=tail}
N 836 130 871 175 {}
C {devices/lab_pin.sym} 871 175 0 1 {name=l12 sig_type=std_logic lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 1151 130 0 0 {name=Ml1 W=5 L=0.5 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 1171 100 1171 55 {}
C {devices/lab_pin.sym} 1171 55 0 0 {name=l13 sig_type=std_logic lab=sp}
N 1131 130 1091 130 {}
C {devices/lab_pin.sym} 1091 130 0 0 {name=l14 sig_type=std_logic lab=sm}
N 1171 160 1171 205 {}
C {devices/lab_pin.sym} 1171 205 0 0 {name=l15 sig_type=std_logic lab=ap}
N 1171 130 1206 175 {}
C {devices/lab_pin.sym} 1206 175 0 1 {name=l16 sig_type=std_logic lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 1486 130 0 0 {name=Ml2 W=5 L=0.5 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 1506 100 1506 55 {}
C {devices/lab_pin.sym} 1506 55 0 0 {name=l17 sig_type=std_logic lab=sm}
N 1466 130 1426 130 {}
C {devices/lab_pin.sym} 1426 130 0 0 {name=l18 sig_type=std_logic lab=sp}
N 1506 160 1506 205 {}
C {devices/lab_pin.sym} 1506 205 0 0 {name=l19 sig_type=std_logic lab=am}
N 1506 130 1541 175 {}
C {devices/lab_pin.sym} 1541 175 0 1 {name=l20 sig_type=std_logic lab=vn}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 146 340 0 0 {name=Mf1 W=5 L=0.5 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 166 310 166 265 {}
C {devices/lab_pin.sym} 166 265 0 0 {name=l21 sig_type=std_logic lab=vp}
N 126 340 86 340 {}
C {devices/lab_pin.sym} 86 340 0 0 {name=l22 sig_type=std_logic lab=sm}
N 166 370 166 415 {}
C {devices/lab_pin.sym} 166 415 0 0 {name=l23 sig_type=std_logic lab=sp}
N 166 340 201 385 {}
C {devices/lab_pin.sym} 201 385 0 1 {name=l24 sig_type=std_logic lab=vp}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 481 340 0 0 {name=Mf2 W=5 L=0.5 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 501 310 501 265 {}
C {devices/lab_pin.sym} 501 265 0 0 {name=l25 sig_type=std_logic lab=vp}
N 461 340 421 340 {}
C {devices/lab_pin.sym} 421 340 0 0 {name=l26 sig_type=std_logic lab=sp}
N 501 370 501 415 {}
C {devices/lab_pin.sym} 501 415 0 0 {name=l27 sig_type=std_logic lab=sm}
N 501 340 536 385 {}
C {devices/lab_pin.sym} 536 385 0 1 {name=l28 sig_type=std_logic lab=vp}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 816 340 0 0 {name=Mr1 W=5 L=0.5 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 836 310 836 265 {}
C {devices/lab_pin.sym} 836 265 0 0 {name=l29 sig_type=std_logic lab=vp}
N 796 340 756 340 {}
C {devices/lab_pin.sym} 756 340 0 0 {name=l30 sig_type=std_logic lab=clk}
N 836 370 836 415 {}
C {devices/lab_pin.sym} 836 415 0 0 {name=l31 sig_type=std_logic lab=sp}
N 836 340 871 385 {}
C {devices/lab_pin.sym} 871 385 0 1 {name=l32 sig_type=std_logic lab=vp}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 1151 340 0 0 {name=Mr2 W=5 L=0.5 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 1171 310 1171 265 {}
C {devices/lab_pin.sym} 1171 265 0 0 {name=l33 sig_type=std_logic lab=vp}
N 1131 340 1091 340 {}
C {devices/lab_pin.sym} 1091 340 0 0 {name=l34 sig_type=std_logic lab=clk}
N 1171 370 1171 415 {}
C {devices/lab_pin.sym} 1171 415 0 0 {name=l35 sig_type=std_logic lab=sm}
N 1171 340 1206 385 {}
C {devices/lab_pin.sym} 1206 385 0 1 {name=l36 sig_type=std_logic lab=vp}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 1486 340 0 0 {name=Mr3 W=5 L=0.5 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 1506 310 1506 265 {}
C {devices/lab_pin.sym} 1506 265 0 0 {name=l37 sig_type=std_logic lab=vp}
N 1466 340 1426 340 {}
C {devices/lab_pin.sym} 1426 340 0 0 {name=l38 sig_type=std_logic lab=clk}
N 1506 370 1506 415 {}
C {devices/lab_pin.sym} 1506 415 0 0 {name=l39 sig_type=std_logic lab=ap}
N 1506 340 1541 385 {}
C {devices/lab_pin.sym} 1541 385 0 1 {name=l40 sig_type=std_logic lab=vp}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 146 550 0 0 {name=Mr4 W=5 L=0.5 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 166 520 166 475 {}
C {devices/lab_pin.sym} 166 475 0 0 {name=l41 sig_type=std_logic lab=vp}
N 126 550 86 550 {}
C {devices/lab_pin.sym} 86 550 0 0 {name=l42 sig_type=std_logic lab=clk}
N 166 580 166 625 {}
C {devices/lab_pin.sym} 166 625 0 0 {name=l43 sig_type=std_logic lab=am}
N 166 550 201 595 {}
C {devices/lab_pin.sym} 201 595 0 1 {name=l44 sig_type=std_logic lab=vp}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 481 550 0 0 {name=Ms_p1 W=3 L=0.5 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 501 520 501 475 {}
C {devices/lab_pin.sym} 501 475 0 0 {name=l45 sig_type=std_logic lab=vp}
N 461 550 421 550 {}
C {devices/lab_pin.sym} 421 550 0 0 {name=l46 sig_type=std_logic lab=sp}
N 501 580 501 625 {}
C {devices/lab_pin.sym} 501 625 0 0 {name=l47 sig_type=std_logic lab=q}
N 501 550 536 595 {}
C {devices/lab_pin.sym} 536 595 0 1 {name=l48 sig_type=std_logic lab=vp}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 816 550 0 0 {name=Ms_p2 W=3 L=0.5 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 836 520 836 475 {}
C {devices/lab_pin.sym} 836 475 0 0 {name=l49 sig_type=std_logic lab=vp}
N 796 550 756 550 {}
C {devices/lab_pin.sym} 756 550 0 0 {name=l50 sig_type=std_logic lab=qb}
N 836 580 836 625 {}
C {devices/lab_pin.sym} 836 625 0 0 {name=l51 sig_type=std_logic lab=q}
N 836 550 871 595 {}
C {devices/lab_pin.sym} 871 595 0 1 {name=l52 sig_type=std_logic lab=vp}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 1151 550 0 0 {name=Ms_n1 W=3 L=0.5 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 1171 520 1171 475 {}
C {devices/lab_pin.sym} 1171 475 0 0 {name=l53 sig_type=std_logic lab=q}
N 1131 550 1091 550 {}
C {devices/lab_pin.sym} 1091 550 0 0 {name=l54 sig_type=std_logic lab=sp}
N 1171 580 1171 625 {}
C {devices/lab_pin.sym} 1171 625 0 0 {name=l55 sig_type=std_logic lab=s_mid}
N 1171 550 1206 595 {}
C {devices/lab_pin.sym} 1206 595 0 1 {name=l56 sig_type=std_logic lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 1486 550 0 0 {name=Ms_n2 W=3 L=0.5 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 1506 520 1506 475 {}
C {devices/lab_pin.sym} 1506 475 0 0 {name=l57 sig_type=std_logic lab=s_mid}
N 1466 550 1426 550 {}
C {devices/lab_pin.sym} 1426 550 0 0 {name=l58 sig_type=std_logic lab=qb}
N 1506 580 1506 625 {}
C {devices/lab_pin.sym} 1506 625 0 0 {name=l59 sig_type=std_logic lab=vn}
N 1506 550 1541 595 {}
C {devices/lab_pin.sym} 1541 595 0 1 {name=l60 sig_type=std_logic lab=vn}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 146 760 0 0 {name=Mb_p1 W=3 L=0.5 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 166 730 166 685 {}
C {devices/lab_pin.sym} 166 685 0 0 {name=l61 sig_type=std_logic lab=vp}
N 126 760 86 760 {}
C {devices/lab_pin.sym} 86 760 0 0 {name=l62 sig_type=std_logic lab=sm}
N 166 790 166 835 {}
C {devices/lab_pin.sym} 166 835 0 0 {name=l63 sig_type=std_logic lab=qb}
N 166 760 201 805 {}
C {devices/lab_pin.sym} 201 805 0 1 {name=l64 sig_type=std_logic lab=vp}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 481 760 0 0 {name=Mb_p2 W=3 L=0.5 nf=1 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 501 730 501 685 {}
C {devices/lab_pin.sym} 501 685 0 0 {name=l65 sig_type=std_logic lab=vp}
N 461 760 421 760 {}
C {devices/lab_pin.sym} 421 760 0 0 {name=l66 sig_type=std_logic lab=q}
N 501 790 501 835 {}
C {devices/lab_pin.sym} 501 835 0 0 {name=l67 sig_type=std_logic lab=qb}
N 501 760 536 805 {}
C {devices/lab_pin.sym} 536 805 0 1 {name=l68 sig_type=std_logic lab=vp}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 816 760 0 0 {name=Mb_n1 W=3 L=0.5 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 836 730 836 685 {}
C {devices/lab_pin.sym} 836 685 0 0 {name=l69 sig_type=std_logic lab=qb}
N 796 760 756 760 {}
C {devices/lab_pin.sym} 756 760 0 0 {name=l70 sig_type=std_logic lab=sm}
N 836 790 836 835 {}
C {devices/lab_pin.sym} 836 835 0 0 {name=l71 sig_type=std_logic lab=b_mid}
N 836 760 871 805 {}
C {devices/lab_pin.sym} 871 805 0 1 {name=l72 sig_type=std_logic lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 1151 760 0 0 {name=Mb_n2 W=3 L=0.5 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 1171 730 1171 685 {}
C {devices/lab_pin.sym} 1171 685 0 0 {name=l73 sig_type=std_logic lab=b_mid}
N 1131 760 1091 760 {}
C {devices/lab_pin.sym} 1091 760 0 0 {name=l74 sig_type=std_logic lab=q}
N 1171 790 1171 835 {}
C {devices/lab_pin.sym} 1171 835 0 0 {name=l75 sig_type=std_logic lab=vn}
N 1171 760 1206 805 {}
C {devices/lab_pin.sym} 1206 805 0 1 {name=l76 sig_type=std_logic lab=vn}
