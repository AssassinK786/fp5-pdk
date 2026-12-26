# N3c: + every ordered pair of cells (R0 and MX copies), 11 x 11 grid at y >= 0; the original left->right chain is at y = -100.
# Abutment test: row0 = all fp5n cells abutted left->right (R0), row1 = same mirrored (MX) 60 um above (a 30 um row flipped about
# its top edge, so vdd rails touch).  Writes abut_test.gds; check with: klayout -b -zz -r ../klayout/fp5.drc -rd input=abut_test.gds -rd top=ABUT
import pya, re, os
D = os.path.dirname(os.path.abspath(globals().get('__file__', 'x')))
ly = pya.Layout(); ly.read(D + '/fp5n_cells.gds'); top = ly.create_cell('ABUT'); x = 0.0
W = {m[1]: float(m[2]) for m in re.finditer(r'MACRO (\S+)\n(?:.*\n)*?  SIZE ([\d.]+) BY', open(D + '/fp5n_cells.lef').read())}
order = ['INVX1', 'INVX2', 'NAND2X1', 'NOR2X1', 'BUFX2', 'TIEHI', 'TIELO', 'FILL', 'FILL2', 'INVX1', 'NAND2X1', 'BUFX2', 'FILL', 'NOR2X1']
order2 = ['DFFPOSX1', 'LATCHX1', 'INVX1', 'DFFPOSX1', 'DFFPOSX1', 'LATCHX1', 'LATCHX1', 'NAND2X1', 'DFFPOSX1', 'NOR2X1', 'BUFX2', 'LATCHX1']   # 2nd chain: no TIE cells (a TIE gate-to-rail net would make the ANT.1 ratio of a long rail net meaningless)
ORD = [n for n in W if ly.cell(n) is not None]
OY = -100.0
for OYc, order_ in ((OY, order), (OY-100.0, order2)):
  x = 0.0
  for n in order_:
    c = ly.cell(n)
    top.insert(pya.DCellInstArray(c.cell_index(), pya.DTrans(pya.DTrans.R0, pya.DVector(x, OYc))))
    top.insert(pya.DCellInstArray(c.cell_index(), pya.DTrans(pya.DTrans.M0, pya.DVector(x, OYc+60.0))))
    x += W[n]
npairs = 0
for i, a in enumerate(ORD):
    for j, b in enumerate(ORD):
        for rot, dy in ((pya.DTrans.R0, 0.0), (pya.DTrans.M0, 60.0)):
            xx = j*100.0
            for n, off in ((a, 0.0), (b, W[a])):
                top.insert(pya.DCellInstArray(ly.cell(n).cell_index(), pya.DTrans(rot, pya.DVector(xx+off, i*130.0+dy))))
        npairs += 1
ly.write(D + '/abut_test.gds'); print('abut width', x, 'ordered pairs', npairs)
