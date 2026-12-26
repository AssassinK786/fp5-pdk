#!/usr/bin/env python3
"""charlib_seq.py (N3c): liberty blocks for the sequential native cells DFFPOSX1 and LATCHX1 (ported from the FP35 native characterizer), spliced into
the lib written by charlib.py.  usage (after charlib.py --corner X [--pex]):  charlib_seq.py --corner tt|ss|ff [--pex]
DFFPOSX1: CLK->Q (rising_edge) delay/transition tables load x CLK slew, setup/hold_rising (2x2: CLK slew x D slew, bisected), pin caps, leakage (settled
transient, gmin-extrapolated).  LATCHX1 (transparent CLK=1): D->Q combinational arc, CLK->Q opening-edge arc, setup/hold_falling, pin caps, leakage.
Same ngspice setup / index tables / units as charlib.py (imported; nice 19, OMP passive, CHARPOOL workers).  No internal_power groups for these two cells."""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import charlib as C
from multiprocessing import Pool
V, H, LOADS, SLEWS = C.V, C.H, C.LOADS, C.SLEWS
CSL = [0.06, 0.6]
def bisect_gen(ok, lo, hi, n=10):
    if not ok(hi): return None
    grid = [hi - (hi-lo)*g/14 for g in range(15)]; good = hi; bad = None
    for t in grid[1:]:
        if ok(t): good = t
        else: bad = t; break
    if bad is None: return lo
    for _ in range(n):
        m = (good+bad)/2
        if ok(m): good = m
        else: bad = m
    return good
# ---------------------------------------------------------------- DFFPOSX1
def dffq_job(cell):
    b = f'vd d 0 pwl(0 0 8n 0 8.1n {V} 35n {V} 35.1n 0)\n'; keys = []; k = 0
    for i, ld in enumerate(LOADS):
        for j, sl in enumerate(SLEWS):
            tt = C.ramp_tt(sl)
            b += f'vc{k} c{k} 0 pwl(0 0 3n 0 {3+tt:.4f}n {V} {12+tt:.4f}n {V} {12+2*tt:.4f}n 0 15n 0 {15+tt:.4f}n {V} {24+tt:.4f}n {V} {24+2*tt:.4f}n 0 40n 0 {40+tt:.4f}n {V} {49+tt:.4f}n {V} {49+2*tt:.4f}n 0)\n'
            b += f'x{k} c{k} d q{k} vdd 0 {cell}\ncl{k} q{k} 0 {ld}p\n'
            b += f'.meas tran dr{k} trig v(c{k}) val={H} rise=2 targ v(q{k}) val={H} rise=1 td=10n\n.meas tran df{k} trig v(c{k}) val={H} rise=3 targ v(q{k}) val={H} fall=1 td=10n\n'
            b += f'.meas tran sr{k} trig v(q{k}) val={0.2*V} rise=1 targ v(q{k}) val={0.8*V} rise=1\n.meas tran sf{k} trig v(q{k}) val={0.8*V} fall=1 targ v(q{k}) val={0.2*V} fall=1\n'
            keys.append((i, j, k)); k += 1
    r = C.run(f'{cell}_cq', b + '.tran 25p 80n\n')
    return {(i, j): (r.get(f'dr{k}'), r.get(f'sr{k}'), r.get(f'df{k}'), r.get(f'sf{k}')) for i, j, k in keys}
