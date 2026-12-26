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
      default:    imm = '0;
    endcase
  end

endmodule
