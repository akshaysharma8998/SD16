// 24-bit mode 0, MSB first. Oversampled by clk. See docs/SPEC.md for timing.
module spi_csr_regs (
    input wire clk, rst_n, spi_cs_n, spi_sclk, spi_mosi,
    output wire spi_miso, spi_miso_oe,
    input wire [15:0] status,
    output reg [9:0] ctrl,
    output reg signed [15:0] offset,
    output reg [15:0] gain, bist_cfg,
    output reg ctrl_changed
);
    (* async_reg = "true" *) reg [1:0] ss, sk, di;
    reg old_sk;
    reg [4:0] count;
    reg [22:0] rx;
    reg [15:0] tx;
    reg miso;
    wire [23:0] word = {rx[22:0],di[1]};
    assign spi_miso = miso;
    assign spi_miso_oe = !spi_cs_n;
    function [15:0] read_reg;
        input [6:0] addr;
        case(addr)
            0: read_reg = {6'b0,ctrl};
            1: read_reg = offset;
            2: read_reg = gain;
            3: read_reg = bist_cfg;
            4: read_reg = status;
            5: read_reg = 16'h5d16;
            default: read_reg = 0;
        endcase
    endfunction
    always @(posedge clk) begin
        if (!rst_n) begin
            ss <= 3; sk <= 0; di <= 0; old_sk <= 0;
            count <= 0; rx <= 0; tx <= 0; miso <= 0;
            ctrl_changed <= 1'b1;
            ctrl <= 10'h00d; offset <= 0; gain <= 16'h4000; bist_cfg <= 1;
        end else begin
            ctrl_changed <= 1'b0;
            ss <= {ss[0],spi_cs_n}; sk <= {sk[0],spi_sclk};
            di <= {di[0],spi_mosi}; old_sk <= sk[1];
            if (ss[1]) begin
                count <= 0; miso <= 0; tx <= 0;
            end else if (sk[1] && !old_sk && count < 24) begin
                rx <= word[22:0];
                count <= count + 1'b1;
                if (count == 7 && !word[7]) tx <= read_reg(word[6:0]);
                if (count == 23 && word[23]) begin
                    case(word[22:16])
                        0: begin
                            ctrl_changed <= ctrl != word[9:0];
                            ctrl <= word[9:0];
                        end
                        1: offset <= word[15:0];
                        2: gain <= word[15:0];
                        3: bist_cfg <= word[15:0];
                        default: ;
                    endcase
                end
            end else if (!sk[1] && old_sk && count >= 8) begin
                miso <= tx[15]; tx <= {tx[14:0],1'b0};
            end
        end
    end
endmodule