def cons_run(cell, kind, t, cs, ds, nm):
    ctt, dtt = C.ramp_tt(cs), C.ramp_tt(ds); e = 15 + ctt/2
    clk = f'vclk clk 0 pwl(0 0 5n 0 {5+ctt:.4f}n {V} 10n {V} {10+ctt:.4f}n 0 15n 0 {15+ctt:.4f}n {V} 20n {V} {20+ctt:.4f}n 0 25n 0 {25+ctt:.4f}n {V} 30n {V} {30+ctt:.4f}n 0)\n'
    def ramp(tc, a, bb): return f'{tc-dtt/2:.4f}n {a} {tc+dtt/2:.4f}n {bb}'
    if kind in ('setR', 'cq'):
        td = 8 if kind == 'cq' else e - t*1e9
        d = f'vd d 0 pwl(0 0 {ramp(td,0,V)} 18n {V} 18.3n 0)\n'
    elif kind == 'setF': d = f'vd d 0 pwl(0 {V} {ramp(e-t*1e9,V,0)})\n'
    elif kind == 'holdR': d = f'vd d 0 pwl(0 0 {ramp(e+t*1e9,0,V)})\n'
    else: d = f'vd d 0 pwl(0 {V} {ramp(e+t*1e9,V,0)})\n'
    b = clk + d + f'x1 clk d q vdd 0 {cell}\ncl q 0 0.08p\n.tran 10p 29n\n'
    if kind in ('cq', 'setR'): b += f'.meas tran cqr trig v(clk) val={H} rise=2 targ v(q) val={H} rise=1 td=10n\n.meas tran qa find v(q) at=22n\n'
    if kind == 'cq': b += f'.meas tran cqf trig v(clk) val={H} rise=3 targ v(q) val={H} fall=1 td=10n\n'
    if kind == 'setF': b += f'.meas tran cqf trig v(clk) val={H} rise=2 targ v(q) val={H} fall=1 td=10n\n.meas tran qa find v(q) at=22n\n'
    if kind.startswith('hold'): b += '.meas tran qa find v(q) at=22n\n'
    return C.run(f'{cell}_{kind}_{nm}_{cs}_{ds}', b)
def cons_job(args):
    cell, cs, ds = args
    nr = cons_run(cell, 'cq', 0, cs, ds, 'n')['cqr']; r = cons_run(cell, 'cq', 0, cs, ds, 'n'); nf = cons_run(cell, 'setF', 3e-9, cs, ds, 'n').get('cqf', r['cqf'])
    def mk(kind, nom):
        key = 'cqr' if kind == 'setR' else 'cqf'
        def ok(t):
            r = cons_run(cell, kind, t, cs, ds, 'b'); q = r.get('qa')
            if q is None: return False
            if kind == 'setR': return q > 0.9*V and key in r and r[key] <= 1.1*nom
            if kind == 'setF': return q < 0.1*V and key in r and r[key] <= 1.1*nom
            if kind == 'holdR': return q < 0.1*V
            return q > 0.9*V
        return ok
    res = {}
    for kind, nom, lo, hi in (('setR', nr, -0.5e-9, 3e-9), ('setF', nf, -0.5e-9, 3e-9), ('holdR', None, -1.5e-9, 2e-9), ('holdF', None, -1.5e-9, 2e-9)):
        res[kind] = bisect_gen(mk(kind, nom), lo, hi)
    return cs, ds, res
def dff_block(pool, areas, cell='DFFPOSX1'):
    cq = pool.apply_async(dffq_job, (cell,))
    caps = {p: c for _, p, c in pool.map(C.cap_job, [(cell, p) for p in ('CLK', 'D')])}
    cons = {(cs, ds): r for cs, ds, r in pool.map(cons_job, [(cell, a, b) for a in CSL for b in CSL])}; cq = cq.get(); lk = C.leak_job(cell)
    print(cell, 'done', flush=True)
    o = [f'\ncell ({cell}) {{\n  area : {areas[cell]};\n  cell_leakage_power : {lk[1]:.5g};\n{C.PG}  ff (IQ,IQN) {{\n    next_state : "D";\n    clocked_on : "CLK";\n  }}\n']
    o.append(f'  pin(CLK) {{\n    direction : input;\n    capacitance : {caps["CLK"][2]:.5g};\n    clock : true;\n  }}\n')
    o.append(f'  pin(D) {{\n    direction : input;\n    capacitance : {caps["D"][2]:.5g};\n')
    for typ, lab in (('setup_rising', 'set'), ('hold_rising', 'hold')):
        o.append(f'    timing() {{\n      related_pin : "CLK";\n      timing_type : {typ};\n')
        for ed, kr in (('rise', lab+'R'), ('fall', lab+'F')):
            t = {(i, j): cons[(CSL[i], CSL[j])][kr] for i in range(2) for j in range(2)}
            o.append(C.table(f'{ed}_constraint', {k: (v if v is not None else float('nan'))*1e9 for k, v in t.items()}, 'constraint_template_2x2', CSL, CSL, 6))
        o.append('    }\n')
    o.append('  }\n  pin(Q) {\n    direction : output;\n    function : "IQ";\n    max_capacitance : 0.6;\n    timing() {\n      related_pin : "CLK";\n      timing_sense : non_unate;\n      timing_type : rising_edge;\n')
    for kind, ix in (('cell_rise', 0), ('rise_transition', 1), ('cell_fall', 2), ('fall_transition', 3)):
        o.append(C.table(kind, {k: v[ix]*1e9 for k, v in cq.items()}, 'delay_template_5x5', LOADS, SLEWS, 6))
    o.append('    }\n  }\n}\n')
    return ''.join(o), dict(cq=cq, cons=cons, caps=caps, lk=lk)
