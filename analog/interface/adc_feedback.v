// Proposed 1.8 V interface to two level-shifted, held comparator decisions.
// hi means above +threshold, lo below -threshold. A separate non-overlap
// generator qualifies the physical reference switches. Capture must coincide
// with the end of the active transfer interval, after both switches open.
module adc_feedback(
    input wire clk, rst_n, capture,
    input wire hi, lo,
    output wire [1:0] symbol,
    output wire [1:0] select_positive,
    output wire invalid
);
    reg rotate;
    assign invalid=hi & lo;
    assign symbol=hi==lo ? 2'b00 : (hi ? 2'b01 : 2'b11);
    // Two unary elements. A midscale conversion advances the pointer by one.
    // Both extreme codes leave the modulo-two pointer unchanged.
    assign select_positive=hi==lo ? (rotate ? 2'b10 : 2'b01) :
                           (hi ? 2'b11 : 2'b00);
    always @(posedge clk) begin
        if (!rst_n) rotate<=1'b0;
        else if(capture && hi==lo) rotate<=~rotate;
    end
endmodule
