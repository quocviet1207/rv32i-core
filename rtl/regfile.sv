module regfile (
    input  logic        clk,
    input  logic        wr_en,
    input  logic [4:0]  rs1_addr,
    input  logic [4:0]  rs2_addr,
    input  logic [4:0]  wr_addr,
    input  logic [31:0] wr_data,
    output logic [31:0] rs1_data,
    output logic [31:0] rs2_data
);

logic [31:0] regs [0:31];  // 32 entries, 32 bits each

always_ff @(posedge clk) begin 
  //if (wr_en) begin
  	if (wr_addr != 0) 
  		regs[wr_addr] <= wr_data;  // write on the clock edge
  //end 
end

assign rs1_data = (rs1_addr == 0) ? 0 : regs[rs1_addr];
assign rs2_data = (rs2_addr == 0) ? 0 : regs[rs2_addr];

endmodule
