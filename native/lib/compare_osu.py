#!/usr/bin/env python3
"""fp5n vs FP5 OSU liberty: delay/transition at mid-table point (load idx 2 = 0.1 pF, slew idx 2 = 0.42 ns), pin cap, leakage. usage: compare_osu.py <osu.lib> <fp5n.lib>"""
import re, sys
def parse(path):
    t = open(path).read(); out = {}
    for m in re.finditer(r'\n\s*cell\s*\((\w+)\)\s*\{', t):
        s = m.end(); nxt = re.search(r'\n\s*cell\s*\(\w+\)\s*\{', t[s:]); blk = t[s: s + nxt.start()] if nxt else t[s:]
        d = {'leak': None, 'cap': {}, 'tab': {}}
        mm = re.search(r'cell_leakage_power\s*:\s*([-\d.eE]+)', blk); d['leak'] = float(mm.group(1)) if mm else None
        for pm in re.finditer(r'pin\s*\((\w+)\)\s*\{[^{}]*?capacitance\s*:\s*([-\d.eE]+)', blk):
            if float(pm.group(2)) > 0: d['cap'].setdefault(pm.group(1), float(pm.group(2)))
        # first timing() arc related_pin A
        tm = re.search(r'timing\(\)\s*\{\s*related_pin\s*:\s*"A"', blk)
        if tm:
            sub = blk[tm.start():]; end = sub.find('internal_power'); sub = sub[:end] if end > 0 else sub
            for k in ('cell_rise', 'cell_fall', 'rise_transition', 'fall_transition'):
                v = re.search(k + r'\(\w+\)\s*\{.*?values\s*\((.*?)\)\s*;', sub, re.S)
                if v:
                    rows = [[float(x) for x in r.split(',')] for r in re.findall(r'"([^"]+)"', v.group(1))]
                    d['tab'][k] = rows[2][2]
        out[m.group(1)] = d
    return out
o = parse(sys.argv[1]); n = parse(sys.argv[2])
print(f'fp5n vs OSU, tt 5 V; arc A->Y at load 0.1 pF, input slew 0.42 ns (ns); caps pF; leakage nW\n(OSU: {sys.argv[1].split("/")[-1]}; fp5n: {sys.argv[2].split("/")[-1]}; fp5n = schematic + junction estimates, no wire RC)\n')
print(f'{"cell":8} {"metric":16} {"OSU":>10} {"fp5n":>10} {"fp5n/OSU":>9}')
for c in ('INVX1', 'INVX2', 'NAND2X1', 'NOR2X1', 'BUFX2'):
    rows = []
    for k in ('cell_rise', 'cell_fall', 'rise_transition', 'fall_transition'): rows.append((k, o[c]['tab'].get(k), n[c]['tab'].get(k)))
    rows.append(('cap A', o[c]['cap'].get('A'), n[c]['cap'].get('A')))
    if 'B' in n[c]['cap']: rows.append(('cap B', o[c]['cap'].get('B'), n[c]['cap'].get('B')))
    rows.append(('leakage nW', o[c]['leak'], n[c]['leak']))
    for k, a, b in rows: print(f'{c:8} {k:16} {a:10.4g} {b:10.4g} {b/a:9.2f}')
