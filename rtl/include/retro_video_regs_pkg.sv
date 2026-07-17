// Generated from config/registers.yaml. Do not edit.
/* verilator lint_off UNUSEDPARAM */
package retro_video_regs_pkg;
  localparam int unsigned RETRO_ADDR_WIDTH = 12;
  localparam logic [31:0] RETRO_CORE_ID = 32'h52565431;
  localparam int unsigned RETRO_CAP_RGB_YCBCR_BIT = 0;
  localparam int unsigned RETRO_CAP_HORIZONTAL_FIR_BIT = 1;
  localparam int unsigned RETRO_CAP_CHROMA_DELAY_BIT = 2;
  localparam int unsigned RETRO_CAP_COLOR_CONTROLS_BIT = 3;
  localparam int unsigned RETRO_CAP_FRAME_COMMIT_BIT = 4;
  localparam int unsigned RETRO_CAP_SOFT_RESET_BIT = 5;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_CORE_ID = 12'h000;
  localparam logic [31:0] RETRO_RESET_CORE_ID = 32'h52565431;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_VERSION = 12'h004;
  localparam logic [31:0] RETRO_RESET_VERSION = 32'h00010000;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_CAPABILITIES = 12'h008;
  localparam logic [31:0] RETRO_RESET_CAPABILITIES = 32'h0000003f;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_GLOBAL_CONTROL = 12'h00c;
  localparam logic [31:0] RETRO_RESET_GLOBAL_CONTROL = 32'h00000003;
  localparam int unsigned RETRO_GLOBAL_CONTROL_ENABLE_LSB = 0;
  localparam logic [31:0] RETRO_GLOBAL_CONTROL_ENABLE_MASK = 32'h00000001;
  localparam int unsigned RETRO_GLOBAL_CONTROL_BYPASS_LSB = 1;
  localparam logic [31:0] RETRO_GLOBAL_CONTROL_BYPASS_MASK = 32'h00000002;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_MODULE_ENABLE = 12'h010;
  localparam logic [31:0] RETRO_RESET_MODULE_ENABLE = 32'h00000000;
  localparam int unsigned RETRO_MODULE_ENABLE_COLOR_LSB = 0;
  localparam logic [31:0] RETRO_MODULE_ENABLE_COLOR_MASK = 32'h00000001;
  localparam int unsigned RETRO_MODULE_ENABLE_FIR_LSB = 1;
  localparam logic [31:0] RETRO_MODULE_ENABLE_FIR_MASK = 32'h00000002;
  localparam int unsigned RETRO_MODULE_ENABLE_CHROMA_DELAY_LSB = 2;
  localparam logic [31:0] RETRO_MODULE_ENABLE_CHROMA_DELAY_MASK = 32'h00000004;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_COMMIT = 12'h014;
  localparam logic [31:0] RETRO_RESET_COMMIT = 32'h00000000;
  localparam int unsigned RETRO_COMMIT_REQUEST_LSB = 0;
  localparam logic [31:0] RETRO_COMMIT_REQUEST_MASK = 32'h00000001;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_PENDING_VERSION = 12'h018;
  localparam logic [31:0] RETRO_RESET_PENDING_VERSION = 32'h00000000;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_ACTIVE_VERSION = 12'h01c;
  localparam logic [31:0] RETRO_RESET_ACTIVE_VERSION = 32'h00000000;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_INPUT_WIDTH = 12'h020;
  localparam logic [31:0] RETRO_RESET_INPUT_WIDTH = 32'h00000500;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_INPUT_HEIGHT = 12'h024;
  localparam logic [31:0] RETRO_RESET_INPUT_HEIGHT = 32'h000002d0;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_FRAME_COUNT = 12'h028;
  localparam logic [31:0] RETRO_RESET_FRAME_COUNT = 32'h00000000;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_LINE_COUNT = 12'h02c;
  localparam logic [31:0] RETRO_RESET_LINE_COUNT = 32'h00000000;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_PIXEL_COUNT = 12'h030;
  localparam logic [31:0] RETRO_RESET_PIXEL_COUNT = 32'h00000000;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_PROTOCOL_ERRORS = 12'h034;
  localparam logic [31:0] RETRO_RESET_PROTOCOL_ERRORS = 32'h00000000;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_SATURATION_COUNT = 12'h038;
  localparam logic [31:0] RETRO_RESET_SATURATION_COUNT = 32'h00000000;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_VIDEO_STATUS = 12'h03c;
  localparam logic [31:0] RETRO_RESET_VIDEO_STATUS = 32'h00000000;
  localparam int unsigned RETRO_VIDEO_STATUS_LOCKED_LSB = 0;
  localparam logic [31:0] RETRO_VIDEO_STATUS_LOCKED_MASK = 32'h00000001;
  localparam int unsigned RETRO_VIDEO_STATUS_COMMIT_PENDING_LSB = 1;
  localparam logic [31:0] RETRO_VIDEO_STATUS_COMMIT_PENDING_MASK = 32'h00000002;
  localparam int unsigned RETRO_VIDEO_STATUS_PIPELINE_BUSY_LSB = 2;
  localparam logic [31:0] RETRO_VIDEO_STATUS_PIPELINE_BUSY_MASK = 32'h00000004;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_COMMIT_COUNT = 12'h040;
  localparam logic [31:0] RETRO_RESET_COMMIT_COUNT = 32'h00000000;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_SOFT_RESET = 12'h044;
  localparam logic [31:0] RETRO_RESET_SOFT_RESET = 32'h00000000;
  localparam int unsigned RETRO_SOFT_RESET_REQUEST_LSB = 0;
  localparam logic [31:0] RETRO_SOFT_RESET_REQUEST_MASK = 32'h00000001;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_LUMA_FIR_SIDE = 12'h100;
  localparam logic [31:0] RETRO_RESET_LUMA_FIR_SIDE = 32'h00000000;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_LUMA_FIR_CENTER = 12'h104;
  localparam logic [31:0] RETRO_RESET_LUMA_FIR_CENTER = 32'h00000100;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_CHROMA_FIR_SIDE = 12'h108;
  localparam logic [31:0] RETRO_RESET_CHROMA_FIR_SIDE = 32'h00000000;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_CHROMA_FIR_CENTER = 12'h10c;
  localparam logic [31:0] RETRO_RESET_CHROMA_FIR_CENTER = 32'h00000100;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_CHROMA_DELAY = 12'h110;
  localparam logic [31:0] RETRO_RESET_CHROMA_DELAY = 32'h00000000;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_LUMA_OFFSET = 12'h200;
  localparam logic [31:0] RETRO_RESET_LUMA_OFFSET = 32'h00000000;

  localparam logic [RETRO_ADDR_WIDTH-1:0] RETRO_REG_SATURATION_Q1_7 = 12'h204;
  localparam logic [31:0] RETRO_RESET_SATURATION_Q1_7 = 32'h00000080;

endpackage
/* verilator lint_on UNUSEDPARAM */
