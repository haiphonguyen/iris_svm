# Worst timing paths of a compiled project (Slow 1200mV 85C model), for the report.
# Usage, from quartus/<project>:  quartus_sta -t ../timing_paths.tcl <project>
# Output: output_files/critical_paths.txt
# Concepts: slack and critical path (L7.17-18), hold (L7.19-22).
set proj [lindex $argv 0]
project_open $proj
create_timing_netlist -model slow
read_sdc
update_timing_netlist
set out "output_files/critical_paths.txt"
file delete -force $out
report_timing -setup    -npaths 3 -detail summary   -file $out -append -panel_name "Worst setup paths"
report_timing -setup    -npaths 1 -detail path_only -file $out -append -panel_name "Worst setup path, detail"
report_timing -hold     -npaths 3 -detail summary   -file $out -append -panel_name "Worst hold paths"
report_timing -recovery -npaths 1 -detail summary   -file $out -append -panel_name "Worst recovery (reset release) path"
report_timing -removal  -npaths 1 -detail summary   -file $out -append -panel_name "Worst removal path"
delete_timing_netlist
project_close
