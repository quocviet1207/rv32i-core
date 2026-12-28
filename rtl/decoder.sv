module decoder (
        /* verilator lint_off UNUSEDSIGNAL */   // register numbers and immediates are used elsewhere
    input  logic [31:0] instr,
    /* verilator lint_on UNUSEDSIGNAL */
    output logic        reg_write,
    output logic        alu_src,
    output logic [1:0]  alu_a_sel,   // 0 = rs1, 1 = PC, 2 = zero
    output logic        mem_read,
    output logic        mem_write,
    output logic [1:0]  wb_sel,    // 0 = ALU, 1 = memory, 2 = PC + 4
    output logic        branch,
    output logic        jump,
    output logic jalr,
    output logic [3:0]  alu_op
);

  always_comb begin
    // Defaults: do nothing
    reg_write = 1'b0;
    alu_src   = 1'b0;
    mem_read  = 1'b0;
    mem_write = 1'b0;
    wb_sel    = 2'b0;
    branch    = 1'b0;
    jump      = 1'b0;
    jalr      = 1'b0;
    alu_op    = 4'b0;
    alu_a_sel = 2'd0;
    

    case (instr[6:0])
      // R-type
      7'b0110011: begin
        reg_write = 1'b1;
        alu_op    = {instr[30], instr[14:12]};
      end
      
      // I-type
      7'b0010011: begin
        reg_write = 1'b1;
        alu_src = 1'b1;
        if (instr[14:12] == 3'b101) alu_op = {instr[30], instr[14:12]};   // srli, srai
  	else                        alu_op = {1'b0, instr[14:12]};
      end
      
      // Loads: lb, lh, lw, lbu, lhu
	7'b0000011: begin
	  reg_write = 1'b1;
	  alu_src   = 1'b1;
	  mem_read  = 1'b1;
	  wb_sel    = 2'd1;     
	end

	// Stores: sb, sh, sw
	7'b0100011: begin
	  alu_src   = 1'b1;
	  mem_write  = 1'b1;
	end

	// Branches: beq, bne, blt...
	7'b1100011: begin
	  branch  = 1'b1;
	end
	
	// jal: rd = PC + 4, jump to PC + imm
	7'b1101111: begin
	  // three signals that aren't 0
	  reg_write = 1'b1;
	  wb_sel   = 2'd2;
	  jump = 1'b1;
	end

	// jalr: rd = PC + 4, jump to rs1 + imm
	7'b1100111: begin
	  // the same three, plus one for the ALU
	  reg_write = 1'b1;
	  wb_sel   = 2'd2;
	  jump = 1'b1;
	  alu_src   = 1'b1;
	  jalr = 1'b1;
	end
	// lui
      7'b0110111: begin
      	  reg_write = 1'b1;
	  alu_src   = 1'b1;      // b: rs2 (0) or the immediate (1)?
	  alu_a_sel = 2'd2;   // a: 0 = rs1, 1 = PC, 2 = zero
      end
      
      // auipc
      7'b0010111: begin
          reg_write = 1'b1;
	  alu_src   = 1'b1;      // b: rs2 (0) or the immediate (1)?
	  alu_a_sel = 2'd1;   // a: 0 = rs1, 1 = PC, 2 = zero
      end
      default: ;
    endcase
  end

endmodule
