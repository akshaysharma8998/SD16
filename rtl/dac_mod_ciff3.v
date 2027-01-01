// CIFF in feedforward coordinates. One input code equals 8000 state units.
// s1=c1*x1+c2*x2+c3*x3, s2=c2*b2*x1+c3*b3*x2, s3=c3*b3*b2*x1.
// The resulting exact input gains are 6000/8000, 2250/8000 and 567/8000.
module dac_mod_ciff3 (
    input wire clk, rst_n, en, dither_en,
    input wire signed [15:0] pcm,
    input wire pcm_valid,
    output reg signed [1:0] sym,
    output reg sym_valid, sat
);
    localparam signed [31:0] TH=86507520; // 0.33 * 32768 * 8000
    localparam signed [31:0] K1=196608000, K2=73728000, K3=18579456;
    reg signed [15:0] held;
    reg signed [31:0] s1,s2,s3;
    reg signed [31:0] x, p1,p2,p3, t1,t2,t3, a1,a2,a3,hi,lo;
    reg signed [31:0] add1,add2,add3,sub1,sub2,sub3;
    reg [23:0] lfsr;
    reg signed [10:0] dither_diff;
    reg signed [31:0] dither_scaled;
    reg [2:0] warm;
    // Two disjoint 10-bit slices give triangular dither. Scale by 125/32.
    wire signed [10:0] diff = $signed({1'b0,lfsr[9:0]})-$signed({1'b0,lfsr[21:12]});
    wire signed [31:0] noise = dither_en ? dither_scaled : 0;
    wire plus = s1 > hi;
    wire minus = s1 < lo;
    // Precompute all three feedback choices. The comparator drives only
    // the final select, with no additional delay in the feedback loop.
    wire [31:0] n10 = s1+s2+a1;
    wire [31:0] n11 = s1+s2+sub1;
    wire [31:0] n1m = s1+s2+add1;
    wire [31:0] n20 = s2+s3+a2;
    wire [31:0] n21 = s2+s3+sub2;
    wire [31:0] n2m = s2+s3+add2;
    wire [31:0] n30 = s3+a3;
    wire [31:0] n31 = s3+sub3;
    wire [31:0] n3m = s3+add3;
    wire overload = (s1[31]!=s1[30]) || (s2[31]!=s2[30]) || (s3[31]!=s3[30]);
    always @(posedge clk) begin
        if(!rst_n || !en) begin
            held<=0; s1<=0; s2<=0; s3<=0;
            t1<=0; t2<=0; t3<=0;
            add1<=0; add2<=0; add3<=0; sub1<=0; sub2<=0; sub3<=0;
            x<=0; p1<=0; p2<=0; p3<=0; a1<=0; a2<=0; a3<=0;
            hi<=TH; lo<=-TH; sym<=0; sym_valid<=0; sat<=0;
            warm<=0; dither_diff<=0; dither_scaled<=0; lfsr<=24'hacf125;
        end else begin
            sat<=overload;
            if(pcm_valid) begin
                if(pcm>16'sd21299) begin held<=16'sd21299; sat<=1; end
                else if(pcm< -16'sd21299) begin held<= -16'sd21299; sat<=1; end
                else held<=pcm;
            end
            dither_diff <= diff;
            dither_scaled <= (dither_diff * 32'sd125) >>> 5;
            lfsr <= (lfsr>>1) ^ (lfsr[0] ? 24'he10000 : 24'd0);
            x<=held*16'sd8000;
            p1<=held*16'sd6144; t1<=held*16'sd144;
            p2<=held*16'sd2304; t2<=held*16'sd54;
            p3<=held*16'sd576;  t3<=held*16'sd9;
            a1<=p1-t1; a2<=p2-t2; a3<=p3-t3;
            add1<=p1-t1+K1; add2<=p2-t2+K2; add3<=p3-t3+K3;
            sub1<=p1-t1-K1; sub2<=p2-t2-K2; sub3<=p3-t3-K3;
            hi<=TH-x-noise; lo<= -TH-x-noise;
            warm<={warm[1:0],1'b1}; sym_valid<=warm[2] && !overload;
            if(overload || !warm[2]) begin s1<=0; s2<=0; s3<=0; sym<=0; end
            else begin
                sym<=plus ? 2'b01 : (minus ? 2'b11 : 2'b00);
                s1<=plus ? n11 : (minus ? n1m : n10);
                s2<=plus ? n21 : (minus ? n2m : n20);
                s3<=plus ? n31 : (minus ? n3m : n30);
            end
        end
    end
endmodule
