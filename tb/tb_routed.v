// Functional comparison uses only public ports so a flattened layout netlist works.
`timescale 1ns/1ps
module tb_routed;
    reg clk=0, rst_n=0, cs=1, sclk=0, mosi=0;
    reg [15:0] pcm=0;
    reg pcm_v=0;
    reg [1:0] adc=0;
    wire [15:0] y;
    wire [1:0] symbol;
    wire valid, sv, miso, oe, pa, pd, rtz;
    sd16_pro_dig_top dut(.clk(clk),.rst_n(rst_n),.spi_cs_n(cs),
        .spi_sclk(sclk),.spi_mosi(mosi),.spi_miso(miso),.spi_miso_oe(oe),
        .adc_sym_in(adc),.adc_pcm_out(y),.adc_pcm_valid(valid),
        .dac_pcm_in(pcm),.dac_pcm_valid(pcm_v),.dac_sym_out(symbol),
        .dac_sym_valid(sv),.pd_adc(pa),.pd_dac(pd),.rtz_en(rtz));
    always #3.125 clk=~clk;
    integer fd,k,cycles=0,results=0;
    reg [8*256-1:0] filename;
    wire [24:0] observed={y,symbol,valid,sv,miso,oe,pa,pd,rtz};
    // Sample away from sequential updates. This test has no SDF delays.
    always @(posedge clk) begin
        #2;
        if(rst_n) begin
            if(^observed===1'bx) begin
                $display("Unknown output on cycle %d",cycles);
                $finish;
            end
            $fdisplay(fd,"%h",observed);
            cycles=cycles+1;
            if(valid) results=results+1;
        end
    end
    task frame;
        input [23:0] word;
        integer i;
        begin
            cs=0;
            repeat(6) @(negedge clk);
            for(i=23;i>=0;i=i-1) begin
                mosi=word[i];
                repeat(8) @(negedge clk);
                sclk=1;
                repeat(8) @(negedge clk);
                sclk=0;
            end
            repeat(6) @(negedge clk); cs=1;
            repeat(6) @(negedge clk);
        end
    endtask
    initial begin
        if(!$value$plusargs("out=%s",filename)) $finish;
        fd=$fopen(filename,"w");
        if(!fd) $finish;
        repeat(5) @(negedge clk); rst_n=1;
        frame(24'h050000);
        frame(24'h81000b);
        frame(24'h825830);
        frame(24'h800039);
        for(k=0;k<2200;k=k+1) begin
            pcm_v=k%5!=0;
            pcm=((k*37)%38400)-19200;
            @(negedge clk);
        end
        frame(24'h830701);
        frame(24'h8000ff);
        repeat(1200) @(negedge clk);
        frame(24'h800013);
        for(k=0;k<1800;k=k+1) begin
            adc=(k%7<4)?1:3;
            @(negedge clk);
        end
        frame(24'h040000);
        frame(24'h800000);
        rst_n=0; repeat(5) @(negedge clk); rst_n=1;
        frame(24'h000000);
        $fclose(fd);
        if(results>=45) $display("PASS routed stimulus %0d clocks %0d samples",cycles,results);
        $finish;
    end
endmodule
