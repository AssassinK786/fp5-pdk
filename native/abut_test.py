# Abutment test: row0 = all fp5n cells abutted left->right (R0), row1 = same mirrored (MX) 60 um above (a 30 um row flipped about
# its top edge, so vdd rails touch).  Writes abut_test.gds; check with: klayout -b -zz -r ../klayout/fp5.drc -rd input=abut_test.gds -rd top=ABUT
import pya, re, os
D = os.path.dirname(os.path.abspath(globals().get('__file__', 'x')))
ly = pya.Layout(); ly.read(D + '/fp5n_cells.gds'); top = ly.create_cell('ABUT'); x = 0.0
W = {m[1]: float(m[2]) for m in re.finditer(r'MACRO (\S+)\n(?:.*\n)*?  SIZE ([\d.]+) BY', open(D + '/fp5n_cells.lef').read())}
order = ['INVX1', 'INVX2', 'NAND2X1', 'NOR2X1', 'BUFX2', 'TIEHI', 'TIELO', 'FILL', 'FILL2', 'INVX1', 'NAND2X1', 'BUFX2', 'FILL', 'NOR2X1']
for n in order:
    c = ly.cell(n)
    top.insert(pya.DCellInstArray(c.cell_index(), pya.DTrans(pya.DTrans.R0, pya.DVector(x, 0))))
    top.insert(pya.DCellInstArray(c.cell_index(), pya.DTrans(pya.DTrans.M0, pya.DVector(x, 60.0))))
    x += W[n]
ly.write(D + '/abut_test.gds'); print('abut width', x)
