# usage: openroad -exit sta/read_test.tcl   (env FP5=<pdk root>, CORNER=tt_5p0v_27c)
set fp5 $::env(FP5); set c $::env(CORNER)
read_lef $fp5/fp5A/libs.ref/fp5_osu/techlef/fp5_osu_tech.lef
read_lef $fp5/native/fp5n_cells.lef
read_liberty $fp5/native/lib/fp5n_$c.lib
read_verilog $fp5/native/sta/toy.v
link_design toy
create_clock -name vclk -period 5
set_input_delay 0 -clock vclk [get_ports {a b}]
set_output_delay 0 -clock vclk [get_ports {y z}]
report_checks -path_delay max -format full
report_cell_usage
