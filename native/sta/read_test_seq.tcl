# N3c: read test with the sequential cells.  usage: openroad -exit sta/read_test_seq.tcl   (env FP5=<pdk root>, CORNER=<lib suffix>)
set fp5 $::env(FP5); set c $::env(CORNER)
read_lef $fp5/fp5A/libs.ref/fp5_osu/techlef/fp5_osu_tech.lef
read_lef $fp5/native/fp5n_cells.lef
read_liberty $fp5/native/lib/fp5n_$c.lib
read_verilog $fp5/native/sta/toy_seq.v
link_design toy_seq
create_clock -name clk -period 10 [get_ports clk]
create_clock -name en -period 20 [get_ports e]
set_input_delay 1 -clock clk [get_ports d]
set_output_delay 1 -clock clk [get_ports {q ql}]
report_checks -path_delay max -format full
report_checks -path_delay min -format full
report_cell_usage