# ---------------------------------------------------------------- LATCHX1
def lat_dq_job(_):
    b = ''; k = 0; keys = []
    for i, ld in enumerate(LOADS):
        for j, sl in enumerate(SLEWS):
            tt = C.ramp_tt(sl)
            b += f'vin{k} in{k} 0 pwl(0 0 2n 0 {2+tt:.4f}n {V} 42n {V} {42+tt:.4f}n 0)\nx{k} vdd in{k} q{k} vdd 0 LATCHX1\ncl{k} q{k} 0 {ld}p\n'
            b += f'.meas tran da{k} trig v(in{k}) val={H} rise=1 targ v(q{k}) val={H} cross=1\n.meas tran db{k} trig v(in{k}) val={H} fall=1 targ v(q{k}) val={H} cross=2\n'
            b += f'.meas tran sa{k} trig v(q{k}) val={0.2*V} rise=1 targ v(q{k}) val={0.8*V} rise=1\n.meas tran sb{k} trig v(q{k}) val={0.8*V} fall=1 targ v(q{k}) val={0.2*V} fall=1\n'
            keys.append((i, j, k)); k += 1
    r = C.run('LATCHX1_dq', b + '.tran 25p 90n\n'); res = {}
    for i, j, k in keys: res[('rise', i, j)] = (r.get(f'da{k}'), r.get(f'sa{k}')); res[('fall', i, j)] = (r.get(f'db{k}'), r.get(f'sb{k}'))
    return res
def lat_cq_job(_):
    b = ''; k = 0; keys = []
    for i, ld in enumerate(LOADS):
        for j, sl in enumerate(SLEWS):
            tt = C.ramp_tt(sl)
            clk = f'pwl(0 0 1n 0 1.2n {V} 8n {V} 8.2n 0 25n 0 {25+tt:.4f}n {V} 40n {V} 40.2n 0 55n 0 {55+tt:.4f}n {V} 70n {V} 70.2n 0)'
            d = f'pwl(0 0 15n 0 15.2n {V} 46n {V} 46.2n 0)'
            b += f'vc{k} c{k} 0 {clk}\nvd{k} d{k} 0 {d}\nx{k} c{k} d{k} q{k} vdd 0 LATCHX1\ncl{k} q{k} 0 {ld}p\n'
            b += f'.meas tran dr{k} trig v(c{k}) val={H} rise=1 td=20n targ v(q{k}) val={H} rise=1 td=20n\n.meas tran df{k} trig v(c{k}) val={H} rise=1 td=50n targ v(q{k}) val={H} fall=1 td=50n\n'
            b += f'.meas tran sr{k} trig v(q{k}) val={0.2*V} rise=1 td=20n targ v(q{k}) val={0.8*V} rise=1 td=20n\n.meas tran sf{k} trig v(q{k}) val={0.8*V} fall=1 td=50n targ v(q{k}) val={0.2*V} fall=1 td=50n\n.meas tran qa{k} find v(q{k}) at=20n\n'
            keys.append((i, j, k)); k += 1
    r = C.run('LATCHX1_cq', b + '.tran 25p 80n\n')
    for i, j, k in keys: assert r.get(f'qa{k}', 1) < 0.1*V, 'Q not 0 before the opening edge'
    return {(i, j): (r.get(f'dr{k}'), r.get(f'sr{k}'), r.get(f'df{k}'), r.get(f'sf{k}')) for i, j, k in keys}
