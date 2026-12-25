# N3b: layout parasitic extraction of the native cells (KLayout LayoutToNetlist, layer connectivity as klayout/fp5.lvs).
# Writes fp5n_cells_pex.spice: per cell the extracted MOSFETs with W/L and true AS/AD/PS/PD from the drawn diffusion, plus lumped
# wire capacitors per net (to gnd) and M1-poly / M2-M1 overlap couplings: per-net area/perimeter x tech caps (CAPS below).
# Wire R is not modelled (cell-internal wires are a few um of 0.09 ohm/sq metal).
#   cd native && nice -n 19 klayout -b -zz -r pex_extract.py [-rd cells=INVX1,NAND2X1]
import os, re, pya
KIT = 'fp5'
# aF/um^2 (area) and aF/um (fringe), MOSIS lot values from tech/wire_rc.txt. poly fringe: no public value (not included).
CAPS = dict(m1_area=28.0, m1_fr=52.0, m2_area=12.0, m2_fr=33.0, poly_area=86.0, m1_poly=63.0, m2_m1=31.0)
GDS = f'{KIT}n_cells.gds'; SPICE = f'{KIT}n_cells.spice'; OUT = f'{KIT}n_cells_pex.spice'; RPT = f'rpt/pex_{KIT}n.txt'
ly = pya.Layout(); ly.read(GDS)
sch = {}
for l in open(SPICE):
    m = re.match(r'\.subckt (\w+)(.*)', l)
    if m: sch[m.group(1)] = m.group(2).split()
