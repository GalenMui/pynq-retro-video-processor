module retro_video_axis_top #(
  parameter int unsigned AXI_ADDR_WIDTH  = 12,
  parameter int unsigned EXPECTED_WIDTH  = 1280,
  parameter int unsigned EXPECTED_HEIGHT = 720
) (
  input  logic                      aclk,
  input  logic                      aresetn,
  input  logic                      video_locked,

  input  logic [23:0]               s_axis_tdata,
  input  logic                      s_axis_tvalid,
  output logic                      s_axis_tready,
  input  logic                      s_axis_tuser,
  input  logic                      s_axis_tlast,
  output logic [23:0]               m_axis_tdata,
  output logic                      m_axis_tvalid,
  input  logic                      m_axis_tready,
  output logic                      m_axis_tuser,
  output logic                      m_axis_tlast,

  input  logic [AXI_ADDR_WIDTH-1:0] s_axi_awaddr,
  input  logic                      s_axi_awvalid,
  output logic                      s_axi_awready,
  input  logic [31:0]               s_axi_wdata,
  input  logic [3:0]                s_axi_wstrb,
  input  logic                      s_axi_wvalid,
  output logic                      s_axi_wready,
  output logic [1:0]                s_axi_bresp,
  output logic                      s_axi_bvalid,
  input  logic                      s_axi_bready,
  input  logic [AXI_ADDR_WIDTH-1:0] s_axi_araddr,
  input  logic                      s_axi_arvalid,
  output logic                      s_axi_arready,
  output logic [31:0]               s_axi_rdata,
  output logic [1:0]                s_axi_rresp,
  output logic                      s_axi_rvalid,
  input  logic                      s_axi_rready
);
  import retro_video_math_pkg::*;

  logic [47:0] stage_1_data;
  logic [47:0] stage_2_data;
  logic [47:0] stage_3_data;
  logic [47:0] stage_4_data;
  logic [47:0] stage_5_data;
  logic stage_1_valid;
  logic stage_2_valid;
  logic stage_3_valid;
  logic stage_4_valid;
  logic stage_5_valid;
  logic stage_1_ready;
  logic stage_2_ready;
  logic stage_3_ready;
  logic stage_4_ready;
  logic stage_5_ready;
  logic stage_1_user;
  logic stage_2_user;
  logic stage_3_user;
  logic stage_4_user;
  logic stage_5_user;
  logic stage_1_last;
  logic stage_2_last;
  logic stage_3_last;
  logic stage_4_last;
  logic stage_5_last;
  logic stage_1_busy;
  logic stage_2_busy;
  logic stage_3_busy;
  logic stage_4_busy;
  logic stage_5_busy;
  logic stage_5_saturated;
  logic pipeline_busy;

  logic commit_pending;
  logic soft_reset_pulse;
  logic core_aresetn;
  logic commit_hold;
  logic commit_apply;
  logic gated_input_valid;
  logic input_accept;
  logic active_global_enable;
  logic active_global_bypass;
  logic active_color_enable;
  logic active_fir_enable;
  logic active_delay_enable;
  logic signed [9:0] active_luma_side;
  logic signed [9:0] active_luma_center;
  logic signed [9:0] active_chroma_side;
  logic signed [9:0] active_chroma_center;
  logic signed [2:0] active_chroma_delay;
  logic signed [8:0] active_luma_offset;
  logic [7:0] active_saturation_q1_7;
  logic [31:0] frame_count;
  logic [31:0] line_count;
  logic [31:0] pixel_count;
  logic [31:0] protocol_error_count;
  logic [31:0] saturation_count;
  /* verilator lint_off UNUSEDSIGNAL */
  logic [15:0] tracker_x;
  logic [15:0] tracker_y;
  /* verilator lint_on UNUSEDSIGNAL */

  assign core_aresetn = aresetn & ~soft_reset_pulse;
  assign pipeline_busy = stage_1_busy | stage_2_busy | stage_3_busy |
                         stage_4_busy | stage_5_busy;
  assign commit_hold = commit_pending & s_axis_tvalid & s_axis_tuser;
  assign commit_apply = commit_hold & ~pipeline_busy;
  assign gated_input_valid = s_axis_tvalid & ~commit_hold & core_aresetn;
  assign s_axis_tready = stage_1_ready & ~commit_hold & core_aresetn;
  assign input_accept = s_axis_tvalid & s_axis_tready;

  assign m_axis_tvalid = stage_5_valid & core_aresetn;
  assign m_axis_tdata = (!active_global_enable || active_global_bypass) ?
                        stage_5_data[47:24] : stage_5_data[23:0];
  assign m_axis_tuser = m_axis_tvalid & stage_5_user;
  assign m_axis_tlast = m_axis_tvalid & stage_5_last;

  rgb_to_ycbcr u_rgb_to_ycbcr (
    .aclk(aclk),
    .aresetn(core_aresetn),
    .s_axis_tdata(s_axis_tdata),
    .s_axis_tvalid(gated_input_valid),
    .s_axis_tready(stage_1_ready),
    .s_axis_tuser(s_axis_tuser),
    .s_axis_tlast(s_axis_tlast),
    .m_axis_tdata(stage_1_data),
    .m_axis_tvalid(stage_1_valid),
    .m_axis_tready(stage_2_ready),
    .m_axis_tuser(stage_1_user),
    .m_axis_tlast(stage_1_last),
    .busy(stage_1_busy)
  );

  video_fir_horizontal u_fir (
    .aclk(aclk),
    .aresetn(core_aresetn),
    .s_axis_tdata(stage_1_data),
    .s_axis_tvalid(stage_1_valid),
    .s_axis_tready(stage_2_ready),
    .s_axis_tuser(stage_1_user),
    .s_axis_tlast(stage_1_last),
    .m_axis_tdata(stage_2_data),
    .m_axis_tvalid(stage_2_valid),
    .m_axis_tready(stage_3_ready),
    .m_axis_tuser(stage_2_user),
    .m_axis_tlast(stage_2_last),
    .enable(active_fir_enable),
    .luma_side(active_luma_side),
    .luma_center(active_luma_center),
    .chroma_side(active_chroma_side),
    .chroma_center(active_chroma_center),
    .busy(stage_2_busy)
  );

  video_chroma_delay u_chroma_delay (
    .aclk(aclk),
    .aresetn(core_aresetn),
    .s_axis_tdata(stage_2_data),
    .s_axis_tvalid(stage_2_valid),
    .s_axis_tready(stage_3_ready),
    .s_axis_tuser(stage_2_user),
    .s_axis_tlast(stage_2_last),
    .m_axis_tdata(stage_3_data),
    .m_axis_tvalid(stage_3_valid),
    .m_axis_tready(stage_4_ready),
    .m_axis_tuser(stage_3_user),
    .m_axis_tlast(stage_3_last),
    .enable(active_delay_enable),
    .chroma_delay(active_chroma_delay),
    .busy(stage_3_busy)
  );

  video_color_controls u_color_controls (
    .aclk(aclk),
    .aresetn(core_aresetn),
    .s_axis_tdata(stage_3_data),
    .s_axis_tvalid(stage_3_valid),
    .s_axis_tready(stage_4_ready),
    .s_axis_tuser(stage_3_user),
    .s_axis_tlast(stage_3_last),
    .m_axis_tdata(stage_4_data),
    .m_axis_tvalid(stage_4_valid),
    .m_axis_tready(stage_5_ready),
    .m_axis_tuser(stage_4_user),
    .m_axis_tlast(stage_4_last),
    .enable(active_color_enable),
    .luma_offset(active_luma_offset),
    .saturation_q1_7(active_saturation_q1_7),
    .busy(stage_4_busy)
  );

  ycbcr_to_rgb u_ycbcr_to_rgb (
    .aclk(aclk),
    .aresetn(core_aresetn),
    .s_axis_tdata(stage_4_data),
    .s_axis_tvalid(stage_4_valid),
    .s_axis_tready(stage_5_ready),
    .s_axis_tuser(stage_4_user),
    .s_axis_tlast(stage_4_last),
    .m_axis_tdata(stage_5_data),
    .m_axis_tvalid(stage_5_valid),
    .m_axis_tready(m_axis_tready),
    .m_axis_tuser(stage_5_user),
    .m_axis_tlast(stage_5_last),
    .m_axis_saturated(stage_5_saturated),
    .busy(stage_5_busy)
  );

  video_xy_tracker #(
    .EXPECTED_WIDTH(EXPECTED_WIDTH),
    .EXPECTED_HEIGHT(EXPECTED_HEIGHT)
  ) u_tracker (
    .aclk(aclk),
    .aresetn(core_aresetn),
    .accept(input_accept),
    .tuser(s_axis_tuser),
    .tlast(s_axis_tlast),
    .pixel_x(tracker_x),
    .pixel_y(tracker_y),
    .frame_count(frame_count),
    .line_count(line_count),
    .pixel_count(pixel_count),
    .protocol_error_count(protocol_error_count)
  );

  always_ff @(posedge aclk) begin
    if (!core_aresetn) begin
      saturation_count <= 32'd0;
    end else if (stage_5_valid && m_axis_tready && stage_5_saturated) begin
      saturation_count <= retro_sat_inc32(saturation_count);
    end
  end

  retro_video_csr #(
    .ADDR_WIDTH(AXI_ADDR_WIDTH),
    .EXPECTED_WIDTH(EXPECTED_WIDTH),
    .EXPECTED_HEIGHT(EXPECTED_HEIGHT)
  ) u_csr (
    .aclk(aclk),
    .aresetn(aresetn),
    .s_axi_awaddr(s_axi_awaddr),
    .s_axi_awvalid(s_axi_awvalid),
    .s_axi_awready(s_axi_awready),
    .s_axi_wdata(s_axi_wdata),
    .s_axi_wstrb(s_axi_wstrb),
    .s_axi_wvalid(s_axi_wvalid),
    .s_axi_wready(s_axi_wready),
    .s_axi_bresp(s_axi_bresp),
    .s_axi_bvalid(s_axi_bvalid),
    .s_axi_bready(s_axi_bready),
    .s_axi_araddr(s_axi_araddr),
    .s_axi_arvalid(s_axi_arvalid),
    .s_axi_arready(s_axi_arready),
    .s_axi_rdata(s_axi_rdata),
    .s_axi_rresp(s_axi_rresp),
    .s_axi_rvalid(s_axi_rvalid),
    .s_axi_rready(s_axi_rready),
    .frame_count(frame_count),
    .line_count(line_count),
    .pixel_count(pixel_count),
    .protocol_error_count(protocol_error_count),
    .saturation_count(saturation_count),
    .video_locked(video_locked),
    .pipeline_busy(pipeline_busy),
    .commit_apply(commit_apply),
    .commit_pending(commit_pending),
    .soft_reset_pulse(soft_reset_pulse),
    .active_global_enable(active_global_enable),
    .active_global_bypass(active_global_bypass),
    .active_color_enable(active_color_enable),
    .active_fir_enable(active_fir_enable),
    .active_delay_enable(active_delay_enable),
    .active_luma_side(active_luma_side),
    .active_luma_center(active_luma_center),
    .active_chroma_side(active_chroma_side),
    .active_chroma_center(active_chroma_center),
    .active_chroma_delay(active_chroma_delay),
    .active_luma_offset(active_luma_offset),
    .active_saturation_q1_7(active_saturation_q1_7)
  );
endmodule
