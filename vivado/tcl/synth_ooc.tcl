# Custom-RTL-only out-of-context synthesis for xc7z020clg400-1.
set script_dir [file dirname [file normalize [info script]]]
set repo_root [file normalize [file join $script_dir ../..]]
set result_dir [file join $repo_root results synth_ooc]
file mkdir $result_dir

set_param general.maxThreads 4

set sources [list \
  [file join $repo_root rtl include retro_video_regs_pkg.sv] \
  [file join $repo_root rtl common retro_video_math_pkg.sv] \
  [file join $repo_root rtl axis video_xy_tracker.sv] \
  [file join $repo_root rtl color rgb_to_ycbcr.sv] \
  [file join $repo_root rtl filters video_fir_horizontal.sv] \
  [file join $repo_root rtl effects video_chroma_delay.sv] \
  [file join $repo_root rtl color video_color_controls.sv] \
  [file join $repo_root rtl color ycbcr_to_rgb.sv] \
  [file join $repo_root rtl control retro_video_csr.sv] \
  [file join $repo_root rtl top retro_video_axis_top.sv] \
]

read_verilog -sv $sources
read_xdc [file join $repo_root vivado constraints retro_video_ooc.xdc]

synth_design -top retro_video_axis_top -part xc7z020clg400-1 \
  -mode out_of_context -flatten_hierarchy rebuilt

write_checkpoint -force [file join $result_dir retro_video_axis_top_synth.dcp]
report_utilization -file [file join $result_dir utilization.rpt]
report_utilization -hierarchical -file [file join $result_dir utilization_hierarchical.rpt]
report_timing_summary -delay_type max -max_paths 20 -report_unconstrained \
  -file [file join $result_dir timing_summary.rpt]
report_timing -delay_type max -sort_by group -max_paths 20 \
  -file [file join $result_dir timing_paths.rpt]
check_timing -verbose -file [file join $result_dir check_timing.rpt]
report_methodology -file [file join $result_dir methodology.rpt]
report_drc -file [file join $result_dir drc.rpt]
report_high_fanout_nets -timing -load_types -max_nets 50 \
  -file [file join $result_dir high_fanout.rpt]

set message_report [open [file join $result_dir messages.rpt] w]
puts $message_report "Synthesized source files:"
foreach source $sources {
  puts $message_report $source
}
puts $message_report "\nCritical warnings:\n"
if {[catch {report_messages -severity {CRITICAL WARNING} -return_string} critical_messages]} {
  puts $message_report "report_messages unavailable; inspect vivado.log"
} else {
  puts $message_report $critical_messages
}
puts $message_report "\nErrors:\n"
if {[catch {report_messages -severity ERROR -return_string} error_messages]} {
  puts $message_report "report_messages unavailable; inspect vivado.log"
} else {
  puts $message_report $error_messages
}
close $message_report

puts "OOC synthesis reports written to $result_dir"
