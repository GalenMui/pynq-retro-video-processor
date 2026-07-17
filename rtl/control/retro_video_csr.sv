module retro_video_csr #(
  parameter int unsigned ADDR_WIDTH      = 12,
  parameter int unsigned EXPECTED_WIDTH  = 1280,
  parameter int unsigned EXPECTED_HEIGHT = 720
) (
  input  logic                  aclk,
  input  logic                  aresetn,

  input  logic [ADDR_WIDTH-1:0] s_axi_awaddr,
  input  logic                  s_axi_awvalid,
  output logic                  s_axi_awready,
  input  logic [31:0]           s_axi_wdata,
  input  logic [3:0]            s_axi_wstrb,
  input  logic                  s_axi_wvalid,
  output logic                  s_axi_wready,
  output logic [1:0]            s_axi_bresp,
  output logic                  s_axi_bvalid,
  input  logic                  s_axi_bready,
  input  logic [ADDR_WIDTH-1:0] s_axi_araddr,
  input  logic                  s_axi_arvalid,
  output logic                  s_axi_arready,
  output logic [31:0]           s_axi_rdata,
  output logic [1:0]            s_axi_rresp,
  output logic                  s_axi_rvalid,
  input  logic                  s_axi_rready,

  input  logic [31:0]           frame_count,
  input  logic [31:0]           line_count,
  input  logic [31:0]           pixel_count,
  input  logic [31:0]           protocol_error_count,
  input  logic [31:0]           saturation_count,
  input  logic                  video_locked,
  input  logic                  pipeline_busy,
  input  logic                  commit_apply,

  output logic                  commit_pending,
  output logic                  soft_reset_pulse,
  output logic                  active_global_enable,
  output logic                  active_global_bypass,
  output logic                  active_color_enable,
  output logic                  active_fir_enable,
  output logic                  active_delay_enable,
  output logic signed [9:0]     active_luma_side,
  output logic signed [9:0]     active_luma_center,
  output logic signed [9:0]     active_chroma_side,
  output logic signed [9:0]     active_chroma_center,
  output logic signed [2:0]     active_chroma_delay,
  output logic signed [8:0]     active_luma_offset,
  output logic [7:0]            active_saturation_q1_7
);
  import retro_video_regs_pkg::*;

  logic                  aw_hold_valid_q;
  logic [ADDR_WIDTH-1:0] aw_hold_addr_q;
  logic                  w_hold_valid_q;
  logic [31:0]           w_hold_data_q;
  logic [3:0]            w_hold_strb_q;
  logic                  bvalid_q;
  logic [1:0]            bresp_q;
  logic                  rvalid_q;
  logic [31:0]           rdata_q;
  logic [1:0]            rresp_q;

  logic [31:0] shadow_global_control_q;
  logic [31:0] shadow_module_enable_q;
  logic [31:0] shadow_pending_version_q;
  logic signed [9:0] shadow_luma_side_q;
  logic signed [9:0] shadow_luma_center_q;
  logic signed [9:0] shadow_chroma_side_q;
  logic signed [9:0] shadow_chroma_center_q;
  logic signed [2:0] shadow_chroma_delay_q;
  logic signed [8:0] shadow_luma_offset_q;
  logic [7:0] shadow_saturation_q;
  logic commit_pending_q;
  logic [31:0] active_version_q;
  logic [31:0] commit_count_q;
  logic soft_reset_request;

  function automatic logic [31:0] apply_wstrb(
    input logic [31:0] prior,
    input logic [31:0] incoming,
    input logic [3:0] strobes
  );
    logic [31:0] result;
    integer index;
    begin
      result = prior;
      for (index = 0; index < 4; index = index + 1) begin
        if (strobes[index]) begin
          result[index*8 +: 8] = incoming[index*8 +: 8];
        end
      end
      apply_wstrb = result;
    end
  endfunction

  function automatic logic [9:0] apply_wstrb10(
    input logic [9:0] prior,
    input logic [9:0] incoming,
    input logic [1:0] strobes
  );
    logic [9:0] result;
    begin
      result = prior;
      if (strobes[0]) result[7:0] = incoming[7:0];
      if (strobes[1]) result[9:8] = incoming[9:8];
      apply_wstrb10 = result;
    end
  endfunction

  function automatic logic [8:0] apply_wstrb9(
    input logic [8:0] prior,
    input logic [8:0] incoming,
    input logic [1:0] strobes
  );
    logic [8:0] result;
    begin
      result = prior;
      if (strobes[0]) result[7:0] = incoming[7:0];
      if (strobes[1]) result[8] = incoming[8];
      apply_wstrb9 = result;
    end
  endfunction

  function automatic logic [7:0] apply_wstrb8(
    input logic [7:0] prior,
    input logic [7:0] incoming,
    input logic strobes
  );
    logic [7:0] result;
    begin
      result = prior;
      if (strobes) result = incoming;
      apply_wstrb8 = result;
    end
  endfunction

  function automatic logic [2:0] apply_wstrb3(
    input logic [2:0] prior,
    input logic [2:0] incoming,
    input logic strobes
  );
    logic [2:0] result;
    begin
      result = prior;
      if (strobes) result = incoming;
      apply_wstrb3 = result;
    end
  endfunction

  assign s_axi_awready = ~aw_hold_valid_q & ~bvalid_q;
  assign s_axi_wready  = ~w_hold_valid_q & ~bvalid_q;
  assign s_axi_bvalid  = bvalid_q;
  assign s_axi_bresp   = bresp_q;
  assign s_axi_arready = ~rvalid_q;
  assign s_axi_rvalid  = rvalid_q;
  assign s_axi_rdata   = rdata_q;
  assign s_axi_rresp   = rresp_q;

  assign commit_pending = commit_pending_q;
  assign soft_reset_request = ~bvalid_q & aw_hold_valid_q & w_hold_valid_q &
                              (aw_hold_addr_q[1:0] == 2'b00) &
                              (aw_hold_addr_q == RETRO_REG_SOFT_RESET) &
                              ((apply_wstrb(32'd0, w_hold_data_q, w_hold_strb_q) &
                                RETRO_SOFT_RESET_REQUEST_MASK) != 32'd0);

  always_ff @(posedge aclk) begin
    if (!aresetn) begin
      aw_hold_valid_q        <= 1'b0;
      aw_hold_addr_q         <= '0;
      w_hold_valid_q         <= 1'b0;
      w_hold_data_q          <= '0;
      w_hold_strb_q          <= '0;
      bvalid_q               <= 1'b0;
      bresp_q                <= 2'b00;
      rvalid_q               <= 1'b0;
      rdata_q                <= 32'd0;
      rresp_q                <= 2'b00;
      shadow_global_control_q <= RETRO_RESET_GLOBAL_CONTROL;
      shadow_module_enable_q  <= RETRO_RESET_MODULE_ENABLE;
      shadow_pending_version_q <= RETRO_RESET_PENDING_VERSION;
      shadow_luma_side_q      <= RETRO_RESET_LUMA_FIR_SIDE[9:0];
      shadow_luma_center_q    <= RETRO_RESET_LUMA_FIR_CENTER[9:0];
      shadow_chroma_side_q    <= RETRO_RESET_CHROMA_FIR_SIDE[9:0];
      shadow_chroma_center_q  <= RETRO_RESET_CHROMA_FIR_CENTER[9:0];
      shadow_chroma_delay_q   <= RETRO_RESET_CHROMA_DELAY[2:0];
      shadow_luma_offset_q    <= RETRO_RESET_LUMA_OFFSET[8:0];
      shadow_saturation_q     <= RETRO_RESET_SATURATION_Q1_7[7:0];
      commit_pending_q        <= 1'b0;
      active_global_enable    <= RETRO_RESET_GLOBAL_CONTROL[RETRO_GLOBAL_CONTROL_ENABLE_LSB];
      active_global_bypass    <= RETRO_RESET_GLOBAL_CONTROL[RETRO_GLOBAL_CONTROL_BYPASS_LSB];
      active_color_enable     <= RETRO_RESET_MODULE_ENABLE[RETRO_MODULE_ENABLE_COLOR_LSB];
      active_fir_enable       <= RETRO_RESET_MODULE_ENABLE[RETRO_MODULE_ENABLE_FIR_LSB];
      active_delay_enable     <= RETRO_RESET_MODULE_ENABLE[RETRO_MODULE_ENABLE_CHROMA_DELAY_LSB];
      active_luma_side        <= RETRO_RESET_LUMA_FIR_SIDE[9:0];
      active_luma_center      <= RETRO_RESET_LUMA_FIR_CENTER[9:0];
      active_chroma_side      <= RETRO_RESET_CHROMA_FIR_SIDE[9:0];
      active_chroma_center    <= RETRO_RESET_CHROMA_FIR_CENTER[9:0];
      active_chroma_delay     <= RETRO_RESET_CHROMA_DELAY[2:0];
      active_luma_offset      <= RETRO_RESET_LUMA_OFFSET[8:0];
      active_saturation_q1_7  <= RETRO_RESET_SATURATION_Q1_7[7:0];
      active_version_q        <= RETRO_RESET_ACTIVE_VERSION;
      commit_count_q          <= RETRO_RESET_COMMIT_COUNT;
      soft_reset_pulse        <= 1'b0;
    end else begin
      soft_reset_pulse <= soft_reset_request;
      if (s_axi_awready && s_axi_awvalid) begin
        aw_hold_valid_q <= 1'b1;
        aw_hold_addr_q  <= s_axi_awaddr;
      end
      if (s_axi_wready && s_axi_wvalid) begin
        w_hold_valid_q <= 1'b1;
        w_hold_data_q  <= s_axi_wdata;
        w_hold_strb_q  <= s_axi_wstrb;
      end

      if (bvalid_q && s_axi_bready) begin
        bvalid_q <= 1'b0;
      end
      if (!bvalid_q && aw_hold_valid_q && w_hold_valid_q) begin
        aw_hold_valid_q <= 1'b0;
        w_hold_valid_q  <= 1'b0;
        bvalid_q        <= 1'b1;
        bresp_q         <= 2'b00;
        if (aw_hold_addr_q[1:0] != 2'b00) begin
          bresp_q <= 2'b10;
        end else begin
          case (aw_hold_addr_q)
            RETRO_REG_GLOBAL_CONTROL: begin
              shadow_global_control_q <=
                apply_wstrb(shadow_global_control_q, w_hold_data_q, w_hold_strb_q) & 32'h0000_0003;
            end
            RETRO_REG_MODULE_ENABLE: begin
              shadow_module_enable_q <=
                apply_wstrb(shadow_module_enable_q, w_hold_data_q, w_hold_strb_q) & 32'h0000_0007;
            end
            RETRO_REG_COMMIT: begin
              if ((apply_wstrb(32'd0, w_hold_data_q, w_hold_strb_q) &
                   RETRO_COMMIT_REQUEST_MASK) != 32'd0) begin
                commit_pending_q <= 1'b1;
              end
            end
            RETRO_REG_SOFT_RESET: begin
              bresp_q <= 2'b00;
            end
            RETRO_REG_PENDING_VERSION: begin
              shadow_pending_version_q <=
                apply_wstrb(shadow_pending_version_q, w_hold_data_q, w_hold_strb_q);
            end
            RETRO_REG_LUMA_FIR_SIDE: begin
              shadow_luma_side_q <= apply_wstrb10(shadow_luma_side_q,
                                                  w_hold_data_q[9:0], w_hold_strb_q[1:0]);
            end
            RETRO_REG_LUMA_FIR_CENTER: begin
              shadow_luma_center_q <= apply_wstrb10(shadow_luma_center_q,
                                                    w_hold_data_q[9:0], w_hold_strb_q[1:0]);
            end
            RETRO_REG_CHROMA_FIR_SIDE: begin
              shadow_chroma_side_q <= apply_wstrb10(shadow_chroma_side_q,
                                                    w_hold_data_q[9:0], w_hold_strb_q[1:0]);
            end
            RETRO_REG_CHROMA_FIR_CENTER: begin
              shadow_chroma_center_q <= apply_wstrb10(shadow_chroma_center_q,
                                                      w_hold_data_q[9:0], w_hold_strb_q[1:0]);
            end
            RETRO_REG_CHROMA_DELAY: begin
              shadow_chroma_delay_q <= apply_wstrb3(shadow_chroma_delay_q,
                                                    w_hold_data_q[2:0], w_hold_strb_q[0]);
            end
            RETRO_REG_LUMA_OFFSET: begin
              shadow_luma_offset_q <= apply_wstrb9(shadow_luma_offset_q,
                                                   w_hold_data_q[8:0], w_hold_strb_q[1:0]);
            end
            RETRO_REG_SATURATION_Q1_7: begin
              shadow_saturation_q <= apply_wstrb8(shadow_saturation_q,
                                                  w_hold_data_q[7:0], w_hold_strb_q[0]);
            end
            default: begin
              bresp_q <= 2'b10;
            end
          endcase
        end
      end

      if (rvalid_q && s_axi_rready) begin
        rvalid_q <= 1'b0;
      end
      if (s_axi_arready && s_axi_arvalid) begin
        rvalid_q <= 1'b1;
        rresp_q  <= 2'b00;
        rdata_q  <= 32'd0;
        if (s_axi_araddr[1:0] != 2'b00) begin
          rresp_q <= 2'b10;
        end else begin
          case (s_axi_araddr)
            RETRO_REG_CORE_ID:           rdata_q <= RETRO_CORE_ID;
            RETRO_REG_VERSION:           rdata_q <= RETRO_RESET_VERSION;
            RETRO_REG_CAPABILITIES:      rdata_q <= RETRO_RESET_CAPABILITIES;
            RETRO_REG_GLOBAL_CONTROL:    rdata_q <= shadow_global_control_q;
            RETRO_REG_MODULE_ENABLE:     rdata_q <= shadow_module_enable_q;
            RETRO_REG_COMMIT:            rdata_q <= 32'd0;
            RETRO_REG_PENDING_VERSION:   rdata_q <= shadow_pending_version_q;
            RETRO_REG_ACTIVE_VERSION:    rdata_q <= active_version_q;
            RETRO_REG_INPUT_WIDTH:       rdata_q <= EXPECTED_WIDTH;
            RETRO_REG_INPUT_HEIGHT:      rdata_q <= EXPECTED_HEIGHT;
            RETRO_REG_FRAME_COUNT:       rdata_q <= frame_count;
            RETRO_REG_LINE_COUNT:        rdata_q <= line_count;
            RETRO_REG_PIXEL_COUNT:       rdata_q <= pixel_count;
            RETRO_REG_PROTOCOL_ERRORS:   rdata_q <= protocol_error_count;
            RETRO_REG_SATURATION_COUNT:  rdata_q <= saturation_count;
            RETRO_REG_VIDEO_STATUS:      rdata_q <= {29'd0, pipeline_busy,
                                                      commit_pending_q, video_locked};
            RETRO_REG_COMMIT_COUNT:      rdata_q <= commit_count_q;
            RETRO_REG_SOFT_RESET:        rdata_q <= 32'd0;
            RETRO_REG_LUMA_FIR_SIDE:     rdata_q <= {22'd0, shadow_luma_side_q};
            RETRO_REG_LUMA_FIR_CENTER:   rdata_q <= {22'd0, shadow_luma_center_q};
            RETRO_REG_CHROMA_FIR_SIDE:   rdata_q <= {22'd0, shadow_chroma_side_q};
            RETRO_REG_CHROMA_FIR_CENTER: rdata_q <= {22'd0, shadow_chroma_center_q};
            RETRO_REG_CHROMA_DELAY:      rdata_q <= {29'd0, shadow_chroma_delay_q};
            RETRO_REG_LUMA_OFFSET:       rdata_q <= {23'd0, shadow_luma_offset_q};
            RETRO_REG_SATURATION_Q1_7:   rdata_q <= {24'd0, shadow_saturation_q};
            default:                     rdata_q <= 32'd0;
          endcase
        end
      end

      if (commit_apply && !soft_reset_request) begin
        active_global_enable   <= shadow_global_control_q[RETRO_GLOBAL_CONTROL_ENABLE_LSB];
        active_global_bypass   <= shadow_global_control_q[RETRO_GLOBAL_CONTROL_BYPASS_LSB];
        active_color_enable    <= shadow_module_enable_q[RETRO_MODULE_ENABLE_COLOR_LSB];
        active_fir_enable      <= shadow_module_enable_q[RETRO_MODULE_ENABLE_FIR_LSB];
        active_delay_enable    <= shadow_module_enable_q[RETRO_MODULE_ENABLE_CHROMA_DELAY_LSB];
        active_luma_side       <= shadow_luma_side_q;
        active_luma_center     <= shadow_luma_center_q;
        active_chroma_side     <= shadow_chroma_side_q;
        active_chroma_center   <= shadow_chroma_center_q;
        active_chroma_delay    <= shadow_chroma_delay_q;
        active_luma_offset     <= shadow_luma_offset_q;
        active_saturation_q1_7 <= shadow_saturation_q;
        active_version_q       <= shadow_pending_version_q;
        commit_count_q         <= (&commit_count_q) ? commit_count_q : commit_count_q + 32'd1;
        commit_pending_q       <= 1'b0;
      end
      if (soft_reset_request) begin
        shadow_global_control_q <= RETRO_RESET_GLOBAL_CONTROL;
        shadow_module_enable_q  <= RETRO_RESET_MODULE_ENABLE;
        shadow_pending_version_q <= RETRO_RESET_PENDING_VERSION;
        shadow_luma_side_q      <= RETRO_RESET_LUMA_FIR_SIDE[9:0];
        shadow_luma_center_q    <= RETRO_RESET_LUMA_FIR_CENTER[9:0];
        shadow_chroma_side_q    <= RETRO_RESET_CHROMA_FIR_SIDE[9:0];
        shadow_chroma_center_q  <= RETRO_RESET_CHROMA_FIR_CENTER[9:0];
        shadow_chroma_delay_q   <= RETRO_RESET_CHROMA_DELAY[2:0];
        shadow_luma_offset_q    <= RETRO_RESET_LUMA_OFFSET[8:0];
        shadow_saturation_q     <= RETRO_RESET_SATURATION_Q1_7[7:0];
        commit_pending_q        <= 1'b0;
        active_global_enable    <= RETRO_RESET_GLOBAL_CONTROL[RETRO_GLOBAL_CONTROL_ENABLE_LSB];
        active_global_bypass    <= RETRO_RESET_GLOBAL_CONTROL[RETRO_GLOBAL_CONTROL_BYPASS_LSB];
        active_color_enable     <= RETRO_RESET_MODULE_ENABLE[RETRO_MODULE_ENABLE_COLOR_LSB];
        active_fir_enable       <= RETRO_RESET_MODULE_ENABLE[RETRO_MODULE_ENABLE_FIR_LSB];
        active_delay_enable     <= RETRO_RESET_MODULE_ENABLE[RETRO_MODULE_ENABLE_CHROMA_DELAY_LSB];
        active_luma_side        <= RETRO_RESET_LUMA_FIR_SIDE[9:0];
        active_luma_center      <= RETRO_RESET_LUMA_FIR_CENTER[9:0];
        active_chroma_side      <= RETRO_RESET_CHROMA_FIR_SIDE[9:0];
        active_chroma_center    <= RETRO_RESET_CHROMA_FIR_CENTER[9:0];
        active_chroma_delay     <= RETRO_RESET_CHROMA_DELAY[2:0];
        active_luma_offset      <= RETRO_RESET_LUMA_OFFSET[8:0];
        active_saturation_q1_7  <= RETRO_RESET_SATURATION_Q1_7[7:0];
        active_version_q        <= RETRO_RESET_ACTIVE_VERSION;
        commit_count_q          <= RETRO_RESET_COMMIT_COUNT;
      end
    end
  end
endmodule
