module video_xy_tracker #(
  parameter int unsigned EXPECTED_WIDTH  = 1280,
  parameter int unsigned EXPECTED_HEIGHT = 720
) (
  input  logic        aclk,
  input  logic        aresetn,
  input  logic        accept,
  input  logic        tuser,
  input  logic        tlast,
  output logic [15:0] pixel_x,
  output logic [15:0] pixel_y,
  output logic [31:0] frame_count,
  output logic [31:0] line_count,
  output logic [31:0] pixel_count,
  output logic [31:0] protocol_error_count
);
  import retro_video_math_pkg::*;

  logic [15:0] x_q;
  logic [15:0] y_q;
  logic        frame_seen_q;
  logic [15:0] current_x;
  logic [15:0] current_y;
  logic [2:0]  error_events;

  always_comb begin
    current_x = tuser ? 16'd0 : x_q;
    current_y = tuser ? 16'd0 : y_q;
    pixel_x = current_x;
    pixel_y = current_y;
    error_events = 3'd0;
    if (accept) begin
      if (tuser && frame_seen_q &&
          ((x_q != 16'd0) || ((EXPECTED_HEIGHT != 0) && (y_q != EXPECTED_HEIGHT[15:0])))) begin
        error_events = error_events + 3'd1;
      end
      if (tlast && (EXPECTED_WIDTH != 0) &&
          (current_x != (EXPECTED_WIDTH[15:0] - 16'd1))) begin
        error_events = error_events + 3'd1;
      end
      if ((EXPECTED_HEIGHT != 0) && (current_y >= EXPECTED_HEIGHT[15:0])) begin
        error_events = error_events + 3'd1;
      end
    end
  end

  always_ff @(posedge aclk) begin
    if (!aresetn) begin
      x_q                  <= 16'd0;
      y_q                  <= 16'd0;
      frame_seen_q         <= 1'b0;
      frame_count          <= 32'd0;
      line_count           <= 32'd0;
      pixel_count          <= 32'd0;
      protocol_error_count <= 32'd0;
    end else if (accept) begin
      pixel_count <= retro_sat_inc32(pixel_count);
      if (tuser) begin
        frame_count  <= retro_sat_inc32(frame_count);
        frame_seen_q <= 1'b1;
      end
      if (tlast) begin
        line_count <= retro_sat_inc32(line_count);
      end
      if (error_events != 3'd0) begin
        protocol_error_count <= retro_sat_add32(protocol_error_count, error_events);
      end
      if (tuser) begin
        if (tlast) begin
          x_q <= 16'd0;
          y_q <= 16'd1;
        end else begin
          x_q <= 16'd1;
          y_q <= 16'd0;
        end
      end else if (tlast) begin
        x_q <= 16'd0;
        y_q <= y_q + 16'd1;
      end else begin
        x_q <= x_q + 16'd1;
      end
    end
  end
endmodule
