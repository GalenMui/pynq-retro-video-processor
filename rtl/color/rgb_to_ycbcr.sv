module rgb_to_ycbcr (
  input  logic        aclk,
  input  logic        aresetn,
  input  logic [23:0] s_axis_tdata,
  input  logic        s_axis_tvalid,
  output logic        s_axis_tready,
  input  logic        s_axis_tuser,
  input  logic        s_axis_tlast,
  output logic [47:0] m_axis_tdata,
  output logic        m_axis_tvalid,
  input  logic        m_axis_tready,
  output logic        m_axis_tuser,
  output logic        m_axis_tlast,
  output logic        busy
);
  import retro_video_math_pkg::*;

  logic        arithmetic_valid_q;
  logic [23:0] arithmetic_original_q;
  logic signed [31:0] y_accumulator_q;
  logic signed [31:0] cb_accumulator_q;
  logic signed [31:0] cr_accumulator_q;
  logic        arithmetic_user_q;
  logic        arithmetic_last_q;
  logic        output_valid_q;
  logic [47:0] output_data_q;
  logic        output_user_q;
  logic        output_last_q;
  logic        arithmetic_ready;
  logic        output_ready;
  logic [7:0]  y_clipped;
  logic [7:0]  cb_clipped;
  logic [7:0]  cr_clipped;
  logic signed [31:0] red_value;
  logic signed [31:0] green_value;
  logic signed [31:0] blue_value;
  (* use_dsp = "yes" *) logic signed [31:0] y_accumulator;
  (* use_dsp = "yes" *) logic signed [31:0] cb_accumulator;
  (* use_dsp = "yes" *) logic signed [31:0] cr_accumulator;

  assign output_ready     = ~output_valid_q | m_axis_tready;
  assign arithmetic_ready = ~arithmetic_valid_q | output_ready;
  assign s_axis_tready    = arithmetic_ready;
  assign m_axis_tvalid    = output_valid_q;
  assign m_axis_tdata     = output_data_q;
  assign m_axis_tuser     = output_user_q;
  assign m_axis_tlast     = output_last_q;
  assign busy             = arithmetic_valid_q | output_valid_q;

  always_comb begin
    red_value      = {24'd0, s_axis_tdata[23:16]};
    green_value    = {24'd0, s_axis_tdata[15:8]};
    blue_value     = {24'd0, s_axis_tdata[7:0]};
    y_accumulator  = 32'sd77 * red_value + 32'sd150 * green_value +
                     32'sd29 * blue_value;
    cb_accumulator = -32'sd43 * red_value - 32'sd85 * green_value +
                     32'sd128 * blue_value;
    cr_accumulator = 32'sd128 * red_value - 32'sd107 * green_value -
                     32'sd21 * blue_value;
    y_clipped  = retro_sat8((y_accumulator_q + 32'sd128) >>> 8);
    cb_clipped = retro_sat8(((cb_accumulator_q + 32'sd128) >>> 8) + 32'sd128);
    cr_clipped = retro_sat8(((cr_accumulator_q + 32'sd128) >>> 8) + 32'sd128);
  end

  always_ff @(posedge aclk) begin
    if (!aresetn) begin
      arithmetic_valid_q    <= 1'b0;
      arithmetic_original_q <= '0;
      y_accumulator_q        <= '0;
      cb_accumulator_q       <= '0;
      cr_accumulator_q       <= '0;
      arithmetic_user_q      <= 1'b0;
      arithmetic_last_q      <= 1'b0;
      output_valid_q         <= 1'b0;
      output_data_q          <= '0;
      output_user_q          <= 1'b0;
      output_last_q          <= 1'b0;
    end else begin
      if (output_ready) begin
        output_valid_q <= arithmetic_valid_q;
        if (arithmetic_valid_q) begin
          output_data_q <= {arithmetic_original_q,
                            y_clipped, cb_clipped, cr_clipped};
          output_user_q <= arithmetic_user_q;
          output_last_q <= arithmetic_last_q;
        end
      end
      if (arithmetic_ready) begin
        arithmetic_valid_q <= s_axis_tvalid;
        if (s_axis_tvalid) begin
          arithmetic_original_q <= s_axis_tdata;
          y_accumulator_q        <= y_accumulator;
          cb_accumulator_q       <= cb_accumulator;
          cr_accumulator_q       <= cr_accumulator;
          arithmetic_user_q      <= s_axis_tuser;
          arithmetic_last_q      <= s_axis_tlast;
        end
      end
    end
  end
endmodule
