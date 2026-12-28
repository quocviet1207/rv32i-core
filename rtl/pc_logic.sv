module pc_logic (
    input  logic [31:0] pc,
    input  logic [31:0] imm,
    input  logic [31:0] alu_result,   // rs1 + imm, for jalr
    input  logic        branch,
    input  logic        taken,
    input  logic        jump,
    input  logic        jalr,
    output logic [31:0] pc_plus4,
    output logic [31:0] next_pc
);

  assign pc_plus4 = pc + 32'd4;

  always_comb begin
    if (jalr)                 next_pc = alu_result & ~32'd1;
    else if ((branch && taken) || jump) 	      next_pc = pc + imm;
    else                      next_pc = pc_plus4;
  end

endmodule
