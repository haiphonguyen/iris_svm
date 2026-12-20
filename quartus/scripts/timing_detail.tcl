# timing_detail.tcl: timing metrics of a compiled project for the performance analysis.
# Usage (from quartus/<project dir>):  quartus_sta -t <root>/quartus/scripts/timing_detail.tcl <project> <out.txt>
# Output lines (one record per line, fields separated by |):
#   CORNER|<operating condition>|setup|<worst slack>       and   ...|hold|<worst slack>
#   PATH|<rank>|<slack>|<data delay>|<logic levels>|<from>|<to>     (30 worst setup paths, slow 85C)
#   POINT|<incr>|<type>|<node>                               (worst setup path, slow 85C)
#   MTBF|<text>                                              (synchronizer report, if available)
set proj [lindex $argv 0]
set outf [lindex $argv 1]
project_open $proj
create_timing_netlist
read_sdc
update_timing_netlist
set fh [open $outf w]
foreach cond [get_available_operating_conditions] {
    set_operating_conditions $cond
    update_timing_netlist
    foreach kind {setup hold} {
        set p [get_timing_paths -$kind -npaths 1]
        foreach_in_collection q $p { puts $fh "CORNER|$cond|$kind|[get_path_info $q -slack]" }
    }
}
set_operating_conditions [lindex [get_available_operating_conditions] 0]
update_timing_netlist
set rank 0
foreach_in_collection q [get_timing_paths -setup -npaths 30] {
    incr rank
    puts $fh "PATH|$rank|[get_path_info $q -slack]|[get_path_info $q -data_delay]|[get_path_info $q -num_logic_levels]|[get_node_info -name [get_path_info $q -from]]|[get_node_info -name [get_path_info $q -to]]"
    if {$rank == 1} {
        foreach_in_collection pt [get_path_info $q -arrival_points] {
            if {[catch {get_node_info -name [get_point_info $pt -node]} nm]} { set nm "" }
            puts $fh "POINT|[get_point_info $pt -incr]|[get_point_info $pt -type]|$nm"
        }
    }
}
if {[catch {report_metastability -file output_files/metastability.txt} err]} {
    puts $fh "MTBF|not available: $err"
} else {
    puts $fh "MTBF|written output_files/metastability.txt"
}
close $fh
delete_timing_netlist
project_close
