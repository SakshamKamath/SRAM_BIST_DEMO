// Behavioural model of the IHP SRAM core with fault injection, used by
// tc_sram_impl_fault.sv. Each MASK_* parameter holds one bit mask per address;
// a set bit puts that fault on that bit.

module SRAM_1P_behavioral_bm_bist (
    A_ADDR,
    A_DIN,
    A_BM,
    A_MEN,
    A_WEN,
    A_REN,
    A_CLK,
    A_DLY,
    A_DOUT,

    A_BIST_EN,
    A_BIST_ADDR,
    A_BIST_DIN,
    A_BIST_BM,
    A_BIST_MEN,
    A_BIST_WEN,
    A_BIST_REN,
    A_BIST_CLK
);

parameter P_DATA_WIDTH = 24;
parameter P_ADDR_WIDTH = 8;
localparam MEM_DEPTH   = 2**(P_ADDR_WIDTH);

parameter EN_FAULT_INJECTION = 1'b0;   // master enable

parameter [P_DATA_WIDTH-1:0] MASK_SAF_0  [0:MEM_DEPTH-1] = '{default: '0}; // stuck-at-0
parameter [P_DATA_WIDTH-1:0] MASK_SAF_1  [0:MEM_DEPTH-1] = '{default: '0}; // stuck-at-1
parameter [P_DATA_WIDTH-1:0] MASK_TF_01  [0:MEM_DEPTH-1] = '{default: '0}; // 0->1 transition fails
parameter [P_DATA_WIDTH-1:0] MASK_TF_10  [0:MEM_DEPTH-1] = '{default: '0}; // 1->0 transition fails
parameter [P_DATA_WIDTH-1:0] MASK_RDF    [0:MEM_DEPTH-1] = '{default: '0}; // read destructive
parameter [P_DATA_WIDTH-1:0] MASK_IRF    [0:MEM_DEPTH-1] = '{default: '0}; // incorrect read
parameter [P_DATA_WIDTH-1:0] MASK_DRDF   [0:MEM_DEPTH-1] = '{default: '0}; // deceptive read destructive
parameter [P_DATA_WIDTH-1:0] MASK_WDF    [0:MEM_DEPTH-1] = '{default: '0}; // write disturb

// Coupling faults: [aggressor address][victim address] -> victim bits that flip

