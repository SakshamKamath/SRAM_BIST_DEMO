// March MSS memory BIST controller.
//
//   Stage 0: ↕(w0)
//   Stage 1: ⇑(r0, r0, w1, w1)
//   Stage 2: ⇑(r1, r1, w0, w0)
//   Stage 3: ⇓(r0, r0, w1, w1)
//   Stage 4: ⇓(r1, r1, w0, w0)
//   Stage 5: ↕(r0)
//
// Failing addresses go into a small FIFO. When it is full, the test pauses
// (St_RepairWait) until resume_or_reset_i, so no failing address is lost.

module march_bist_controller #(
    parameter DataWidth      = 32,
    parameter AddrWidth      = 10,
    parameter FifoDepth      = 2,   // FIFO holds 2^FifoDepth addresses

    // Derived, do not override
    parameter NumWords         = 1 << AddrWidth
)
    (
        input  logic tclk_i,
        input  logic trst_ni,

        // Control and status
        input  logic       start_i,
        input  logic       resume_or_reset_i,
        input  logic       erraddr_rd_i,
        output logic [3:0] status_o,          // {pause, fail, busy, done}
        output logic       bist_en_o,

        // Memory port
        input  logic [DataWidth -1:0] rdata_i,
        output logic [AddrWidth -1:0] memaddr_o,
        output logic [DataWidth -1:0] wdata_o,
        output logic                  memen_o,
        output logic                  memren_o,
        output logic                  memwen_o,
        output logic [DataWidth -1:0] membm_o,

        // Head of the failing-address FIFO
        output logic [AddrWidth -1:0] mbist_erraddr_o

    );

import march_pkg::*;