want = [c for c in globals().get('cells', '').split(',') if c] or list(sch)
out = [f'* {KIT}n native cells extracted from layout (pex_extract.py): true AS/AD/PS/PD + lumped wire caps (aF/um2, aF/um in the script header)\n']
rpt = [f'{KIT}n parasitic extraction (pex_extract.py): per-net lumped caps, fF\n']
SUB = 999
for cell in want:
    top = ly.cell(cell)
    top.flatten(True)
    top.shapes(ly.layer(SUB, 0)).clear()
    top.shapes(ly.layer(SUB, 0)).insert(top.bbox().enlarged(10000, 10000))      # substrate = whole cell area minus n-well
    l2n = pya.LayoutToNetlist(pya.RecursiveShapeIterator(ly, top, []))
    L = lambda n: l2n.make_layer(ly.layer(n, 0), f'l{n}')
    nwell, active, psel, nsel, poly, pcon, acon, m1, v1, m2, v2, m3, bulk = [L(n) for n in (42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 61, 62, SUB)]
    ptg = l2n.make_layer(ly.layer(46, 0), 'ptg'); ntg = l2n.make_layer(ly.layer(42, 0), 'ntg')
    tl = [l2n.make_text_layer(ly.layer(n, 0), f't{n}') for n in (109, 110, 111, 49)]
    gate = poly & active; sd = active - gate
    pgate = gate & psel & nwell; ngate = (gate & nsel) - nwell
    psd = sd & psel & nwell; nsd = (sd & nsel) - nwell; ntap = sd & nsel & nwell; ptap = (sd & psel) - nwell
    bulk = bulk - nwell
    l2n.extract_devices(pya.DeviceExtractorMOS4Transistor('fp5p'), {'SD': psd, 'G': pgate, 'tG': ptg, 'W': ntg})
    l2n.extract_devices(pya.DeviceExtractorMOS4Transistor('fp5n'), {'SD': nsd, 'G': ngate, 'tG': poly, 'W': bulk})
    for a, b in ((psd, acon), (nsd, acon), (ntap, acon), (ptap, acon), (ntap, nwell), (ptap, bulk), (poly, pcon), (pcon, m1), (acon, m1),
                 (m1, v1), (v1, m2), (m2, v2), (v2, m3), (ptg, poly), (ntg, nwell), (m1, tl[0]), (m2, tl[1]), (m3, tl[2])): l2n.connect(a, b)
    for r in (psd, nsd, ntap, ptap, nwell, poly, pcon, acon, m1, v1, m2, v2, m3): l2n.connect(r)
    l2n.connect(m1, tl[3])
    l2n.connect_global(bulk, 'gnd')
    l2n.extract_netlist()
    circ = l2n.netlist().circuit_by_name(cell)
    def nn(n): return None if n is None else ((n.name.split(',')[0] if n.name else f'n{n.cluster_id}'))
    ports = sch[cell]; body = []; k = 0
    if False: print(cell, [(n.name, n.cluster_id, n.terminal_count()) for n in circ.each_net()], [[ (t.name) for t in d.device_class().terminal_definitions()] for d in circ.each_device()][:1], [[(d.net_for_terminal(i).name if d.net_for_terminal(i) else None) for i in range(4)] for d in circ.each_device()])
    for d in circ.each_device():
        t = {tn: nn(d.net_for_terminal(i)) for i, tn in enumerate(('S', 'G', 'D', 'B'))}
        mod = 'nfet' if d.device_class().name == 'fp5n' else 'pfet'
        p = lambda x: d.parameter(x)
        body.append(f'M{k} {t["D"]} {t["G"]} {t["S"]} {t["B"]} {mod} w={p("W"):.5g}u l={p("L"):.5g}u as={p("AS"):.5g}p ad={p("AD"):.5g}p ps={p("PS"):.5g}u pd={p("PD"):.5g}u'); k += 1
    # per-net caps
    nets = {nn(n): n for n in circ.each_net()}
    def sh(n, lay): return l2n.shapes_of_net(n, lay, True)          # Region, um-scaled by dbu below
    A = lambda r: r.area()*ly.dbu**2; P = lambda r: r.perimeter()*ly.dbu
    cg = {}; cc = {}; info = []
    polyfield = poly - active
    for name, n in nets.items():
        r1 = sh(n, m1); r2 = sh(n, m2); rp = sh(n, poly)
        # M1 over poly of ANY net -> coupling to that net; M2 over M1 likewise. Remainder to substrate.
        ground = A(r1 - poly)*CAPS['m1_area'] + P(r1)*CAPS['m1_fr'] + A(r2 - m1)*CAPS['m2_area'] + P(r2)*CAPS['m2_fr'] + A(rp & polyfield)*CAPS['poly_area']
        cg[name] = cg.get(name, 0) + ground
        for oname, o in nets.items():
            ap = A(r1 & sh(o, poly))
            if ap > 0: cc[(name, oname)] = cc.get((name, oname), 0) + ap*CAPS['m1_poly']
            if r2.area() > 0 and o is not n:
                am = A(r2 & sh(o, m1))
                if am > 0: cc[(name, oname)] = cc.get((name, oname), 0) + am*CAPS['m2_m1']
        info.append((name, A(r1), P(r1), A(r2), A(rp & polyfield)))
    rails = ('vdd', 'gnd')
    for name, c in cg.items():
        if name in rails or c <= 0: continue
        body.append(f'Cw_{name} {name} gnd {c/1000:.5g}f')
    for (a, b), c in cc.items():
        if c <= 0: continue
        if a == b or (a in rails and b in rails): continue          # same-net overlap: no cap
        if a in rails or b in rails:
            sig = b if a in rails else a
            body.append(f'Cx_{a}_{b} {sig} gnd {c/1000:.5g}f')
        else: body.append(f'Cx_{a}_{b} {a} {b} {c/1000:.5g}f')
    out.append(f'.subckt {cell} {" ".join(ports)}\n' + '\n'.join(body) + '\n.ends\n')
    rpt.append(f'{cell}: ' + '; '.join(f'{n}: m1 {a1:.1f}um2/{p1:.1f}um m2 {a2:.1f} polyfield {ap:.1f}' for n, a1, p1, a2, ap in info if n not in rails)
               + f'  | Cw ' + ' '.join(f'{n}={c/1000:.2f}' for n, c in cg.items() if n not in rails) + ' fF')
open(OUT, 'w').write(''.join(out)); os.makedirs('rpt', exist_ok=True); open(RPT, 'w').write('\n'.join(rpt) + '\n')
print('wrote', OUT)
