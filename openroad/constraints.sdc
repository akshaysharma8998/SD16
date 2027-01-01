# Timing constraints for sd16_pro_dig_top (160 MHz master clock, async SPI)
create_clock [get_ports clk] -name clk -period 6.25
set_clock_uncertainty 0.25 [get_clocks clk]
set_clock_transition 0.15 [get_clocks clk]

set_driving_cell -lib_cell sky130_fd_sc_hd__inv_2 -pin Y [all_inputs]
set_load 0.03344 [all_outputs]
set_max_transition 0.55 [current_design]
set_max_fanout 10 [current_design]

# Synchronous data/control I/Os relative to clk (20% budget = 1.25 ns)
set sync_in [get_ports {rst_n adc_sym_in[*] dac_pcm_in[*] dac_pcm_valid}]
set sync_out [get_ports {adc_pcm_out[*] adc_pcm_valid dac_sym_out[*] dac_sym_valid pd_adc pd_dac rtz_en}]
set_input_delay -clock clk -max 1.25 $sync_in
set_input_delay -clock clk -min 0.25 $sync_in
set_output_delay -clock clk -max 1.25 $sync_out
set_output_delay -clock clk -min -0.10 $sync_out

# Asynchronous SPI interface (oversampled via 2-FF synchronizers in spi_csr_regs)
set async_spi_in [get_ports {spi_cs_n spi_sclk spi_mosi}]
set async_spi_out [get_ports {spi_miso spi_miso_oe}]
set_false_path -from $async_spi_in
set_false_path -to $async_spi_out
