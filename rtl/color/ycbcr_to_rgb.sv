module ycbcr_to_rgb (
  input  logic        aclk,
  input  logic        aresetn,
  input  logic [47:0] s_axis_tdata,
  input  logic        s_axis_tvalid,
  output logic        s_axis_tready,
  input  logic        s_axis_tuser,
  input  logic        s_axis_tlast,
  output logic [47:0] m_axis_tdata,
  output logic        m_axis_tvalid,
  input  logic        m_axis_tready,
  output logic        m_axis_tuser,
  output logic        m_axis_tlast,
  output logic        m_axis_saturated,
  output logic        busy
);
  import retro_video_math_pkg::*;

  logic        arithmetic_valid_q;
  logic [23:0] arithmetic_original_q;
  logic signed [31:0] red_raw_q;
  logic signed [31:0] green_raw_q;
  logic signed [31:0] blue_raw_q;
  logic        arithmetic_user_q;
  logic        arithmetic_last_q;
  logic        output_valid_q;
  logic [47:0] output_data_q;
  logic        output_user_q;
  logic        output_last_q;
  logic        output_saturated_q;
  logic        arithmetic_ready;
  logic        output_ready;
  logic signed [31:0] y_value;
  logic signed [31:0] cb_delta;
  logic signed [31:0] cr_delta;
  logic signed [31:0] red_raw;
  logic signed [31:0] green_raw;
  logic signed [31:0] blue_raw;
  logic [7:0] red_clipped;
  logic [7:0] green_clipped;
  logic [7:0] blue_clipped;
  logic saturated_clipped;

  assign output_ready     = ~output_valid_q | m_axis_tready;
  assign arithmetic_ready = ~arithmetic_valid_q | output_ready;
  assign s_axis_tready    = arithmetic_ready;
  assign m_axis_tvalid    = output_valid_q;
  assign m_axis_tdata     = output_data_q;
  assign m_axis_tuser     = output_user_q;
  assign m_axis_tlast     = output_last_q;
  assign m_axis_saturated = output_saturated_q;
  assign busy             = arithmetic_valid_q | output_valid_q;

  always_comb begin
    y_value   = {24'd0, s_axis_tdata[23:16]};
    cb_delta  = $signed({24'd0, s_axis_tdata[15:8]}) - 32'sd128;
    cr_delta  = $signed({24'd0, s_axis_tdata[7:0]}) - 32'sd128;
    red_raw   = y_value + ((32'sd359 * cr_delta + 32'sd128) >>> 8);
    green_raw = y_value - ((32'sd88 * cb_delta + 32'sd183 * cr_delta + 32'sd128) >>> 8);
    blue_raw  = y_value + ((32'sd454 * cb_delta + 32'sd128) >>> 8);
    red_clipped   = retro_sat8(red_raw_q);
    green_clipped = retro_sat8(green_raw_q);
    blue_clipped  = retro_sat8(blue_raw_q);
    saturated_clipped = (red_raw_q < 0) || (red_raw_q > 255) ||
                        (green_raw_q < 0) || (green_raw_q > 255) ||
                        (blue_raw_q < 0) || (blue_raw_q > 255);
  end

  always_ff @(posedge aclk) begin
    if (!aresetn) begin
      arithmetic_valid_q    <= 1'b0;
      arithmetic_original_q <= '0;
      red_raw_q              <= '0;
      green_raw_q            <= '0;
      blue_raw_q             <= '0;
      arithmetic_user_q      <= 1'b0;
      arithmetic_last_q      <= 1'b0;
      output_valid_q         <= 1'b0;
      output_data_q          <= '0;
      output_user_q          <= 1'b0;
      output_last_q          <= 1'b0;
      output_saturated_q     <= 1'b0;
    end else begin
      if (output_ready) begin
        output_valid_q <= arithmetic_valid_q;
        if (arithmetic_valid_q) begin
          output_data_q      <= {arithmetic_original_q,
                                 red_clipped, green_clipped, blue_clipped};
          output_user_q      <= arithmetic_user_q;
          output_last_q      <= arithmetic_last_q;
          output_saturated_q <= saturated_clipped;
        end
      end
      if (arithmetic_ready) begin
        arithmetic_valid_q <= s_axis_tvalid;
        if (s_axis_tvalid) begin
          arithmetic_original_q <= s_axis_tdata[47:24];
          red_raw_q              <= red_raw;
          green_raw_q            <= green_raw;
          blue_raw_q             <= blue_raw;
          arithmetic_user_q      <= s_axis_tuser;
          arithmetic_last_q      <= s_axis_tlast;
        end
      end
    end
  end
endmodule
