#!/bin/bash
# DRC + LVS of every cell in fp5n_cells.gds with the FP5 klayout decks (fp5.drc / fp5.lvs), single cells, nice 19.
# Heavy gate: waits while >2 heavy jobs (by process name) run or <2 GB free.   usage: ./check.sh [CELL ...]
D=$(cd "$(dirname "$0")" && pwd); K=$D/..; KL=${KLAYOUT:-klayout}; mkdir -p $D/rpt
gate() { while :; do n=$(ps -eo comm | grep -cE '^(quartus_|nextpnr|openroad|klayout|ngspice)'); p=$(ps -eo args | grep -c '[r]oute3c_v.py'); f=$(free -m | awk '/Mem:/{print $7}'); [ $((n+p)) -le 1 ] && [ "$f" -gt 2048 ] && break; sleep 60; done; }
cells=${@:-$(grep -o '^.subckt [A-Za-z0-9_]*' $D/fp5n_cells.spice | awk '{print $2}')}
for c in $cells; do
  gate; rm -f $D/rpt/${c}_drc.lyrdb
  nice -n 19 $KL -b -zz -r $K/klayout/fp5.drc -rd input=$D/fp5n_cells.gds -rd top=$c -rd report=$D/rpt/${c}_drc.lyrdb > $D/rpt/${c}_drc.log 2>&1
  d=$(grep -c "<item>" $D/rpt/${c}_drc.lyrdb 2>/dev/null); d=${d:-NA}
  gate
  nice -n 19 $KL -b -zz -r $K/klayout/fp5.lvs -rd input=$D/fp5n_cells.gds -rd schematic=$D/fp5n_cells.spice -rd top=$c -rd report=$D/rpt/$c.lvsdb > $D/rpt/${c}_lvs.log 2>&1
  grep -q "LVS MATCH" $D/rpt/${c}_lvs.log && l=MATCH || l=MISMATCH
  echo "$c DRC=$d LVS=$l"
done
