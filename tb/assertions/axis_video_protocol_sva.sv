module axis_video_protocol_sva #(
  parameter int unsigned DATA_WIDTH = 24
) (
  input logic                  aclk,
  input logic                  aresetn,
  input logic [DATA_WIDTH-1:0] tdata,
  input logic                  tvalid,
  input logic                  tready,
  input logic                  tuser,
  input logic                  tlast
);
`ifdef RETRO_ENABLE_SVA
  property payload_stable_while_stalled;
    @(posedge aclk) disable iff (!aresetn)
      tvalid && !tready |=> tvalid && $stable({tdata, tuser, tlast});
  endproperty

  property sidebands_only_when_valid;
    @(posedge aclk) disable iff (!aresetn)
      (tuser || tlast) |-> tvalid;
  endproperty

  assert property (payload_stable_while_stalled);
  assert property (sidebands_only_when_valid);
`endif
endmodule

`ifdef RETRO_ENABLE_SVA
bind retro_video_axis_top axis_video_protocol_sva #(
  .DATA_WIDTH(24)
) m_axis_protocol_sva (
  .aclk(aclk),
  .aresetn(aresetn),
  .tdata(m_axis_tdata),
  .tvalid(m_axis_tvalid),
  .tready(m_axis_tready),
  .tuser(m_axis_tuser),
  .tlast(m_axis_tlast)
);
`endif
