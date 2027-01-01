// Icarus and Verilator. All configuration, including loopback, goes over SPI.
`timescale 1ns/1ps
module tb_sd16_pro_loopback;
    reg clk=0, rst_n=0, cs=1, sclk=0, mosi=0;
    reg signed [15:0] pcm=0;
    reg pcm_v=0;
    reg signed [1:0] adc=0;
    wire signed [15:0] y;
    wire signed [1:0] symbol;
    wire valid, sv, miso, oe, pa, pd, rtz;
    sd16_pro_dig_top dut(clk,rst_n,cs,sclk,mosi,miso,oe,adc,y,valid,
                         pcm,pcm_v,symbol,sv,pa,pd,rtz);
    always #3.125 clk=~clk;
    reg [15:0] result;
    integer i, j, k, osr, fd, n, ticks, last, samples, cycles, trim, peak;
    real wave;
    task fail;
        input [8*64-1:0] msg;
        begin $display("FAIL %s at %t",msg,$time); $finish; end
    endtask
    task transfer;
        input [23:0] frame;
        input integer bits;
        integer b;
        begin
            @(negedge clk); cs=0; result=0;
            repeat(6) @(negedge clk);
            if(oe!==1) fail("MISO enable");
            for(b=23;b>=24-bits;b=b-1) begin
                mosi=frame[b]; repeat(8) @(negedge clk);
                sclk=1; result={result[14:0],miso}; repeat(8) @(negedge clk);
                sclk=0;
            end
            repeat(6) @(negedge clk); cs=1;
            repeat(6) @(negedge clk);
            if(oe!==0) fail("MISO release");
        end
    endtask
    task wr;
        input [6:0] addr;
        input [15:0] data;
        begin transfer({1'b1,addr,data},24); end
    endtask
    task rd;
        input [6:0] addr;
        input [15:0] expected;
        begin
            transfer({1'b0,addr,16'b0},24);
            if(result!==expected) begin
                $display("CSR %h read %h want %h",addr,result,expected); fail("readback");
            end
        end
    endtask
    initial begin
        repeat(6) @(negedge clk); rst_n=1;
        rd(0,13); rd(1,0); rd(2,16'h4000); rd(3,1); rd(4,16'h1001); rd(5,16'h5d16);
        wr(5,0); rd(5,16'h5d16); wr(4,16'hffff); rd(4,16'h1001); rd(7,0);
        transfer(24'h800000,19); rd(0,13);
        wr(1,-17); rd(1,-17); wr(1,0); wr(3,16'h4001); rd(3,16'h4001);
        wr(0,16'h03c5); rd(4,16'h1001);
        if(!pa || !pd || !rtz || valid || sv) fail("power controls");
        wr(0,16'h0085); rd(4,16'h1009);
        for(i=0;i<32;i=i+1) begin
            @(negedge clk);
            case(dut.bist.phase)
                64: if(dut.stimulus!==0) fail("sine zero");
                128: if(dut.stimulus!==19661) fail("sine peak");
                192: if(dut.stimulus!==0) fail("sine zero");
                0: if(dut.stimulus!== -16'sd19661) fail("sine trough");
                default: fail("sine step");
            endcase
        end
        wr(3,0);
        for(i=0;i<64;i=i+1) begin
            @(negedge clk);
            if(dut.stimulus!==16'sd16384 && dut.stimulus!== -16'sd16384) fail("PRBS");
        end
        for(j=0;j<4;j=j+1) begin
            osr=64<<j;
            wr(0,0); adc=1; wr(0,1+2*j);
            last=-1; samples=0;
            for(k=0;k<osr*10;k=k+1) begin
                @(negedge clk);
                if(valid) begin
                    if(last>=0 && k-last!=osr) fail("OSR cadence");
                    last=k; samples=samples+1;
                    if(samples>5 && y!==32767) fail("positive saturation");
                end
            end
            if(samples<9) fail("too few samples");
        end
        pcm=32767; pcm_v=1; repeat(10) @(negedge clk); pcm_v=0;
        rd(4,16'h1007);
        wr(0,0); if(!pa || !pd || valid || sv) fail("disabled");
        rst_n=0; repeat(3) @(negedge clk); rst_n=1;
        adc=0; rd(4,16'h1001);
        $display("PASS CSR BIST power reset saturation OSR");
        if(!$test$plusargs("fft")) $finish;
        if(!$value$plusargs("n=%d",n)) n=4096;
        if(!$value$plusargs("cycles=%d",cycles)) cycles=137;
        if(!$value$plusargs("gain=%d",trim)) trim=26211;
        if(!$value$plusargs("peak=%d",peak)) peak=20480;
        wr(0,0); wr(2,trim); wr(0,16'h003d);
        fd=$fopen("build/sim/pcm.txt","w"); if(!fd) fail("open output");
        pcm_v=1; last=-1; samples=0;
        for(ticks=0;ticks<(n+68)*256;ticks=ticks+1) begin
            wave=peak*$sin(6.283185307179586*cycles*ticks/(n*256.0));
            pcm=$rtoi(wave+(wave<0 ? -0.5 : 0.5));
            @(negedge clk);
            if(!sv || symbol===2'b10 || ^symbol===1'bx) fail("invalid symbol");
            if(dut.adc_sticky || dut.dac_sticky) fail("loopback saturation");
            if(valid) begin
                if(last>=0 && ticks-last!=256) fail("loopback cadence");
                last=ticks;
                if(^y===1'bx) fail("X sample");
                if(samples>=64 && samples<n+64) $fdisplay(fd,"%0d",y);
                samples=samples+1;
            end
        end
        if(samples<n+64) fail("incomplete FFT record");
        $fclose(fd); $display("PASS loopback capture"); $finish;
    end
endmodule
