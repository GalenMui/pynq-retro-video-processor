module video_fir_horizontal (
  input  logic               aclk,
  input  logic               aresetn,
  input  logic [47:0]        s_axis_tdata,
  input  logic               s_axis_tvalid,
  output logic               s_axis_tready,
  input  logic               s_axis_tuser,
  input  logic               s_axis_tlast,
  output logic [47:0]        m_axis_tdata,
  output logic               m_axis_tvalid,
  input  logic               m_axis_tready,
  output logic               m_axis_tuser,
  output logic               m_axis_tlast,
  input  logic               enable,
  input  logic signed [9:0]  luma_side,
  input  logic signed [9:0]  luma_center,
  input  logic signed [9:0]  chroma_side,
  input  logic signed [9:0]  chroma_center,
  output logic               busy
);
  import retro_video_math_pkg::*;

  logic        valid_q;
  logic [47:0] data_q;
  logic        user_q;
  logic        last_q;
  logic        line_start_q;
  logic [7:0]  y_previous_1_q;
  logic [7:0]  y_previous_2_q;
  logic [7:0]  cb_previous_1_q;
  logic [7:0]  cb_previous_2_q;
  logic [7:0]  cr_previous_1_q;
  logic [7:0]  cr_previous_2_q;
  logic [7:0]  y_current;
  logic [7:0]  cb_current;
  logic [7:0]  cr_current;
  logic [7:0]  y_previous_1;
  logic [7:0]  y_previous_2;
  logic [7:0]  cb_previous_1;
  logic [7:0]  cb_previous_2;
  logic [7:0]  cr_previous_1;
  logic [7:0]  cr_previous_2;
  logic signed [31:0] y_accumulator;
  logic signed [31:0] cb_accumulator;
  logic signed [31:0] cr_accumulator;
  logic signed [31:0] luma_side_value;
  logic signed [31:0] luma_center_value;
  logic signed [31:0] chroma_side_value;
  logic signed [31:0] chroma_center_value;
  logic signed [31:0] y_current_value;
  logic signed [31:0] y_previous_1_value;
  logic signed [31:0] y_previous_2_value;
  logic signed [31:0] cb_current_value;
  logic signed [31:0] cb_previous_1_value;
  logic signed [31:0] cb_previous_2_value;
  logic signed [31:0] cr_current_value;
  logic signed [31:0] cr_previous_1_value;
  logic signed [31:0] cr_previous_2_value;
  logic signed [31:0] y_side_sum;
  logic signed [31:0] cb_side_sum;
  logic signed [31:0] cr_side_sum;
  (* use_dsp = "yes" *) logic signed [31:0] y_side_product;
  (* use_dsp = "yes" *) logic signed [31:0] y_center_product;
  (* use_dsp = "yes" *) logic signed [31:0] cb_side_product;
  (* use_dsp = "yes" *) logic signed [31:0] cb_center_product;
  (* use_dsp = "yes" *) logic signed [31:0] cr_side_product;
  (* use_dsp = "yes" *) logic signed [31:0] cr_center_product;
  logic [7:0] y_filtered;
  logic [7:0] cb_filtered;
  logic [7:0] cr_filtered;

  assign s_axis_tready = ~valid_q | m_axis_tready;
  assign m_axis_tvalid = valid_q;
  assign m_axis_tdata  = data_q;
  assign m_axis_tuser  = user_q;
  assign m_axis_tlast  = last_q;
  assign busy          = valid_q;

  always_comb begin
    y_current  = s_axis_tdata[23:16];
    cb_current = s_axis_tdata[15:8];
    cr_current = s_axis_tdata[7:0];
    if (line_start_q || s_axis_tuser) begin
      y_previous_1  = y_current;
      y_previous_2  = y_current;
      cb_previous_1 = cb_current;
      cb_previous_2 = cb_current;
      cr_previous_1 = cr_current;
      cr_previous_2 = cr_current;
    end else begin
      y_previous_1  = y_previous_1_q;
      y_previous_2  = y_previous_2_q;
      cb_previous_1 = cb_previous_1_q;
      cb_previous_2 = cb_previous_2_q;
      cr_previous_1 = cr_previous_1_q;
      cr_previous_2 = cr_previous_2_q;
    end
    luma_side_value      = {{22{luma_side[9]}}, luma_side};
    luma_center_value    = {{22{luma_center[9]}}, luma_center};
    chroma_side_value    = {{22{chroma_side[9]}}, chroma_side};
    chroma_center_value  = {{22{chroma_center[9]}}, chroma_center};
    y_current_value      = {24'd0, y_current};
    y_previous_1_value   = {24'd0, y_previous_1};
    y_previous_2_value   = {24'd0, y_previous_2};
    cb_current_value     = {24'd0, cb_current};
    cb_previous_1_value  = {24'd0, cb_previous_1};
    cb_previous_2_value  = {24'd0, cb_previous_2};
    cr_current_value     = {24'd0, cr_current};
    cr_previous_1_value  = {24'd0, cr_previous_1};
    cr_previous_2_value  = {24'd0, cr_previous_2};
    y_side_sum           = y_current_value + y_previous_2_value;
    cb_side_sum          = cb_current_value + cb_previous_2_value;
    cr_side_sum          = cr_current_value + cr_previous_2_value;
    y_side_product       = luma_side_value * y_side_sum;
    y_center_product     = luma_center_value * y_previous_1_value;
    cb_side_product      = chroma_side_value * cb_side_sum;
    cb_center_product    = chroma_center_value * cb_previous_1_value;
    cr_side_product      = chroma_side_value * cr_side_sum;
    cr_center_product    = chroma_center_value * cr_previous_1_value;
    y_accumulator        = y_side_product + y_center_product;
    cb_accumulator       = cb_side_product + cb_center_product;
    cr_accumulator       = cr_side_product + cr_center_product;
    y_filtered  = enable ? retro_sat8((y_accumulator + 32'sd128) >>> 8) : y_current;
    cb_filtered = enable ? retro_sat8((cb_accumulator + 32'sd128) >>> 8) : cb_current;
    cr_filtered = enable ? retro_sat8((cr_accumulator + 32'sd128) >>> 8) : cr_current;
  end

  always_ff @(posedge aclk) begin
    if (!aresetn) begin
      valid_q         <= 1'b0;
      data_q          <= '0;
      user_q          <= 1'b0;
      last_q          <= 1'b0;
      line_start_q    <= 1'b1;
      y_previous_1_q  <= '0;
      y_previous_2_q  <= '0;
      cb_previous_1_q <= '0;
      cb_previous_2_q <= '0;
      cr_previous_1_q <= '0;
      cr_previous_2_q <= '0;
    end else if (s_axis_tready) begin
      valid_q <= s_axis_tvalid;
      if (s_axis_tvalid) begin
        data_q <= {s_axis_tdata[47:24], y_filtered, cb_filtered, cr_filtered};
        user_q <= s_axis_tuser;
        last_q <= s_axis_tlast;
        if (line_start_q || s_axis_tuser) begin
          y_previous_1_q  <= y_current;
          y_previous_2_q  <= y_current;
          cb_previous_1_q <= cb_current;
          cb_previous_2_q <= cb_current;
          cr_previous_1_q <= cr_current;
          cr_previous_2_q <= cr_current;
        end else begin
          y_previous_2_q  <= y_previous_1_q;
          y_previous_1_q  <= y_current;
          cb_previous_2_q <= cb_previous_1_q;
          cb_previous_1_q <= cb_current;
          cr_previous_2_q <= cr_previous_1_q;
          cr_previous_1_q <= cr_current;
        end
        line_start_q <= s_axis_tlast;
      end
    end
  end
endmodule
