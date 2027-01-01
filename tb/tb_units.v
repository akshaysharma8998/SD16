// File-driven tests alongside tb/units.py. Check each valid cycle and the data.
`timescale 1ns/1ps
module tb_units;
    reg clk=0, rst_n=0, en=0, use_fir=0, v=0, dither=0;
    reg [1:0] osr=0;
    reg signed [1:0] code=0;
    reg signed [23:0] x=0;
    reg signed [25:0] cx=0;
    reg signed [15:0] off=0, pcm=0;
    reg [15:0] gain=0;
    wire signed [23:0] dec;
    wire signed [25:0] y;
    wire signed [15:0] z;
    wire signed [1:0] sym;
    wire dv,yv,zv,sat,sv,overload;
    adc_cic_sinc4 cic(clk,rst_n,en,osr,code,dec,dv);
    adc_fir_droop fir(clk,rst_n,en,use_fir,x,v,y,yv);
    adc_cal_stage cal(clk,rst_n,en,cx,v,off,gain,z,zv,sat);
    dac_mod_ciff3 dac(clk,rst_n,en,dither,pcm,v,sym,sv,overload);
    integer f,g,r,cycle;
    always #3.125 clk=~clk;
    initial begin
        f=$fopen("build/sim/input.txt","r");
        g=$fopen("build/sim/output.txt","w");
        if(!f || !g) $finish;
        repeat(3) @(negedge clk); rst_n=1;
        cycle=0;
        while(!$feof(f)) begin
            r=$fscanf(f,"%d %d %d %d %d %d %d %d %d %d %d\n",
                en,osr,code,use_fir,x,cx,v,off,gain,pcm,dither);
            if(r!=11) $finish;
            @(negedge clk);
            $fdisplay(g,"%0d %0d %0d %0d %0d %0d %0d %0d %0d %0d",
                dv,dec,yv,y,zv,z,sat,sv,sym,overload);
            cycle=cycle+1;
        end
        $fclose(g); $fclose(f); $display("Captured %0d cycles",cycle); $finish;
    end
endmodule
