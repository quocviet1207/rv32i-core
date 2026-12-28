module imem (
    /* verilator lint_off UNUSEDSIGNAL */   // only 4 KB, and instructions are always word-aligned
    input  logic [31:0] addr,
    /* verilator lint_on UNUSEDSIGNAL */
    output logic [31:0] instr
);

  logic [31:0] mem [0:1023];          // the same size as your data memory

  // Simulation only: load the program given with +IMEM=<file>
  string file;
  initial begin
    if ($value$plusargs("IMEM=%s", file)) $readmemh(file, mem);
    else $display("imem: no program given (+IMEM=<file>)");
  end

  assign instr = mem[addr[11:2]];              // the word at this address

endmodule
