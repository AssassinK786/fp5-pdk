#!/bin/bash
# N3c: re-characterize (extracted netlist) + splice the sequential cells, corners tt ss ff.   cd lib && ./run_n3c.sh [corner ...]
cd "$(dirname "$0")"; export OMP_WAIT_POLICY=passive CHARPOOL=${CHARPOOL:-2}
for c in ${@:-tt ss ff}; do
  while :; do n=$(ps -eo comm | grep -cE '^(quartus_|nextpnr|openroad|klayout|ngspice)'); p=$(ps -eo args | grep -c '[r]oute3c_v.py'); f=$(free -m | awk '/Mem:/{print $7}'); [ $((n+p)) -le 1 ] && [ "$f" -gt 2048 ] && break; sleep 30; done
  nice -n 19 python3 charlib.py --corner $c --pex > work_n3c_$c.log 2>&1 && nice -n 19 python3 charlib_seq.py --corner $c --pex >> work_n3c_$c.log 2>&1
  echo "$c done $(date +%T)" >> n3c_progress.txt
done
