`include "common_cells/assertions.svh"

module vad_core #(
    parameter int FRAME_SIZE = 320
)(
    input logic        clk_sys_i,
    input logic        rst_sys_ni,

    input logic        vad_wakeup_i,

    output logic [$clog2(FRAME_SIZE)-1:0] sram_addr_o,
    input  logic [15:0]                   sram_data_i,

    output logic        speech_detected_o,

    input logic vad_enable_i,

    input logic [31:0] energy_threshold_i,
    input logic [15:0] zcr_threshold_i,

    // Observability: last frame result, written by software and evaluated with eval_i
    input  logic        last_energy_lo_we_i,
    input  logic        last_energy_hi_we_i,
    input  logic        last_zcr_we_i,
    input  logic [31:0] last_wdata_i,
    input  logic        eval_i,
    output logic [47:0] last_energy_o,
    output logic [15:0] last_zcr_o
);

typedef enum logic [2:0] {
    IDLE,
    READ_WAIT,
    READ_REG,   // Testability: the SRAM read data passes one more register (see vad_frame_sram)
    PROCESS,
    DECIDE
} state_e;

state_e state_q, state_d;

typedef logic [$clog2(FRAME_SIZE)-1:0] frame_addr_t;

frame_addr_t addr_q, addr_d;
logic [47:0] energy_acc_q, energy_acc_d;
logic [15:0] zcr_acc_q, zcr_acc_d;
logic        prev_sign_q, prev_sign_d;
// Observability: last frame result
logic [47:0] last_energy_q, last_energy_d;
logic [15:0] last_zcr_q, last_zcr_d;

// Observability: comparator shared by the frame decision and EVAL
logic [47:0] decide_energy;
logic [15:0] decide_zcr;
logic        decide_speech;

logic signed [15:0] current_sample;
logic signed [31:0] squared_sample;
logic signed [31:0] sample_32;

// The I2S wrapper is off by one bit: bit 15 is noise and the sign is bit 14.
// Rebuild the sample by repeating bit 14 and dropping bit 15.
assign current_sample = {sram_data_i[14], sram_data_i[14:0]};

assign sample_32 = {{16{current_sample[15]}}, current_sample};
assign squared_sample = sample_32 * sample_32;

assign decide_energy = (state_q == DECIDE) ? energy_acc_q : last_energy_q;
assign decide_zcr    = (state_q == DECIDE) ? zcr_acc_q    : last_zcr_q;
// <= so that a ZCR equal to the threshold still counts as speech
assign decide_speech = vad_enable_i && (decide_energy > {16'b0, energy_threshold_i}) &&
                       (decide_zcr <= zcr_threshold_i);

always_comb begin
    state_d      = state_q;
    addr_d       = addr_q;
    energy_acc_d = energy_acc_q;
    zcr_acc_d    = zcr_acc_q;
    prev_sign_d  = prev_sign_q;
    speech_detected_o = 1'b0;

    // Observability: software writes to the last frame result
    last_energy_d = last_energy_q;
    last_zcr_d    = last_zcr_q;
    if (last_energy_lo_we_i) last_energy_d[31:0]  = last_wdata_i;
    if (last_energy_hi_we_i) last_energy_d[47:32] = last_wdata_i[15:0];
    if (last_zcr_we_i)       last_zcr_d           = last_wdata_i[15:0];

    case(state_q)
        IDLE: begin
            addr_d       = '0;
            energy_acc_d = '0;
            zcr_acc_d    = '0;
            prev_sign_d  = 1'b0;

            // Observability: EVAL
            if (eval_i) begin
                speech_detected_o = decide_speech;
            end

            if (vad_wakeup_i) begin
                state_d = READ_WAIT;
            end
        end

        READ_WAIT: begin
            // wait one cycle for the SRAM read data
            state_d = READ_REG;
        end

        READ_REG: begin
            // Testability: one more cycle for the read-data register (see vad_frame_sram)
            state_d = PROCESS;
        end

        PROCESS: begin
            // accumulate energy
            energy_acc_d = energy_acc_q + {16'b0, squared_sample};

            // count zero crossings
            if (addr_q > 0 && (current_sample[15] != prev_sign_q)) begin
                zcr_acc_d = zcr_acc_q + 1;
            end

            // Store current sign
            prev_sign_d = current_sample[15];

            if(addr_q == frame_addr_t'(FRAME_SIZE - 1)) begin
                state_d = DECIDE;
            end else begin
                addr_d = addr_q + frame_addr_t'(1);
                state_d = READ_WAIT;
            end
        end

        DECIDE: begin
            speech_detected_o = decide_speech;

            // Observability: keep the frame result
            last_energy_d = energy_acc_q;
            last_zcr_d    = zcr_acc_q;

            // clear the accumulators for the next frame
            addr_d       = '0;
            energy_acc_d = '0;
            zcr_acc_d    = '0;
            prev_sign_d  = 1'b0;

            state_d = IDLE;
        end

        default: state_d = IDLE;

    endcase
end

always_ff @(posedge clk_sys_i or negedge rst_sys_ni) begin
    if(!rst_sys_ni) begin
        state_q    <= IDLE;
        addr_q     <= '0;
        energy_acc_q <= '0;
        zcr_acc_q   <= '0;
        prev_sign_q <= 1'b0;
        last_energy_q <= '0;
        last_zcr_q    <= '0;
    end else begin
        state_q     <= state_d;
        addr_q      <= addr_d;
        energy_acc_q <= energy_acc_d;
        zcr_acc_q   <= zcr_acc_d;
        prev_sign_q <= prev_sign_d;
        last_energy_q <= last_energy_d;
        last_zcr_q    <= last_zcr_d;
    end
end

assign sram_addr_o   = addr_q;
assign last_energy_o = last_energy_q;
assign last_zcr_o    = last_zcr_q;

`ASSERT_INIT(FrameSize, FRAME_SIZE >= 2 && FRAME_SIZE <= 512,
             "FRAME_SIZE must be between 2 and 512 samples")
// Incoming samples must be at least four system cycles apart. A frame arriving
// before processing completes is unsupported by the baseline ping-pong protocol.
`ASSERT(FrameProcessingComplete, vad_wakeup_i |-> state_q == IDLE,
        clk_sys_i, !rst_sys_ni, "A completed frame arrived while the VAD core was busy")

endmodule
