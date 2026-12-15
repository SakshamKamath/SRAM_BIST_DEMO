// States of the March MSS controller (march_bist_controller.sv).
package march_pkg;
  typedef enum logic [3:0] {
    St_Idle,
    St_Stage0,
    St_Stage1,
    St_Stage2,
    St_Stage3,
    St_Stage4,
    St_Stage5,
    St_Done,
    St_RepairWait   // failing-address FIFO full, waiting for resume
  } seq_e;
endpackage
