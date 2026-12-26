#!/usr/bin/env python3
"""fp5n native cells - Liberty characterizer (ported from the FP35 native characterizer). ngspice BSIM3 with models/fp5.lib, schematic netlist
fp5n_cells.spice + estimated AS/AD/PS/PD, NO layout/wire parasitics. Units and index tables follow the FP5 OSU liberty
(ns, pF, 20-80 % slews, 50 % delays; table index_1 = load pF, index_2 = input slew ns).
Corners as the FP5 OSU libs: tt 5.0 V, ss 4.5 V, ff 5.5 V (all 25 C in the OSU libs; tt here 27 C = model TNOM).
Usage: charlib.py [--corner tt|ss|ff]   (CHARPOOL=n processes, default 2). Combinational cells + TIE/FILL; DFFPOSX1 / LATCHX1 blocks come from charlib_seq.py (N3c, run after this)."""
import os, re, subprocess, sys, itertools
from multiprocessing import Pool
D = os.path.dirname(os.path.abspath(__file__)); N = os.path.dirname(D)
CORNERS = {'tt': (5.0, 27, '5p0v', '27c'), 'ss': (4.5, 25, '4p5v', '25c'), 'ff': (5.5, 25, '5p5v', '25c')}
CORNER = 'tt'
if '--corner' in sys.argv: CORNER = sys.argv[sys.argv.index('--corner')+1]
V, TEMP, VTAG, TTAG = CORNERS[CORNER]; H = V/2
LIBNAME = f'fp5n_{CORNER}_{VTAG}_{TTAG}'
PEX = '--pex' in sys.argv       # N3b: use the layout-extracted netlist (true AS/AD/PS/PD + lumped wire caps)
W = os.path.join(D, ('work' if CORNER == 'tt' else 'work_' + CORNER) + ('_pex' if PEX else '')); os.makedirs(W, exist_ok=True)
MOD = os.path.abspath(os.path.join(N, '..', 'models', 'fp5.lib'))
LOADS = [0.025, 0.05, 0.1, 0.3, 0.6]           # pF  (same as FP5 OSU liberty)
SLEWS = [0.06, 0.18, 0.42, 0.6, 1.2]           # ns (20-80)
FUN = {'INVX1': ('Y', lambda a: 1-a['A']), 'INVX2': ('Y', lambda a: 1-a['A']), 'BUFX2': ('Y', lambda a: a['A']),
 'NAND2X1': ('Y', lambda a: 1-(a['A'] & a['B'])), 'NOR2X1': ('Y', lambda a: 1-(a['A'] | a['B']))}
FSTR = {'INVX1': '!A', 'INVX2': '!A', 'BUFX2': 'A', 'NAND2X1': '!(A&B)', 'NOR2X1': '!(A|B)'}
def parse_net():
    cells = {}; cur = None; out = []
    for l in open(os.path.join(N, 'fp5n_cells_pex.spice' if PEX else 'fp5n_cells.spice')):
        m = re.match(r'\.subckt (\w+) (.*)', l)
        if m: cur = m.group(1); cells[cur] = [p for p in m.group(2).split() if p not in ('vdd', 'gnd')]
        l = l.strip()
        m = re.match(r'(M\w+ .* (?:nfet|pfet)) w=([\d.]+)u l=([\d.]+)u', l)
        if m and PEX:
            l = re.sub(r'nfet|pfet', 'fp5n' if 'nfet' in l.split()[5] else 'fp5p', l, count=1)
        elif m:
            w = float(m.group(2)); mod = 'fp5n' if 'nfet' in m.group(1) else 'fp5p'
            l = re.sub(r'nfet|pfet', mod, m.group(1)) + f' w={w}u l={m.group(3)}u as={w*1.35:.3g}p ad={w*1.35:.3g}p ps={2*(w+1.35):.3g}u pd={2*(w+1.35):.3g}u'
        out.append(l + '\n')
    p = os.path.join(W, 'cells.sp'); open(p, 'w').writelines(out); return cells, p
