// 5 coherent cycles at 48.828125 kHz over 16384 DAC symbols (HD2/HD3/HD5 in-band), plus warm-up.
`timescale 1ns/1ps
module tb_dac_sine;
    reg clk=0, rst_n=0;
    reg signed [15:0] pcm=0;
    wire signed [1:0] sym;
    wire valid,sat;
    integer i,fd;
    real val;
    dac_mod_ciff3 dut(clk,rst_n,1'b1,1'b1,pcm,1'b1,sym,valid,sat);
    always #3.125 clk=~clk;
    initial begin
        fd=$fopen("build/sim/dac_sine.txt","w");
        repeat (4) @(negedge clk);
        rst_n=1;
        for(i=0;i<16643;i=i+1) begin
            val=18022.0*$sin(6.283185307179586*5*(i-256)/16384.0);
            pcm=$rtoi(val+(val<0 ? -0.5 : 0.5));
            @(negedge clk);
            if(sat!==0 || (i>=3 && valid!==1)) $finish;
            if(valid) $fdisplay(fd,"%0d",sym);
        end
        $fclose(fd);
        $display("PASS sine drive");
        $finish;
    end
endmodule
