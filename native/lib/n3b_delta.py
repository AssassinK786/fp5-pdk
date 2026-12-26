#!/usr/bin/env python3
"""N3b: schematic (N2/N3a, *.lib.pre_n3b) vs layout-extracted (current *.lib) characterization.
Pin cap A (pF) and arc A->Y delay at load 0.1 pF / input slew 0.42 ns (ns), tt/ss/ff.  usage: n3b_delta.py <prefix: fp5n|fb5n> [old-suffix, default .pre_n3b]  (N3c: '.pre_n3c' = change by the BUFX2 compaction vs the N3b libs)"""
import re, sys, glob
def parse(path):
    t = open(path).read(); out = {}
    for m in re.finditer(r'\n\s*cell\s*\((\w+)\)\s*\{', t):
        s = m.end(); nxt = re.search(r'\n\s*cell\s*\(\w+\)\s*\{', t[s:]); blk = t[s: s + nxt.start()] if nxt else t[s:]
        d = {'cap': {}, 'tab': {}}
        for pm in re.finditer(r'pin\s*\((\w+)\)\s*\{[^{}]*?capacitance\s*:\s*([-\d.eE]+)', blk):
            if float(pm.group(2)) > 0: d['cap'].setdefault(pm.group(1), float(pm.group(2)))
        tm = re.search(r'timing\(\)\s*\{\s*related_pin\s*:\s*"A"', blk)
        if tm:
            sub = blk[tm.start():]; end = sub.find('internal_power'); sub = sub[:end] if end > 0 else sub
            for k in ('cell_rise', 'cell_fall'):
                v = re.search(k + r'\(\w+\)\s*\{.*?values\s*\((.*?)\)\s*;', sub, re.S)
                rows = [[float(x) for x in r.split(',')] for r in re.findall(r'"([^"]+)"', v.group(1))]
                d['tab'][k] = rows[2][2]; d['tab'][k + '_light'] = rows[0][1]       # light load 0.025 pF / slew 0.18
        out[m.group(1)] = d
    return out
P = sys.argv[1]; SUF = sys.argv[2] if len(sys.argv) > 2 else '.pre_n3b'; res = []
print(f'{P}: old ({SUF[1:] if len(sys.argv) > 2 else "schematic N2/N3a, no wire/true junction"}) -> new libs; A->Y, load 0.1 pF, slew 0.42 ns; light = 0.025 pF / 0.18 ns')
print(f'{"corner":6} {"cell":8} {"capA old":>9} {"new":>8} {"d%":>6} | {"rise old":>8} {"new":>7} {"d%":>6} | {"fall old":>8} {"new":>7} {"d%":>6} | {"light rise d%":>13} {"light fall d%":>13}')
for f in sorted(glob.glob(f'{P}_*.lib'), key=lambda x: ('tt', 'ss', 'ff').index(re.search(r'_(tt|ss|ff)_', x).group(1))):
    c = re.search(r'_(tt|ss|ff)_', f).group(1); o = parse(f + SUF); n = parse(f)
    for cell in ('INVX1', 'INVX2', 'NAND2X1', 'NOR2X1', 'BUFX2'):
        a, b = o[cell], n[cell]; pc = lambda x, y: 100*(y/x-1)
        print(f'{c:6} {cell:8} {a["cap"]["A"]:9.4f} {b["cap"]["A"]:8.4f} {pc(a["cap"]["A"], b["cap"]["A"]):6.1f} | {a["tab"]["cell_rise"]:8.3f} {b["tab"]["cell_rise"]:7.3f} {pc(a["tab"]["cell_rise"], b["tab"]["cell_rise"]):6.1f} | {a["tab"]["cell_fall"]:8.3f} {b["tab"]["cell_fall"]:7.3f} {pc(a["tab"]["cell_fall"], b["tab"]["cell_fall"]):6.1f} | {pc(a["tab"]["cell_rise_light"], b["tab"]["cell_rise_light"]):13.1f} {pc(a["tab"]["cell_fall_light"], b["tab"]["cell_fall_light"]):13.1f}')
