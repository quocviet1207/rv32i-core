module alu (
	input logic [3:0] op,
	input logic [31:0] a,
	input logic [31:0] b,
	output logic [31:0] result
);

	always_comb begin
	case (op)
		4'b0000:	result = a + b; // ADD
		4'b1000: 	result = a - b; // SUB
		default: result = '0;
	endcase
	end

endmodule
