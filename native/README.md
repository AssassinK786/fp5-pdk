# fp5n - native standard cells for FP5 (0.5 um, 5 V)

Own cell library, drawn by `gen_cells.py` (ported from the FP35 native generator ~/pdks/fp35/_p3/native). Own layouts, no third-party geometry.
Same row as the OSU cells (height 30 um, site 2.4 um, 1.8 um rails on y=0 / y=30, LEF pins on metal1), so fp5n and OSU cells can share rows.

**Status (2026-12-26): N0 + N1 + N2 + N3a + N3b + N3c done** (N3c: BUFX2 compaction, DFFPOSX1 + LATCHX1, see below)
(2026-12-25: N0 + N1 + N2 + N3a done (N3a: NOR2X1 P widened to the OSU 12 um) (N2: liberty tt/ss/ff in `lib/`, see below) - - FILL FILL2 TIEHI TIELO INVX1 INVX2 NAND2X1 NOR2X1 BUFX2: DRC 0 / LVS MATCH (FP5 decks), abutment DRC 0, LEF checked against the GDS. No complex cells in the default build.)
Results table (areas vs OSU): `rpt/summary.txt`.

## Rules
Every rule used is a lambda rule of `../klayout/fp5.drc` (lambda 0.30 um); the table with deck line numbers is the comment block at the top of `gen_cells.py`. Cells are drawn on a 0.2 um design lambda (as FP35) and scaled by K = 1.5 at write-out (GDS, LEF, SPICE W/L: INVX1 = W 6u/3u, L 0.6u like OSU). All coordinates fall on the 0.15 um LEF manufacturing grid (`grid_check.py`).
n-well enclosure of an n+ tap (3 lambda) has no rule in fp5.drc; SCMOS value kept.

## Run
    cd ~/pdks/fp5/native
    nice -n 19 klayout -b -zz -r gen_cells.py        # N1 set -> fp5n_cells.gds/.spice/.lef  (NCELLS=DFFPOSX1,LATCHX1 adds the N3c cells; NALL=1: every ported cell, not yet checked for FP5)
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

## N3c - BUFX2 compaction, DFFPOSX1, LATCHX1 (2026-12-26)
Build with `NCELLS=DFFPOSX1,LATCHX1 nice -n 19 klayout -b -zz -r gen_cells.py` (11 cells in `fp5n_cells.*`). All 11: DRC 0 / LVS MATCH (`./check.sh`, `rpt/check_n3c.txt`), grid 0 off, LEF vs GDS as before (`rpt/lef_vs_gds.out`).
Abutment (`abut_test.py`): two chains with mirrored rows (the old 14-cell chain + a TIE-free chain of the sequential cells) + **all 121 ordered pairs** of the 11 cells in R0 and MX: DRC 0. (TIE cells stay out of the long chain: their gate-to-rail metal1 net would make the generic ANT.1 ratio of a 290 um rail meaningless.)

**BUFX2 compaction (what changed).** The first-stage drain diffusion carried a 0.6 lambda routing gap (input pad on the gate column, left of the stage-2 gate pad). The input pad A now sits *below* the first-stage NMOS (poly pad + metal1 at y 1.2..2.0 um design, left of the gnd strap) and the stage-2 gate pad is moved left over the gnd/vdd column, so the diffusion gaps shrink (internal-node drain junctions: PMOS AD 14.4 -> 9.0 p, NMOS AS 7.2 -> 4.5 p; output contact gap 0.6 -> 0.2 lambda: output-node drain areas 28.8 -> 21.6 p (P) and 14.4 -> 10.8 p (N)). Same 4 sites / 9.6 um / pins A, Y (A moved to the lower left), same transistor sizes; the m1 bar of node `n` is unchanged (full height, at its minimum width). Cell is still 4 sites: the stage-2 pad cannot move further without breaking poly spacing to gate A.
A->Y, load 0.1 pF / slew 0.42 ns, extracted libs, old (N3b) -> new (N3c), `rpt/n3c_delta.txt`:

| corner | rise old -> new | fall old -> new | light load (25 fF / 0.18 ns) rise / fall | pin cap A |
|---|---|---|---|---|
| tt | 0.383 -> 0.364 ns (-4.9 %) | 0.399 -> 0.383 ns (-4.0 %) | -6.4 % / -5.6 % | 15.2 -> 15.4 fF |
| ss | 0.442 -> 0.420 ns (-5.1 %) | 0.460 -> 0.440 ns (-4.3 %) | -6.8 % / -6.0 % | 14.7 -> 14.9 fF |
| ff | 0.346 -> 0.331 ns (-4.5 %) | 0.355 -> 0.341 ns (-3.9 %) | -6.0 % / -5.3 % | 15.6 -> 15.8 fF |

