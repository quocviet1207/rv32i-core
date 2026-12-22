// Parameterized up counter. Day 1 toolchain exercise.
//
// Spec (all behaviour on the rising edge of clk):
//   1. rst = 1           -> count becomes 0, regardless of en
//   2. rst = 0, en = 1   -> count increments by 1
//   3. rst = 0, en = 0   -> count holds
//   4. count at all-ones and enabled -> wraps to 0
module counter #(
    parameter int WIDTH = 8
) (
    input  logic             clk,
    input  logic             rst,    // synchronous, active high
    input  logic             en,
    output logic [WIDTH-1:0] count
);

  always_ff @(posedge clk) begin
    if (rst == 0 && en ==1) begin
    	count <= count + 1;
    end
    else if (rst == 1) begin
    	count <= '0;
    end
  end

endmodule
