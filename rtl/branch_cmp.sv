module branch_cmp (
    input  logic [31:0] rs1_data,
    input  logic [31:0] rs2_data,
    input  logic [2:0]  funct3,
    output logic        taken
);

  always_comb begin
    case (funct3)
      3'b000:  taken = (rs1_data == rs2_data);   // beq
      3'b001:  taken = (rs1_data != rs2_data);   // bne
      3'b100:  taken = ($signed(rs1_data) < $signed(rs2_data));   // blt
      3'b101:  taken = ($signed(rs1_data) >= $signed(rs2_data));   // bge
      3'b110:  taken = (rs1_data < rs2_data);   // bltu - less than unsigned
      3'b111:  taken = (rs1_data >= rs2_data);   // bgeu
      // five more lines
      default: taken = 1'b0;
    endcase
  end

endmodule