Penalty of the extracted BUFX2 over the schematic library: +12.7 / +10.6 % (N3b) -> **+7.3 / +6.2 %** (tt, 0.1 pF), light load +17.4 / +15.2 % -> +9.9 / +8.8 % (`rpt/n3b_delta.txt`). The rest is the unavoidable m1 bar (about 4 fF of node `n`) and the real junction areas. Not done: a bigger first stage speeds BUFX2 up (+17 % first-stage width: -4 to -7 % delay) but raises the input cap by the same 17 %, so the sizes were kept.

**DFFPOSX1** (CLK D Q, 40.8 x 30 um = 1224 um2, 17 sites, 22 transistors, positive-edge master/slave from two latches with the clock inverter inside; OSU DFFPOSX1 28.8 um = 864 um2, ratio 1.42) and **LATCHX1** (CLK D Q, transparent for CLK = 1, 24.0 x 30 um = 720 um2, 10 sites, 12 transistors; the OSU LATCH macro is 16.8 um, ratio 1.43). Structure and gate-column / metal2-trunk routing are the FP35 cells scaled by K = 1.5. One FP5 deck change was needed in DFFPOSX1: via1 to contact spacing 2 lambda (V1.5, `fp5.drc` line 47) forced the metal2 tracks `cb_lo`, `CLK_lo`, `m`, `mi`, `cb_hi` to move by 0.1 um (design) so the vias on the `cb` contact column clear the contact cuts. Pins: CLK, D (metal1), Q (metal1 bar); metal2 trunks are in the LEF OBS. The cells keep the FP35 C7 frame contract (n+ S/D top edge <= 8.0 um and n-well bottom edge >= 9.2 um in the 0.8 um abutment strips, design units), which is why every ordered pair abuts clean.

**Characterization** (`lib/charlib_seq.py`, run after `charlib.py --pex`; `lib/run_n3c.sh [corner ...]` does both, 3 corners about 5 min each): BUFX2 + all N3b cells re-characterized from the extracted netlist; DFFPOSX1: CLK->Q (rising_edge) tables load x CLK slew, setup/hold_rising (2x2: CLK slew x D slew, bisected, +-10 % Q delay criterion for setup), pin caps, leakage (settled transient, gmin-extrapolated); LATCHX1: D->Q combinational arc, CLK->Q opening-edge arc, setup/hold_falling, pin caps, leakage. **No internal_power groups for the two sequential cells** (the combinational cells keep theirs). `lib/seq_func.py fp5`: clocked pattern on the extracted netlist, Q sampled mid-cycle: DFF takes D only at the rising edge, latch is transparent for CLK = 1 and holds for CLK = 0: PASS (`rpt/seq_func.txt`). OpenROAD read test with the new cells (`sta/read_test_seq.tcl`, `sta/toy_seq.v`, DFF -> INV -> latch with a clock/enable): 0 warnings/errors in 3 corners, the latch time-borrowing path is recognised.

### Speed table (extracted libs, 50 fF load, 180 ps input slew; ps; setup/hold = smallest entry of the 2x2 table)

| cell | arc | tt | ss | ff |
|---|---|---|---|---|
| BUFX2 | A->Y | 268 / 266 | 309 / 309 | 241 / 236 |
| DFFPOSX1 | CLK->Q | 423 / 516 | 499 / 617 | 370 / 447 |
| DFFPOSX1 | D vs CLK hold_rising (rise/fall, min of table) | -314 / -558 | -371 / -638 | -282 / -504 |
| DFFPOSX1 | D vs CLK setup_rising (rise/fall, min of table) | 405 / 361 | 481 / 444 | 350 / 303 |
| LATCHX1 | CLK->Q | 423 / 545 | 499 / 650 | 370 / 473 |
| LATCHX1 | D vs CLK hold_falling (rise/fall, min of table) | -487 / -420 | -557 / -500 | -442 / -364 |
| LATCHX1 | D vs CLK setup_falling (rise/fall, min of table) | 403 / 246 | 464 / 299 | 354 / 215 |
| LATCHX1 | D->Q | 465 / 452 | 550 / 554 | 407 / 382 |

Table from the Liberty NLDM tables (bilinear interpolation, `lib/speed_table.py fp5n`). INVX1/INVX2/NAND2X1/NOR2X1 are unchanged from N3b.
Files: `lib/charlib_seq.py`, `lib/run_n3c.sh`, `lib/seq_func.py`, `lib/speed_table.py`, `lib/n3b_delta.py` (2nd argument = old-lib suffix), `sta/toy_seq.v`, `sta/read_test_seq.tcl` + logs, `rpt/n3c_delta.txt`, `rpt/speed_n3c.md`, `rpt/seq_func.txt`; backups `*.pre_n3c` (generator, check.sh, abut_test.py, charlib.py, libs, README).
