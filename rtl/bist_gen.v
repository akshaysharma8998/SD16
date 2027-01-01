// PRBS-15 (x^15+x^14+1) or an 8-bit phase accumulator with quarter-wave ROM.
module bist_gen (
    input wire clk, rst_n, en, sine_mode,
    input wire [7:0] sine_step,
    output reg signed [15:0] pcm,
    output reg valid
);
    reg [14:0] prbs;
    reg [7:0] phase;
    wire [6:0] addr = phase[6] ? 7'd64-{1'b0,phase[5:0]} : {1'b0,phase[5:0]};
    function signed [15:0] sine;
        input [6:0] index;
        case(index)
            0: sine=16'sd0;
            1: sine=16'sd483;
            2: sine=16'sd965;
            3: sine=16'sd1446;
            4: sine=16'sd1927;
            5: sine=16'sd2407;
            6: sine=16'sd2885;
            7: sine=16'sd3361;
            8: sine=16'sd3836;
            9: sine=16'sd4308;
            10: sine=16'sd4777;
            11: sine=16'sd5244;
            12: sine=16'sd5707;
            13: sine=16'sd6167;
            14: sine=16'sd6624;
            15: sine=16'sd7076;
            16: sine=16'sd7524;
            17: sine=16'sd7967;
            18: sine=16'sd8406;
            19: sine=16'sd8840;
            20: sine=16'sd9268;
            21: sine=16'sd9691;
            22: sine=16'sd10108;
            23: sine=16'sd10519;
            24: sine=16'sd10923;
            25: sine=16'sd11321;
            26: sine=16'sd11712;
            27: sine=16'sd12096;
            28: sine=16'sd12473;
            29: sine=16'sd12842;
            30: sine=16'sd13204;
            31: sine=16'sd13557;
            32: sine=16'sd13902;
            33: sine=16'sd14239;
            34: sine=16'sd14568;
            35: sine=16'sd14887;
            36: sine=16'sd15198;
            37: sine=16'sd15500;
            38: sine=16'sd15792;
            39: sine=16'sd16075;
            40: sine=16'sd16348;
            41: sine=16'sd16611;
            42: sine=16'sd16864;
            43: sine=16'sd17107;
            44: sine=16'sd17339;
            45: sine=16'sd17562;
            46: sine=16'sd17773;
            47: sine=16'sd17974;
            48: sine=16'sd18164;
            49: sine=16'sd18344;
            50: sine=16'sd18512;
            51: sine=16'sd18669;
            52: sine=16'sd18814;
            53: sine=16'sd18949;
            54: sine=16'sd19072;
            55: sine=16'sd19183;
            56: sine=16'sd19283;
            57: sine=16'sd19372;
            58: sine=16'sd19448;
            59: sine=16'sd19513;
            60: sine=16'sd19566;
            61: sine=16'sd19608;
            62: sine=16'sd19637;
            63: sine=16'sd19655;
            64: sine=16'sd19661;
            default: sine=0;
        endcase
    endfunction
    always @(posedge clk) begin
        if(!rst_n || !en) begin
            prbs<=15'h7fff; phase<=0; pcm<=0; valid<=0;
        end else begin
            valid<=1;
            prbs<={prbs[13:0],prbs[14]^prbs[13]};
            phase<=phase+sine_step;
            if(sine_mode) pcm<=phase[7] ? -sine(addr) : sine(addr);
            else pcm<=prbs[14] ? 16'sd16384 : -16'sd16384;
        end
    end
endmodule