def lat_cap_job(pin):
    b = f'vc pn 0 pwl(0 0 1n 0 2n {V} 5n {V} 6n 0)\n'
    conn = {'CLK': 'pn' if pin == 'CLK' else '0', 'D': 'pn' if pin == 'D' else '0'}
    b += f'x1 {conn["CLK"]} {conn["D"]} q vdd 0 LATCHX1\n.tran 5p 9n\n.meas tran qup integ i(vc) from=0.9n to=3n\n.meas tran qdn integ i(vc) from=4.9n to=7.5n\n'
    r = C.run(f'cap_LATCHX1_{pin}', b); res = [abs(r['qup'])/V*1e12, abs(r['qdn'])/V*1e12]
    return pin, (min(res), max(res), sum(res)/2)
def lat_leak_job(_):
    b = ''; n = 0
    for c in (0, 1):
        for d in (0, 1):
            for q in (0, 1):
                cpwl = f'pwl(0 0 10n 0 10.1n {V} ' + ('30n %g 30.1n 0 100000000n 0)' % V if c == 0 else '100000000n %g)' % V)
                dpwl = f'pwl(0 {V*q} 50n {V*q} 50.1n {V*d} 100000000n {V*d})'
                b += f'vv{n} vd{n} 0 {V}\nvc{n} c{n} 0 {cpwl}\nvsd{n} d{n} 0 {dpwl}\nx{n} c{n} d{n} q{n} vd{n} 0 LATCHX1\n'
                b += f'.meas tran l{n} avg i(vv{n}) from=80m to=100m\n.meas tran m{n} avg i(vv{n}) from=50m to=70m\n'; n += 1
    b += '.tran 1n 100m 0 500u\n'; vs = C.leak_gmin0('LATCHX1', b, n, tran=True)
    return sum(vs)/len(vs), vs
def lat_run(kind, t, cs, ds, nm):
    ctt, dtt = C.ramp_tt(cs), C.ramp_tt(ds); e = 20 + ctt/2
    clk = f'vclk clk 0 pwl(0 0 2n 0 {2+ctt:.4f}n {V} 20n {V} {20+ctt:.4f}n 0)\n'
    def ramp(tc, a, bb): return f'{tc-dtt/2:.4f}n {a} {tc+dtt/2:.4f}n {bb}'
    if kind == 'setR': d = f'vd d 0 pwl(0 0 {ramp(e-t*1e9, 0, V)})\n'
    elif kind == 'setF': d = f'vd d 0 pwl(0 {V} {ramp(e-t*1e9, V, 0)})\n'
    elif kind == 'holdR': d = f'vd d 0 pwl(0 0 {ramp(e+t*1e9, 0, V)})\n'
    else: d = f'vd d 0 pwl(0 {V} {ramp(e+t*1e9, V, 0)})\n'
    b = clk + d + 'x1 clk d q vdd 0 LATCHX1\ncl q 0 0.08p\n.tran 10p 34n\n.meas tran qa find v(q) at=32n\n'
    if kind == 'setR': b += f'.meas tran dq trig v(d) val={H} rise=1 targ v(q) val={H} rise=1\n'
    if kind == 'setF': b += f'.meas tran dq trig v(d) val={H} fall=1 targ v(q) val={H} fall=1\n'
    return C.run(f'LATCHX1_{kind}_{nm}_{cs}_{ds}', b)
def lat_cons_job(args):
    cs, ds = args; res = {}
    nr = lat_run('setR', 3e-9, cs, ds, 'n')['dq']; nf = lat_run('setF', 3e-9, cs, ds, 'n')['dq']
    def mk(kind, nom):
        def ok(t):
            r = lat_run(kind, t, cs, ds, 'b'); q = r.get('qa')
            if q is None: return False
            if kind == 'setR': return q > 0.9*V and 'dq' in r and r['dq'] <= 1.1*nom
            if kind == 'setF': return q < 0.1*V and 'dq' in r and r['dq'] <= 1.1*nom
            if kind == 'holdR': return q < 0.1*V
            return q > 0.9*V
        return ok
    for kind, nom, lo, hi in (('setR', nr, -0.5e-9, 3e-9), ('setF', nf, -0.5e-9, 3e-9), ('holdR', None, -1.5e-9, 2e-9), ('holdF', None, -1.5e-9, 2e-9)):
        res[kind] = bisect_gen(mk(kind, nom), lo, hi)
    return cs, ds, res