localparam logic [DataWidth-1:0] DATA_ZERO = {DataWidth{1'b0}};
localparam logic [DataWidth-1:0] DATA_ONE  = {DataWidth{1'b1}};


seq_e       seq_d, seq_q;
logic       err_d, err_q;
logic [1:0] sub_op_d, sub_op_q;   // operation within the current address
logic       ren, wen;
logic       is_first_addr, is_last_addr;
logic       read_error;

logic [DataWidth-1:0] wdata;
logic [AddrWidth-1:0] addr_d, addr_q;
logic [AddrWidth-1:0] mbist_erraddr;

assign is_first_addr  = (addr_q == '0);
assign is_last_addr   = (addr_q == NumWords - 1);

logic fifo_wren, fifo_rden;
logic fifo_full, fifo_empty;

// Log each failing address only once
logic read_logged_d, read_logged_q;

// Stage to continue with after a pause
seq_e                    recov_seq_d, recov_seq_q;


always_comb begin
        seq_d         = seq_q;
        addr_d        = addr_q;
        sub_op_d      = sub_op_q;
        err_d         = err_q;
        wen           = 1'b0;
        ren           = 1'b0;
        wdata         = DATA_ZERO;
        fifo_wren     = 1'b0;
        fifo_rden     = erraddr_rd_i;
        read_error    = 1'b0;
        read_logged_d = read_logged_q;

        recov_seq_d    = recov_seq_q;

    // Pause only between addresses (sub_op_q == 0). addr_q already points to the
    // next address, so the test resumes there.
    if (fifo_full && (sub_op_q == 2'd0) &&
        (seq_q != St_Idle) && (seq_q != St_Done) && (seq_q != St_RepairWait)) begin
        seq_d = St_RepairWait;
        recov_seq_d    = seq_q;
    end else begin
        unique case(seq_q)
            St_Idle:    begin
                            if(start_i) begin
                                seq_d         = St_Stage0;
                                addr_d        = '0;   // a previous run ends at the last address
                                sub_op_d      = 2'b0;
                                err_d         = 1'b0;
                                read_logged_d = 1'b0;
                            end
                        end

            // Stage 0: ↕(w0)
            St_Stage0:  begin
                            wen    = 1'b1;
                            wdata  = DATA_ZERO;

                            if (is_last_addr) begin
                                seq_d  = St_Stage1;
                                addr_d = '0;
                            end else begin
                                addr_d = addr_q + 1'b1;
                            end
                        end

            // Stage 1: ⇑(r0, r0, w1, w1)
            St_Stage1:  begin
                            case (sub_op_q)

                                2'd0: begin ren = 1'b1; sub_op_d = 2'd1; end // r0
                                2'd1: begin // check r0, r0
                                    if (rdata_i != DATA_ZERO) begin
                                        read_error = 1'b1;
                                    end
                                    ren      = 1'b1;
                                    sub_op_d = 2'd2;
                                end
                                2'd2: begin // check r0, w1
                                    if (rdata_i != DATA_ZERO) begin
                                        read_error = 1'b1;
                                    end
                                    wen      = 1'b1;
                                    wdata    = DATA_ONE;
                                    sub_op_d = 2'd3;
                                end
                                2'd3: begin // w1
                                    wen      = 1'b1;
                                    wdata    = DATA_ONE;
                                    sub_op_d = 2'd0;
                                    read_logged_d = 1'b0;
                                    if (is_last_addr) begin
                                        seq_d  = St_Stage2;
                                        addr_d = '0;
                                    end else begin
                                        addr_d = addr_q + 1'b1;
                                    end
                                end
                            endcase
                        end

            // Stage 2: ⇑(r1, r1, w0, w0)
            St_Stage2:  begin
                            case (sub_op_q)
                                2'd0: begin ren = 1'b1; sub_op_d = 2'd1; end // r1
                                2'd1: begin // check r1, r1
                                    if (rdata_i != DATA_ONE) begin
                                        read_error = 1'b1;
                                    end
                                    ren      = 1'b1;
                                    sub_op_d = 2'd2;
                                end
                                2'd2: begin // check r1, w0
                                    if (rdata_i != DATA_ONE) begin
                                        read_error = 1'b1;
                                    end
                                    wen      = 1'b1;
                                    wdata    = DATA_ZERO;
                                    sub_op_d = 2'd3;
                                end
                                2'd3: begin // w0
                                    wen      = 1'b1;
                                    wdata    = DATA_ZERO;
                                    sub_op_d = 2'd0;
                                    read_logged_d = 1'b0;
                                    if (is_last_addr) begin
                                        seq_d  = St_Stage3;
                                        addr_d = NumWords - 1; // next stage counts down
                                    end else begin
                                        addr_d = addr_q + 1'b1;
                                    end
                                end
                            endcase
                        end

            // Stage 3: ⇓(r0, r0, w1, w1)
            St_Stage3:  begin
                            case (sub_op_q)
                                2'd0: begin ren = 1'b1; sub_op_d = 2'd1; end
                                2'd1: begin
                                    if (rdata_i != DATA_ZERO) begin
                                        read_error = 1'b1;
                                    end
                                    ren      = 1'b1;
                                    sub_op_d = 2'd2;
                                end
                                2'd2: begin
                                    if (rdata_i != DATA_ZERO) begin
                                        read_error = 1'b1;
                                    end
                                    wen      = 1'b1;
                                    wdata    = DATA_ONE;
                                    sub_op_d = 2'd3;
                                end
                                2'd3: begin
                                    wen           = 1'b1;
                                    wdata         = DATA_ONE;
                                    sub_op_d      = 2'd0;
                                    read_logged_d = 1'b0;
                                    if (is_first_addr) begin
                                        seq_d  = St_Stage4;
                                        addr_d = NumWords - 1;
                                    end else begin
                                        addr_d = addr_q - 1'b1;
                                    end
                                end
                            endcase
                        end

            // Stage 4: ⇓(r1, r1, w0, w0)
            St_Stage4:  begin
                            case (sub_op_q)
                                2'd0: begin ren = 1'b1; sub_op_d = 2'd1; end
                                2'd1: begin
                                    if (rdata_i != DATA_ONE) begin
                                        read_error = 1'b1;
                                    end
                                    ren      = 1'b1;
                                    sub_op_d = 2'd2;
                                end
                                2'd2: begin
                                    if (rdata_i != DATA_ONE) begin
                                        read_error = 1'b1;
                                    end
                                    wen      = 1'b1;
                                    wdata    = DATA_ZERO;
                                    sub_op_d = 2'd3;
                                end
                                2'd3: begin
                                    wen      = 1'b1;
                                    wdata    = DATA_ZERO;
                                    sub_op_d = 2'd0;
                                    read_logged_d = 1'b0;
                                    if (is_first_addr) begin
                                        seq_d  = St_Stage5;
                                        addr_d = '0;
                                    end else begin
                                        addr_d = addr_q - 1'b1;
                                    end
                                end
                            endcase
                        end

            // Stage 5: ↕(r0)
            St_Stage5:  begin
                            case (sub_op_q)
                                2'd0: begin
                                    ren      = 1'b1;
                                    sub_op_d = 2'd1;
                                    // Cleared here: in 2'd1 a new error would set it again
                                    // in the same cycle.
                                    read_logged_d = 1'b0;
                                end
                                2'd1: begin
                                    if (rdata_i != DATA_ZERO) begin
                                        read_error = 1'b1;
                                    end
                                    sub_op_d = 2'd0;
                                    if (is_last_addr) begin
                                        seq_d = St_Done;
                                    end else begin
                                        addr_d = addr_q + 1'b1;
                                    end
                                end
                                default: sub_op_d = 2'd0;
                            endcase
                        end


            St_Done:        begin
                                if(resume_or_reset_i) begin
                                    seq_d = St_Idle;
                                end
                            end

            St_RepairWait:  begin
                                if (resume_or_reset_i) begin
                                    seq_d         = recov_seq_q;
                                    sub_op_d      = 2'd0;
                                    read_logged_d = 1'b0;
                                end
                            end

            default: seq_d = St_Idle;

        endcase
        if (read_error) begin
            err_d = 1'b1;
            if (!read_logged_q && !fifo_full) begin
                fifo_wren     = 1'b1;
                read_logged_d = 1'b1;
            end
        end
    end
end


// Address of the last read, logged when its data turns out wrong
logic [AddrWidth-1:0] err_addr_d, err_addr_q;

always_comb begin
    err_addr_d = err_addr_q;
    if (ren) begin
        err_addr_d = addr_q;
    end
end

always_ff @(posedge tclk_i) begin
    if (!trst_ni) begin
        err_addr_q <= '0;
    end else begin
        err_addr_q <= err_addr_d;
    end
end


generate
    if (FifoDepth > 0) begin : gen_fifo_enabled
        fifo #(
            .FifoDepth(FifoDepth),
            .FifoWidth(AddrWidth)
        ) u_err_fifo (
            .clk_i(tclk_i),
            .rst_ni(trst_ni),
            .wen_i(fifo_wren),
            .ren_i(fifo_rden),
            .data_i(err_addr_q),
            .data_o(mbist_erraddr_o),
            .full_o(fifo_full),
            .empty_o(fifo_empty)
        );
    end else begin : gen_fifo_disabled
        assign fifo_full  = err_q;
        assign fifo_empty = !err_q;
    end

endgenerate

always_ff @(posedge tclk_i) begin
if (!trst_ni) begin
        seq_q         <= St_Idle;
        addr_q        <= '0;
        sub_op_q      <= '0;
        err_q         <= 1'b0;
        read_logged_q <= 1'b0;
        recov_seq_q   <= St_Idle;
    end else begin
        seq_q         <= seq_d;
        addr_q        <= addr_d;
        sub_op_q      <= sub_op_d;
        err_q         <= err_d;
        read_logged_q <= read_logged_d;
        recov_seq_q   <= recov_seq_d;
    end
end

// Status register
logic fail_d, busy_d, done_d, pause_d;
logic fail_q, busy_q, done_q, pause_q;

always_ff @( posedge tclk_i ) begin
    if(!trst_ni) begin
        pause_q <= 1'b0;
        fail_q  <= 1'b0;
        busy_q  <= 1'b0;
        done_q  <= 1'b0;
    end
    else begin
        pause_q <= pause_d;
        fail_q  <= fail_d;
        busy_q  <= busy_d;
        done_q  <= done_d;
    end
end


always_comb begin
    pause_d = (seq_q == St_RepairWait);
    fail_d  = !fifo_empty;
    busy_d  = (seq_q != St_Idle) && (seq_q != St_Done);
    done_d  = (seq_q == St_Done);
end


assign status_o  = {pause_q, fail_q, busy_q, done_q};
assign memaddr_o = addr_q;
assign bist_en_o = (seq_q != St_Idle) && (seq_q != St_Done);
assign wdata_o   = wdata;
assign memwen_o  = wen;
assign memren_o  = ren;
assign memen_o   = busy_d;
assign membm_o   = '1;

endmodule
