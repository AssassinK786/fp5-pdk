# fp5n - native standard cells for FP5 (0.5 um, 5 V)

Own cell library, drawn by `gen_cells.py` (ported from the FP35 native generator ~/pdks/fp35/_p3/native). Own layouts, no third-party geometry.
Same row as the OSU cells (height 30 um, site 2.4 um, 1.8 um rails on y=0 / y=30, LEF pins on metal1), so fp5n and OSU cells can share rows.

**Status (2026-12-25): N0 + N1 + N2 + N3a done** (N3a: NOR2X1 P widened to the OSU 12 um) (N2: liberty tt/ss/ff in `lib/`, see below) - - FILL FILL2 TIEHI TIELO INVX1 INVX2 NAND2X1 NOR2X1 BUFX2: DRC 0 / LVS MATCH (FP5 decks), abutment DRC 0, LEF checked against the GDS. No DFF/complex cells in the default build.
Results table (areas vs OSU): `rpt/summary.txt`.

## Rules
Every rule used is a lambda rule of `../klayout/fp5.drc` (lambda 0.30 um); the table with deck line numbers is the comment block at the top of `gen_cells.py`. Cells are drawn on a 0.2 um design lambda (as FP35) and scaled by K = 1.5 at write-out (GDS, LEF, SPICE W/L: INVX1 = W 6u/3u, L 0.6u like OSU). All coordinates fall on the 0.15 um LEF manufacturing grid (`grid_check.py`).
n-well enclosure of an n+ tap (3 lambda) has no rule in fp5.drc; SCMOS value kept.

## Run
    cd ~/pdks/fp5/native
    nice -n 19 klayout -b -zz -r gen_cells.py        # N1 set -> fp5n_cells.gds/.spice/.lef  (NALL=1: every ported cell, not yet checked for FP5)
    ./check.sh [CELL ...]                             # DRC + LVS per cell (waits for the heavy-job gate), reports in rpt/
    klayout -b -zz -r abut_test.py                    # abut_test.gds, then fp5.drc -rd top=ABUT
    klayout -b -zz -r grid_check.py; klayout -b -zz -r lefchk/lef_vs_gds.py

Files: `lefchk/lef_from_gds.py` (pin ports from GDS metal1/metal2, OBS), `lib/charlib_fp35_ref.py.txt` (FP35 characterizer, reference copy for N2).

## N2 - liberty (characterization)
    cd ~/pdks/fp5/native/lib && OMP_WAIT_POLICY=passive CHARPOOL=2 nice -n 19 python3 charlib.py --corner tt   # also ss, ff
Outputs `lib/fp5n_tt_5p0v_27c.lib`, `fp5n_ss_4p5v_25c.lib`, `fp5n_ff_5p5v_25c.lib` (corners/conditions as the FP5 OSU libs; tt 27 C = model TNOM). Models `../models/fp5.lib`, schematic `fp5n_cells.spice` + estimated junction areas, N3b: **layout-extracted netlist** `fp5n_cells_pex.spice` (`pex_extract.py`, `charlib.py --pex`): true AS/AD/PS/PD + lumped wire/poly C per net, no wire R. Index tables identical to the FP5 OSU liberty (load 0.025..0.6 pF, slew 0.06..1.2 ns). NLDM delay/transition (max over side-input states), pin caps, leakage (gmin-extrapolated), internal power; TIE/FILL are no-arc cells with area + pg_pin; all cells have pg_pin vdd/gnd. Comparison with OSU: `rpt/n2_vs_osu.txt` (`lib/compare_osu.py`). OpenROAD read test: `sta/read_test.tcl` + `sta/toy.v` (env FP5=<pdk root>, CORNER=<lib suffix>). `lib/work*/` are scratch decks (regenerable).

## N3b - extracted parasitics
    cd ~/pdks/fp5/native && nice -n 19 klayout -b -zz -r pex_extract.py          # -> fp5n_cells_pex.spice, rpt/pex_fp5n.txt
    cd lib && OMP_WAIT_POLICY=passive CHARPOOL=2 nice -n 19 python3 charlib.py --corner tt --pex   # also ss, ff; python3 n3b_delta.py fp5n = change vs the schematic libs (*.lib.pre_n3b)
Caps in the header of `pex_extract.py` (MOSIS lot values of `tech/wire_rc.txt`); no wire R, no poly fringe.