CELLS, NETLIST = parse_net()
def lefarea():
    a = {}; cur = None
    for l in open(os.path.join(N, 'fp5n_cells.lef')):
        m = re.match(r'MACRO (\w+)', l)
        if m: cur = m.group(1)
        m = re.match(r'\s*SIZE ([\d.]+) BY ([\d.]+)', l)
        if m and cur: a[cur] = round(float(m.group(1))*float(m.group(2)), 3)
    return a
def run(name, body):
    deck = f'* {name}\n.lib "{MOD}" {CORNER}\n.include {NETLIST}\n.temp {TEMP}\n.option method=gear reltol=1e-4 abstol=1e-13 vntol=1e-6\nvdd vdd 0 {V}\n' + body + '\n.end\n'
    f = os.path.join(W, name + '.cir'); open(f, 'w').write(deck)
    r = subprocess.run(['nice', '-n', '19', 'ngspice', '-b', f], capture_output=True, text=True, env=dict(os.environ, OMP_WAIT_POLICY='passive'))
    res = {}
    for m in re.finditer(r'^(\w+)\s*=\s*([-+0-9.eE]+)', r.stdout, re.M): res[m.group(1).lower()] = float(m.group(2))
    open(os.path.join(W, name + '.log'), 'w').write(r.stdout[-3000:] + r.stderr[-500:])
    return res
def pwl_edge(v0, v1, t0, tt):  # helper string pieces
    return f'{t0}n {v0} {t0+tt:.4f}n {v1}'
def ramp_tt(slew): return slew/0.6
# ---------------- combinational arcs
def arc_job(args):
    cell, pin, side = args
    ins = [p for p in CELLS[cell] if p != 'Y']; fn = FUN[cell][1]
    a0 = dict(side); a0[pin] = 0; a1 = dict(side); a1[pin] = 1
    y0, y1 = fn(a0), fn(a1)
    b = ''; k = 0; keys = []
    for i, ld in enumerate(LOADS):
        for j, sl in enumerate(SLEWS):
            tt = ramp_tt(sl)
            b += f'vin{k} in{k} 0 pwl(0 0 2n 0 {2+tt:.4f}n {V} 42n {V} {42+tt:.4f}n 0)\n'
            conn = ' '.join(f'in{k}' if p == pin else ('vdd' if side[p] else '0') for p in ins)
            b += f'x{k} {conn} y{k} vdd 0 {cell}\ncl{k} y{k} 0 {ld}p\n'
            ea, eb = ('rise', 'fall') if y1 > y0 else ('fall', 'rise')   # out edge for input rise (a) / input fall (b)
            lo, hi = 0.2*V, 0.8*V
            b += f'.meas tran da{k} trig v(in{k}) val={H} rise=1 targ v(y{k}) val={H} cross=1\n'
            b += f'.meas tran db{k} trig v(in{k}) val={H} fall=1 targ v(y{k}) val={H} cross=2\n'
            for tag, e in (('a', ea), ('b', eb)):
                t1, t2 = (lo, hi) if e == 'rise' else (hi, lo)
                b += f'.meas tran s{tag}{k} trig v(y{k}) val={t1} {e}=1 targ v(y{k}) val={t2} {e}=1\n'
            keys.append((i, j, k)); k += 1
    b += '.tran 25p 90n\n'
    r = run(f'{cell}_{pin}_' + ''.join(str(side[p]) for p in ins if p != pin), b)
    out = {}
    for i, j, k in keys:
        ea, eb = ('rise', 'fall') if y1 > y0 else ('fall', 'rise')
        for tag, e in (('a', ea), ('b', eb)):
            d, s = r.get(f'd{tag}{k}'), r.get(f's{tag}{k}')
            out[(e, i, j)] = (d, s)
    return (cell, pin, tuple(sorted(side.items())), y1 > y0, out)
def comb_arcs():
    jobs = []
    for cell, (o, fn) in FUN.items():
        if cell not in CELLS: continue
        ins = [p for p in CELLS[cell] if p != 'Y']
        for pin in ins:
            others = [p for p in ins if p != pin]
            for vals in itertools.product((0, 1), repeat=len(others)):
                side = dict(zip(others, vals)); a0 = dict(side); a0[pin] = 0; a1 = dict(side); a1[pin] = 1
                if fn(a0) != fn(a1): jobs.append((cell, pin, side))
    return jobs
