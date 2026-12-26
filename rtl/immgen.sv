module immgen (
    input  logic [31:0] instr,
    output logic [31:0] imm
);

  always_comb begin
    case (instr[6:0])
    // I-type: addi/andi/slli..., loads (lw, lb...), jalr
      	7'b0010011, 7'b0000011, 7'b1100111: begin
		if (instr[31]) imm = {20'hFFFFF, instr[31:20]};   // negative: fill with 1s
		else           imm = {20'h00000, instr[31:20]};   // positive: fill with 0s
	end
      	7'b0100011: imm = {{20{instr[31]}}, instr[31:25], instr[11:7]};
      // U-type: lui, auipc
	7'b0110111, 7'b0010111: imm = {instr[31:12], 12'b0};
      // B-type: beq, bne, blt...
	7'b1100011: imm = {{19{instr[31]}}, instr[31], instr[7], instr[30:25], instr[11:8], 1'b0};
	// J-type: jal
7'b1101111: imm = {{11{instr[31]}}, instr[31], instr[19:12], instr[20], instr[30:21], 1'b0};
      default:    imm = '0;
    endcase
  end

endmodule
