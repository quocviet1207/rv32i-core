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
		4'b0111: 	result = a & b; // AND
		4'b0110: 	result = a | b; // OR
		4'b0100: 	result = a ^ b; // XOR
		4'b0001: 	result = a << b[4:0]; //SLL - logic with 0
		4'b0101: 	result = a >> b[4:0]; //SRL - logic with 0
		4'b1101:	result = $signed(a) >>> b[4:0]; // SRA - fills with the sign bit
		4'b0010:	result = ($signed(a) < $signed(b)) ? 1 : 0; // SLT: if a<b is true then take first condition (1), else false then take second (0)
		4'b0011:	result = (a < b) ? 1 : 0; // SLTU
		default: result = '0;
	endcase
	end

endmodule