parameter [P_DATA_WIDTH-1:0] MASK_CF_WRITE [0:MEM_DEPTH-1][0:MEM_DEPTH-1] = '{default: '{default: '0}};
parameter [P_DATA_WIDTH-1:0] MASK_CF_READ  [0:MEM_DEPTH-1][0:MEM_DEPTH-1] = '{default: '{default: '0}};

input wire  [P_ADDR_WIDTH-1:0]  A_ADDR;
input wire  [P_DATA_WIDTH-1:0]  A_DIN;
input wire  [P_DATA_WIDTH-1:0]  A_BM;
input wire                      A_MEN;
input wire                      A_WEN;
input wire                      A_REN;
input wire                      A_CLK;
input wire                      A_DLY;
output wire [P_DATA_WIDTH-1:0]  A_DOUT;

input wire                      A_BIST_EN;
input wire  [P_ADDR_WIDTH-1:0]  A_BIST_ADDR;
input wire  [P_DATA_WIDTH-1:0]  A_BIST_DIN;
input wire  [P_DATA_WIDTH-1:0]  A_BIST_BM;
input wire                      A_BIST_MEN;
input wire                      A_BIST_WEN;
input wire                      A_BIST_REN;
input wire                      A_BIST_CLK;

reg [P_DATA_WIDTH-1:0] memory [0:MEM_DEPTH-1];
reg [P_DATA_WIDTH-1:0] dr_r;

wire [P_ADDR_WIDTH-1:0] ADDR_MUX;
wire [P_DATA_WIDTH-1:0] DIN_MUX;
wire [P_DATA_WIDTH-1:0] BM_MUX;
wire                    MEN_MUX;
wire                    WEN_MUX;
wire                    REN_MUX;
wire                    CLK_MUX;

// BIST port takes over while A_BIST_EN is set
assign ADDR_MUX = (A_BIST_EN == 1'b1) ? A_BIST_ADDR : A_ADDR;
assign DIN_MUX  = (A_BIST_EN == 1'b1) ? A_BIST_DIN  : A_DIN;
assign BM_MUX   = (A_BIST_EN == 1'b1) ? A_BIST_BM   : A_BM;
assign MEN_MUX  = (A_BIST_EN == 1'b1) ? A_BIST_MEN  : A_MEN;
assign WEN_MUX  = (A_BIST_EN == 1'b1) ? A_BIST_WEN  : A_WEN;
assign REN_MUX  = (A_BIST_EN == 1'b1) ? A_BIST_REN  : A_REN;
assign CLK_MUX  = (A_BIST_EN == 1'b1) ? A_BIST_CLK  : A_CLK;

reg [P_DATA_WIDTH-1:0] write_data;
reg [P_DATA_WIDTH-1:0] current_mem;
integer i, v_addr;

always @(posedge CLK_MUX) begin
    if (MEN_MUX == 1'b1) begin
        // Write
        if (WEN_MUX == 1'b1) begin
            current_mem = memory[ADDR_MUX];
            write_data = (current_mem & ~BM_MUX) | (DIN_MUX & BM_MUX);

            if (EN_FAULT_INJECTION) begin
                for (i = 0; i < P_DATA_WIDTH; i = i + 1) begin
                    if (BM_MUX[i]) begin
                        if (MASK_TF_01[ADDR_MUX][i] && !current_mem[i] && DIN_MUX[i]) begin
                            write_data[i] = 1'b0;
                        end
                        if (MASK_TF_10[ADDR_MUX][i] && current_mem[i] && !DIN_MUX[i]) begin
                            write_data[i] = 1'b1;
                        end
                        if (MASK_WDF[ADDR_MUX][i]) begin
                            write_data[i] = ~write_data[i];
                        end
                    end
                end

                // Coupling faults triggered by a write
                for (v_addr = 0; v_addr < MEM_DEPTH; v_addr = v_addr + 1) begin
                    if (MASK_CF_WRITE[ADDR_MUX][v_addr] != '0) begin
                        memory[v_addr] = memory[v_addr] ^ MASK_CF_WRITE[ADDR_MUX][v_addr];
                    end
                end
            end

            memory[ADDR_MUX] = write_data;

            if (REN_MUX == 1'b1) begin
                dr_r <= write_data;
            end
        end

        // Read
        else if (REN_MUX == 1'b1) begin
            dr_r <= memory[ADDR_MUX];

            if (EN_FAULT_INJECTION) begin
                // IRF: wrong value read, cell unchanged
                if (MASK_IRF[ADDR_MUX] != '0) begin
                    dr_r <= memory[ADDR_MUX] ^ MASK_IRF[ADDR_MUX];
                end

                // RDF: cell flips, wrong value read
                if (MASK_RDF[ADDR_MUX] != '0) begin
                    dr_r             <= memory[ADDR_MUX] ^ MASK_RDF[ADDR_MUX];
                    memory[ADDR_MUX] = memory[ADDR_MUX] ^ MASK_RDF[ADDR_MUX];
                end

                // DRDF: correct value read, cell flips afterwards
                if (MASK_DRDF[ADDR_MUX] != '0) begin
                    dr_r             <= memory[ADDR_MUX];
                    memory[ADDR_MUX] = memory[ADDR_MUX] ^ MASK_DRDF[ADDR_MUX];
                end

                // Coupling faults triggered by a read
                for (v_addr = 0; v_addr < MEM_DEPTH; v_addr = v_addr + 1) begin
                    if (MASK_CF_READ[ADDR_MUX][v_addr] != '0) begin
                        memory[v_addr] = memory[v_addr] ^ MASK_CF_READ[ADDR_MUX][v_addr];
                    end
                end
            end
        end

        // Stuck-at faults override the cell after every access
        if (EN_FAULT_INJECTION) begin
            for (i = 0; i < MEM_DEPTH; i = i + 1) begin
                if (MASK_SAF_0[i] != '0 || MASK_SAF_1[i] != '0) begin
                    memory[i] = (memory[i] & ~MASK_SAF_0[i]) | MASK_SAF_1[i];
                end
            end
        end

    end
end

assign A_DOUT = dr_r;

endmodule
