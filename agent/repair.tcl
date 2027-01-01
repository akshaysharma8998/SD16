# Independent trial from the same post-CTS database. Never modify the source ODB.
set sc sky130_fd_sc_hd
read_liberty $::env(PDK_ROOT)/sky130A/libs.ref/$sc/lib/${sc}__tt_025C_1v80.lib.gz
read_db $::env(BASE).odb
read_sdc $::env(BASE).sdc
set_propagated_clock [all_clocks]
set_wire_rc -signal -layer met2
set_wire_rc -clock -layer met3
estimate_parasitics -placement
repair_design -max_wire_length $::env(WIRE) -cap_margin $::env(MARGIN) -slew_margin $::env(MARGIN)
detailed_placement
estimate_parasitics -placement
puts "CANDIDATE"
report_design_area
report_worst_slack -max -digits 5
report_worst_slack -min -digits 5
report_power -digits 6
exit
