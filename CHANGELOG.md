# Changelog

## v1.2 - 2026-12-03 (branch fix-xl-model)

Model fix: ngspice and HSPICE/Spectre now simulate the same FP5 device.

- **XL was silently dropped in ngspice.** The cards are BSIM3 `VERSION = 3.1`
  with the MOSIS mask bias `XL = 1E-7` (T89Y report: XL = 0.10 um for
  SCMOS_SUBM). ngspice's v3.1 code ignores XL/XW ("unrecognized parameter (xl)
  - ignored"), so every device was 0.1 um shorter than intended (about +7 %
  Idsat and -15 % gate area). HSPICE and Spectre apply XL, so the simulators
  disagreed. Fix: XL is folded into LINT (`LINT' = LINT - XL/2`; N 0.0464 um,
  P 0.0685 um) and the XL/XW entries are removed. The cards stay at v3.1. DLC is
  not set, so the CV length follows LINT. DC and Cgg are identical to
  `VERSION = 3.2` with XL honoured.
- **Hidden ngspice S/D resistance.** ngspice BSIM3 defaults NRD = NRS = 1
  square; HSPICE ACM = 0 defaults to 0. With RSH = 87.7 / 110.4 ohm/sq this added
  about 90-110 ohm per side in ngspice only. Together with XL, this is why the old
  recentring had to cut RDSW to x0.268. RSH is now 0 in the MOS cards; RDSW
  holds the S/D resistance.
- **Re-recentred.** Recentring now uses the MOSIS SHORT device geometry, W/L
  20/0.6 (was 15/0.6). With the same lot targets (T89Y Idss N 461 / P 246 uA/um),
  RDSW is x0.850 / x0.784 (1038 / 2352 ohm-um; was 327 / 2118). The corners are
  rebuilt from the corrected raw card with the same +-3 sigma method.
  `build_corners.py` now writes `fp5_pre_recentre.lib`, and `recentre.py`
  writes `fp5.lib` and the `fp5_<c>_cards.sp` files.
- **CGDO and LINT are unchanged.** They are the MOSIS-extracted values. TOX 141 A
  gives Cox = 2449 aF/um^2, against the measured poly-over-active 2446 aF/um^2.
  There is no public evidence for changing them.
- **Effect (tt, pre-layout):**
  - INVX1 FO4: 136/133 -> 181/175 ps.
  - 31-stage ring: 210-256 -> 162-214 MHz (MOSIS T89Y measured 94.5 MHz).
  - NMOS Cgg (10/0.6, Vgs = 5 V): 13.3 -> 15.8 fF.
  - Kerstetter op-amp (5 V): 86.2 -> 82.9 dB (paper 82.4 dB).
  - Details in `validation/README.md`.
- **Liberty regenerated.** tt/ff/ss come from recharz; fs/sf come from
  `digital/char_corners.py`. Both `digital/lib` and `fp5A/libs.ref/fp5_osu/lib`
  were regenerated. Median table delay change vs v1.1:
  cell_rise about x1.04-1.06 and cell_fall about x1.12-1.15 at every corner. The recharz
  cell decks have no S/D junction area, so the change is smaller than the FO4
  shift. The ff/ss `nom_voltage` headers were restored to 5.5/4.5 by hand,
  because recharz writes 5.
- Regression: `make check` PASSED. `klayout/check_cells.sh` gives 38/38 cells
  DRC 0 / LVS match. The cnt8 LibreLane STA and the Butler bandgap were not
  re-run.

## v1.1 - 2026-11-02

- Repackaged the PDK in the `open_pdks` layout: `fp5A/libs.tech` and
  `fp5A/libs.ref/fp5_osu`.
- Added LibreLane 3.x configuration, tracks, PDN settings, exclusion lists and
  a routed `cnt8` smoke design.
- Added KLayout `.lyt/.lyp/.map` technology files and an OpenRCX ruleset
  (first-order).
- Added Magic technology/startup files, Netgen setup and xschem symbols.
- Added `Makefile`, `tools/check_pdk.sh`, `tools/run_librelane.sh`,
  `LICENSE`, `NOTICE` and `SOURCES`.
- Removed hard-coded `$HOME`/`/home/fpga` paths from flow and validation
  scripts.
- Fixed `klayout/check_cells.sh` to use absolute report paths and fail on
  missing reports; added TIE cell handling.
- Added `write_gds` to the legacy OpenROAD flow.
- Added global Monte Carlo wrappers (`mc_global`), Liberty `pg_pin` blocks and
  a physical `FILL` Liberty cell.
- Added `rpoly2`/`rhr` PCells and hi-res/poly2-contact DRC checks.
- Installed only core cells + TIEHI/TIELO; PAD GDS/ESD views were removed
  from the new reference library (they were not physically complete).
- Added TAP (well/substrate), DECAP (poly-poly) and ENDCAP cells; at the
  tuned 35 % core utilization the cnt8 design inserts 28 TAP, 12 ENDCAP and
  47 DECAP cells.
- Verified the LibreLane flow through GDS streamout and KLayout DRC with 0
  DRC/route-DRC/antenna/power-grid violations and 0 setup/hold WNS at tt/ff/ss.
- Added an edge-ring PDN (metal1 rails + metal2/metal3 ring) and ran IR drop:
  worst-case vdd 0.602 V, gnd 0.565 V on the cnt8 example.
- Tuned the cnt8 baseline to `FP_CORE_UTIL` 35 %; core area 34,992 um^2 and
  routed wirelength 6,019 um at 0 route/DRC errors. See
  `docs/ROUTING_UTILIZATION.md`.

## v1.0 - 2026-10-23

- Initial research-complete release: five BSIM3 corners, passives, Monte
  Carlo mismatch, KLayout DRC/LVS, OSU cells, tie cells, legacy Yosys/OpenROAD
  flow and validation decks.