# ---------------- sequential
def cap_job(args):
    cell, pin = args
    ins = CELLS[cell]; outp = [p for p in ins if p in ('Y', 'Q')][0]; ip = [p for p in ins if p != outp]
    seq = cell.startswith('DFF'); res = []
    if seq: sides = [{p: 0 for p in ip if p != pin}]
    else:
        fn = FUN[cell][1]; o = [p for p in ip if p != pin]; sides = []
        for vals in itertools.product((0, 1), repeat=len(o)):
            s = dict(zip(o, vals)); a0 = dict(s); a0[pin] = 0; a1 = dict(s); a1[pin] = 1
            if fn(a0) != fn(a1): sides.append(s)
    for si, s in enumerate(sides):
        b = f'vc {pin}_n 0 pwl(0 0 1n 0 2n {V} 5n {V} 6n 0)\n'
        conn = ' '.join(f'{pin}_n' if p == pin else ('vdd' if s.get(p) else '0') if p != outp else 'out' for p in ins)
        b += f'x1 {conn} vdd 0 {cell}\n.tran 5p 9n\n.meas tran qup integ i(vc) from=0.9n to=3n\n.meas tran qdn integ i(vc) from=4.9n to=7.5n\n'
        r = run(f'cap_{cell}_{pin}_{si}', b); res += [abs(r['qup'])/V*1e12, abs(r['qdn'])/V*1e12]   # pF
    return cell, pin, (min(res), max(res), sum(res)/len(res))

# ---------------- power: leakage + internal energy (separate decks with per-instance rails; timing decks untouched)
FOLD = []; PRUN = {}; LAST = {}; PREV = {}
def prun(name, body, opts='reltol=1e-4 abstol=1e-13 vntol=1e-6'):
    deck = f'* {name}\n.lib "{MOD}" {CORNER}\n.include {NETLIST}\n.temp {TEMP}\n.option method=gear {opts}\n' + body + '\n.end\n'
    f = os.path.join(W, 'pw_' + name + '.cir'); open(f, 'w').write(deck)
    r = subprocess.run(['nice', '-n', '19', 'ngspice', '-b', f], capture_output=True, text=True, env=dict(os.environ, OMP_WAIT_POLICY='passive'))
    res = {}
    for m in re.finditer(r'^(\w+)\s*=\s*([-+0-9.eE]+)', r.stdout, re.M): res[m.group(1).lower()] = float(m.group(2))
    open(os.path.join(W, 'pw_' + name + '.log'), 'w').write(r.stdout[-2000:] + r.stderr[-500:])
    return res
def leak_job(cell):
    ins = [p for p in CELLS[cell] if p not in ('Y', 'Q')]; seq = cell.startswith('DFF'); b = ''; n = 0
    if not seq:
        for st in itertools.product((0, 1), repeat=len(ins)):
            b += f'vv{n} vd{n} 0 {V}\n'
            conn = ' '.join(f'i{n}_{p}' for p in ins) + (' ' if ins else '') + f'o{n}'
            for p, v in zip(ins, st): b += f'vi{n}_{p} i{n}_{p} 0 {V*v}\n'
            b += f'x{n} {conn} vd{n} 0 {cell}\n.meas dc l{n} find i(vv{n}) at=0\n'; n += 1
        b += 'vsw sw 0 0\n.dc vsw 0 1 1\n'
        vs = leak_gmin0(cell, b, n)
        return cell, sum(vs)/len(vs), vs
    # DFF: settled transient per state (clk,d,q): load q with a clock pulse (d=q), then set clk=c, d=d and hold 100 ms; leakage = mean i(vdd) over the tail
    # (the DC op of the dynamic master/slave nodes is ill-defined). gmin extrapolated to 0 as for the combinational cells.
    for c in (0, 1):
        for d in (0, 1):
            for q in (0, 1):
                tr = 0.1
                cpwl = f'pwl(0 0 10n 0 {10+tr}n {V} ' + ('30n %g 30.1n 0 100000000n 0)' % V if c == 0 else '100000000n %g)' % V)
                dpwl = f'pwl(0 {V*q} 50n {V*q} 50.1n {V*d} 100000000n {V*d})'
                b += f'vv{n} vd{n} 0 {V}\nvc{n} c{n} 0 {cpwl}\nvsd{n} d{n} 0 {dpwl}\nx{n} c{n} d{n} q{n} vd{n} 0 {cell}\n'
                b += f'.meas tran l{n} avg i(vv{n}) from=80m to=100m\n.meas tran m{n} avg i(vv{n}) from=50m to=70m\n'; n += 1
    b += '.tran 1n 100m 0 500u\n'
    vs = leak_gmin0(cell, b, n, tran=True)
    return cell, sum(vs)/len(vs), vs
