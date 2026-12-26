# fp5n status (native/)
- N0 done: generator ported to FP5 rules (lambda 0.3), INVX1 DRC 0 / LVS MATCH.
- N1 done: FILL FILL2 TIEHI TIELO INVX1 INVX2 NAND2X1 NOR2X1 BUFX2 DRC 0 / LVS MATCH; abutment DRC 0; LEF from GDS checked.
- N2 done (2026-12-25): lib/charlib.py, liberty tt 5.0 V / ss 4.5 V / ff 5.5 V, rpt/n2_vs_osu.txt, OpenROAD read test.
- N3a done (2026-12-25): NOR2X1 series PMOS widened to the OSU 12 um.
- N3b done (2026-12-25): layout-extracted parasitics (pex_extract.py, charlib.py --pex), libs regenerated.
- N3c done (2026-12-26): BUFX2 compaction (extracted delay -4 / -5 % vs N3b, penalty over the schematic lib +12 % -> +7 %); DFFPOSX1 (40.8 um) and LATCHX1 (24.0 um) added: DRC 0 / LVS MATCH, abutment DRC 0 incl. all 121 ordered pairs, libs with CLK->Q / D->Q / setup / hold (no internal power for the sequential cells), function check PASS, OpenROAD read test 0 warnings. See README N3c and the speed table.
- Open: other ported cells in `gen_cells.py` (NALL=1: NAND3 NOR3 AOI/OAI MUX XOR DFFR drive-strength variants ... not yet checked against the FP5 deck); internal power of the sequential cells; wire R in the extraction.
