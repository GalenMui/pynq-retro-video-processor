# Out-of-context timing target for one-pixel-per-clock 720p60 processing.
# This is not a board pinout or full-overlay constraint set.
create_clock -name aclk -period 13.468 [get_ports aclk]
set_property HD.CLK_SRC BUFGCTRL_X0Y0 [get_ports aclk]

# Give the synchronous interfaces a small, explicit external delay so I/O paths
# remain visible without implying identical min/max delays. The integrated
# overlay must replace these assumptions with constraints for its real topology.
set synchronous_inputs [get_ports -filter {DIRECTION == IN && NAME != aclk}]
set_input_delay -clock aclk -min 0.000 $synchronous_inputs
set_input_delay -clock aclk -max 0.500 $synchronous_inputs
set_output_delay -clock aclk -min 0.000 [all_outputs]
set_output_delay -clock aclk -max 0.500 [all_outputs]
