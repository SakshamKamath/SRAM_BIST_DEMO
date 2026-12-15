// OBI cuts on every crossbar port, chained into one JTAG scan chain.
// In isolation they cut the crossbar off from managers and subordinates, and
// JTAG drives and observes every port. The address map can be set over JTAG.

module obi_multicut #(
    /// The OBI configuration for the subordinate ports (input ports).
    parameter obi_pkg::obi_cfg_t SbrPortObiCfg      = obi_pkg::ObiDefaultConfig,
    /// The OBI configuration for the manager ports (output ports).
    parameter obi_pkg::obi_cfg_t MgrPortObiCfg      = SbrPortObiCfg,
    /// The request struct for the subordinate ports (input ports).
    parameter type               sbr_port_obi_req_t = logic,
    /// The A channel struct for the subordinate ports (input ports).
    parameter type               sbr_port_a_chan_t  = logic,
    /// The response struct for the subordinate ports (input ports).
    parameter type               sbr_port_obi_rsp_t = logic,
    /// The R channel struct for the subordinate ports (input ports).
    parameter type               sbr_port_r_chan_t  = logic,
    /// The request struct for the manager ports (output ports).
    parameter type               mgr_port_obi_req_t = sbr_port_obi_req_t,
    /// The A channel struct for the manager ports (output ports).
    parameter type               mgr_port_a_chan_t  = logic,
    /// The response struct for the manager ports (output ports).
    parameter type               mgr_port_obi_rsp_t = sbr_port_obi_rsp_t,
    /// The R channel struct for the manager ports (output ports).
    parameter type               mgr_port_r_chan_t  = logic,
    /// The struct type for isolation bus signals
    parameter type               xcnct_isol_misc_t  = logic,
    /// The number of subordinate ports (input ports).
    parameter int unsigned       NumSbrPorts        = 32'd0,
    /// The number of manager ports (output ports).
    parameter int unsigned       NumMgrPorts        = 32'd0,
      /// The maximum number of outstanding transactions.
    parameter int unsigned       NumMaxTrans        = 32'd0,
    /// The number of address rules.
    parameter int unsigned       NumAddrRules       = 32'd0,
    /// The address map rule type.
    parameter type               addr_map_rule_t    = logic,
    /// Bits of an address rule that can be set over JTAG in isolation (1 = from JTAG);
    /// the others keep their value from addr_map_i. Default: every bit.
    parameter logic [$bits(addr_map_rule_t)-1:0] RuleProgMask = '1,
    /// Bypass enable for request side cuts.
    parameter bit [NumSbrPorts-1:0] BypassReqSbr    = '0,
    /// Bypass enable for response side cuts.
    parameter bit [NumSbrPorts-1:0] BypassRspSbr    = '0,
    /// Bypass enable for manager side requests.
    parameter bit [NumMgrPorts-1:0] BypassReqMgr    = '0,
    /// Bypass enable for manager side responses.
    parameter bit [NumMgrPorts-1:0] BypassRspMgr    = '0
) (
    input  logic clk_i,
    input  logic rst_ni,
    // System clock of the subordinates (clk_i is TCK during isolation)
    input  logic sys_clk_i,
    // JTAG
    input  logic tdi_i,
    input  logic isol_en_i,
    // Sub-access mode: subordinate-side cuts may issue one real transaction per step
    input  logic sub_access_i,
    input  logic capture_dr_i,
    input  logic shift_dr_i,
    input  logic update_dr_i,
    output logic tdo_o,

    // Crossbar subordinate ports (face the managers)
    input  sbr_port_obi_req_t [NumSbrPorts-1:0] mst_cut_sbr_ports_req_i, // manager -> xbar
    input  sbr_port_obi_rsp_t [NumSbrPorts-1:0] xbar_cut_sbr_ports_rsp_i, // xbar -> manager

    output sbr_port_obi_req_t [NumSbrPorts-1:0] cut_xbar_sbr_ports_req_o,
    output sbr_port_obi_rsp_t [NumSbrPorts-1:0] cut_mst_sbr_ports_rsp_o,

    // Crossbar manager ports (face the subordinates)
    input  mgr_port_obi_req_t [NumMgrPorts-1:0] xbar_cut_mgr_ports_req_i, // xbar -> subordinate
    input  mgr_port_obi_rsp_t [NumMgrPorts-1:0] slv_cut_mgr_ports_rsp_i, // subordinate -> xbar

    output mgr_port_obi_req_t [NumMgrPorts-1:0] cut_slv_mgr_ports_req_o,
    output mgr_port_obi_rsp_t [NumMgrPorts-1:0] cut_xbar_mgr_ports_rsp_o,

    // Address map and default index (set over JTAG in isolation)
    input  addr_map_rule_t [NumAddrRules-1:0]   addr_map_i,
    input  logic [NumSbrPorts-1:0]              en_default_idx_i,
    input  logic [NumSbrPorts-1:0][cf_math_pkg::idx_width(NumMgrPorts)-1:0] default_idx_i,

    output addr_map_rule_t [NumAddrRules-1:0]   addr_map_o,
    output logic [NumSbrPorts-1:0]              en_default_idx_o,
    output logic [NumSbrPorts-1:0][cf_math_pkg::idx_width(NumMgrPorts)-1:0] default_idx_o,

    // Isolation register contents
    input  xcnct_isol_misc_t                    xcnct_isol_miscbus_i

);


