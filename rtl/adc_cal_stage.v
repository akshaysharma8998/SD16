// Input retains seven fractional bits relative to offset and 16-bit PCM.
// Multiply via a 16-cycle signed shift-add. Saturate after nearest rounding.
module adc_cal_stage (
    input wire clk, rst_n, en,
    input wire signed [25:0] sample,
    input wire valid,
    input wire signed [15:0] offset,
    input wire [15:0] gain,
    output reg signed [15:0] pcm,
    output reg pcm_valid, sat
);
    reg signed [43:0] a, total;
    reg [15:0] b;
    reg [4:0] step;
    wire signed [26:0] delta = {sample[25],sample} - {{4{offset[15]}},offset,7'b0};
    always @(posedge clk) begin
        if(!rst_n || !en) begin
            a<=0; b<=0; total<=0; step<=0; pcm<=0; pcm_valid<=0; sat<=0;
        end else begin
            pcm_valid<=0; sat<=0;
            if(valid) begin
                a<={{17{delta[26]}},delta}; b<=gain;
                total<=44'sd1048576; step<=1;
            end else if(step!=0 && step<17) begin
                if(b[0]) total<=total+a;
                b<=b>>1; a<=a<<<1; step<=step+1'b1;
            end else if(step==17) begin
                step<=0; pcm_valid<=1;
                if(total[43:36]=={8{total[36]}}) pcm<=total[36:21];
                else begin sat<=1; pcm<=total[43] ? 16'h8000 : 16'h7fff; end
            end
        end
    end
endmodule
