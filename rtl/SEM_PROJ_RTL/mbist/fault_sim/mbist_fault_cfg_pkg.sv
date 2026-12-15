// Faults injected by tc_sram_impl_fault.sv (`run_vsim.sh --mbist-fault`).
//
// A bank is one 256x64 macro with two interleaved 32-bit words per row: word w
// is in row w/2, on the even bits if w is even, on the odd bits if w is odd.
// add_word_fault() does this mapping. Byte address of word w in bank b:
// 0x1000_0000 + b*0x800 + w*4.
//
// Keep FaultBank = 1: bank 0 holds the program, so faults there break the CPU.

package mbist_fault_cfg_pkg;

  localparam int unsigned NumRows = 256;
  typedef logic [63:0] row_mask_t [0:NumRows-1];

  localparam int unsigned FaultBank = 1;

  // Mark the bits `bits` of 32-bit word `word` as faulty in mask `m`.
  function automatic row_mask_t add_word_fault(row_mask_t m, int unsigned word, logic [31:0] bits);
    for (int i = 0; i < 32; i++)
      if (bits[i]) m[word / 2][2 * i + (word % 2)] = 1'b1;
    return m;
  endfunction

  // Same, with a CPU byte address (e.g. 32'h1000_0828) inside bank FaultBank.
  function automatic row_mask_t add_addr_fault(row_mask_t m, logic [31:0] byte_addr, logic [31:0] bits);
    return add_word_fault(m, (byte_addr >> 2) & (2 * NumRows - 1), bits);
  endfunction

  // Fault list, edit here. The default gives 7 errors (the FIFO fills once):
  //   word  10 (0x1000_0828): all bits stuck-at-0 -> fails r1 in stages 2 and 4
  //   word  11 (0x1000_082C): bit 0 stuck-at-0    -> fails r1 in stages 2 and 4
  //   word 300 (0x1000_0CB0): bit 5 stuck-at-1    -> fails r0 in stages 1, 3 and 5
  function automatic row_mask_t saf0_init();   // stuck-at-0
    row_mask_t m = '{default: '0};
    m = add_word_fault(m, 10, 32'hFFFF_FFFF);
    m = add_word_fault(m, 11, 32'h0000_0001);
    return m;
  endfunction

  function automatic row_mask_t saf1_init();   // stuck-at-1
    row_mask_t m = '{default: '0};
    m = add_word_fault(m, 300, 32'h0000_0020);
    return m;
  endfunction

  function automatic row_mask_t none_init();
    row_mask_t m = '{default: '0};
    return m;
  endfunction

  localparam row_mask_t MASK_SAF_0 = saf0_init();
  localparam row_mask_t MASK_SAF_1 = saf1_init();
  localparam row_mask_t MASK_TF_01 = none_init();  // transition 0->1 fails
  localparam row_mask_t MASK_TF_10 = none_init();  // transition 1->0 fails
  localparam row_mask_t MASK_RDF   = none_init();  // read destructive
  localparam row_mask_t MASK_IRF   = none_init();  // incorrect read
  localparam row_mask_t MASK_DRDF  = none_init();  // deceptive read destructive
  localparam row_mask_t MASK_WDF   = none_init();  // write disturb
  // Coupling faults (MASK_CF_WRITE/READ): model default, none.

endpackage