localparam int IsolBitWidth = $bits(xcnct_isol_misc_t);
localparam int unsigned RuleW        = $bits(addr_map_rule_t);
localparam int unsigned RuleProgBits = $countones(RuleProgMask);

// The isolation register holds only the programmable bits of each rule (RuleProgMask), packed
// LSB first; the other bits come from addr_map_i.
function automatic logic [RuleProgBits-1:0] rule_pack(input logic [RuleW-1:0] rule);
  int unsigned k;
  k         = 0;
  rule_pack = '0;
  for (int unsigned b = 0; b < RuleW; b++) begin
    if (RuleProgMask[b]) begin
      rule_pack[k] = rule[b];
      k++;
    end
  end
endfunction

function automatic logic [RuleW-1:0] rule_unpack(input logic [RuleW-1:0]        fixed,
                                                 input logic [RuleProgBits-1:0] prog);
  int unsigned k;
  k           = 0;
  rule_unpack = fixed;
  for (int unsigned b = 0; b < RuleW; b++) begin
    if (RuleProgMask[b]) begin
      rule_unpack[b] = prog[k];
      k++;
    end
  end
endfunction

xcnct_isol_misc_t xcnct_isol_misc_d, xcnct_isol_misc_q;

always_ff @(posedge clk_i) begin
  if(!rst_ni) begin
    xcnct_isol_misc_q <= '0;
  end
  else begin
    xcnct_isol_misc_q <= xcnct_isol_misc_d;
  end

end

always_comb begin
  xcnct_isol_misc_d = xcnct_isol_misc_q;

  if(isol_en_i) begin
    if(update_dr_i) xcnct_isol_misc_d = xcnct_isol_miscbus_i;
  end
  else begin
    for (int unsigned r = 0; r < NumAddrRules; r++) begin
      xcnct_isol_misc_d.addrmap[r] = rule_pack(addr_map_i[r]);
    end
    xcnct_isol_misc_d.default_idx = default_idx_i;
  end

end


// One scan chain through all cuts: TDI -> manager-facing -> subordinate-facing -> TDO
localparam int unsigned TotalCuts = NumSbrPorts + NumMgrPorts;
logic [TotalCuts:0] scan_chain;

assign scan_chain[0] = tdi_i;
assign tdo_o         = scan_chain[TotalCuts];


