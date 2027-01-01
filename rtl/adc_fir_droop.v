// Symmetric inverse-sinc^4 fit, Q16. Shared signed shift-add multiplier.
// Two coefficient bits per clock, 8 digits per tap would be too slow for
// OSR64, so use three bits per clock and six clocks per unique coefficient.
module adc_fir_droop (
    input wire clk, rst_n, en, fir_en,
    input wire signed [23:0] sample,
    input wire valid,
    output reg signed [25:0] filtered,
    output reg out_valid
);
    reg signed [23:0] h[0:14];
    reg signed [24:0] pair;
    reg signed [23:0] left, right;
    reg [17:0] coeff;
    reg neg, busy;
    reg [2:0] tap, digit;
    reg signed [42:0] acc;
    integer k;
    function [17:0] magnitude;
        input [2:0] t;
        case(t)
            0: magnitude=128054;
            1: magnitude=43003;
            2: magnitude=16503;
            3: magnitude=6670;
            4: magnitude=2624;
            5: magnitude=933;
            6: magnitude=272;
            7: magnitude=52;
        endcase
    endfunction
    // Parallel partial sums for one radix-8 digit, then pipeline the reduction.
    reg signed [28:0] partial;
    reg [2:0] shift;
    reg pv, last, pv_d, last_d;
    reg signed [42:0] term;
    wire signed [3:0] factor = neg ? -$signed({1'b0,coeff[2:0]}) : $signed({1'b0,coeff[2:0]});
    wire signed [42:0] extended = {{14{partial[28]}},partial};
    wire signed [42:0] sum = acc + term;
    always @(posedge clk) begin
        if (!rst_n || !en) begin
            for(k=0;k<15;k=k+1) h[k]<=0;
            busy<=0; tap<=0; digit<=0; acc<=0; filtered<=0; out_valid<=0;
            coeff<=0; pair<=0; left<=0; right<=0; neg<=0; pv<=0; last<=0; partial<=0;
            shift<=0; pv_d<=0; last_d<=0; term<=0;
        end else begin
            out_valid<=0;
            if(valid) begin
                for(k=14;k>0;k=k-1) h[k]<=h[k-1];
                h[0]<=sample;
                busy<=fir_en; tap<=0; digit<=0;
                acc<=43'sd32768;
                if(!fir_en) begin
                    filtered<={{2{sample[23]}},sample}; out_valid<=1;
                end
            end
            if (valid || digit==6) begin
                left <= valid ? h[6] : (tap==7 ? 24'sd0 : h[6-tap]);
                right <= (valid || tap==7) ? 24'sd0 : h[8+tap];
            end
            if(busy) begin
                if(digit==0) begin
                    pair <= left + right;
                    coeff<=magnitude(tap); neg<=tap[0];
                end else coeff<=coeff>>3;
                if(digit==6) begin
                    digit<=0; tap<=tap+1'b1; if(tap==7) busy<=0;
                end else digit<=digit+1'b1;
            end
            pv<=busy && digit!=0;
            last<=busy && tap==7 && digit==6;
            partial<=pair*factor;
            shift<=digit-1'b1;
            pv_d<=pv; last_d<=last;
            case(shift)
                0: term<=extended;
                1: term<=extended<<<3;
                2: term<=extended<<<6;
                3: term<=extended<<<9;
                4: term<=extended<<<12;
                default: term<=extended<<<15;
            endcase
            if(pv_d) begin
                acc<=sum;
                if(last_d) begin filtered<=sum[41:16]; out_valid<=1; end
            end
        end
    end
endmodule