def latch_block(pool, areas):
    dq = pool.apply_async(lat_dq_job, (0,)); cq = pool.apply_async(lat_cq_job, (0,)); caps = dict(pool.map(lat_cap_job, ['CLK', 'D']))
    cons = {(cs, ds): r for cs, ds, r in pool.map(lat_cons_job, [(a, b) for a in CSL for b in CSL])}; dq = dq.get(); cq = cq.get(); lk = lat_leak_job(0)
    print('LATCHX1 done', flush=True)
    o = [f'\ncell (LATCHX1) {{\n  area : {areas["LATCHX1"]};\n  cell_leakage_power : {lk[0]:.5g};\n{C.PG}  latch (IQ,IQN) {{\n    data_in : "D";\n    enable : "CLK";\n  }}\n']
    o.append(f'  pin(CLK) {{\n    direction : input;\n    capacitance : {caps["CLK"][2]:.5g};\n    clock : true;\n  }}\n')
    o.append(f'  pin(D) {{\n    direction : input;\n    capacitance : {caps["D"][2]:.5g};\n')
    for typ, lab in (('setup_falling', 'set'), ('hold_falling', 'hold')):
        o.append(f'    timing() {{\n      related_pin : "CLK";\n      timing_type : {typ};\n')
        for ed, kr in (('rise', lab+'R'), ('fall', lab+'F')):
            t = {(i, j): cons[(CSL[i], CSL[j])][kr] for i in range(2) for j in range(2)}
            o.append(C.table(f'{ed}_constraint', {k: (v if v is not None else float('nan'))*1e9 for k, v in t.items()}, 'constraint_template_2x2', CSL, CSL, 6))
        o.append('    }\n')
    o.append('  }\n  pin(Q) {\n    direction : output;\n    function : "IQ";\n    max_capacitance : 0.6;\n    timing() {\n      related_pin : "D";\n      timing_sense : positive_unate;\n      timing_type : combinational;\n')
    for e, ck, tk in (('rise', 'cell_rise', 'rise_transition'), ('fall', 'cell_fall', 'fall_transition')):
        o.append(C.table(ck, {(i, j): dq[(e, i, j)][0]*1e9 for i in range(5) for j in range(5)}, 'delay_template_5x5', LOADS, SLEWS, 6))
        o.append(C.table(tk, {(i, j): dq[(e, i, j)][1]*1e9 for i in range(5) for j in range(5)}, 'delay_template_5x5', LOADS, SLEWS, 6))
    o.append('    }\n    timing() {\n      related_pin : "CLK";\n      timing_sense : non_unate;\n      timing_type : rising_edge;\n')
    for kind, ix in (('cell_rise', 0), ('rise_transition', 1), ('cell_fall', 2), ('fall_transition', 3)):
        o.append(C.table(kind, {k: v[ix]*1e9 for k, v in cq.items()}, 'delay_template_5x5', LOADS, SLEWS, 6))
    o.append('    }\n  }\n}\n')
    return ''.join(o), dict(cons=cons, lk=lk, dq=dq, cq=cq)
CT = '''  lu_table_template(constraint_template_2x2) {
    variable_1 : related_pin_transition;
    variable_2 : constrained_pin_transition;
    index_1 ("1000.0, 1001.0");
    index_2 ("1000.0, 1001.0");
  }
'''
def main():
    import pickle
    areas = C.lefarea(); pool = Pool(int(os.environ.get('CHARPOOL', '2'))); txt = ''; extra = {}
    for cell in ('DFFPOSX1', 'LATCHX1'):
        t, e = dff_block(pool, areas) if cell == 'DFFPOSX1' else latch_block(pool, areas); txt += t; extra[cell] = e
    lib = os.path.join(C.D, C.LIBNAME + '.lib'); s = open(lib).read()
    for cell in ('DFFPOSX1', 'LATCHX1'):                       # idempotent splice
        m = re.search(r'\ncell \(%s\) \{.*?\n\}\n' % cell, s, re.S)
        if m: s = s[:m.start()] + s[m.end():]
    if 'constraint_template_2x2' not in s:
        i = s.index('  power_lut_template(energy_template_5x5)'); s = s[:i] + CT + s[i:]
    k = s.rstrip().rfind('}'); s = s[:k] + txt + '}\n'
    open(lib, 'w').write(s)
    pickle.dump(extra, open(os.path.join(C.W, 'seq.pkl'), 'wb'))
if __name__ == '__main__': main()
