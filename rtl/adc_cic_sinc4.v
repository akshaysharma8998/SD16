// CIC modulo arithmetic is intentional. All four integrators and combs wrap
// at the same width. Their differences fit in 38 bits at R=512, M=1.
module adc_cic_sinc4 (
    input wire clk, rst_n, en,
    input wire [1:0] osr_sel,
    input wire signed [1:0] sym,
    output reg signed [23:0] sample,
    output reg valid
);
    reg signed [37:0] i1,i2,i3,i4,d1,d2,d3,d4,c1,c2,c3,c4;
    reg [8:0] count;
    reg [6:0] token;
    reg [3:0] carry, borrow;
    reg [1:0] code;
    reg prev_sign;
    reg signed [24:0] scaled;
    wire [8:0] last = (9'd64 << osr_sel) - 1'b1;
    wire [18:0] input_lo = {{18{code[1]}},code[0]};
    // Upper limbs lag lower limbs by one clock. Carry and borrow are
    // registered at bit 19 and the same skew is preserved in all stages.
    always @(posedge clk) begin
        if (!rst_n || !en) begin
            i1<=0; i2<=0; i3<=0; i4<=0; count<=0; token<=0;
            carry<=0; borrow<=0; code<=0; prev_sign<=0;
            d1<=0; d2<=0; d3<=0; d4<=0; c1<=0; c2<=0; c3<=0; c4<=0;
            scaled<=0; sample<=0; valid<=0;
        end else begin
            code <= sym==2'b10 ? 2'b00 : sym;
            prev_sign <= code[1];
            count <= count == last ? 0 : count + 1'b1;
            token <= {token[5:0],count == last};
            {carry[0],i1[18:0]} <= {1'b0,i1[18:0]} + {1'b0,input_lo};
            i1[37:19] <= i1[37:19] + {19{prev_sign}} + {{18{1'b0}},carry[0]};
            {carry[1],i2[18:0]} <= {1'b0,i2[18:0]} + {1'b0,i1[18:0]};
            i2[37:19] <= i2[37:19] + i1[37:19] + {{18{1'b0}},carry[1]};
            {carry[2],i3[18:0]} <= {1'b0,i3[18:0]} + {1'b0,i2[18:0]};
            i3[37:19] <= i3[37:19] + i2[37:19] + {{18{1'b0}},carry[2]};
            {carry[3],i4[18:0]} <= {1'b0,i4[18:0]} + {1'b0,i3[18:0]};
            i4[37:19] <= i4[37:19] + i3[37:19] + {{18{1'b0}},carry[3]};
            if(token[0]) begin
                {borrow[0],c1[18:0]} <= {1'b0,i4[18:0]} - {1'b0,d1[18:0]};
                d1[18:0] <= i4[18:0];
            end
            if(token[1]) begin
                c1[37:19] <= i4[37:19] - d1[37:19] - {{18{1'b0}},borrow[0]};
                d1[37:19] <= i4[37:19];
            end
            if(token[1]) begin
                {borrow[1],c2[18:0]} <= {1'b0,c1[18:0]} - {1'b0,d2[18:0]};
                d2[18:0] <= c1[18:0];
            end
            if(token[2]) begin
                c2[37:19] <= c1[37:19] - d2[37:19] - {{18{1'b0}},borrow[1]};
                d2[37:19] <= c1[37:19];
            end
            if(token[2]) begin
                {borrow[2],c3[18:0]} <= {1'b0,c2[18:0]} - {1'b0,d3[18:0]};
                d3[18:0] <= c2[18:0];
            end
            if(token[3]) begin
                c3[37:19] <= c2[37:19] - d3[37:19] - {{18{1'b0}},borrow[2]};
                d3[37:19] <= c2[37:19];
            end
            if(token[3]) begin
                {borrow[3],c4[18:0]} <= {1'b0,c3[18:0]} - {1'b0,d4[18:0]};
                d4[18:0] <= c3[18:0];
            end
            if(token[4]) begin
                c4[37:19] <= c3[37:19] - d4[37:19] - {{18{1'b0}},borrow[3]};
                d4[37:19] <= c3[37:19];
            end
            // Keep one guard bit for nearest rounding to 22 fractional bits.
            case (osr_sel)
                0: scaled <= c4[25:1];
                1: scaled <= c4[29:5];
                2: scaled <= c4[33:9];
                3: scaled <= c4[37:13];
            endcase
            valid <= token[6];
            if (token[6]) sample <= scaled[24:1]+{{23{1'b0}},scaled[0]};
        end
    end
endmodule