def leak_gmin0(cell, b, n, tran=False):
    # ngspice's gmin (1e-12 S default) across every junction is comparable to the real pA-level leakage and floating latch nodes need it to converge:
    # run gmin = 1e-14 and 1e-13 and extrapolate linearly to gmin = 0 (leak(g) = L0 + a*g): L0 = (10*L(1e-14) - L(1e-13))/9
    L = {}
    for g in ('1e-14', '1e-13'):
        r = prun(f'leak_{cell}_g{g}', b, (f'reltol=1e-4 abstol=1e-15 vntol=1e-7 gmin={g}' if tran else f'reltol=1e-4 abstol=1e-14 vntol=1e-6 gmin={g}'))
        L[g] = [-r['l%d' % i]*V*1e9 for i in range(n)]
        if tran: LAST[g] = [-r['m%d' % i]*V*1e9 for i in range(n)]
    if tran: PREV[cell] = [(10*a - c)/9 for a, c in zip(LAST['1e-14'], LAST['1e-13'])]
    return [max((10*a - c)/9, 0.0) for a, c in zip(L['1e-14'], L['1e-13'])]
def parc_job(args):
    cell, pin, side = args
    ins = [p for p in CELLS[cell] if p != 'Y']; fn = FUN[cell][1]
    a0 = dict(side); a0[pin] = 0; a1 = dict(side); a1[pin] = 1; y0, y1 = fn(a0), fn(a1)
    ea, eb = ('rise', 'fall') if y1 > y0 else ('fall', 'rise'); b = ''; keys = []; k = 0
    for i, ld in enumerate(LOADS):
        for j, sl in enumerate(SLEWS):
            tt = ramp_tt(sl)
            b += f'vv{k} vd{k} 0 {V}\nvin{k} in{k} 0 pwl(0 0 2n 0 {2+tt:.4f}n {V} 42n {V} {42+tt:.4f}n 0)\n'
            conn = ' '.join(f'in{k}' if p == pin else ('vd%d' % k if side[p] else '0') for p in ins)
            b += f'x{k} {conn} y{k} vd{k} 0 {cell}\ncl{k} y{k} 0 {ld}p\n'
            b += f'.meas tran ea{k} integ i(vv{k}) from=1.9n to=40n\n.meas tran eb{k} integ i(vv{k}) from=41.9n to=90n\n'
            keys.append((i, j, k)); k += 1
    b += '.tran 25p 90n\n'
    r = prun(f'{cell}_{pin}_' + ''.join(str(side[p]) for p in ins if p != pin), b)
    out = {}
    for i, j, k in keys:
        raw = {}
        for tag, e in (('a', ea), ('b', eb)):
            raw[e] = -r['e%s%d' % (tag, k)]*V*1e12       # pJ drawn from vdd over the window of this input edge
        # Miller/gate-drain coupling: a fast input edge couples charge through Cgd onto the output (overshoot above vdd on an output-fall edge)
        # and that charge is returned to vdd, so the fall-edge integral can be slightly negative; the opposite edge pays the same amount back.
        # Fold: move the negative part onto the rise edge (the full-cycle energy rise+fall is conserved), so fall >= 0 and no clamping loses energy.
        if raw['fall'] < 0:
            open(os.path.join(W, 'fold.log'), 'a').write(f'{cell} {pin} side={side} load_idx={i} slew_idx={j} fall_raw_pJ={raw["fall"]:.5f}\n'); raw['rise'] += raw['fall']; raw['fall'] = 0.0
        out[('rise', i, j)] = raw['rise'] - LOADS[i]*V*V    # rise: minus C*V^2 (kit convention: flat in load)
        out[('fall', i, j)] = raw['fall']
    return cell, pin, out
