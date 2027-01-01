# Use OpenROAD GUI rendering from the actual routed ODB.
read_db $::env(CHIP_ODB)
gui::fit
save_image $::env(CHIP_PNG) -resolution 0.20
exit
