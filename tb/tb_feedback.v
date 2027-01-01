`timescale 1ns/1ps
module tb_feedback;
    reg clk=0,reset_n=0,take=0,hi=0,lo=0;
    wire [1:0] mask,code;
    wire invalid;
    integer i,balance=0;
    reg [15:0] seq=16'h31f7;
    adc_feedback dut(clk,reset_n,take,hi,lo,code,mask,invalid);
    always #3.125 clk=~clk;
    initial begin
        repeat(4) @(negedge clk);
        reset_n=1;
        for(i=0;i<8192;i=i+1) begin
            seq={seq[14:0],seq[15]^seq[13]^seq[12]^seq[10]};
            {take,hi,lo}=seq[2:0];
            #1;
            if(invalid!==(hi&lo)) begin $display("FAIL illegal pair"); $finish; end
            case({hi,lo})
                2'b10: if(code!==1 || mask!==3) begin $display("FAIL positive"); $finish; end
                2'b01: if(code!==3 || mask!==0) begin $display("FAIL negative"); $finish; end
                default: begin
                    if(code!==0 || mask!==(balance==0 ? 2'b01 : 2'b10)) begin
                        $display("FAIL midscale rotation"); $finish;
                    end
                    if(take) balance=balance+(mask[0]?1:-1);
                end
            endcase
            @(negedge clk);
        end
        $display("PASS feedback 8192 vectors");
        $finish;
    end
endmodule
