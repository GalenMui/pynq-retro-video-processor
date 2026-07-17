package retro_video_math_pkg;
  function automatic logic [7:0] retro_sat8(input logic signed [31:0] value);
    if (value < 0) begin
      retro_sat8 = 8'd0;
    end else if (value > 255) begin
      retro_sat8 = 8'd255;
    end else begin
      retro_sat8 = value[7:0];
    end
  endfunction

  function automatic logic [31:0] retro_sat_inc32(input logic [31:0] value);
    retro_sat_inc32 = (&value) ? value : value + 32'd1;
  endfunction

  function automatic logic [31:0] retro_sat_add32(
    input logic [31:0] value,
    input logic [2:0] increment
  );
    logic [32:0] extended;
    begin
      extended = {1'b0, value} + {{30{1'b0}}, increment};
      retro_sat_add32 = extended[32] ? 32'hffff_ffff : extended[31:0];
    end
  endfunction
endpackage
