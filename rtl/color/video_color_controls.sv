module video_color_controls (
  input  logic              aclk,
  input  logic              aresetn,
  input  logic [47:0]       s_axis_tdata,
  input  logic              s_axis_tvalid,
  output logic              s_axis_tready,
  input  logic              s_axis_tuser,
  input  logic              s_axis_tlast,
  output logic [47:0]       m_axis_tdata,
  output logic              m_axis_tvalid,
  input  logic              m_axis_tready,
  output logic              m_axis_tuser,
  output logic              m_axis_tlast,
  input  logic              enable,
  input  logic signed [8:0] luma_offset,
  input  logic [7:0]        saturation_q1_7,
  output logic              busy
);
  import retro_video_math_pkg::*;

  logic        valid_q;
  logic [47:0] data_q;
  logic        user_q;
  logic        last_q;
  logic signed [31:0] y_value;
  logic signed [31:0] cb_delta;
  logic signed [31:0] cr_delta;
  logic signed [31:0] offset_value;
  logic signed [31:0] saturation_value;
  logic signed [31:0] y_adjusted;
  logic signed [31:0] cb_adjusted;
  logic signed [31:0] cr_adjusted;
  logic [7:0] y_next;
  logic [7:0] cb_next;
  logic [7:0] cr_next;

  assign s_axis_tready = ~valid_q | m_axis_tready;
  assign m_axis_tvalid = valid_q;
  assign m_axis_tdata  = data_q;
  assign m_axis_tuser  = user_q;
  assign m_axis_tlast  = last_q;
  assign busy          = valid_q;

  always_comb begin
    y_value          = {24'd0, s_axis_tdata[23:16]};
    cb_delta         = $signed({24'd0, s_axis_tdata[15:8]}) - 32'sd128;
    cr_delta         = $signed({24'd0, s_axis_tdata[7:0]}) - 32'sd128;
    offset_value     = {{23{luma_offset[8]}}, luma_offset};
    saturation_value = {24'd0, saturation_q1_7};
    y_adjusted  = y_value + offset_value;
    cb_adjusted = ((cb_delta * saturation_value + 32'sd64) >>> 7) + 32'sd128;
    cr_adjusted = ((cr_delta * saturation_value + 32'sd64) >>> 7) + 32'sd128;
    y_next  = enable ? retro_sat8(y_adjusted) : s_axis_tdata[23:16];
    cb_next = enable ? retro_sat8(cb_adjusted) : s_axis_tdata[15:8];
    cr_next = enable ? retro_sat8(cr_adjusted) : s_axis_tdata[7:0];
  end

  always_ff @(posedge aclk) begin
    if (!aresetn) begin
      valid_q <= 1'b0;
      data_q  <= '0;
      user_q  <= 1'b0;
      last_q  <= 1'b0;
    end else if (s_axis_tready) begin
      valid_q <= s_axis_tvalid;
      if (s_axis_tvalid) begin
        data_q <= {s_axis_tdata[47:24], y_next, cb_next, cr_next};
        user_q <= s_axis_tuser;
        last_q <= s_axis_tlast;
      end
    end
  end
endmodule
