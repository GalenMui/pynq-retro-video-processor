module video_chroma_delay (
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
  input  logic signed [2:0] chroma_delay,
  output logic              busy
);
  logic        valid_q;
  logic [47:0] data_q;
  logic        user_q;
  logic        last_q;
  logic        line_start_q;
  logic [7:0]  y_delay_1_q;
  logic [7:0]  y_delay_2_q;
  logic [7:0]  cb_delay_1_q;
  logic [7:0]  cb_delay_2_q;
  logic [7:0]  cb_delay_3_q;
  logic [7:0]  cb_delay_4_q;
  logic [7:0]  cr_delay_1_q;
  logic [7:0]  cr_delay_2_q;
  logic [7:0]  cr_delay_3_q;
  logic [7:0]  cr_delay_4_q;
  logic [7:0]  y_current;
  logic [7:0]  cb_current;
  logic [7:0]  cr_current;
  logic [7:0]  y_selected;
  logic [7:0]  cb_selected;
  logic [7:0]  cr_selected;
  logic        start_of_line;
  integer signed chroma_index;

  function automatic logic [7:0] select_tap(
    input integer signed index,
    input logic [7:0] current,
    input logic [7:0] delay_1,
    input logic [7:0] delay_2,
    input logic [7:0] delay_3,
    input logic [7:0] delay_4
  );
    case (index)
      0: select_tap = current;
      1: select_tap = delay_1;
      2: select_tap = delay_2;
      3: select_tap = delay_3;
      default: select_tap = delay_4;
    endcase
  endfunction

  assign s_axis_tready = ~valid_q | m_axis_tready;
  assign m_axis_tvalid = valid_q;
  assign m_axis_tdata  = data_q;
  assign m_axis_tuser  = user_q;
  assign m_axis_tlast  = last_q;
  assign busy          = valid_q;

  always_comb begin
    y_current    = s_axis_tdata[23:16];
    cb_current   = s_axis_tdata[15:8];
    cr_current   = s_axis_tdata[7:0];
    start_of_line = line_start_q || s_axis_tuser;
    chroma_index = 2 + $signed({{29{chroma_delay[2]}}, chroma_delay});
    if (chroma_index < 0) begin
      chroma_index = 0;
    end else if (chroma_index > 4) begin
      chroma_index = 4;
    end
    if (!enable || start_of_line) begin
      y_selected  = y_current;
      cb_selected = cb_current;
      cr_selected = cr_current;
    end else begin
      y_selected = y_delay_2_q;
      cb_selected = select_tap(chroma_index, cb_current, cb_delay_1_q, cb_delay_2_q,
                               cb_delay_3_q, cb_delay_4_q);
      cr_selected = select_tap(chroma_index, cr_current, cr_delay_1_q, cr_delay_2_q,
                               cr_delay_3_q, cr_delay_4_q);
    end
  end

  always_ff @(posedge aclk) begin
    if (!aresetn) begin
      valid_q       <= 1'b0;
      data_q        <= '0;
      user_q        <= 1'b0;
      last_q        <= 1'b0;
      line_start_q  <= 1'b1;
      y_delay_1_q   <= '0;
      y_delay_2_q   <= '0;
      cb_delay_1_q  <= '0;
      cb_delay_2_q  <= '0;
      cb_delay_3_q  <= '0;
      cb_delay_4_q  <= '0;
      cr_delay_1_q  <= '0;
      cr_delay_2_q  <= '0;
      cr_delay_3_q  <= '0;
      cr_delay_4_q  <= '0;
    end else if (s_axis_tready) begin
      valid_q <= s_axis_tvalid;
      if (s_axis_tvalid) begin
        data_q <= {s_axis_tdata[47:24], y_selected, cb_selected, cr_selected};
        user_q <= s_axis_tuser;
        last_q <= s_axis_tlast;
        if (start_of_line) begin
          y_delay_1_q  <= y_current;
          y_delay_2_q  <= y_current;
          cb_delay_1_q <= cb_current;
          cb_delay_2_q <= cb_current;
          cb_delay_3_q <= cb_current;
          cb_delay_4_q <= cb_current;
          cr_delay_1_q <= cr_current;
          cr_delay_2_q <= cr_current;
          cr_delay_3_q <= cr_current;
          cr_delay_4_q <= cr_current;
        end else begin
          y_delay_2_q  <= y_delay_1_q;
          y_delay_1_q  <= y_current;
          cb_delay_4_q <= cb_delay_3_q;
          cb_delay_3_q <= cb_delay_2_q;
          cb_delay_2_q <= cb_delay_1_q;
          cb_delay_1_q <= cb_current;
          cr_delay_4_q <= cr_delay_3_q;
          cr_delay_3_q <= cr_delay_2_q;
          cr_delay_2_q <= cr_delay_1_q;
          cr_delay_1_q <= cr_current;
        end
        line_start_q <= s_axis_tlast;
      end
    end
  end
endmodule
