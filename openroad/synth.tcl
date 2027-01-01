# Standalone structural check independent of LibreLane's mapped netlist.
set lib $::env(PDK_ROOT)/$::env(PDK)/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
yosys read_verilog {*}[lsort [glob rtl/*.v]]
yosys hierarchy -check -top sd16_pro_dig_top
yosys proc
yosys select -assert-none {t:$dlatch} {t:$adlatch} {t:$dlatchsr}
yosys check -assert
yosys synth -flatten -top sd16_pro_dig_top
yosys dfflibmap -liberty $lib
yosys abc -liberty $lib -D 6250
yosys clean
yosys select -assert-none {t:$_DLATCH*} {t:$_DFF*} {t:$_SDFF*}
yosys stat -liberty $lib
yosys write_verilog -noattr -noexpr build/synth/digital.v
