v {xschem version=3.4.7 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {SKY130A   /   SD16 PRO} 30 -100 0 0 0.5 0.5 {layer=4}
T {Folded cascode    /    Double-cascode OTA} 30 -46 0 0 0.65 0.65 {layer=7}
L 4 30 14 1675 14 {}
C {devices/iopin.sym} 65 35 0 0 {name=P0 lab=ip}
C {devices/iopin.sym} 170 35 0 0 {name=P1 lab=im}
C {devices/iopin.sym} 275 35 0 0 {name=P2 lab=op}
C {devices/iopin.sym} 380 35 0 0 {name=P3 lab=om}
C {devices/iopin.sym} 485 35 0 0 {name=P4 lab=bp}
C {devices/iopin.sym} 590 35 0 0 {name=P5 lab=bpc}
C {devices/iopin.sym} 695 35 0 0 {name=P6 lab=bn}
C {devices/iopin.sym} 800 35 0 0 {name=P7 lab=bnc}
C {devices/iopin.sym} 905 35 0 0 {name=P8 lab=gp}
C {devices/iopin.sym} 1010 35 0 0 {name=P9 lab=gn}
C {devices/iopin.sym} 1115 35 0 0 {name=P10 lab=tail}
C {devices/iopin.sym} 1220 35 0 0 {name=P11 lab=vp}
C {devices/iopin.sym} 1325 35 0 0 {name=P12 lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 146 130 0 0 {name=Mt W=30 L=1 nf=2 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 166 100 166 55 {}
C {devices/lab_pin.sym} 166 55 0 0 {name=l1 sig_type=std_logic lab=nt}
N 126 130 86 130 {}
C {devices/lab_pin.sym} 86 130 0 0 {name=l2 sig_type=std_logic lab=tail}
N 166 160 166 205 {}
C {devices/lab_pin.sym} 166 205 0 0 {name=l3 sig_type=std_logic lab=vn}
N 166 130 201 175 {}
C {devices/lab_pin.sym} 201 175 0 1 {name=l4 sig_type=std_logic lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 481 130 0 0 {name=Min1 W=20 L=0.5 nf=4 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 501 100 501 55 {}
C {devices/lab_pin.sym} 501 55 0 0 {name=l5 sig_type=std_logic lab=np}
N 461 130 421 130 {}
C {devices/lab_pin.sym} 421 130 0 0 {name=l6 sig_type=std_logic lab=ip}
N 501 160 501 205 {}
C {devices/lab_pin.sym} 501 205 0 0 {name=l7 sig_type=std_logic lab=nt}
N 501 130 536 175 {}
C {devices/lab_pin.sym} 536 175 0 1 {name=l8 sig_type=std_logic lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 816 130 0 0 {name=Min2 W=20 L=0.5 nf=4 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 836 100 836 55 {}
C {devices/lab_pin.sym} 836 55 0 0 {name=l9 sig_type=std_logic lab=nm}
N 796 130 756 130 {}
C {devices/lab_pin.sym} 756 130 0 0 {name=l10 sig_type=std_logic lab=im}
N 836 160 836 205 {}
C {devices/lab_pin.sym} 836 205 0 0 {name=l11 sig_type=std_logic lab=nt}
N 836 130 871 175 {}
C {devices/lab_pin.sym} 871 175 0 1 {name=l12 sig_type=std_logic lab=vn}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 1151 130 0 0 {name=Mps1 W=100 L=1 nf=5 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 1171 100 1171 55 {}
C {devices/lab_pin.sym} 1171 55 0 0 {name=l13 sig_type=std_logic lab=vp}
N 1131 130 1091 130 {}
C {devices/lab_pin.sym} 1091 130 0 0 {name=l14 sig_type=std_logic lab=bp}
N 1171 160 1171 205 {}
C {devices/lab_pin.sym} 1171 205 0 0 {name=l15 sig_type=std_logic lab=np}
N 1171 130 1206 175 {}
C {devices/lab_pin.sym} 1206 175 0 1 {name=l16 sig_type=std_logic lab=vp}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 1486 130 0 0 {name=Mps2 W=100 L=1 nf=5 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 1506 100 1506 55 {}
C {devices/lab_pin.sym} 1506 55 0 0 {name=l17 sig_type=std_logic lab=vp}
N 1466 130 1426 130 {}
C {devices/lab_pin.sym} 1426 130 0 0 {name=l18 sig_type=std_logic lab=bp}
N 1506 160 1506 205 {}
C {devices/lab_pin.sym} 1506 205 0 0 {name=l19 sig_type=std_logic lab=nm}
N 1506 130 1541 175 {}
C {devices/lab_pin.sym} 1541 175 0 1 {name=l20 sig_type=std_logic lab=vp}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 146 340 0 0 {name=Mpx1 W=40 L=0.50 nf=4 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 166 310 166 265 {}
C {devices/lab_pin.sym} 166 265 0 0 {name=l21 sig_type=std_logic lab=px1}
N 126 340 86 340 {}
C {devices/lab_pin.sym} 86 340 0 0 {name=l22 sig_type=std_logic lab=gp}
N 166 370 166 415 {}
C {devices/lab_pin.sym} 166 415 0 0 {name=l23 sig_type=std_logic lab=om}
N 166 340 201 385 {}
C {devices/lab_pin.sym} 201 385 0 1 {name=l24 sig_type=std_logic lab=vp}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 481 340 0 0 {name=Mpc1 W=40 L=0.5 nf=4 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 501 310 501 265 {}
C {devices/lab_pin.sym} 501 265 0 0 {name=l25 sig_type=std_logic lab=np}
N 461 340 421 340 {}
C {devices/lab_pin.sym} 421 340 0 0 {name=l26 sig_type=std_logic lab=bpc}
N 501 370 501 415 {}
C {devices/lab_pin.sym} 501 415 0 0 {name=l27 sig_type=std_logic lab=px1}
N 501 340 536 385 {}
C {devices/lab_pin.sym} 536 385 0 1 {name=l28 sig_type=std_logic lab=vp}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 816 340 0 0 {name=Mpx2 W=40 L=0.50 nf=4 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 836 310 836 265 {}
C {devices/lab_pin.sym} 836 265 0 0 {name=l29 sig_type=std_logic lab=px2}
N 796 340 756 340 {}
C {devices/lab_pin.sym} 756 340 0 0 {name=l30 sig_type=std_logic lab=gp}
N 836 370 836 415 {}
C {devices/lab_pin.sym} 836 415 0 0 {name=l31 sig_type=std_logic lab=op}
N 836 340 871 385 {}
C {devices/lab_pin.sym} 871 385 0 1 {name=l32 sig_type=std_logic lab=vp}
C {sky130_fd_pr/pfet_g5v0d10v5.sym} 1151 340 0 0 {name=Mpc2 W=40 L=0.5 nf=4 mult=1 model=pfet_g5v0d10v5 spiceprefix=X}
N 1171 310 1171 265 {}
C {devices/lab_pin.sym} 1171 265 0 0 {name=l33 sig_type=std_logic lab=nm}
N 1131 340 1091 340 {}
C {devices/lab_pin.sym} 1091 340 0 0 {name=l34 sig_type=std_logic lab=bpc}
N 1171 370 1171 415 {}
C {devices/lab_pin.sym} 1171 415 0 0 {name=l35 sig_type=std_logic lab=px2}
N 1171 340 1206 385 {}
C {devices/lab_pin.sym} 1206 385 0 1 {name=l36 sig_type=std_logic lab=vp}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 1486 340 0 0 {name=Mnx1 W=20 L=0.50 nf=2 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 1506 310 1506 265 {}
C {devices/lab_pin.sym} 1506 265 0 0 {name=l37 sig_type=std_logic lab=om}
N 1466 340 1426 340 {}
C {devices/lab_pin.sym} 1426 340 0 0 {name=l38 sig_type=std_logic lab=gn}
N 1506 370 1506 415 {}
C {devices/lab_pin.sym} 1506 415 0 0 {name=l39 sig_type=std_logic lab=nx1}
N 1506 340 1541 385 {}
C {devices/lab_pin.sym} 1541 385 0 1 {name=l40 sig_type=std_logic lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 146 550 0 0 {name=Mnc1 W=20 L=0.5 nf=2 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 166 520 166 475 {}
C {devices/lab_pin.sym} 166 475 0 0 {name=l41 sig_type=std_logic lab=nx1}
N 126 550 86 550 {}
C {devices/lab_pin.sym} 86 550 0 0 {name=l42 sig_type=std_logic lab=bnc}
N 166 580 166 625 {}
C {devices/lab_pin.sym} 166 625 0 0 {name=l43 sig_type=std_logic lab=nn1}
N 166 550 201 595 {}
C {devices/lab_pin.sym} 201 595 0 1 {name=l44 sig_type=std_logic lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 481 550 0 0 {name=Mnx2 W=20 L=0.50 nf=2 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 501 520 501 475 {}
C {devices/lab_pin.sym} 501 475 0 0 {name=l45 sig_type=std_logic lab=op}
N 461 550 421 550 {}
C {devices/lab_pin.sym} 421 550 0 0 {name=l46 sig_type=std_logic lab=gn}
N 501 580 501 625 {}
C {devices/lab_pin.sym} 501 625 0 0 {name=l47 sig_type=std_logic lab=nx2}
N 501 550 536 595 {}
C {devices/lab_pin.sym} 536 595 0 1 {name=l48 sig_type=std_logic lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 816 550 0 0 {name=Mnc2 W=20 L=0.5 nf=2 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 836 520 836 475 {}
C {devices/lab_pin.sym} 836 475 0 0 {name=l49 sig_type=std_logic lab=nx2}
N 796 550 756 550 {}
C {devices/lab_pin.sym} 756 550 0 0 {name=l50 sig_type=std_logic lab=bnc}
N 836 580 836 625 {}
C {devices/lab_pin.sym} 836 625 0 0 {name=l51 sig_type=std_logic lab=nn2}
N 836 550 871 595 {}
C {devices/lab_pin.sym} 871 595 0 1 {name=l52 sig_type=std_logic lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 1151 550 0 0 {name=Mns1 W=20 L=1 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 1171 520 1171 475 {}
C {devices/lab_pin.sym} 1171 475 0 0 {name=l53 sig_type=std_logic lab=nn1}
N 1131 550 1091 550 {}
C {devices/lab_pin.sym} 1091 550 0 0 {name=l54 sig_type=std_logic lab=bn}
N 1171 580 1171 625 {}
C {devices/lab_pin.sym} 1171 625 0 0 {name=l55 sig_type=std_logic lab=vn}
N 1171 550 1206 595 {}
C {devices/lab_pin.sym} 1206 595 0 1 {name=l56 sig_type=std_logic lab=vn}
C {sky130_fd_pr/nfet_g5v0d10v5.sym} 1486 550 0 0 {name=Mns2 W=20 L=1 nf=1 mult=1 model=nfet_g5v0d10v5 spiceprefix=X}
N 1506 520 1506 475 {}
C {devices/lab_pin.sym} 1506 475 0 0 {name=l57 sig_type=std_logic lab=nn2}
N 1466 550 1426 550 {}
C {devices/lab_pin.sym} 1426 550 0 0 {name=l58 sig_type=std_logic lab=bn}
N 1506 580 1506 625 {}
C {devices/lab_pin.sym} 1506 625 0 0 {name=l59 sig_type=std_logic lab=vn}
N 1506 550 1541 595 {}
C {devices/lab_pin.sym} 1541 595 0 1 {name=l60 sig_type=std_logic lab=vn}