// Cuts at the crossbar subordinate ports (facing the managers)
for (genvar i = 0; i < NumSbrPorts; i++) begin : gen_sbr_cuts
    obi_cut_mod #(
      .ObiCfg            ( SbrPortObiCfg      ),
      .obi_a_chan_t      ( sbr_port_a_chan_t  ),
      .obi_r_chan_t      ( sbr_port_r_chan_t  ),
      .obi_req_t         ( sbr_port_obi_req_t ),
      .obi_rsp_t         ( sbr_port_obi_rsp_t ),
      .xcnct_isol_t      ( xcnct_isol_misc_t  ),
      .BypassReq         ( BypassReqSbr[i]    ),
      .BypassRsp         ( BypassRspSbr[i]    ),
      // Faces a manager: req into the crossbar from scan, gnt/rvalid to the manager held 0
      .IsolDriveReq      ( 1'b1               ),
      .IsolDriveGnt      ( 1'b0               ),
      .IsolDriveRvalid   ( 1'b0               ),
      .IsolSubAccess     ( 1'b0               )
    ) i_sbr_obi_cut      (
      .clk_i,
      .rst_ni,
      .sys_clk_i,

      .sbr_port_req_i ( mst_cut_sbr_ports_req_i[i]  ),
      .sbr_port_rsp_o ( cut_mst_sbr_ports_rsp_o[i]  ),

      .mgr_port_req_o ( cut_xbar_sbr_ports_req_o[i] ),
      .mgr_port_rsp_i ( xbar_cut_sbr_ports_rsp_i[i] ),

      // JTAG
      .isol_en_i,
      .sub_access_i ( isol_en_i && sub_access_i ),
      .capture_dr_i,
      .shift_dr_i,
      .update_dr_i,

      // scan chain
      .tdi_i          ( scan_chain[i]     ),
      .tdo_o          ( scan_chain[i+1]   )
    );
    end

for (genvar j = 0; j < NumMgrPorts; j++) begin : gen_mgr_cuts
    localparam int unsigned ChainIdx = NumSbrPorts + j;

    obi_cut_mod #(
      .ObiCfg            ( MgrPortObiCfg      ),
      .obi_a_chan_t      ( mgr_port_a_chan_t  ),
      .obi_r_chan_t      ( mgr_port_r_chan_t  ),
      .obi_req_t         ( mgr_port_obi_req_t ),
      .obi_rsp_t         ( mgr_port_obi_rsp_t ),
      .xcnct_isol_t      ( xcnct_isol_misc_t  ),
      .BypassReq         ( BypassReqMgr[j]    ),
      .BypassRsp         ( BypassRspMgr[j]    ),
      // Faces a subordinate: grants the crossbar during a step, rvalid from scan, req to the subordinate held 0
      .IsolDriveReq      ( 1'b0               ),
      .IsolDriveGnt      ( 1'b1               ),
      .IsolDriveRvalid   ( 1'b1               ),
      .IsolSubAccess     ( 1'b1               )
    ) i_mgr_obi_cut (
      .clk_i,
      .rst_ni,
      .sys_clk_i,

      .sbr_port_req_i ( xbar_cut_mgr_ports_req_i[j] ),
      .sbr_port_rsp_o ( cut_xbar_mgr_ports_rsp_o[j] ),

      .mgr_port_req_o ( cut_slv_mgr_ports_req_o[j]  ),
      .mgr_port_rsp_i ( slv_cut_mgr_ports_rsp_i[j]  ),

      // JTAG
      .isol_en_i,
      .sub_access_i ( isol_en_i && sub_access_i ),
      .capture_dr_i,
      .shift_dr_i,
      .update_dr_i,

      // scan chain, continued
      .tdi_i          ( scan_chain[ChainIdx]   ),
      .tdo_o          ( scan_chain[ChainIdx+1] )
    );
  end


for (genvar r = 0; r < NumAddrRules; r++) begin : gen_addr_map
  assign addr_map_o[r] = addr_map_rule_t'(rule_unpack(addr_map_i[r], xcnct_isol_misc_q.addrmap[r]));
end
// Not set over JTAG: with it 0 the decoder picks index 0, which default_idx = 0 also gives
assign en_default_idx_o = en_default_idx_i;
assign default_idx_o    = xcnct_isol_misc_q.default_idx;


endmodule
