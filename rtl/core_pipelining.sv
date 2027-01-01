module core_pipelining (
    input logic clk,
    input logic rst,
    
    // Commit log: what the finished instruction did
    output logic        commit_valid,
    output logic [31:0] commit_pc,
    output logic [31:0] commit_instr,
    output logic        commit_rd_we,
    output logic [4:0]  commit_rd_addr,
    output logic [31:0] commit_rd_data,
    output logic        commit_mem_we,
    output logic [31:0] commit_mem_addr,
    output logic [31:0] commit_mem_data
);

  logic [31:0] pc;
  logic [31:0] instr;
  logic [31:0] imm, rs1_data, rs2_data, wb_data;
  logic        reg_write, alu_src, mem_read, mem_write, branch, jump, jalr;
  logic [1:0]  alu_a_sel, wb_sel;
  logic [3:0]  alu_op;
  logic [31:0] alu_a, alu_b, alu_result, rd_data;
  logic [31:0] next_pc, pc_plus4;
  logic        taken;
  logic        flush;
  logic        stall;
  logic [31:0] target_ex;
  logic [31:0] rs1_fwd, rs2_fwd;
  logic        mem_has_rd, wb_has_rd;
  
    // IF/ID pipeline register
  logic [31:0] pc_id, pc_plus4_id, instr_id;
  logic        valid_id;

  // PC register
  always_ff @(posedge clk) begin
    if (rst) pc <= 32'd0;
    else if (!stall)    pc <= next_pc;
  end

  always_ff @(posedge clk) begin
    if (rst || flush) begin
      valid_id <= 1'b0;          // reset: no real instruction in ID yet
    end else if (!stall) begin
      valid_id    <= 1'b1;       // we fetched a real instruction
      pc_id       <= pc;         // its address
      pc_plus4_id <= pc_plus4;   // its address + 4
      instr_id    <= instr;      // the instruction itself
    end
  end

  imem u_imem (
      .addr (pc),
      .instr(instr)
  );
  
      decoder u_decoder (
      .instr    (instr_id),
      .reg_write(reg_write),
      .alu_src  (alu_src),
      .alu_a_sel(alu_a_sel),
      .mem_read(mem_read),
      .mem_write(mem_write),
      .wb_sel(wb_sel),
      .branch(branch),
      .jump(jump),
      .jalr(jalr),
      .alu_op   (alu_op)        
  );

  regfile u_regfile (
      .clk     (clk),
      .wr_en   (reg_write_wb && valid_wb),     
      .rs1_addr(instr_id[19:15]),
      .rs2_addr(instr_id[24:20]),
      .wr_addr (instr_wb[11:7]),
      .wr_data (wb_data),
      .rs1_data(rs1_data),
      .rs2_data(rs2_data)
  );

    // Forward from WB to ID
  logic [31:0] rs1_id, rs2_id;

  always_comb begin
    rs1_id = rs1_data;          // normally: the value from the register file
    rs2_id = rs2_data;
    if (reg_write_wb && valid_wb && instr_wb[11:7] != 5'd0) begin
      if (instr_wb[11:7] == instr_id[19:15]) rs1_id = wb_data;;
      if (instr_wb[11:7] == instr_id[24:20]) rs2_id = wb_data;;
    end
  end
  
    immgen u_immgen (
      .instr(instr_id),
      .imm  (imm)
  );
  
    // ID/EX pipeline register
  logic [31:0] pc_ex, pc_plus4_ex, instr_ex;
  logic [31:0] rs1_data_ex, rs2_data_ex, imm_ex;
  logic        valid_ex, reg_write_ex, mem_write_ex, mem_read_ex;
  logic        branch_ex, jump_ex, jalr_ex, alu_src_ex;
  logic [1:0]  alu_a_sel_ex, wb_sel_ex;
  logic [3:0]  alu_op_ex;
  
  always_ff @(posedge clk) begin
    if (rst || flush || stall) begin
      valid_ex <= 1'b0;
    end else begin
      valid_ex     <= valid_id;
  
      // made in IF: the _id copy
      pc_ex        <= pc_id;
      pc_plus4_ex  <= pc_plus4_id;
      instr_ex     <= instr_id;
  
      // made in ID: the plain name
      rs1_data_ex  <= rs1_id;
      rs2_data_ex  <= rs2_id;
      imm_ex       <= imm;
      alu_src_ex   <= alu_src;
      alu_a_sel_ex <= alu_a_sel;
      alu_op_ex    <= alu_op;
      branch_ex    <= branch;
      jump_ex      <= jump;
      jalr_ex      <= jalr;
      mem_read_ex  <= mem_read;
      mem_write_ex <= mem_write;
      reg_write_ex <= reg_write;
      wb_sel_ex    <= wb_sel;
    end
  end

    always_comb begin
    // ALU input a
    case (alu_a_sel_ex)
      2'd1:    alu_a = pc_ex;       // auipc
      2'd2:    alu_a = 0;       // lui
      default: alu_a = rs1_fwd;
    endcase

    // ALU input b
    alu_b = alu_src_ex ? imm_ex : rs2_fwd;

    // Value saved in rd
    case (wb_sel_wb)
      2'd1:    wb_data = rd_data_wb;           // loads
      2'd2:    wb_data = pc_plus4_wb;     // jal, jalr
      default: wb_data = alu_result_wb;           // everything else
    endcase
  end
  
    alu u_alu (
      .op    (alu_op_ex),
      .a     (alu_a),
      .b     (alu_b),
      .result(alu_result)
  );

    // EX/MEM pipeline register
logic [31:0] pc_mem, pc_plus4_mem, instr_mem;
logic [31:0] alu_result_mem, rs2_data_mem;
logic        valid_mem, reg_write_mem, mem_read_mem, mem_write_mem;
logic [1:0]  wb_sel_mem;

always_ff @(posedge clk) begin
  if (rst) begin
    valid_mem <= 1'b0;
  end else begin
    valid_mem      <= valid_ex;
    pc_mem         <= pc_ex;
    pc_plus4_mem   <= pc_plus4_ex;
    instr_mem      <= instr_ex;
    alu_result_mem <= alu_result;    
    rs2_data_mem   <= rs2_fwd;
    reg_write_mem  <= reg_write_ex;
    mem_read_mem   <= mem_read_ex;
    mem_write_mem  <= mem_write_ex;
    wb_sel_mem     <= wb_sel_ex;
  end
end

  dmem u_dmem (
      .clk      (clk),
      .mem_read (mem_read_mem),
      .mem_write(mem_write_mem && valid_mem),
      .funct3   (instr_mem[14:12]),
      .addr     (alu_result_mem),
      .wr_data  (rs2_data_mem),
      .rd_data  (rd_data)
  );

    // MEM/WB pipeline register
logic [31:0] pc_wb, pc_plus4_wb, instr_wb;
logic [31:0] alu_result_wb, rs2_data_wb, rd_data_wb;
logic        valid_wb, reg_write_wb, mem_write_wb;
logic [1:0]  wb_sel_wb;

always_ff @(posedge clk) begin
  if (rst) begin
    valid_wb <= 1'b0;
  end else begin
    valid_wb      <= valid_mem;
    pc_wb         <= pc_mem;
    pc_plus4_wb   <= pc_plus4_mem;
    instr_wb      <= instr_mem;
    alu_result_wb <= alu_result_mem;
    rs2_data_wb   <= rs2_data_mem;
    rd_data_wb    <= rd_data;
    reg_write_wb  <= reg_write_mem;
    mem_write_wb  <= mem_write_mem;
    wb_sel_wb     <= wb_sel_mem;
  end
end

    // Load-use: the load in EX writes a register that ID needs
  assign stall = valid_ex && mem_read_ex && (instr_ex[11:7] != 5'd0)
              && ((instr_ex[11:7] == instr_id[19:15]) || (instr_ex[11:7] == instr_id[24:20]));

  // Forward from MEM or WB to EX
  assign mem_has_rd = reg_write_mem && valid_mem && (instr_mem[11:7] != 5'd0);
  assign wb_has_rd  = reg_write_wb && valid_wb && (instr_wb[11:7] != 5'd0);

  always_comb begin
    if      (mem_has_rd && instr_mem[11:7] == instr_ex[19:15]) rs1_fwd = alu_result_mem;
    else if (wb_has_rd  && instr_wb[11:7]  == instr_ex[19:15])            rs1_fwd = wb_data;
    else                                                       rs1_fwd = rs1_data_ex;

    if      (mem_has_rd && instr_mem[11:7] == instr_ex[24:20]) rs2_fwd = alu_result_mem;
    else if (wb_has_rd  && instr_wb[11:7]  == instr_ex[24:20]) rs2_fwd = wb_data;
    else                         rs2_fwd = rs2_data_ex;
  end

  branch_cmp u_branch_cmp (
      .rs1_data(rs1_fwd),
      .rs2_data(rs2_fwd),
      .funct3  (instr_ex[14:12]),
      .taken   (taken)
  );

  pc_logic u_pc_logic (
      .pc        (pc_ex),
      .imm       (imm_ex),
      .alu_result(alu_result),
      .branch    (branch_ex),
      .taken    (taken),
      .jump    (jump_ex),
      .jalr    (jalr_ex),
      /* verilator lint_off PINCONNECTEMPTY */
      .pc_plus4  (),              // not used: IF makes its own
      /* verilator lint_on PINCONNECTEMPTY */
      .next_pc   (target_ex)
  );

  assign pc_plus4 = pc + 32'd4;                                     // IF
  assign flush    = valid_ex && (jump_ex || (branch_ex && taken));       // EX
  assign next_pc  = flush ? target_ex : pc_plus4;
  
    // Commit log
  assign commit_valid   = valid_wb;           // 1 when not in reset
  assign commit_pc      = pc_wb;
  assign commit_instr   = instr_wb;
  assign commit_rd_we   = reg_write_wb && (instr_wb[11:7] != 5'd0);
  assign commit_rd_addr = instr_wb[11:7];
  assign commit_rd_data = wb_data;
	
	
  assign commit_mem_we   = mem_write_wb;
  assign commit_mem_addr = alu_result_wb;
  assign commit_mem_data = rs2_data_wb;
endmodule