def vals(tab, nI, nJ):
    rows = [', '.join(f'{tab[(i, j)]:.5g}' for j in range(nJ)) for i in range(nI)]
    return 'values ( ' + ', \\\n            '.join(f'"{r}"' for r in rows) + ' ) ;'
def table(kind, tab, tmpl, i1, i2, ind):
    sp = ' '*ind
    s = f'{sp}{kind}({tmpl}) {{\n{sp}  index_1 ("{", ".join(map(str, i1))}");\n{sp}  index_2 ("{", ".join(map(str, i2))}");\n'
    s += sp + '  ' + vals(tab, len(i1), len(i2)) + f'\n{sp}}}\n'
    return s
ptable = table
HEAD = '''/* fp5n NATIVE cells (own layouts, native/), CORNERTXT: first-pass NLDM characterization by charlib.py (ngspice BSIM3, fp5.lib CORNER,
   schematic netlist + estimated junction areas, NO wire/layout parasitics). Units/templates/thresholds/index tables follow the FP5 OSU .lib. PERSONAL USE, PREDICTIVE. */
library(LIBNAME) {
  delay_model : table_lookup;
  in_place_swap_mode : match_footprint;
  time_unit : "1ns";
  voltage_unit : "1V";
  current_unit : "1uA";
  pulling_resistance_unit : "1kohm";
  leakage_power_unit : "1nW";
  capacitive_load_unit (1,pf);
  slew_upper_threshold_pct_rise : 80;
  slew_lower_threshold_pct_rise : 20;
  slew_upper_threshold_pct_fall : 80;
  slew_lower_threshold_pct_fall : 20;
  input_threshold_pct_rise : 50;
  input_threshold_pct_fall : 50;
  output_threshold_pct_rise : 50;
  output_threshold_pct_fall : 50;
  nom_process : 1;
  nom_voltage : VOLT;
  nom_temperature : TEMPC;
  default_max_transition : 2.0 ;
  voltage_map (vdd, VOLT);
  voltage_map (gnd, 0);
  operating_conditions ( OPC ) {
     process : 1;
     voltage : VOLT;
     temperature : TEMPC;
  }
  default_operating_conditions : OPC;
  lu_table_template(delay_template_5x5) {
    variable_1 : total_output_net_capacitance;
    variable_2 : input_net_transition;
    index_1 ("1000.0, 1001.0, 1002.0, 1003.0, 1004.0");
    index_2 ("1000.0, 1001.0, 1002.0, 1003.0, 1004.0");
  }
  power_lut_template(energy_template_5x5) {
    variable_1 : total_output_net_capacitance;
    variable_2 : input_transition_time;
    index_1 ("1000.0, 1001.0, 1002.0, 1003.0, 1004.0");
    index_2 ("1000.0, 1001.0, 1002.0, 1003.0, 1004.0");
  }
'''
PG = '  pg_pin(vdd) {\n    pg_type : primary_power;\n    voltage_name : "vdd";\n  }\n  pg_pin(gnd) {\n    pg_type : primary_ground;\n    voltage_name : "gnd";\n  }\n'
def main():
    areas = lefarea(); pool = Pool(int(os.environ.get('CHARPOOL', '2')))
    arcs = pool.map(arc_job, comb_arcs()); print('comb decks', len(arcs), flush=True)
    caps = {}
    for cell, pin, c in pool.map(cap_job, [(c, p) for c in CELLS if c in FUN for p in CELLS[c] if p != 'Y']): caps[(cell, pin)] = c
    print('caps done', flush=True)
    pw = {'leak': {c: (a, v) for c, a, v in pool.map(leak_job, [c for c in CELLS if c in FUN])}}; print('leak done', flush=True)
    pa = {}
    for cell, pin, out in pool.map(parc_job, comb_arcs()): pa.setdefault((cell, pin), []).append(out)
    pw['arc'] = {k: {key: sum(o[key] for o in v)/len(v) for key in v[0]} for k, v in pa.items()}; print('arc power done', flush=True)
    LK = pw['leak']
    o = [HEAD]
    for cell in CELLS:
        if cell in ('DFFPOSX1', 'LATCHX1'): continue        # sequential cells: charlib_seq.py splices their blocks (N3c)
        if cell.startswith('FILL'):
            o.append(f'\ncell ({cell}) {{\n  area : {areas[cell]};\n  dont_touch : true;\n{PG}}}\n'); continue
        if cell in ('TIEHI', 'TIELO'):
            o.append(f'\ncell ({cell}) {{\n  area : {areas[cell]};\n  dont_touch : true;\n{PG}  pin (Y) {{\n    direction : output;\n    function : "{1 if cell == "TIEHI" else 0}";\n    max_capacitance : 1.0;\n  }}\n}}\n'); continue
        o.append(f'\ncell ({cell}) {{\n  area : {areas[cell]};\n  cell_leakage_power : {LK[cell][0]:.5g};\n{PG}')
        ins = [p for p in CELLS[cell] if p != 'Y']
        for p in ins:
            c = caps[(cell, p)]
            o.append(f'  pin({p}) {{\n    direction : input;\n    capacitance : {c[2]:.5g};\n    rise_capacitance : {c[2]:.5g};\n    fall_capacitance : {c[2]:.5g};\n  }}\n')
        o.append(f'  pin(Y) {{\n    direction : output;\n    function : "{FSTR[cell]}";\n    max_capacitance : 0.4;\n')
        for p in ins:
            mine = [a for a in arcs if a[0] == cell and a[1] == p]
            sense = {('pos' if a[3] else 'neg') for a in mine}
            ts = 'non_unate' if len(sense) > 1 else ('positive_unate' if 'pos' in sense else 'negative_unate')
            o.append(f'    timing() {{\n      related_pin : "{p}";\n      timing_sense : {ts};\n')
            for e, ck, tk in (('rise', 'cell_rise', 'rise_transition'), ('fall', 'cell_fall', 'fall_transition')):
                dl = {}; tr = {}
                for i in range(5):
                    for j in range(5):
                        ds = [a[4][(e, i, j)] for a in mine if (e, i, j) in a[4]]
                        if any(x[0] is None or x[1] is None for x in ds): print('MISSING', cell, p, e, i, j, ds)
                        dl[(i, j)] = max((x[0] for x in ds if x[0] is not None), default=float('nan'))*1e9
                        tr[(i, j)] = max((x[1] for x in ds if x[1] is not None), default=float('nan'))*1e9
                o.append(table(ck, dl, 'delay_template_5x5', LOADS, SLEWS, 6)); o.append(table(tk, tr, 'delay_template_5x5', LOADS, SLEWS, 6))
            o.append('    }\n')
        for p in ins:
            o.append(f'    internal_power() {{\n      related_pin : "{p}";\n')
            for kind, e in (('fall_power', 'fall'), ('rise_power', 'rise')): o.append(table(kind, {(i, j): pw['arc'][(cell, p)][(e, i, j)] for i in range(5) for j in range(5)}, 'energy_template_5x5', LOADS, SLEWS, 6))
            o.append('    }\n')
        o.append('  }\n}\n')
    o.append('}\n')
    txt = ''.join(o)
    opc = f'{CORNER}_{VTAG}'
    for a, b in (('CORNERTXT', f'{CORNER} corner {V:g} V {TEMP} C'), ('CORNER,', f'{CORNER},'), ('LIBNAME', LIBNAME), ('VOLT', f'{V:g}'), ('TEMPC', f'{TEMP}'), ('OPC', opc)):
        txt = txt.replace(a, b)
    if PEX: txt = txt.replace('schematic netlist + estimated junction areas, NO wire/layout parasitics', 'layout-extracted netlist (N3b): true AS/AD/PS/PD + lumped wire/poly C, no wire R')
    open(os.path.join(D, LIBNAME + '.lib'), 'w').write(txt)
if __name__ == '__main__': main()
