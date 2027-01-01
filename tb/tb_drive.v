// Capture real CIFF codes for the RTZ driver transient.
`timescale 1ns/1ps
module tb_drive;
    reg clk=0,rst_n=0;
    reg signed [15:0] pcm=0;
    wire signed [1:0] sym;
    wire valid,sat;
    integer i,f;
    dac_mod_ciff3 dut(clk,rst_n,1'b1,1'b1,pcm,1'b1,sym,valid,sat);
    always #3.125 clk=~clk;
    initial begin
        f=$fopen("build/sim/drive.txt","w");
        repeat(3) @(negedge clk);
        rst_n=1;
        for(i=0;i<259;i=i+1) begin
            pcm=(i<128) ? 16'sd16384 : -16'sd16384;
            @(negedge clk);
            if(sat) $finish;
            if(valid) $fdisplay(f,"%0d",sym);
        end
        $fclose(f);
        $finish;
    end
endmodule
