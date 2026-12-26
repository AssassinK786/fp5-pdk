#!/usr/bin/env python3
"""N3c function check of DFFPOSX1 / LATCHX1 on the layout-extracted netlist (tt): clocked pattern, Q sampled mid-cycle.
usage: seq_func.py <fp5|fb5>  -> prints PASS/FAIL per check (DFF: Q takes D at the rising edge only; LATCH: transparent for CLK=1, holds for CLK=0)"""
import sys, os, re, subprocess
kit = sys.argv[1]; V = {'fp5': 5.0, 'fb5': 3.3}[kit]; N = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
mod = os.path.join(N, '..', 'models', kit + '.lib')
net = open(os.path.join(N, kit + 'n_cells_pex.spice')).read().replace('nfet', kit + 'n').replace('pfet', kit + 'p')
# clock period 20 ns (rise at 10+20k, fall at 20+20k); D changes at 4, 14(not at edge), 24, 36, 44, 56 ns
dpts = [(0, 0), (4, 1), (24, 0), (36, 1), (44, 0)]
def pwl(pts): return 'pwl(' + ' '.join(f'{t}n {V*v} {t+0.2}n {V*v}' if i == 0 else f'{t}n {V*pts[i-1][1]} {t+0.2}n {V*v}' for i, (t, v) in enumerate(pts)) + ')'
clk = f'pwl(0 0 10n 0 10.2n {V} 20n {V} 20.2n 0 30n 0 30.2n {V} 40n {V} 40.2n 0 50n 0 50.2n {V} 60n {V} 60.2n 0)'
deck = f'* f\n.lib "{mod}" tt\n{net}\n.temp 27\n.option method=gear reltol=1e-4\nvdd vdd 0 {V}\nvc c 0 {clk}\nvd d 0 {pwl(dpts)}\nx1 c d q1 vdd 0 DFFPOSX1\nx2 c d q2 vdd 0 LATCHX1\ncl1 q1 0 0.05p\ncl2 q2 0 0.05p\n.tran 20p 62n\n'
# D(t) = last value of the dpts list; DFF: Q = D at the last rising edge (10, 30, 50 ns); LATCH: Q = D while CLK=1 (10..20, 30..40, 50..60), else D at the last falling edge
checks = [(t, 0, 0) for t in (14, 19, 22, 28, 33, 35.5, 39, 43, 46, 49, 55, 58, 61)]
for t, a, b in checks: deck += f'.meas tran a{str(t).replace(".","_")} find v(q1) at={t}n\n.meas tran b{str(t).replace(".","_")} find v(q2) at={t}n\n'
deck += '.end\n'
# expected values need the DFF history; derive them instead of trusting the table: DFF Q = D at the last rising edge (10, 30, 50)
D = lambda t: [v for tt, v in dpts if tt + 0.2 <= t][-1]
def dff_exp(t): return D([x for x in (10, 30, 50) if x <= t][-1] - 0.01)
WIN = [(10, 20), (30, 40), (50, 60)]
def lat_exp(t):
    for s, e in WIN:
        if s <= t < e: return D(t)
    return D([e for s, e in WIN if e <= t][-1] - 0.01)
f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work_seq_func.cir'); open(f, 'w').write(deck)
r = subprocess.run(['nice', '-n', '19', 'ngspice', '-b', f], capture_output=True, text=True, env=dict(os.environ, OMP_WAIT_POLICY='passive')).stdout
bad = 0
for t, _, _ in checks:
    k = str(t).replace('.', '_')
    va = float(re.search(rf'^a{k}\s*=\s*([-+0-9.eE]+)', r, re.M)[1]); vb = float(re.search(rf'^b{k}\s*=\s*([-+0-9.eE]+)', r, re.M)[1])
    ea, eb = dff_exp(t), lat_exp(t)
    ok = (va > 0.8*V) == bool(ea) and (va < 0.2*V or va > 0.8*V) and (vb > 0.8*V) == bool(eb) and (vb < 0.2*V or vb > 0.8*V)
    bad += not ok; print(f't={t:5} ns  DFF q={va:5.2f} exp {ea}  LATCH q={vb:5.2f} exp {eb}  {"ok" if ok else "FAIL"}')
print('FUNCTION', 'PASS' if not bad else f'FAIL ({bad})')
