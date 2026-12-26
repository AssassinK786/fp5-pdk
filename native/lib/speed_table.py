#!/usr/bin/env python3
"""speed table rows (ps) from the fp5n/fb5n liberty files: delay at 50 fF load / 180 ps input slew (bilinear interpolation of the NLDM tables).
usage: speed_table.py <prefix fp5n|fb5n> [cell ...]   (default: BUFX2 DFFPOSX1 LATCHX1); also prints setup/hold (min over the 2x2 table corners) for the sequential cells"""
import re, sys, glob
P = sys.argv[1]; CELLS = sys.argv[2:] or ['BUFX2', 'DFFPOSX1', 'LATCHX1']
def nums(s): return [float(x) for x in re.findall(r'[-+0-9.eE]+', s)]
def interp(i1, i2, rows, x, y):
    def seg(ax, v):
        for k in range(len(ax)-1):
            if v <= ax[k+1] or k == len(ax)-2: return k, (v-ax[k])/(ax[k+1]-ax[k])
    a, fa = seg(i1, x); b, fb = seg(i2, y)
    return (rows[a][b]*(1-fa)*(1-fb) + rows[a+1][b]*fa*(1-fb) + rows[a][b+1]*(1-fa)*fb + rows[a+1][b+1]*fa*fb)
def tables(blk):
    """-> list of (related_pin, timing_type, kind, i1, i2, rows)"""
    out = []
    for tm in re.finditer(r'timing\(\)\s*\{(.*?)\n    \}', blk, re.S):
        body = tm.group(1); rp = re.search(r'related_pin : "(\w+)"', body)[1]; tt = (re.search(r'timing_type : (\w+)', body) or [0, 'combinational'])[1]
        for t in re.finditer(r'(\w+)\(\w+\) \{\s*index_1 \("([^"]*)"\);\s*index_2 \("([^"]*)"\);\s*values \((.*?)\)\s*;', body, re.S):
            rows = [nums(r) for r in re.findall(r'"([^"]+)"', t.group(4))]
            out.append((rp, tt, t.group(1), nums(t.group(2)), nums(t.group(3)), rows))
    return out
res = {}
for f in glob.glob(f'{P}_*.lib'):
    c = re.search(r'_(tt|ss|ff)_', f)[1]; t = open(f).read()
    for cell in CELLS:
        m = re.search(r'\ncell \(%s\) \{.*?\n\}\n' % cell, t, re.S)
        if not m: continue
        for rp, tt, kind, i1, i2, rows in tables(m.group(0)):
            if kind in ('cell_rise', 'cell_fall'): res.setdefault((cell, f'{rp}->{"Q" if cell != "BUFX2" else "Y"}' + ('' if tt in ('combinational', 'rising_edge') else ' ' + tt), kind), {})[c] = interp(i1, i2, rows, 0.05, 0.18)*1000
            elif kind.endswith('_constraint'):
                res.setdefault((cell, 'D vs CLK ' + tt, kind), {})[c] = min(min(r) for r in rows)*1000
keys = sorted({k[:2] for k in res})
print(f'| cell | arc | tt | ss | ff |\n|---|---|---|---|---|')
for cell, arc in sorted(keys, key=lambda k: (CELLS.index(k[0]), k[1])):
    if arc.startswith('D vs CLK'):
        cols = [' / '.join(f'{res[(cell, arc, k)].get(c, float("nan")):.0f}' for k in ('rise_constraint', 'fall_constraint')) for c in ('tt', 'ss', 'ff')]
        print(f'| {cell} | {arc} (rise/fall, min of table) | ' + ' | '.join(cols) + ' |')
    else:
        cols = [' / '.join(f'{res[(cell, arc, k)].get(c, float("nan")):.0f}' for k in ('cell_rise', 'cell_fall')) for c in ('tt', 'ss', 'ff')]
        print(f'| {cell} | {arc} | ' + ' | '.join(cols) + ' |')
