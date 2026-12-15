// Copyright 2023 ETH Zurich and University of Bologna.
// Solderpad Hardware License, Version 0.51, see LICENSE for details.
// SPDX-License-Identifier: SHL-0.51
//
// Authors:
// - Thomas Benz <tbenz@iis.ee.ethz.ch>
// - Tobias Senti <tsenti@student.ethz.ch>
// - Paul Scheffler <paulsc@iis.ee.ethz.ch>
//
// IHP SRAM wrapper with a March MSS BIST controller per macro. The controller
// drives the macro's dedicated BIST port, so the functional port is untouched.

module tc_sram_blackbox #(
  parameter int unsigned NumWords     = 32'd0,
  parameter int unsigned DataWidth    = 32'd0,
  parameter int unsigned ByteWidth    = 32'd0,
  parameter int unsigned NumPorts     = 32'd0,
  parameter int unsigned Latency      = 32'd0,
  parameter              SimInit      = "none",
  parameter bit          PrintSimCfg  = 1'b0,
  parameter              ImplKey      = "none"
) ();
endmodule

module tc_sram_impl #(
  parameter int unsigned NumWords     = 32'd1024,
  parameter int unsigned DataWidth    = 32'd128,
  parameter int unsigned ByteWidth    = 32'd8,
  parameter int unsigned NumPorts     = 32'd2,
  parameter int unsigned Latency      = 32'd1,
  parameter              SimInit      = "none",
  parameter bit          PrintSimCfg  = 1'b0,
  parameter              ImplKey      = "none",
  parameter type         impl_in_t    = logic,
  parameter type         impl_out_t   = logic,
  parameter impl_out_t   ImplOutSim   = '0,
  parameter int unsigned FifoDepth    = 32'd2,  // Depth is 2**FifoDepth
  parameter bit          BistEnable   = 1'b1,   // 0: no March BIST controller
  parameter int unsigned BankIdx      = 32'd0,  // used only by tc_sram_impl_fault.sv
  // DEPENDENT PARAMETERS, DO NOT OVERWRITE!
  parameter int unsigned AddrWidth    = (NumWords > 32'd1) ? $clog2(NumWords) : 32'd1,
  parameter int unsigned BeWidth      = (DataWidth + ByteWidth - 32'd1) / ByteWidth,
  parameter type         addr_t       = logic [AddrWidth-1:0],
  parameter type         data_t       = logic [DataWidth-1:0],
  parameter type         be_t         = logic [BeWidth-1:0]
) (
  input  logic                 clk_i,
  input  logic                 rst_ni,

  input  impl_in_t             impl_i,
  output impl_out_t            impl_o,

  input  logic  [NumPorts-1:0] req_i,
  input  logic  [NumPorts-1:0] we_i,
  input  addr_t [NumPorts-1:0] addr_i,
  input  data_t [NumPorts-1:0] wdata_i,
  input  be_t   [NumPorts-1:0] be_i,

  output data_t [NumPorts-1:0] rdata_o,

  input  logic                 mbist_start_i,
  input  logic                 mbist_resume_i,
  input  logic                 mbist_erraddrread_i,
  output logic  [3:0]          mbist_status_o,

  output addr_t                mbist_erraddr_o
);

  localparam P1L1 = (NumPorts == 1 & Latency == 1);

  // Assemble bit mask
  data_t [NumPorts-1:0] bm;

  for (genvar p = 0; p < NumPorts; ++p) begin : gen_bm_ports
      for (genvar b = 0; b < DataWidth; ++b) begin : gen_bm_bits
        assign bm[p][b] = be_i[p][b/ByteWidth];
      end
  end

  // We drive a static value for `impl_o` in behavioral simulation.
  assign impl_o = ImplOutSim;



  // ---------------- March BIST controller ----------------
  logic [AddrWidth-1:0] march_addr;
  logic [DataWidth-1:0] march_wdata;
  logic [DataWidth-1:0] march_bitmask;
  logic                 march_memen;
  logic                 march_memwen;
  logic                 march_memren;
  logic                 march_bisten;

  if (BistEnable) begin : gen_bist
    march_bist_controller #(
      .DataWidth ( DataWidth ),
      .AddrWidth ( AddrWidth ),
      .FifoDepth ( FifoDepth )
    ) u_bist_controller (
      .tclk_i            ( clk_i               ),
      .trst_ni           ( rst_ni              ),
      .start_i           ( mbist_start_i       ),
      .resume_or_reset_i ( mbist_resume_i      ),
      .erraddr_rd_i      ( mbist_erraddrread_i ),
      .status_o          ( mbist_status_o      ),
      .bist_en_o         ( march_bisten        ),
      .rdata_i           ( rdata_o             ),
      .memaddr_o         ( march_addr          ),
      .wdata_o           ( march_wdata         ),
      .memen_o           ( march_memen         ),
      .memren_o          ( march_memren        ),
      .memwen_o          ( march_memwen        ),
      .membm_o           ( march_bitmask       ),
      .mbist_erraddr_o   ( mbist_erraddr_o     )
    );
  end else begin : gen_no_bist
    // No BIST: the macro's BIST port is tied off, the status reads 0
    assign march_bisten    = 1'b0;
    assign march_addr      = '0;
    assign march_wdata     = '0;
    assign march_bitmask   = '0;
    assign march_memen     = 1'b0;
    assign march_memwen    = 1'b0;
    assign march_memren    = 1'b0;
    assign mbist_status_o  = '0;
    assign mbist_erraddr_o = '0;
  end


  // Generate desired cuts
  if (NumWords == 64 && DataWidth == 64 && P1L1) begin: gen_64x64xBx1
    logic [63:0] wdata64, rdata64, bm64;

    assign rdata_o = rdata64;
    assign wdata64 = wdata_i;
    assign bm64    = bm;

    RM_IHPSG13_1P_64x64_c2_bm_bist i_cut (
      .A_CLK   ( clk_i    ),
      .A_DLY   ( impl_i  ),
      .A_ADDR  ( addr_i [0][5:0] ),
      .A_BM    ( bm64     ),
      .A_MEN   ( req_i    ),
      .A_WEN   ( we_i     ),
      .A_REN   ( ~we_i    ),
      .A_DIN   ( wdata64  ),
      .A_DOUT       ( rdata64  ),
      .A_BIST_CLK   ( clk_i         ),
      .A_BIST_ADDR  ( march_addr    ),
      .A_BIST_DIN   ( march_wdata   ),
      .A_BIST_BM    ( march_bitmask ),
      .A_BIST_MEN   ( march_memen   ),
      .A_BIST_WEN   ( march_memwen  ),
      .A_BIST_REN   ( march_memren  ),
      .A_BIST_EN    ( march_bisten  )
    );

  end else if (NumWords == 256 & DataWidth == 64 & P1L1) begin : gen_256x64xBx1
    logic [63:0] wdata64, rdata64, bm64;

    assign rdata_o = rdata64;
    assign wdata64 = wdata_i;
    assign bm64    = bm;

    RM_IHPSG13_1P_256x64_c2_bm_bist i_cut (
      .A_CLK   ( clk_i    ),
      .A_DLY   ( impl_i  ),
      .A_ADDR  ( addr_i [0][7:0] ),
      .A_BM    ( bm64     ),
      .A_MEN   ( req_i    ),
      .A_WEN   ( we_i     ),
      .A_REN   ( ~we_i    ),
      .A_DIN        ( wdata64  ),
      .A_DOUT       ( rdata64  ),
      .A_BIST_CLK   ( clk_i         ),
      .A_BIST_ADDR  ( march_addr    ),
      .A_BIST_DIN   ( march_wdata   ),
      .A_BIST_BM    ( march_bitmask ),
      .A_BIST_MEN   ( march_memen   ),
      .A_BIST_WEN   ( march_memwen  ),
      .A_BIST_REN   ( march_memren  ),
      .A_BIST_EN    ( march_bisten    )
    );

  end else if (NumWords == 512 & DataWidth == 64 & P1L1) begin : gen_512x64xBx1
    logic [63:0] wdata64, rdata64, bm64;

    assign rdata_o = rdata64;
    assign wdata64 = wdata_i;
    assign bm64    = bm;

    RM_IHPSG13_1P_512x64_c2_bm_bist i_cut (
      .A_CLK   ( clk_i    ),
      .A_DLY   ( impl_i  ),
      .A_ADDR  ( addr_i [0][8:0] ),
      .A_BM    ( bm64     ),
      .A_MEN   ( req_i    ),
      .A_WEN   ( we_i     ),
      .A_REN   ( ~we_i    ),
      .A_DIN        ( wdata64  ),
      .A_DOUT       ( rdata64  ),
      .A_BIST_CLK   ( clk_i         ),
      .A_BIST_ADDR  ( march_addr    ),
      .A_BIST_DIN   ( march_wdata   ),
      .A_BIST_BM    ( march_bitmask ),
      .A_BIST_MEN   ( march_memen   ),
      .A_BIST_WEN   ( march_memwen  ),
      .A_BIST_REN   ( march_memren  ),
      .A_BIST_EN    ( march_bisten    )
    );

  end else if (NumWords == 1024 & DataWidth == 64 & P1L1) begin : gen_1024x64xBx1
    logic [63:0] wdata64, rdata64, bm64;

    assign rdata_o = rdata64;
    assign wdata64 = wdata_i;
    assign bm64    = bm;

    RM_IHPSG13_1P_1024x64_c2_bm_bist i_cut (
       .A_CLK   ( clk_i    ),
       .A_DLY   ( impl_i  ),
       .A_ADDR  ( addr_i [0][9:0] ),
       .A_BM    ( bm64     ),
       .A_MEN   ( req_i    ),
       .A_WEN   ( we_i     ),
       .A_REN   ( ~we_i    ),
       .A_DIN        ( wdata64  ),
       .A_DOUT       ( rdata64  ),
       .A_BIST_CLK   ( clk_i         ),
       .A_BIST_ADDR  ( march_addr    ),
       .A_BIST_DIN   ( march_wdata   ),
       .A_BIST_BM    ( march_bitmask ),
       .A_BIST_MEN   ( march_memen   ),
       .A_BIST_WEN   ( march_memwen  ),
       .A_BIST_REN   ( march_memren  ),
       .A_BIST_EN    ( march_bisten    )
      );

  end else if (NumWords == 2048 & DataWidth == 64 & P1L1) begin : gen_2048x64xBx1
    logic [63:0] wdata64, rdata64, bm64;

    assign rdata_o = rdata64;
    assign wdata64 = wdata_i;
    assign bm64    = bm;

    RM_IHPSG13_1P_2048x64_c2_bm_bist i_cut (
       .A_CLK   ( clk_i    ),
       .A_DLY   ( impl_i   ),
       .A_ADDR  ( addr_i [0][10:0] ),
       .A_BM    ( bm64     ),
       .A_MEN   ( req_i    ),
       .A_WEN   ( we_i     ),
       .A_REN   ( ~we_i    ),
       .A_DIN        ( wdata64  ),
       .A_DOUT       ( rdata64  ),
       .A_BIST_CLK   ( clk_i         ),
       .A_BIST_ADDR  ( march_addr    ),
       .A_BIST_DIN   ( march_wdata   ),
       .A_BIST_BM    ( march_bitmask ),
       .A_BIST_MEN   ( march_memen   ),
       .A_BIST_WEN   ( march_memwen  ),
       .A_BIST_REN   ( march_memren  ),
       .A_BIST_EN    ( march_bisten    )
      );
  end else if (NumWords == 512 && DataWidth == 32 && P1L1) begin: gen_512x32xBx1
    logic [63:0] wdata64, rdata64, bm64;
    logic [63:0] wdata64_bist, bm64_bist;
    logic sel_d, sel_q;

    // Two 32-bit words per 64-bit row, interleaved bit by bit (shorter routing).
    // The address LSB picks even or odd bits. The BIST path does the same.
    always_comb begin : gen_bit_interleaving
      for (int i = 0; i < 32; i++) begin
          wdata64[2*i]   = wdata_i[0][i];
          bm64[2*i]      = bm[0][i] & ~addr_i[0][0];
          wdata64[2*i+1] = wdata_i[0][i];
          bm64[2*i+1]    = bm[0][i] & addr_i[0][0];

          wdata64_bist[2*i]   = march_wdata[i];
          bm64_bist[2*i]      = march_bitmask[i] & ~march_addr[0];
          wdata64_bist[2*i+1] = march_wdata[i];
          bm64_bist[2*i+1]    = march_bitmask[i] & march_addr[0];

          if(~sel_q) begin
            rdata_o[0][i] = rdata64[2*i];
          end else begin
            rdata_o[0][i] = rdata64[2*i+1];
          end
      end
    end

    // Address LSB of the read, used to pick the half one cycle later
    assign sel_d = march_bisten ? march_addr[0]: addr_i[0][0];

    logic sel_en;
    assign sel_en = march_bisten ? march_memren : (req_i & ~we_i);

    always_ff @(posedge clk_i or negedge rst_ni) begin : proc_mem_sel_q
      if(~rst_ni)             sel_q <= '0;
      else if (sel_en) sel_q <= sel_d;
    end

    RM_IHPSG13_1P_256x64_c2_bm_bist i_cut (
     .A_CLK   ( clk_i   ),
     .A_DLY   ( impl_i  ),
     .A_ADDR  ( addr_i [0][8:1] ),
     .A_BM    ( bm64    ),
     .A_MEN   ( req_i   ),
     .A_WEN   ( we_i    ),
     .A_REN   ( ~we_i   ),
     .A_DIN        ( wdata64 ),
     .A_DOUT       ( rdata64 ),
     .A_BIST_CLK   ( clk_i           ),
     .A_BIST_ADDR  ( march_addr[8:1] ),
     .A_BIST_DIN   ( wdata64_bist    ),
     .A_BIST_BM    ( bm64_bist       ),
     .A_BIST_MEN   ( march_memen     ),
     .A_BIST_WEN   ( march_memwen    ),
     .A_BIST_REN   ( march_memren    ),
     .A_BIST_EN    ( march_bisten      )
    );

  end else if (NumWords == 1024 && DataWidth == 32 && P1L1) begin: gen_1024x32xBx1
    logic [63:0] wdata64, rdata64, bm64;
    logic [63:0] wdata64_bist, bm64_bist;
    logic sel_d, sel_q;

    // Two 32-bit words per 64-bit row, interleaved bit by bit (shorter routing).
    // The address LSB picks even or odd bits. The BIST path does the same.
    always_comb begin : gen_bit_interleaving
      for (int i = 0; i < 32; i++) begin
          wdata64[2*i]   = wdata_i[0][i];
          bm64[2*i]      = bm[0][i] & ~addr_i[0][0];
          wdata64[2*i+1] = wdata_i[0][i];
          bm64[2*i+1]    = bm[0][i] & addr_i[0][0];

          wdata64_bist[2*i]   = march_wdata[i];
          bm64_bist[2*i]      = march_bitmask[i] & ~march_addr[0];
          wdata64_bist[2*i+1] = march_wdata[i];
          bm64_bist[2*i+1]    = march_bitmask[i] & march_addr[0];

          if(~sel_q) begin
            rdata_o[0][i] = rdata64[2*i];
          end else begin
            rdata_o[0][i] = rdata64[2*i+1];
          end
      end
    end

    // Address LSB of the read, used to pick the half one cycle later
    assign sel_d = march_bisten ? march_addr[0]: addr_i[0][0];

    logic sel_en;
    assign sel_en = march_bisten ? march_memren : (req_i & ~we_i);

    always_ff @(posedge clk_i or negedge rst_ni) begin : proc_mem_sel_q
      if(~rst_ni)             sel_q <= '0;
      else if (sel_en) sel_q <= sel_d;
    end


    RM_IHPSG13_1P_512x64_c2_bm_bist i_cut (
     .A_CLK   ( clk_i   ),
     .A_DLY   ( impl_i  ),
     .A_ADDR  ( addr_i [0][9:1] ),
     .A_BM    ( bm64    ),
     .A_MEN   ( req_i   ),
     .A_WEN   ( we_i    ),
     .A_REN   ( ~we_i   ),
     .A_DIN        ( wdata64 ),
     .A_DOUT       ( rdata64 ),
     .A_BIST_CLK   ( clk_i           ),
     .A_BIST_ADDR  ( march_addr[9:1] ),
     .A_BIST_DIN   ( wdata64_bist    ),
     .A_BIST_BM    ( bm64_bist       ),
     .A_BIST_MEN   ( march_memen     ),
     .A_BIST_WEN   ( march_memwen    ),
     .A_BIST_REN   ( march_memren    ),
     .A_BIST_EN    ( march_bisten      )
    );
  end else if (NumWords == 2048 && DataWidth == 32 && P1L1) begin: gen_2048x32xBx1
    logic [63:0] wdata64, rdata64, bm64;
    logic [63:0] wdata64_bist, bm64_bist;
    logic sel_d, sel_q;

    // Two 32-bit words per 64-bit row, interleaved bit by bit (shorter routing).
    // The address LSB picks even or odd bits. The BIST path does the same.
    always_comb begin : gen_bit_interleaving
      for (int i = 0; i < 32; i++) begin
          wdata64[2*i]   = wdata_i[0][i];
          bm64[2*i]      = bm[0][i] & ~addr_i[0][0];
          wdata64[2*i+1] = wdata_i[0][i];
          bm64[2*i+1]    = bm[0][i] & addr_i[0][0];

          wdata64_bist[2*i]   = march_wdata[i];
          bm64_bist[2*i]      = march_bitmask[i] & ~march_addr[0];
          wdata64_bist[2*i+1] = march_wdata[i];
          bm64_bist[2*i+1]    = march_bitmask[i] & march_addr[0];

          if(~sel_q) begin
            rdata_o[0][i] = rdata64[2*i];
          end else begin
            rdata_o[0][i] = rdata64[2*i+1];
          end
      end
    end

    // Address LSB of the read, used to pick the half one cycle later
    assign sel_d = march_bisten ? march_addr[0]: addr_i[0][0];

    logic sel_en;
    assign sel_en = march_bisten ? march_memren : (req_i & ~we_i);

    always_ff @(posedge clk_i or negedge rst_ni) begin : proc_mem_sel_q
      if(~rst_ni)             sel_q <= '0;
      else if (sel_en) sel_q <= sel_d;
    end

    RM_IHPSG13_1P_1024x64_c2_bm_bist i_cut (
     .A_CLK   ( clk_i   ),
     .A_DLY   ( impl_i  ),
     .A_ADDR  ( addr_i [0][10:1] ),
     .A_BM    ( bm64    ),
     .A_MEN   ( req_i   ),
     .A_WEN   ( we_i    ),
     .A_REN   ( ~we_i   ),
     .A_DIN        ( wdata64 ),
     .A_DOUT       ( rdata64 ),
     .A_BIST_CLK   ( clk_i            ),
     .A_BIST_ADDR  ( march_addr[10:1] ),
     .A_BIST_DIN   ( wdata64_bist     ),
     .A_BIST_BM    ( bm64_bist        ),
     .A_BIST_MEN   ( march_memen      ),
     .A_BIST_WEN   ( march_memwen     ),
     .A_BIST_REN   ( march_memren     ),
     .A_BIST_EN    ( march_bisten       )
    );

  end else if (NumWords == 2048 & DataWidth == 64 & P1L1) begin : gen_2048x64xBx1
    logic [63:0] wdata64, rdata64, bm64;

    assign rdata_o = rdata64;
    assign wdata64 = wdata_i;
    assign bm64    = bm;

    RM_IHPSG13_1P_2048x64_c2_bm_bist i_cut (
       .A_CLK   ( clk_i    ),
       .A_DLY   ( impl_i   ),
       .A_ADDR  ( addr_i [0][10:0] ),
       .A_BM    ( bm64     ),
       .A_MEN   ( req_i    ),
       .A_WEN   ( we_i     ),
       .A_REN   ( ~we_i    ),
       .A_DIN        ( wdata64  ),
       .A_DOUT       ( rdata64  ),
       .A_BIST_CLK   ( clk_i         ),
       .A_BIST_ADDR  ( march_addr    ),
       .A_BIST_DIN   ( march_wdata   ),
       .A_BIST_BM    ( march_bitmask ),
       .A_BIST_MEN   ( march_memen   ),
       .A_BIST_WEN   ( march_memwen  ),
       .A_BIST_REN   ( march_memren  ),
       .A_BIST_EN    ( march_bisten    )
      );

  end else begin : gen_blackbox

  `ifndef SYNTHESIS
    initial $fatal("No tc_sram for %m: NumWords %0d, DataWidth %0d NumPorts %0d, Latency %0d",
        NumWords, DataWidth, NumPorts);
  `endif

  // Instantiate a non-linkable blackbox with parameters for debugging
  `ifdef SYNTHESIS
    (* dont_touch = "true" *)
    tc_sram_blackbox #(
      .NumWords     ( NumWords    ),
      .DataWidth    ( DataWidth   ),
      .ByteWidth    ( ByteWidth   ),
      .NumPorts     ( NumPorts    ),
      .Latency      ( Latency     ),
      .SimInit      ( SimInit     ),
      .PrintSimCfg  ( PrintSimCfg ),
      .ImplKey      ( ImplKey     )
    ) i_sram_blackbox ();
  `endif

end

endmodule
