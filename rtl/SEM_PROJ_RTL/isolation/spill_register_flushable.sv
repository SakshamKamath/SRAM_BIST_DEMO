// Copyright 2021 ETH Zurich and University of Bologna.
//
// Copyright and related rights are licensed under the Solderpad Hardware
// License, Version 0.51 (the "License"); you may not use this file except in
// compliance with the License. You may obtain a copy of the License at
// http://solderpad.org/licenses/SHL-0.51. Unless required by applicable law
// or agreed to in writing, software, hardware and materials distributed under
// this License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR
// CONDITIONS OF ANY KIND, either express or implied. See the License for the
// specific language governing permissions and limitations under the License.
//
// Fabian Schuiki <fschuiki@iis.ee.ethz.ch>

`include "common_cells/assertions.svh"

/// A register with handshakes that completely cuts any combinational paths
/// between the input and output. This spill register can be flushed.
module spill_register_flushable_mod #(
  parameter type T           = logic,
  parameter bit  Bypass      = 1'b0,  // make this spill register transparent
  // Isolation: drive valid_o from the scan cell for one step cycle.
  // Keep 0 for outputs that face a functional manager or subordinate.
  parameter bit  IsolDriveValid = 1'b0,
  // Isolation: assert ready_o in the step cycle.
  parameter bit  IsolDriveReady = 1'b0
) (
  input  logic clk_i   ,
  input  logic rst_ni  ,
  input  logic valid_i ,
  input  logic flush_i ,
  output logic ready_o ,
  input  T     data_i  ,
  output logic valid_o ,
  input  logic ready_i ,
  output T     data_o  ,

  // JTAG isolation chain
  input  logic isol_en_i,
  input  logic capture_dr_i,
  input  logic shift_dr_i,
  input  logic update_dr_i,
  // Capture-DR always loads the live input, also after a step
  input  logic isol_cap_live_i,
  // High in the step cycle if the cell's valid bit is set
  output logic isol_step_valid_o,
  input  logic tdi_i,
  output logic tdo_o

);

// Isolation (isol_en_i = 1): the A register becomes a scan cell.
// Shift:   TDI -> valid_q -> a_data_q -> TDO (bit 0 next to TDO).
// Update:  b_data_q <- a_data_q, valid_upd_q <- valid_q, and one step cycle follows.
// Step:    for one clock, valid_o = valid_upd_q (if IsolDriveValid) and ready_o = 1
//          (if IsolDriveReady). The cell samples data_i and valid_i of that cycle.
// Capture: loads data_i / valid_i, unless a step was sampled since the last Update
//          (with isol_cap_live_i: always at Capture-DR, never at the step).


  if (Bypass) begin : gen_bypass
    assign valid_o = valid_i;
    assign ready_o = ready_i;
    assign data_o  = data_i;
    assign tdo_o   = tdi_i;
    assign isol_step_valid_o = 1'b0;

  end else begin : gen_spill_reg
    // The A register.
    T a_data_q;
    logic a_full_q;
    logic a_fill, a_drain;

    T a_data_d;
    localparam int unsigned TDataBits = $bits(T);

    // Valid bit of the scan cell (req or rvalid of the payload)
    logic valid_q, valid_d;
    logic valid_upd_q;
    logic step_q, stepped_q;

    always_ff @(posedge clk_i or negedge rst_ni) begin : ps_isol_hs
      if (!rst_ni) begin
        valid_q     <= 1'b0;
        valid_upd_q <= 1'b0;
        step_q      <= 1'b0;
        stepped_q   <= 1'b0;
      end else if (!isol_en_i) begin
        valid_q     <= 1'b0;
        valid_upd_q <= 1'b0;
        step_q      <= 1'b0;
        stepped_q   <= 1'b0;
      end else begin
        valid_q <= valid_d;
        step_q  <= update_dr_i;  // one step per Update-DR
        if (update_dr_i) begin
          valid_upd_q <= valid_q;
          stepped_q <= 1'b0;
        end else if (step_q) begin
          stepped_q <= 1'b1;
        end
      end
    end


    always_ff @(posedge clk_i or negedge rst_ni) begin : ps_a_data
      if (!rst_ni)
        a_data_q <= T'('0);
      else 
        a_data_q <= a_data_d;
    end

    always_comb begin
      a_data_d = a_data_q;
      valid_d  = valid_q;

      if (isol_en_i && shift_dr_i) begin
        valid_d  = tdi_i;
        a_data_d = T'({valid_q, a_data_q[TDataBits-1:1]});
      end
      else if (isol_en_i && capture_dr_i && (!stepped_q || isol_cap_live_i)) begin // capture
        valid_d  = valid_i;
        a_data_d = data_i;
      end
      else if (isol_en_i && step_q && !isol_cap_live_i) begin // step
        valid_d  = valid_i;
        a_data_d = data_i;
      end
      else if (a_fill) begin
        a_data_d = data_i;
      end
    end

    always_ff @(posedge clk_i or negedge rst_ni) begin : ps_a_full
      if (!rst_ni)
        a_full_q <= 0;
      else if (isol_en_i) // scan data, not a pending transfer
        a_full_q <= 0;
      else if (a_fill || a_drain)
        a_full_q <= a_fill;
    end


    // The B register.
    T b_data_q;
    logic b_full_q;
    logic b_fill, b_drain;

    T b_data_d;

    always_ff @(posedge clk_i or negedge rst_ni) begin : ps_b_data
      if (!rst_ni)
        b_data_q <= T'('0);
      else
        b_data_q <= b_data_d;
    end

    always_comb begin
      b_data_d = b_data_q;

      if (isol_en_i && update_dr_i) begin
        b_data_d = a_data_q;
      end
      else if (b_fill) begin
        b_data_d = a_data_q;
      end
    end


    always_ff @(posedge clk_i or negedge rst_ni) begin : ps_b_full
      if (!rst_ni)
        b_full_q <= 0;
      else if (isol_en_i)
        b_full_q <= 0;
      else if (b_fill || b_drain)
        b_full_q <= b_fill;
    end


    // Fill the A register when the A or B register is empty. Drain the A register
    // whenever it is full and being filled, or if a flush is requested.
    assign a_fill = valid_i && ready_o && (!flush_i) && (!isol_en_i);
    assign a_drain = (a_full_q && !b_full_q) || flush_i;

    // Fill the B register whenever the A register is drained, but the downstream
    // circuit is not ready. Drain the B register whenever it is full and the
    // downstream circuit is ready, or if a flush is requested.
    assign b_fill = a_drain && (!ready_i) && (!flush_i);
    assign b_drain = (b_full_q && ready_i) || flush_i;

    // We can accept input as long as register B is not full.
    // Note: flush_i and valid_i must not be high at the same time,
    // otherwise an invalid handshake may occur
    // Isolation: ready_o / valid_o only in the step cycle, if enabled
    assign ready_o = isol_en_i ? (IsolDriveReady && step_q)
                               : (!a_full_q || !b_full_q);

    // The unit provides output as long as one of the registers is filled.
    assign valid_o = isol_en_i ? (IsolDriveValid && step_q && valid_upd_q)
                               : (a_full_q | b_full_q);

    // We empty the spill register before the slice register.
    assign data_o = isol_en_i ? b_data_q: (b_full_q ? b_data_q : a_data_q);

    assign tdo_o   = isol_en_i ? a_data_q[0] : tdi_i;
    assign isol_step_valid_o = isol_en_i && step_q && valid_upd_q;

    `ifndef COMMON_CELLS_ASSERTS_OFF
    `ASSERT(flush_valid, flush_i |-> ~valid_i, clk_i, !rst_ni,
           "Trying to flush and feed the spill register simultaneously. You will lose data!")
   `endif
  end
endmodule
