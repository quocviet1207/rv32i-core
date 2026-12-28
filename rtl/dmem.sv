module dmem (
    input  logic        clk,
    input  logic        mem_read,
    input  logic        mem_write,
    input  logic [2:0]  funct3,     // size: byte, half or word
        /* verilator lint_off UNUSEDSIGNAL */   // only 4 KB: the upper address bits are ignored
    input  logic [31:0] addr,
    /* verilator lint_on UNUSEDSIGNAL */
    input  logic [31:0] wr_data,
    output logic [31:0] rd_data
);

  logic [31:0] mem [0:1023];        // 1024 words = 4 KB

  always_ff @(posedge clk) begin
  if (mem_write) begin
    case (funct3)
      3'b000: begin                              // sb: one byte
        case (addr[1:0])
          2'd0: mem[addr[11:2]][7:0]   <= wr_data[7:0];
          2'd1: mem[addr[11:2]][15:8] <= wr_data[7:0];
          2'd2: mem[addr[11:2]][23:16] <= wr_data[7:0];
          2'd3: mem[addr[11:2]][31:24] <= wr_data[7:0];
        endcase
      end

      3'b001: begin                              // sh: two bytes
        if (addr[1]) mem[addr[11:2]][31:16] <= wr_data[15:0];   // high half
        else         mem[addr[11:2]][15:0] <= wr_data[15:0];   // low half
      end

      3'b010:  mem[addr[11:2]] <= wr_data;       // sw: the whole word
      default: ;
    endcase
  end
end
	
  	logic [31:0] word;
	logic [15:0] h;
	logic [7:0]  b;

	always_comb begin
	  word = mem[addr[11:2]];

	  case (addr[1:0])                 // pick the byte
	    2'd0: b = word[7:0];
	    2'd1: b = word[15:8];
	    2'd2: b = word[23:16];
	    2'd3: b = word[31:24];
	  endcase

	  if (addr[1]) h = word[31:16];    // pick the half
	  else         h = word[15:0];

	  rd_data = 32'b0;
	  if (mem_read) begin
	    case (funct3)
	      3'b000:  rd_data = {{24{b[7]}}, b};   // lb
	      3'b001:  rd_data = {{16{h[15]}}, h};               // lh
	      3'b010:  rd_data = word;               // lw
	      3'b100:  rd_data = {24'b0, b};         // lbu
	      3'b101:  rd_data = {16'b0, h};              // lhu
	      default: ;
	    endcase
	  end
	end

endmodule
