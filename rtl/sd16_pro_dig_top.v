module sd16_pro_dig_top (
    input wire clk, rst_n,
    input wire spi_cs_n, spi_sclk, spi_mosi,
    output wire spi_miso, spi_miso_oe,
    input wire [1:0] adc_sym_in,
    output wire [15:0] adc_pcm_out,
    output wire adc_pcm_valid,
    input wire [15:0] dac_pcm_in,
    input wire dac_pcm_valid,
    output wire [1:0] dac_sym_out,
    output wire dac_sym_valid, pd_adc, pd_dac, rtz_en
);
    wire [9:0] ctrl;
    wire [15:0] gain, bist_cfg;
    wire signed [15:0] offset, stimulus;
    wire bist_valid, adc_sat, dac_sat;
    reg adc_sticky, dac_sticky;
    // CSR registers the change at commit, avoiding a wide equality tree
    // feeding every datapath reset on every cycle.
    wire ctrl_changed;
    wire run = ctrl[0] && !ctrl_changed;
    wire loopback = ctrl[5];
    wire dac_run = run && (!ctrl[9] || loopback);
    wire adc_run = run && (loopback ? dac_sym_valid : !ctrl[8]);
    wire bist_run = dac_run && ctrl[7];
    wire [15:0] status = {8'h10,4'b0,bist_run,dac_sticky,adc_sticky,run};
    assign pd_adc = !ctrl[0] || ctrl[8];
    assign pd_dac = !ctrl[0] || ctrl[9];
    assign rtz_en = ctrl[6];
    always @(posedge clk) begin
        if(!rst_n) begin
            adc_sticky<=0; dac_sticky<=0;
        end else begin
            adc_sticky<=adc_sticky || adc_sat;
            dac_sticky<=dac_sticky || dac_sat;
        end
    end
    spi_csr_regs csr(clk,rst_n,spi_cs_n,spi_sclk,spi_mosi,spi_miso,spi_miso_oe,
                     status,ctrl,offset,gain,bist_cfg,ctrl_changed);
    bist_gen bist(clk,rst_n,bist_run,bist_cfg[0],bist_cfg[15:8],stimulus,bist_valid);
    dac_mod_ciff3 dac(clk,rst_n,dac_run,ctrl[3],ctrl[7] ? stimulus : dac_pcm_in,
                     ctrl[7] ? bist_valid : dac_pcm_valid,dac_sym_out,dac_sym_valid,dac_sat);
    wire signed [23:0] dec;
    wire signed [25:0] corrected;
    wire dec_valid, fir_valid;
    adc_cic_sinc4 cic(clk,rst_n,adc_run,ctrl[2:1],loopback ? dac_sym_out : adc_sym_in,
                     dec,dec_valid);
    adc_fir_droop fir(clk,rst_n,adc_run,ctrl[4],dec,dec_valid,corrected,fir_valid);
    adc_cal_stage cal(clk,rst_n,adc_run,corrected,fir_valid,offset,gain,
                      adc_pcm_out,adc_pcm_valid,adc_sat);
endmodule
