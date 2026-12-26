# gen_cells.py - FP5 native standard cells "fp5n" (0.5 um, 5 V), ported from the FP35 native generator (~/pdks/fp35/_p3/native).
# usage: klayout -b -zz -r gen_cells.py [-rd out=DIR]   (writes fp5n_cells.gds / .spice / .lef; env NALL=1 builds every ported cell, default = N1 set)
# Own design from the rule constants below; no third-party geometry is read or copied.
# Method: the cells are drawn on the lambda grid L0 = 0.2 um ("design space", exactly as in the FP35 generator); every FP5 rule
# used here is a pure lambda rule (SCMOS SUBM, FP5 lambda = 0.30 um), so the finished layout is scaled by K = 0.30/0.20 = 1.5
# (shapes, labels, LEF, SPICE W/L) at write-out.  All design-space coordinates are multiples of 0.05 um -> multiples of 0.075 um
# after scaling; the layout is also checked to sit on the 0.15 um LEF MANUFACTURINGGRID (check_grid in check.sh).
import pya, os
ALL = os.environ.get('NALL') == '1'
L = 0.2            # design-space lambda (um)
LAM5 = 0.30        # FP5 lambda (um)    fp5.drc line 6: L = 0.30
K = LAM5 / L       # 1.5
# ---- rule constants (design-space um; x K = FP5 um). Rule ids / source = ~/pdks/fp5/klayout/fp5.drc (line numbers) ---------------
# POLY_W   2L  fp5.drc:22 P.1 poly width (= gate length, P.3 :24)
# GATE_EXT 2L  fp5.drc:28 P.6 poly end cap beyond active
# SD_EXT   3L  fp5.drc:27 P.5 active beyond gate; value used = CONT_GATE+CONT+ACT_ENC = 5L
# CONT     2L  fp5.drc:36 C.1 contact size; CUT_PITCH 5L from C.2 contact space 3L (:36)
# CONT_GATE 2L fp5.drc:41 C.8 active contact to gate
# ACT_ENC  1L  fp5.drc:37 C.3 active enclosure of contact;  POLY_ENC 1L :38 C.4;  M1_ENC 1L :42 C.9
# M1_W     3L  fp5.drc:44 M1.1 (M1.2 space 3L, same line)
# SEL_ENC  2L  fp5.drc:31-32 S.2 / S.2n select enclosure of active
# WELL_ENC_SD 6L fp5.drc:15-16 W.3 / W.4 (n+ active to well, well around p+ active); WELL_MINW 12L W.1 :13; well space 6L W.2 :14
# WELL_ENC_TAP 3L: n-well around an n+ tap - fp5.drc has NO rule for it; the SCMOS value (3L) is kept
# A.1/A.2 active width/space 3L fp5.drc:18-19;  P.2 poly space 3L :23;  C.7 poly contact to active 2L :40

POLY_W   = 2*L    # 3.1 / gate length
GATE_EXT = 2*L    # 3.3 poly beyond active
SD_EXT   = 3*L    # 3.4 active beyond poly (min); we use CONT_GATE + CONT + ACT_ENC = 5 L
CONT     = 2*L    # 5.1 contact size
CONT_GATE= 2*L    # 6.4 active contact to gate
ACT_ENC  = 1*L    # 6.2b active overlap of contact (alt)
POLY_ENC = 1*L    # 5.2b poly overlap of contact (alt)
M1_ENC   = 1*L    # 7.3
M1_W     = 3*L    # 7.1
SEL_ENC  = 2*L    # 4.2
WELL_ENC_SD  = 6*L   # 2.3b
WELL_ENC_TAP = 3*L   # 2.4b
WELL_MINW    = 12*L  # 1.1
CUT_PITCH    = CONT + 3*L   # 5.3 space 3 L
# ---- cell frame -----------------------------------------------------------------------------------------------
SITE_W, H = 1.6, 20.0
RAIL = 1.2                      # metal1 rail width, centred on cell edge y=0 (gnd) / y=H (vdd)
WELL_Y0, WELL_Y1 = 10.0, 21.0   # WELL_Y0 default; cells may override via new(..., well_y0=)
N_Y0, N_Y1 = 4.0, 6.0           # NMOS active  (W 2 um X1 finger)
P_Y0, P_Y1 = 12.0, 16.0         # PMOS active  (W 4 um X1 finger)
TAP = 0.8                       # tap active size (min 4 L = 3 L width + contact enclosure)
TAP_X0 = 0.4

ly = pya.Layout(); ly.dbu = 0.001
LY = {k: ly.layer(g, 0) for k, g in dict(nwell=42, active=43, psel=44, nsel=45, poly=46, pcon=47, acon=48,
      m1=49, v1=50, m2=51).items()}
spice = []; meta = {}; obs = {}
def box(c, lay, x0, y0, x1, y1):
    c.shapes(LY[lay]).insert(pya.DBox(x0, y0, x1, y1))
def label(c, text, x, y):
    c.shapes(LY['m1']).insert(pya.DText(text, pya.DTrans(pya.DVector(x, y))))
def cuts(c, lay, x0, y0, x1, y1):
    """cut array of 2L cuts, pitch 5L, centred in box [x0,x1]x[y0,y1] (box = legal cut region)"""
    nx = int((x1-x0-CONT)/CUT_PITCH + 1e-6) + 1; ny = int((y1-y0-CONT)/CUT_PITCH + 1e-6) + 1
    ox = x0 + (x1-x0-(CONT+(nx-1)*CUT_PITCH))/2; oy = y0 + (y1-y0-(CONT+(ny-1)*CUT_PITCH))/2
    for i in range(nx):
        for j in range(ny):
            box(c, lay, ox+i*CUT_PITCH, oy+j*CUT_PITCH, ox+i*CUT_PITCH+CONT, oy+j*CUT_PITCH+CONT)
WELL_OVH_X = WELL_ENC_SD - 0.4   # well sticks out 0.8 um sideways: p+ S/D active sits 0.4 inside the cell edge, rule 2.3b needs 1.2
def frame(c, W, well_ovh_x=WELL_OVH_X, well_y0=WELL_Y0):
    """rails, n-well, substrate / well ties (inside the cell, centred on the rails)"""
    box(c, 'm1', 0, -RAIL/2, W, RAIL/2); box(c, 'm1', 0, H-RAIL/2, W, H+RAIL/2)
    label(c, 'gnd', 0.2, 0.0); label(c, 'vdd', 0.2, H)
    box(c, 'nwell', -well_ovh_x, well_y0, W+well_ovh_x, WELL_Y1)
    x0, x1 = TAP_X0, TAP_X0+TAP
    for yc, sel in ((0.0, 'psel'), (H, 'nsel')):                    # ptap on gnd rail, ntap on vdd rail
        box(c, 'active', x0, yc-TAP/2, x1, yc+TAP/2)
        box(c, sel, x0-SEL_ENC, yc-TAP/2-SEL_ENC, x1+SEL_ENC, yc+TAP/2+SEL_ENC)
        box(c, 'acon', x0+ACT_ENC, yc-CONT/2, x0+ACT_ENC+CONT, yc+CONT/2)
def new(name, W, **kw):
    c = ly.create_cell(name); frame(c, W, **kw); meta[name] = dict(W=W, pins=[]); return c
def pin(name, cell, text, x0, y0, x1, y1, d):
    label(cell, text, (x0+x1)/2, (y0+y1)/2); meta[name]['pins'].append((text, d, (x0, y0, x1, y1)))

# ---- FILL ------------------------------------------------------------------------------------------------------
def fill(k):
    W = SITE_W*k
    new(f'FILL{k}' if k > 1 else 'FILL', W)
    spice.append(f".subckt {'FILL' if k==1 else f'FILL{k}'} vdd gnd\n.ends")
# ---- single-device 'half cell' building blocks ------------------------------------------------------------------
def mos(c, kind, x0, y0, y1, fingers, gx_pad=None):
    """fingers of one MOS between y0..y1 starting at active x0: S G D G S ... ; returns (src_x list, drn_x list, gate_x list, x_end)"""
    sel = 'nsel' if kind == 'n' else 'psel'
    pitch = 2*(CONT_GATE+CONT+CONT_GATE) - 2*0  # unused
    xs = x0 + ACT_ENC                      # first contact left edge  (active starts at x0)
    x = xs; srcs, drns, gates = [], [], []
    contacts = [(x, 'S')]; x += CONT
    for f in range(fingers):
        gx = x + CONT_GATE; gates.append(gx); x = gx + POLY_W
        cx = x + CONT_GATE; contacts.append((cx, 'D' if f % 2 == 0 else 'S')); x = cx + CONT
        if f < fingers-1: x += 0                                    # next gate follows after the contact gap
    # re-walk: contact gap between gates is CONT_GATE + CONT + CONT_GATE
    x_end = x + ACT_ENC
    box(c, 'active', x0, y0, x_end, y1)
    box(c, sel, x0-SEL_ENC, y0-SEL_ENC, x_end+SEL_ENC, y1+SEL_ENC)
    for cx, t in contacts:
        cuts(c, 'acon', cx, y0+ACT_ENC, cx+CONT, y1-ACT_ENC)
    for gx in gates:
        box(c, 'poly', gx, y0-GATE_EXT, gx+POLY_W, y1+GATE_EXT)
    return contacts, gates, x_end
def inv(fingers):
    name = f'INVX{fingers}'; nf = fingers
    W = SITE_W*(2 if fingers == 1 else 3)
    c = new(name, W)
    x0 = 0.4
    cn, gates, xe = mos(c, 'n', x0, N_Y0, N_Y1, fingers)
    cp, _, _ = mos(c, 'p', x0, P_Y0, P_Y1, fingers)
    # gates: horizontal poly bar + input pad (poly contact) at the left, inside the field between the devices
    py0, py1 = 7.8, 8.6
    box(c, 'poly', 0.4, py0, gates[-1]+POLY_W, py1)
    for gx in gates: box(c, 'poly', gx, N_Y0-GATE_EXT, gx+POLY_W, P_Y1+GATE_EXT)
    box(c, 'pcon', 0.6, py0+POLY_ENC, 0.6+CONT, py0+POLY_ENC+CONT)
    box(c, 'm1', 0.4, py0, 1.2, 9.0); pin(name, c, 'A', 0.4, py0, 1.2, 9.0, 'INPUT')
    # source straps (vdd / gnd) and drain bar
    for (cx, t) in cn:
        if t == 'S': box(c, 'm1', cx-ACT_ENC, 0.0, cx+CONT+ACT_ENC, N_Y1-ACT_ENC+0.2 - 0.0)
    for (cx, t) in cp:
        if t == 'S': box(c, 'm1', cx-ACT_ENC, P_Y0+ACT_ENC-0.2, cx+CONT+ACT_ENC, H)
    dxs = [cx for cx, t in cn if t == 'D']
    for cx in dxs: box(c, 'm1', cx-ACT_ENC, N_Y0, cx+CONT+ACT_ENC, P_Y1)
    cx = dxs[0]; pin(name, c, 'Y', cx-ACT_ENC, N_Y0, cx+CONT+ACT_ENC, P_Y1, 'OUTPUT')
    if len(dxs) > 1: raise SystemExit('multi-drain not supported')
    spice.append(f".subckt {name} A Y vdd gnd\nM0 Y A vdd vdd pfet w={4*fingers}u l=0.4u\nM1 Y A gnd gnd nfet w={2*fingers}u l=0.4u\n.ends")

# ---- generic diffusion strip (step 3): ordered items, series stacks and shared contacts ---------------------------
def strip(c, kind, y0, y1, items, x0=0.4, gg=None):
    """one diffusion strip y0..y1 from active x0. items = ordered ('c', net) contacts and ('g', net) gates.
    c->g and g->c spacing = CONT_GATE; g->g (series, NO contact, diffusion only) = 2*CONT_GATE+CONT (keeps the gate
    pitch identical to a contacted pitch so N and P gates line up). Returns (contacts [(x,net)], gates [(x,net)])."""
    sel = 'nsel' if kind == 'n' else 'psel'
    x = x0 + ACT_ENC; prev = None; cs, gs = [], []
    for it in items:
        k, net = it[0], it[1]
        if len(it) > 2: x += it[2]
        if prev == 'c' and k == 'g' or prev == 'g' and k == 'c': x += CONT_GATE
        elif prev == 'g' and k == 'g': x += 2*CONT_GATE + CONT if gg is None else gg
        elif prev == 'c' and k == 'c': raise SystemExit('two adjacent contacts')
        if k == 'c': cs.append((x, net)); x += CONT
        else:        gs.append((x, net)); x += POLY_W
        prev = k
    x_end = x + ACT_ENC
    box(c, 'active', x0, y0, x_end, y1); box(c, sel, x0-SEL_ENC, y0-SEL_ENC, x_end+SEL_ENC, y1+SEL_ENC)
    for cx, _ in cs: cuts(c, 'acon', cx, y0+ACT_ENC, cx+CONT, y1-ACT_ENC)
    return cs, gs
def cm1(c, cx, y0, y1): box(c, 'm1', cx-ACT_ENC, y0, cx+CONT+ACT_ENC, y1)      # m1 bar over a contact column
def gate_bar(c, gx, y0, y1): box(c, 'poly', gx, y0, gx+POLY_W, y1)
def nand2():
    name = 'NAND2X1'; W = 3*SITE_W; c = new(name, W)
    NY0, NY1, PY0, PY1 = 4.0, 8.0, 12.0, 16.0
    cn, gn = strip(c, 'n', NY0, NY1, [('c','gnd'), ('g','A'), ('g','B'), ('c','Y')])
    cp, gp = strip(c, 'p', PY0, PY1, [('c','vdd'), ('g','A'), ('c','Y'), ('g','B'), ('c','vdd')])
    assert [round(g[0],4) for g in gn] == [round(g[0],4) for g in gp]
    for gx, _ in gn: gate_bar(c, gx, NY0-GATE_EXT, PY1+GATE_EXT)
    cm1(c, cn[0][0], 0.0, NY1); cm1(c, cp[0][0], PY0, H); cm1(c, cp[2][0], PY0, H)       # gnd / vdd straps
    ycx = cp[1][0]; yn = cn[1][0]
    cm1(c, ycx, 10.4, PY1); box(c, 'm1', ycx-ACT_ENC, 10.4, yn+CONT+ACT_ENC, 11.0); cm1(c, yn, NY0, NY1); box(c, 'm1', yn, NY1, yn+CONT+ACT_ENC, 11.0)   # Y: P drain -> N drain
    pin(name, c, 'Y', ycx-ACT_ENC, PY0, ycx+CONT+ACT_ENC, PY1, 'OUTPUT')
    py0, py1 = 8.6, 9.4
    ax = gn[0][0]                                          # A pad: bump left of gate A
    box(c, 'poly', 0.4, py0, ax+POLY_W, py1); box(c, 'pcon', 0.6, py0+POLY_ENC, 0.6+CONT, py0+POLY_ENC+CONT)
    box(c, 'm1', 0.4, py0, 1.2, py1); pin(name, c, 'A', 0.4, py0, 1.2, py1, 'INPUT')
    bx = gn[1][0]                                          # B pad: bump left of gate B (clear of gate A by 2 L)
    box(c, 'poly', bx-0.6, py0, bx+POLY_W, py1); box(c, 'pcon', bx-0.4, py0+POLY_ENC, bx-0.4+CONT, py0+POLY_ENC+CONT)
    box(c, 'm1', bx-0.6, py0, bx+0.2, py1); pin(name, c, 'B', bx-0.6, py0, bx+0.2, py1, 'INPUT')
    spice.append(".subckt NAND2X1 A B Y vdd gnd\nM0 Y A vdd vdd pfet w=4u l=0.4u\nM1 Y B vdd vdd pfet w=4u l=0.4u\nM2 n1 A gnd gnd nfet w=4u l=0.4u\nM3 Y B n1 gnd nfet w=4u l=0.4u\n.ends")
def nor2():
    name = 'NOR2X1'; W = 3*SITE_W; c = new(name, W, well_y0=9.2)
    NY0, NY1, PY0, PY1 = 4.0, 6.0, 10.4, 18.4          # N3a: series PMOS 5.6 -> 8.0 design (8.4 -> 12 um), = OSU NOR2X1 P width
    cn, gn = strip(c, 'n', NY0, NY1, [('c','gnd'), ('g','A'), ('c','Y'), ('g','B'), ('c','gnd')])
    cp, gp = strip(c, 'p', PY0, PY1, [('c','vdd'), ('g','A'), ('g','B'), ('c','Y')])
    assert [round(g[0],4) for g in gn] == [round(g[0],4) for g in gp]
    for gx, _ in gn: gate_bar(c, gx, NY0-GATE_EXT, PY1+GATE_EXT)
    cm1(c, cn[0][0], 0.0, NY1); cm1(c, cn[2][0], 0.0, NY1); cm1(c, cp[0][0], PY0, H)
    yn, yp = cn[1][0], cp[1][0]
    cm1(c, yn, NY0, 8.8); box(c, 'm1', yn-ACT_ENC, 8.2, yp+CONT+ACT_ENC, 8.8); cm1(c, yp, 8.2, PY1)           # Y: N drain -> P drain
    pin(name, c, 'Y', yp-ACT_ENC, PY0, yp+CONT+ACT_ENC, PY1, 'OUTPUT')
    py0, py1 = 6.6, 7.4
    ax = gn[0][0]
    box(c, 'poly', 0.4, py0, ax+POLY_W, py1); box(c, 'pcon', 0.6, py0+POLY_ENC, 0.6+CONT, py0+POLY_ENC+CONT)
    box(c, 'm1', 0.4, py0, 1.2, py1); pin(name, c, 'A', 0.4, py0, 1.2, py1, 'INPUT')
    bx = gn[1][0]                                          # B pad: bump right of gate B
    box(c, 'poly', bx, py0, bx+1.2, py1); box(c, 'pcon', bx+0.6, py0+POLY_ENC, bx+0.6+CONT, py0+POLY_ENC+CONT)
    box(c, 'm1', bx+0.4, py0, bx+1.2, py1); pin(name, c, 'B', bx+0.4, py0, bx+1.2, py1, 'INPUT')
    spice.append(".subckt NOR2X1 A B Y vdd gnd\nM0 n1 A vdd vdd pfet w=8u l=0.4u\nM1 Y B n1 vdd pfet w=8u l=0.4u\nM2 Y A gnd gnd nfet w=2u l=0.4u\nM3 Y B gnd gnd nfet w=2u l=0.4u\n.ends")
def aoi21():
    name = 'AOI21X1'; W = 4*SITE_W; c = new(name, W, well_y0=9.2)
    NY0, NY1, PY0, PY1 = 4.0, 8.0, 12.6, 17.2
    cn, gn = strip(c, 'n', NY0, NY1, [('c','gnd'), ('g','A'), ('g','B'), ('c','Y'), ('g','C'), ('c','gnd')])
    cp, gp = strip(c, 'p', PY0, PY1, [('c','n1'), ('g','A'), ('c','vdd'), ('g','B'), ('c','n1'), ('g','C'), ('c','Y')])
    assert [round(g[0],4) for g in gn] == [round(g[0],4) for g in gp]
    for gx, _ in gn: gate_bar(c, gx, NY0-GATE_EXT, PY1+GATE_EXT)
    cm1(c, cn[0][0], 0.0, NY1); cm1(c, cn[2][0], 0.0, NY1); cm1(c, cp[1][0], PY0, H)          # gnd, gnd, vdd straps
    yn, yp = cn[1][0], cp[3][0]
    cm1(c, yn, NY0, NY1); box(c, 'm1', yn+0.0, NY1, yn+0.6, 10.6)                              # Y: N drain up
    box(c, 'm1', yn, 10.0, yp+CONT+ACT_ENC, 10.6); cm1(c, yp, 10.0, PY1)                       # Y: bar to P drain column
    pin(name, c, 'Y', yp-ACT_ENC, PY0, yp+CONT+ACT_ENC, PY1, 'OUTPUT')
    n0, n1 = cp[0][0], cp[2][0]                                                                # internal PMOS node n1: m1 jumper
    cm1(c, n0, 11.2, PY1); cm1(c, n1, 11.2, PY1); box(c, 'm1', n0-ACT_ENC, 11.2, n1+CONT+ACT_ENC, 11.8)
    py0, py1 = 8.6, 9.4
    ax = gn[0][0]
    box(c, 'poly', 0.4, py0, ax+POLY_W, py1); box(c, 'pcon', 0.6, py0+POLY_ENC, 0.6+CONT, py0+POLY_ENC+CONT)
    box(c, 'm1', 0.4, py0, 1.2, py1); pin(name, c, 'A', 0.4, py0, 1.2, py1, 'INPUT')
    bx = gn[1][0]
    box(c, 'poly', bx-0.6, py0, bx+POLY_W, py1); box(c, 'pcon', bx-0.4, py0+POLY_ENC, bx-0.4+CONT, py0+POLY_ENC+CONT)
    box(c, 'm1', bx-0.6, py0, bx+0.2, py1); pin(name, c, 'B', bx-0.6, py0, bx+0.2, py1, 'INPUT')
    cx_ = gn[2][0]                                          # C pad: bump right of gate C
    box(c, 'poly', cx_, py0, cx_+1.2, py1); box(c, 'pcon', cx_+0.6, py0+POLY_ENC, cx_+0.6+CONT, py0+POLY_ENC+CONT)
    box(c, 'm1', cx_+0.4, py0, cx_+1.2, py1); pin(name, c, 'C', cx_+0.4, py0, cx_+1.2, py1, 'INPUT')
    spice.append(".subckt AOI21X1 A B C Y vdd gnd\nM0 n1 A vdd vdd pfet w=4.6u l=0.4u\nM1 n1 B vdd vdd pfet w=4.6u l=0.4u\nM2 Y C n1 vdd pfet w=4.6u l=0.4u\nM3 n2 A gnd gnd nfet w=4u l=0.4u\nM4 Y B n2 gnd nfet w=4u l=0.4u\nM5 Y C gnd gnd nfet w=4u l=0.4u\n.ends")

def mux2(nm=False):
    """MUX2X1: Y = !(S ? A : B).  N gates B,Sb,S,A  P gates B,S,Sb,A  (Y between gates 2,3); poly space is 3 L (0.6).
    S crossing: poly jog (P-g2 stub down, bar, N-g3).  Sb crossing: metal2 jumper (also carries the S-bar inverter output)."""
    name = 'MUX2X1'; W = 8*SITE_W; c = new(name, W, well_y0=9.2)
    NY0, NY1, PY0, PY1 = 3.2, 7.2, 10.4, 18.4
    cn, gn = strip(c, 'n', NY0, NY1, [('c','gnd'), ('g','B'), ('g','Sb',0.2), ('c','Y'), ('g','S'), ('g','A',0.2), ('c','gnd')])
    cp, gp = strip(c, 'p', PY0, PY1, [('c','vdd'), ('g','B'), ('g','S',0.2), ('c','Y'), ('g','Sb'), ('g','A',0.2), ('c','vdd')])
    assert [round(g[0],4) for g in gn] == [round(g[0],4) for g in gp]
    g1, g2, g3, g4 = [g[0] for g in gn]
    ci, gi = strip(c, 'n', NY0, NY0+2.0, [('c','gnd'), ('g','S'), ('c','Sb')], x0=8.6)
    cj, gj = strip(c, 'p', PY1-4.0, PY1, [('c','vdd'), ('g','S'), ('c','Sb')], x0=8.6)
    gate_bar(c, g1, NY0-GATE_EXT, PY1+GATE_EXT); gate_bar(c, g4, NY0-GATE_EXT, PY1+GATE_EXT)
    gate_bar(c, g2, 1.4, 7.6); gate_bar(c, g2, 8.2, PY1+GATE_EXT)
    gate_bar(c, g3, 1.4, 8.6); gate_bar(c, g3, 9.2, PY1+GATE_EXT)
    box(c, 'poly', g2, 8.2, g3+POLY_W, 8.6)
    gx5 = gi[0][0]; gate_bar(c, gx5, NY0-GATE_EXT, PY1+GATE_EXT)
    cm1(c, cn[0][0], 0.0, NY1); cm1(c, cn[2][0], 0.0, NY1)
    cm1(c, cp[0][0], PY0, H); cm1(c, cp[2][0], PY0, H)
    cm1(c, ci[0][0], 0.0, NY0+2.0); cm1(c, cj[0][0], PY1-4.0, H)
    yx = cn[1][0]; box(c, 'm1', yx-ACT_ENC, NY0, yx+CONT+ACT_ENC, PY1)
    pin(name, c, 'Y', yx-ACT_ENC, 10.4, yx+CONT+ACT_ENC, 16.4, 'OUTPUT')
    def pcon(x, y): box(c, 'pcon', x, y, x+CONT, y+CONT)
    def via(x, y): box(c, 'v1', x, y, x+CONT, y+CONT)
    box(c, 'poly', 0.4, 8.8, g1+POLY_W, 9.6); pcon(0.6, 9.0); box(c, 'm1', 0.4, 8.8, 1.2, 9.6); pin(name, c, 'B', 0.4, 8.8, 1.2, 9.6, 'INPUT')
    box(c, 'poly', g4, 8.8, g4+1.2, 9.6); pcon(g4+0.6, 9.0); box(c, 'm1', g4+0.4, 8.8, g4+1.2, 9.6); pin(name, c, 'A', g4+0.4, 8.8, g4+1.2, 9.6, 'INPUT')
    box(c, 'poly', g2-0.8, 9.2, g2+POLY_W, 10.0); pcon(g2-0.6, 9.4); box(c, 'm1', g2-0.8, 9.2, g2, 12.3)
    pin(name, c, 'S', g2-0.8, 9.2, g2, 10.4, 'INPUT'); via(g2-0.6, 11.7)
    box(c, 'poly', gx5-0.8, 8.8, gx5+POLY_W, 9.6); pcon(gx5-0.6, 9.0); box(c, 'm1', gx5-0.8, 8.8, gx5, 12.3); via(gx5-0.6, 11.7)
    ox = ci[1][0]; box(c, 'm1', ox-ACT_ENC, NY0, ox+CONT+ACT_ENC, PY1); via(ox, 10.3)
    box(c, 'poly', g2-0.8, 1.4, g2+POLY_W, 2.2); gate_bar(c, g2, 1.4, 3.0); pcon(g2-0.6, 1.6); box(c, 'm1', g2-0.8, 1.4, yx+CONT+ACT_ENC, 2.2); via(yx, 1.6)
    box(c, 'poly', g3, 9.2, g4-0.6, 10.0); pcon(g4-1.2, 9.4); box(c, 'm1', g4-1.4, 9.2, g4-0.6, 10.9); via(g4-1.2, 10.3)
    r = [(yx-ACT_ENC, 1.4, yx+CONT+ACT_ENC, 10.9), (yx-ACT_ENC, 10.1, ox+CONT+ACT_ENC, 10.9), (g2-0.8, 11.5, gx5, 12.3)]
    for rr in r: box(c, 'm2', *rr)
    obs[name] = r
    spice.append(".subckt MUX2X1 A B S Y vdd gnd\nM0 sb S vdd vdd pfet w=4u l=0.4u\nM1 n17 B vdd vdd pfet w=8u l=0.4u\nM2 Y S n17 vdd pfet w=8u l=0.4u\nM3 n30 sb Y vdd pfet w=8u l=0.4u\nM4 vdd A n30 vdd pfet w=8u l=0.4u\nM5 gnd S sb gnd nfet w=2u l=0.4u\nM6 n10 B gnd gnd nfet w=4u l=0.4u\nM7 Y sb n10 gnd nfet w=4u l=0.4u\nM8 n30n S Y gnd nfet w=4u l=0.4u\nM9 gnd A n30n gnd nfet w=4u l=0.4u\n.ends")


def onpad(c, gx, y0, name=None, label_pin=None, d='INPUT', x_l=-0.2, x_r=0.6):
    """poly pad on the gate column: poly+m1 x gx+x_l..gx+x_r, y y0..y0+0.8, pcon centred; optional pin"""
    box(c, 'poly', gx+x_l, y0, gx+x_r, y0+0.8); box(c, 'pcon', gx, y0+0.2, gx+CONT, y0+0.6); box(c, 'm1', gx+x_l, y0, gx+x_r, y0+0.8)
    if label_pin: pin(name, c, label_pin, gx+x_l, y0, gx+x_r, y0+0.8, d)
def nand3():
    name = 'NAND3X1'; c = new(name, (5 if EXY > 0.3 else 4)*SITE_W, well_y0=9.2)
    NY0, NY1, PY0, PY1 = 2.0, 8.0, 12.0, 16.0
    cn, gn = strip(c, 'n', NY0, NY1, [('c','gnd'), ('g','A'), ('g','B'), ('g','C'), ('c','Y', EXY)])
    cp, gp = strip(c, 'p', PY0, PY1, [('c','vdd'), ('g','A'), ('c','Y'), ('g','B'), ('c','vdd'), ('g','C'), ('c','Y', EXY)])
    assert [round(g[0],4) for g in gn] == [round(g[0],4) for g in gp]
    for gx, _ in gn: gate_bar(c, gx, NY0-GATE_EXT, PY1+GATE_EXT)
    cm1(c, cn[0][0], 0.0, NY1); cm1(c, cp[0][0], PY0, H); cm1(c, cp[2][0], PY0, H)
    ym, yl = cp[1][0], cp[3][0]
    cm1(c, ym, 10.8, PY1); box(c, 'm1', ym-ACT_ENC, 10.8, yl+CONT+ACT_ENC, 11.4); cm1(c, yl, NY0, PY1)
    pin(name, c, 'Y', yl-ACT_ENC, PY0, yl+CONT+ACT_ENC, PY1, 'OUTPUT')
    PYD = 9.4
    box(c, 'poly', 0.4, PYD, gn[0][0]+POLY_W, PYD+0.8); box(c, 'pcon', 0.6, PYD+0.2, 0.6+CONT, PYD+0.6)
    box(c, 'm1', 0.4, PYD, 1.2, PYD+0.8); pin(name, c, 'A', 0.4, PYD, 1.2, PYD+0.8, 'INPUT')
    onpad(c, gn[1][0], PYD, name, 'B'); onpad(c, gn[2][0], PYD, name, 'C')
    spice.append(".subckt NAND3X1 A B C Y vdd gnd\nM0 Y A vdd vdd pfet w=4u l=0.4u\nM1 Y B vdd vdd pfet w=4u l=0.4u\nM2 Y C vdd vdd pfet w=4u l=0.4u\nM3 n1 A gnd gnd nfet w=6u l=0.4u\nM4 n2 B n1 gnd nfet w=6u l=0.4u\nM5 Y C n2 gnd nfet w=6u l=0.4u\n.ends")
EXY = float(os.environ.get('EXY', 0.6))

def oai21():
    name = 'OAI21X1'; c = new(name, 5*SITE_W, well_y0=9.2)
    NY, PY = 3.2, 18.4
    N = [('c','Y',None,0), ('g','C',4,0.6), ('c','n2',None,0), ('g','A',4,0), ('c','gnd',None,0), ('g','B',4,0), ('c','n2',None,0)]
    P = [('c','Y',None,0), ('g','C',4,0.6), ('c','vdd',None,0), ('g','A',8,0), ('g','B',8,0), ('c','Y',None,0)]
    cn, gn, _ = dstrip(c, 'n', N, 0.4, NY); cp, gp, _ = dstrip(c, 'p', P, 0.4, PY, clip={'vdd': 12.2})
    assert [round(g[0],4) for g in gn] == [round(g[0],4) for g in gp]
    for a, b in zip(gn, gp): gate_bar(c, a[0], a[2]-GATE_EXT, b[3]+GATE_EXT)
    x0, x1, x2, x3 = [v[0] for v in cn]; yr = cp[-1][0]
    cm1(c, x0, NY, PY)                                                         # Y: left column N drain .. P drain
    pin(name, c, 'Y', x0-ACT_ENC, 14.4, x0+CONT+ACT_ENC, PY, 'OUTPUT')
    box(c, 'm1', x0-ACT_ENC, 10.8, yr+CONT+ACT_ENC, 11.4); cm1(c, yr, 10.4, PY)   # Y: bar to right P drain
    cm1(c, x2, 0.0, NY+4.0)                                                    # gnd
    cm1(c, cp[1][0], 12.0, H)                                                  # vdd
    cm1(c, x1, NY, 8.4); cm1(c, x3, NY, 8.4); box(c, 'm1', x1-ACT_ENC, 7.8, x3+CONT+ACT_ENC, 8.4)   # n2 jumper
    PYD = 9.0
    for g in gn: onpad(c, g[0], PYD, name, g[1])
    spice.append(".subckt OAI21X1 A B C Y vdd gnd\nM0 n1 A vdd vdd pfet w=8u l=0.4u\nM1 Y B n1 vdd pfet w=8u l=0.4u\nM2 vdd C Y vdd pfet w=4u l=0.4u\nM3 gnd A n2 gnd nfet w=4u l=0.4u\nM4 n2 B gnd gnd nfet w=4u l=0.4u\nM5 Y C n2 gnd nfet w=4u l=0.4u\n.ends")

def nor3():
    name = 'NOR3X1'; c = new(name, 5*SITE_W, well_y0=9.2)
    NY, PY = 4.0, 18.4
    N = [('c','gnd',None,0), ('g','A',2,0), ('c','Y',None,0), ('g','B',2,0), ('c','gnd',None,0), ('g','C',2,0), ('c','Y',None,0.6)]
    P = [('c','vdd',None,0), ('g','A',8,0), ('g','B',8,0), ('g','C',8,0), ('c','Y',None,0.6)]
    cn, gn, _ = dstrip(c, 'n', N, 0.4, NY); cp, gp, _ = dstrip(c, 'p', P, 0.4, PY, clip={'vdd': 12.2})
    assert [round(g[0],4) for g in gn] == [round(g[0],4) for g in gp]
    for a, b in zip(gn, gp): gate_bar(c, a[0], a[2]-GATE_EXT, b[3]+GATE_EXT)
    g0, y1c, g1, y2c = cn[0][0], cn[1][0], cn[2][0], cn[3][0]; yp = cp[1][0]
    cm1(c, g0, 0.0, 6.0); cm1(c, g1, 0.0, 6.0); cm1(c, cp[0][0], 12.0, H)       # gnd, gnd, vdd
    cm1(c, y1c, NY, 8.8); cm1(c, y2c, NY, 6.0); box(c, 'm1', y1c-ACT_ENC, 8.2, yp+CONT+ACT_ENC, 8.8)   # Y: N drains
    cm1(c, yp, 8.2, PY); box(c, 'm1', y2c-ACT_ENC, 4.0, y2c+CONT+ACT_ENC, 8.8)
    pin(name, c, 'Y', yp-ACT_ENC, 10.4, yp+CONT+ACT_ENC, PY, 'OUTPUT')
    for g in gn: onpad(c, g[0], 9.4, name, g[1])
    spice.append(".subckt NOR3X1 A B C Y vdd gnd\nM0 n1 A vdd vdd pfet w=8u l=0.4u\nM1 n2 B n1 vdd pfet w=8u l=0.4u\nM2 Y C n2 vdd pfet w=8u l=0.4u\nM3 Y A gnd gnd nfet w=2u l=0.4u\nM4 Y B gnd gnd nfet w=2u l=0.4u\nM5 Y C gnd gnd nfet w=2u l=0.4u\n.ends")

def bufx2():
    # n3c compaction: gate-A input pad moved BELOW the first-stage NMOS (poly pad + m1 at y 1.2..2.0, left of the gnd strap), so the first
    # stage drain diffusion loses its 0.6 L routing gap (drain 1.5 um instead of 2.4 um); gate-n pad shifted left over the gnd/vdd column
    # (poly 0.6 from gate A), output contact gap 0.6 -> 0.2.  Internal node n: smaller drain junctions (~ -40 %), same m1 bar.
    name = 'BUFX2'; c = new(name, 4*SITE_W, well_y0=9.2)
    NY, PY = 3.2, 18.4
    N = [('c','n',None,0), ('g','A',2,0), ('c','gnd',None,0), ('g','n',4,0), ('c','Y',None,0.2)]
    P = [('c','n',None,0), ('g','A',4,0), ('c','vdd',None,0), ('g','n',8,0), ('c','Y',None,0.2)]
    cn, gn, _ = dstrip(c, 'n', N, 0.4, NY, clip_hi={'gnd': 5.6}); cp, gp, _ = dstrip(c, 'p', P, 0.4, PY, clip={'vdd': 12.2})
    assert [round(g[0],4) for g in gn] == [round(g[0],4) for g in gp]
    for a, b in zip(gn, gp): gate_bar(c, a[0], a[2]-GATE_EXT, b[3]+GATE_EXT)
    xn, xg, xy = cn[0][0], cn[1][0], cn[2][0]
    cm1(c, xn, NY, PY); cm1(c, xg, 0.0, 5.4); cm1(c, cp[1][0], 12.0, H); cm1(c, xy, NY, PY)
    pin(name, c, 'Y', xy-ACT_ENC, 10.4, xy+CONT+ACT_ENC, PY, 'OUTPUT')
    ga = gn[0][0]                                                  # input pad below the NMOS: poly pad [ga-0.8, ga], contact + m1
    box(c, 'poly', ga-0.8, 1.2, ga+POLY_W, 2.0); box(c, 'poly', ga, 1.9, ga+POLY_W, gn[0][2]-GATE_EXT+0.1)
    box(c, 'pcon', ga-0.6, 1.4, ga-0.2, 1.8); box(c, 'm1', ga-0.8, 1.2, ga, 2.0); pin(name, c, 'A', ga-0.8, 1.2, ga, 2.0, 'INPUT')
    gb = gn[1][0]                                                  # stage-2 gate pad shifted left (net n)
    box(c, 'poly', gb-0.6, 9.0, gb+POLY_W, 9.8); box(c, 'pcon', gb-0.4, 9.2, gb, 9.6); box(c, 'm1', gb-0.6, 9.0, gb+0.2, 9.8)
    box(c, 'm1', xn-ACT_ENC, 9.0, gb+0.2, 9.8)                     # n -> gate of output inverter
    spice.append(".subckt BUFX2 A Y vdd gnd\nM0 n A vdd vdd pfet w=4u l=0.4u\nM1 Y n vdd vdd pfet w=8u l=0.4u\nM2 n A gnd gnd nfet w=2u l=0.4u\nM3 Y n gnd gnd nfet w=4u l=0.4u\n.ends")

# ---- DFFPOSX1 (work in progress, behind DFF=1) ----------------------------------------------------------------------
def dstrip(c, kind, items, x0, yref, clip=None, clip_hi=None):
    """strip with per-gate widths. items ('c',net) / ('g',net,W). kind n: bottom-aligned at yref; p: top-aligned at yref.
    contact height = max of adjacent gate widths; returns contacts [(x,net,y0,y1)], gates [(x,net,y0,y1)], x_end"""
    sel = 'nsel' if kind == 'n' else 'psel'
    def yr(w): return (yref, yref+w) if kind == 'n' else (yref-w, yref)
    x = x0 + ACT_ENC; prev = None; cs, gs = [], []; seq = []
    for i, it in enumerate(items):
        k = it[0]
        if prev == 'c' and k == 'g' or prev == 'g' and k == 'c': x += CONT_GATE
        elif prev == 'g' and k == 'g': x += 2*CONT_GATE + CONT
        if len(it) > 3: x += it[3]
        if k == 'c':
            nb = [items[j][2] for j in (i-1, i+1) if 0 <= j < len(items) and items[j][0] == 'g']
            y0, y1 = yr(max(nb)); cs.append((x, it[1], y0, y1)); seq.append((x, x+CONT, y0, y1)); x += CONT
        else:
            y0, y1 = yr(it[2]); gs.append((x, it[1], y0, y1)); seq.append((x, x+POLY_W, y0, y1)); x += POLY_W
        prev = k
    x_end = x + ACT_ENC
    # active: item boxes + gaps (gap height = gate height for c/g, min for g/g) + end caps
    box(c, 'active', x0, seq[0][2], x0+ACT_ENC, seq[0][3]); box(c, 'active', x, seq[-1][2], x_end, seq[-1][3])
    for i, (a0, a1, y0, y1) in enumerate(seq):
        box(c, 'active', a0-(ACT_ENC if items[i][0]=='c' else 0), y0, a1+(ACT_ENC if items[i][0]=='c' else 0), y1)
        if i+1 < len(seq):
            b0, b1, z0, z1 = seq[i+1]
            if items[i][0] == 'g' and items[i+1][0] == 'g': gy = (max(y0, z0), min(y1, z1))
            else: gy = (y0, y1) if items[i][0] == 'g' else (z0, z1)
            box(c, 'active', a1, gy[0], b0, gy[1])
    ys = [s[2] for s in seq]+[s[3] for s in seq]
    box(c, 'psel' if kind == 'p' else 'nsel', x0-SEL_ENC, min(ys)-SEL_ENC, x_end+SEL_ENC, max(ys)+SEL_ENC)
    for cx, nt, y0, y1 in cs: cuts(c, 'acon', cx, max(y0+ACT_ENC, (clip or {}).get(nt, -9)), cx+CONT, min(y1-ACT_ENC, (clip_hi or {}).get(nt, 99)))
    return cs, gs, x_end
def dff(variant='a'):
    """DFFPOSX1 (variant a: OSU sizes, mi inverter at the right end) / DFFPOSX1_S (small CLK inverter, same routing).
    Routing: gate pads + m1 verticals + 8 m2 trunks (see rpt/dff_plan.md)."""
    small = variant == 's'; name = 'DFFPOSX1_S' if small else 'DFFPOSX1'; NY, PY = 3.2, 18.4
    EX = 0.6
    aw, ap = (2, 4) if small else (4, 8)
    def g(n, w, ex=EX): return ('g', n, w, ex)
    def cc(n, ex=EX): return ('c', n, None, ex)
    E = [0, .6, .6, 0, 0, .6, .6, 0, 0, 0, 0, .6, .6, 0, .6, .6, .6]    # extra x before each item of chain 1 (see dff_plan.md)
    if os.environ.get('DFF_E'): E = [float(v) for v in os.environ['DFF_E'].split(',')]
    N1 = [cc('cb', 0), g('CLK', aw), cc('gnd'), g('D', 2), g('cb', 2), cc('m'), g('CLK', 2), g('mi', 2), cc('gnd'), g('mi', 2), g('CLK', 2), cc('s'), g('cb', 2), g('Q', 2), cc('gnd'), g('s', 4), cc('Q')]
    P1 = [cc('cb', 0), g('CLK', ap), cc('vdd'), g('D', 4), g('CLK', 4), cc('m'), g('cb', 4), g('mi', 4), cc('vdd'), g('mi', 4), g('cb', 4), cc('s'), g('CLK', 2), g('Q', 2), cc('vdd'), g('s', 8), cc('Q')]
    N1 = [it[:3] + (e,) for it, e in zip(N1, E)]; P1 = [it[:3] + (e,) for it, e in zip(P1, E)]
    EB = float(os.environ.get('DFF_EB', 0.6))
    N2 = [cc('mi', 0), g('m', 2, EB), cc('gnd')]; P2 = [cc('mi', 0), g('m', 4, EB), cc('vdd')]
    tmp = ly.create_cell('tmp_dff'); _, _, xe1 = dstrip(tmp, 'n', N1, 0.4, NY)
    x2 = xe1 + 3*L; _, _, xe2 = dstrip(tmp, 'n', N2, x2, NY); ly.delete_cell(tmp.cell_index())
    W = (int((xe2+0.4)/SITE_W - 1e-9) + 1)*SITE_W
    c = new(name, W, well_y0=9.2)
    cn1, gn1, _ = dstrip(c, 'n', N1, 0.4, NY); cp1, gp1, _ = dstrip(c, 'p', P1, 0.4, PY)
    cn2, gn2, _ = dstrip(c, 'n', N2, x2, NY); cp2, gp2, _ = dstrip(c, 'p', P2, x2, PY)
    cn, cp, gn, gp = cn1+cn2, cp1+cp2, gn1+gn2, gp1+gp2
    for (cx, net, y0, y1) in cn:
        if net == 'gnd': box(c, 'm1', cx-ACT_ENC, 0.0, cx+CONT+ACT_ENC, y1)
    for (cx, net, y0, y1) in cp:
        if net == 'vdd': box(c, 'm1', cx-ACT_ENC, y0, cx+CONT+ACT_ENC, H)
    bars = {}                                                       # through nets: N and P contact in the same column
    for (a, b) in zip(cn, cp):
        if a[1] == b[1] and a[1] not in ('gnd', 'vdd') and abs(a[0]-b[0]) < 1e-6: bars[a[1]] = a[0]
    # tracks (m2 centre y)
    T = dict(Q=1.6, cb_lo=6.5, CLK_lo=7.9, m=9.3, mi=10.7, cb_hi=12.1, CLK_hi=13.6, s=17.8)   # n3c: cb/m/mi/CLK_lo tracks moved 0.1 (V1.5 via1-contact, fp5.drc:47)
    def padpoly(gx, yc): box(c, 'poly', gx-0.2, yc-0.4, gx+0.6, yc+0.4); box(c, 'pcon', gx, yc-0.2, gx+CONT, yc+0.2); box(c, 'm1', gx-0.2, yc-0.4, gx+0.6, yc+0.4)
    def via(x, yc): box(c, 'v1', x, yc-0.2, x+CONT, yc+0.2); box(c, 'm1', x-0.2, yc-0.4, x+0.6, yc+0.4)
    def m1v(gx, y0, y1): box(c, 'm1', gx-0.2, y0, gx+0.6, y1)
    G = [x[0] for x in gn]                                          # column x: 0 A,1 D,2..3 cb/CLK,4 mi,5 mi,6,7,8 Q,9 s,10 m
    for i, (a, b) in enumerate(zip(gn, gp)):
        gx = a[0]
        if a[1] == b[1]: box(c, 'poly', gx, a[2]-GATE_EXT, gx+POLY_W, b[3]+GATE_EXT)
        else:
            nl = T['cb_lo'] if a[1] == 'cb' else T['CLK_lo']; ph = T['CLK_hi'] if b[1] == 'CLK' else T['cb_hi']
            box(c, 'poly', gx, a[2]-GATE_EXT, gx+POLY_W, nl+0.4); box(c, 'poly', gx, ph-0.4, gx+POLY_W, b[3]+GATE_EXT)
            padpoly(gx, nl); via(gx, nl); padpoly(gx, ph); via(gx, ph)
    # shared columns
    padpoly(G[0], 9.0); m1v(G[0], 7.6, 14.0); via(G[0], T['CLK_lo']); via(G[0], T['CLK_hi'])
    padpoly(G[1], 9.0)
    for i in (4, 5): padpoly(G[i], T['mi']); via(G[i], T['mi'])
    padpoly(G[8], 9.0); m1v(G[8], 1.2, 9.4); via(G[8], T['Q'])
    padpoly(G[9], 9.0); m1v(G[9], 8.6, 18.2); via(G[9], T['s'])
    padpoly(G[10], T['m']); via(G[10], T['m'])
    # bars
    cbx, mx, sx, qx, mix = bars['cb'], bars['m'], bars['s'], bars['Q'], bars['mi']
    for net, x in bars.items():
        y0 = 1.2 if net == 'Q' else min(v[2] for v in cn if v[0] == x); y1 = max(v[3] for v in cp if v[0] == x) if net != 's' else 18.4
        box(c, 'm1', x-ACT_ENC, y0, x+CONT+ACT_ENC, y1)
    via(cbx, T['cb_lo']); via(cbx, T['cb_hi']); via(mx, T['m']); via(sx, T['s']); via(qx, T['Q']); via(mix, T['mi'])
    # m2 trunks
    tr = {'cb_lo': (cbx, G[7]), 'CLK_lo': (G[0], G[6]), 'm': (mx, G[10]), 'mi': (G[4], mix), 'cb_hi': (cbx, G[6]), 'CLK_hi': (G[0], G[7]), 'Q': (G[8], qx), 's': (sx, G[9])}
    rects = []
    for k, (xa, xb) in tr.items():
        lo, hi = min(xa, xb), max(xa, xb); r = (lo-0.2, T[k]-0.4, hi+0.6, T[k]+0.4); box(c, 'm2', *r); rects.append(r)
    obs[name] = rects
    # lefchk: D pad raised to y 9.8 so a V1 can sit at y 9.4 clear (0.6) of the CLK metal2 trunk at 7.6-8.4
    box(c, 'm1', G[1]-0.2, 8.6, G[1]+0.6, 9.8)
    pin(name, c, 'CLK', G[0]-0.2, 7.6, G[0]+0.6, 10.0, 'INPUT'); pin(name, c, 'D', G[1]-0.2, 8.6, G[1]+0.6, 9.8, 'INPUT')
    pin(name, c, 'Q', qx-ACT_ENC, 7.6, qx+CONT+ACT_ENC, 16.4, 'OUTPUT')
    sp = DFF_SPICE.replace('DFFPOSX1', name)
    if small: sp = sp.replace('M0 vdd CLK cb vdd pfet w=8u', 'M0 vdd CLK cb vdd pfet w=4u').replace('M10 gnd CLK cb gnd nfet w=4u', 'M10 gnd CLK cb gnd nfet w=2u')
    spice.append(sp)
DFF_SPICE = """.subckt DFFPOSX1 CLK D Q vdd gnd
M0 vdd CLK cb vdd pfet w=8u l=0.4u
M1 a17 D vdd vdd pfet w=4u l=0.4u
M2 m CLK a17 vdd pfet w=4u l=0.4u
M3 a31 cb m vdd pfet w=4u l=0.4u
M4 vdd mi a31 vdd pfet w=4u l=0.4u
M5 mi m vdd vdd pfet w=4u l=0.4u
M6 a61 mi vdd vdd pfet w=4u l=0.4u
M7 s cb a61 vdd pfet w=4u l=0.4u
M8 a76 CLK s vdd pfet w=2u l=0.4u
M9 vdd Q a76 vdd pfet w=2u l=0.4u
M10 gnd CLK cb gnd nfet w=4u l=0.4u
M11 Q s vdd vdd pfet w=8u l=0.4u
M12 b17 D gnd gnd nfet w=2u l=0.4u
M13 m cb b17 gnd nfet w=2u l=0.4u
M14 b31 CLK m gnd nfet w=2u l=0.4u
M15 gnd mi b31 gnd nfet w=2u l=0.4u
M16 mi m gnd gnd nfet w=2u l=0.4u
M17 b61 mi gnd gnd nfet w=2u l=0.4u
M18 s CLK b61 gnd nfet w=2u l=0.4u
M19 b76 cb s gnd nfet w=2u l=0.4u
M20 gnd Q b76 gnd nfet w=2u l=0.4u
M21 Q s gnd gnd nfet w=4u l=0.4u
.ends"""
def compose(name, parts, W, wires, pins, spice_txt):
    """cell built from instances of existing cells (parts = [(cellname, x)]), joined by m2 trunks.
    wires = {net: [(rect_name, (cx, cy))...]} done by the caller below; here: parts + generic helpers"""
    c = ly.create_cell(name); meta[name] = dict(W=W, pins=[])
    for cn, x in parts:
        c.insert(pya.DCellInstArray(ly.cell(cn).cell_index(), pya.DTrans(pya.DTrans.R0, pya.DVector(x, 0))))
    box(c, 'm1', 0, -RAIL/2, W, RAIL/2); box(c, 'm1', 0, H-RAIL/2, W, H+RAIL/2)   # top-level rails tie the instance rails
    return c
def pinc(name, cn, x, pn):
    """centre of pin pn of cell cn placed at x"""
    for t, d, r in meta[cn]['pins']:
        if t == pn: return ((r[0]+r[2])/2+x, (r[1]+r[3])/2), (r[0]+x, r[1], r[2]+x, r[3])
def m2via(c, name, x, y):
    box(c, 'v1', x-0.2, y-0.2, x+0.2, y+0.2); return (x-0.4, y-0.4, x+0.4, y+0.4)
def m2rect(c, name, r):
    box(c, 'm2', *r); obs.setdefault(name, []).append(r)
def xor2(xnor=False):
    name = 'XNOR2X1' if xnor else 'XOR2X1'; XN, XA = 0.0, meta['NOR2X1']['W']; XI = XA+meta['AOI21X1']['W']
    c = compose(name, [('NOR2X1', XN), ('AOI21X1', XA)] + ([('INVX1', XI)] if xnor else []), XI+(meta['INVX1']['W'] if xnor else 0), None, None, None)
    na, ra = pinc(name, 'NOR2X1', XN, 'A'); nb, rb = pinc(name, 'NOR2X1', XN, 'B'); ny, ry = pinc(name, 'NOR2X1', XN, 'Y')
    aa, _ = pinc(name, 'AOI21X1', XA, 'A'); ab, _ = pinc(name, 'AOI21X1', XA, 'B'); ac, _ = pinc(name, 'AOI21X1', XA, 'C'); ayc, ayr = pinc(name, 'AOI21X1', XA, 'Y')
    ny = (ny[0], 13.0)
    def stubv(x, y0, y1): m2rect(c, name, (x-0.4, min(y0, y1)-0.4, x+0.4, max(y0, y1)+0.4))
    def trunk(y, x0, x1): m2rect(c, name, (min(x0, x1)-0.4, y-0.4, max(x0, x1)+0.4, y+0.4))
    for (x, y) in (na, nb, ny, aa, ab, ac): m2via(c, name, x, y)
    YA, YB, YN = 9.0, 7.0, 13.0
    stubv(na[0], na[1], YA); trunk(YA, na[0], aa[0]); stubv(aa[0], aa[1], YA)                  # A
    trunk(YB, nb[0], ab[0]); stubv(nb[0], nb[1], YB); stubv(ab[0], ab[1], YB)                  # B
    trunk(YN, ny[0], ac[0]); stubv(ny[0], ny[1], YN); stubv(ac[0], ac[1], YN)                  # n -> C
    pin(name, c, 'A', *ra, 'INPUT'); pin(name, c, 'B', *rb, 'INPUT')
    if not xnor:
        pin(name, c, 'Y', *ayr, 'OUTPUT')
        spice.append(".subckt XOR2X1 A B Y vdd gnd\nX0 A B n vdd gnd NOR2X1\nX1 A B n Y vdd gnd AOI21X1\n.ends")
    else:       # XNOR2 = XOR2 followed by INVX1 (12 transistors); xor node -> INV.A over metal2
        ia, _ = pinc(name, 'INVX1', XI, 'A'); iy, iyr = pinc(name, 'INVX1', XI, 'Y')
        yv = (ayc[0], 15.0); m2via(c, name, *yv); m2via(c, name, *ia)
        trunk(15.0, yv[0], ia[0]); stubv(ia[0], ia[1], 15.0)
        pin(name, c, 'Y', *iyr, 'OUTPUT')
        spice.append(".subckt XNOR2X1 A B Y vdd gnd\nX0 A B n vdd gnd NOR2X1\nX1 A B x vdd gnd AOI21X1\n".replace('X1 A B x vdd gnd', 'X1 A B n x vdd gnd')+"X2 x Y vdd gnd INVX1\n.ends")

# ---- ties ---------------------------------------------------------------------------------------------------------
def tie(high):
    name = 'TIEHI' if high else 'TIELO'; W = 2*SITE_W
    c = new(name, W)
    kind, y0, y1 = ('p', 14.0, 16.0) if high else ('n', N_Y0, N_Y1)
    cs, gates, xe = mos(c, kind, 0.4, y0, y1, 1)
    gx = gates[0]
    (sx, _), (dx, _) = cs
    # source strap to its rail, drain pin
    if high: box(c, 'm1', sx-ACT_ENC, y0+ACT_ENC-0.2, sx+CONT+ACT_ENC, H)
    else:    box(c, 'm1', sx-ACT_ENC, 0.0, sx+CONT+ACT_ENC, y1-ACT_ENC+0.2)
    box(c, 'm1', dx-ACT_ENC, y0, dx+CONT+ACT_ENC, y1); pin(name, c, 'Y', dx-ACT_ENC, y0, dx+CONT+ACT_ENC, y1, 'OUTPUT')
    # gate runs through the field to a poly contact next to the opposite rail (PMOS gate->gnd, NMOS gate->vdd)
    if high:
        pc0, pc1 = 1.2, 2.0; box(c, 'poly', gx, pc0, gx+POLY_W, y1+GATE_EXT); box(c, 'poly', gx-0.2, pc0, gx+POLY_W+0.2, pc1)
        box(c, 'pcon', gx, pc0+POLY_ENC, gx+CONT, pc0+POLY_ENC+CONT); box(c, 'm1', gx-0.2, 0.0, gx+POLY_W+0.2+0.0, pc1+0.2)
    else:
        pc0, pc1 = H-2.0, H-1.2; box(c, 'poly', gx, y0-GATE_EXT, gx+POLY_W, pc1); box(c, 'poly', gx-0.2, pc0, gx+POLY_W+0.2, pc1)
        box(c, 'pcon', gx, pc0+POLY_ENC, gx+CONT, pc0+POLY_ENC+CONT); box(c, 'm1', gx-0.2, pc0-0.2, gx+POLY_W+0.2, H)
    if high: spice.append(f".subckt {name} Y vdd gnd\nM0 Y gnd vdd vdd pfet w=2u l=0.4u\n.ends")
    else:    spice.append(f".subckt {name} Y vdd gnd\nM0 Y vdd gnd gnd nfet w=2u l=0.4u\n.ends")

# ---- DFFRX1: DFFPOSX1 core without the mi / Q inverters + NOR2(m,rst)->mi, NOR2(rst,s)->Q, INVX1(RN)->rst (P5) -------------
def dffr():
    name = 'DFFRX1'; NY, PY = 3.2, 18.4; EX = 0.6; aw, ap = 4, 8
    def g(n, w, ex=EX): return ('g', n, w, ex)
    def cc(n, ex=EX): return ('c', n, None, ex)
    E = [0, .6, .6, 0, 0, .6, .6, 0, 0, 0, 0, .6, .6, 0, .6]
    N1 = [cc('cb', 0), g('CLK', aw), cc('gnd'), g('D', 2), g('cb', 2), cc('m'), g('CLK', 2), g('mi', 2), cc('gnd'), g('mi', 2), g('CLK', 2), cc('s'), g('cb', 2), g('Q', 2), cc('gnd')]
    P1 = [cc('cb', 0), g('CLK', ap), cc('vdd'), g('D', 4), g('CLK', 4), cc('m'), g('cb', 4), g('mi', 4), cc('vdd'), g('mi', 4), g('cb', 4), cc('s'), g('CLK', 2), g('Q', 2), cc('vdd')]
    N1 = [it[:3] + (e,) for it, e in zip(N1, E)]; P1 = [it[:3] + (e,) for it, e in zip(P1, E)]
    tmp = ly.create_cell('tmp_dffr'); _, _, xe1 = dstrip(tmp, 'n', N1, 0.4, NY); ly.delete_cell(tmp.cell_index())
    WC = (int((xe1+0.4)/SITE_W - 1e-9) + 1)*SITE_W
    WI, WN = meta['INVX1']['W'], meta['NOR2X1']['W']; xI = WC; x0 = xI+WI; x1 = x0+WN; WT = x1+WN
    c = new(name, WC, well_y0=9.2)
    cn, gn, _ = dstrip(c, 'n', N1, 0.4, NY); cp, gp, _ = dstrip(c, 'p', P1, 0.4, PY)
    for (cx, net, y0, y1) in cn:
        if net == 'gnd': box(c, 'm1', cx-ACT_ENC, 0.0, cx+CONT+ACT_ENC, y1)
    for (cx, net, y0, y1) in cp:
        if net == 'vdd': box(c, 'm1', cx-ACT_ENC, y0, cx+CONT+ACT_ENC, H)
    bars = {}
    for (a, b) in zip(cn, cp):
        if a[1] == b[1] and a[1] not in ('gnd', 'vdd') and abs(a[0]-b[0]) < 1e-6: bars[a[1]] = a[0]
    T = dict(Q=1.6, cb_lo=6.4, CLK_lo=8.0, m=9.4, mi=10.8, cb_hi=12.2, CLK_hi=13.6, s=17.8, rst=15.0)
    def padpoly(gx, yc): box(c, 'poly', gx-0.2, yc-0.4, gx+0.6, yc+0.4); box(c, 'pcon', gx, yc-0.2, gx+CONT, yc+0.2); box(c, 'm1', gx-0.2, yc-0.4, gx+0.6, yc+0.4)
    def via(x, yc): box(c, 'v1', x, yc-0.2, x+CONT, yc+0.2); box(c, 'm1', x-0.2, yc-0.4, x+0.6, yc+0.4)
    def m1v(gx, y0, y1): box(c, 'm1', gx-0.2, y0, gx+0.6, y1)
    G = [x[0] for x in gn]
    for i, (a, b) in enumerate(zip(gn, gp)):
        gx = a[0]
        if a[1] == b[1]: box(c, 'poly', gx, a[2]-GATE_EXT, gx+POLY_W, b[3]+GATE_EXT)
        else:
            nl = T['cb_lo'] if a[1] == 'cb' else T['CLK_lo']; ph = T['CLK_hi'] if b[1] == 'CLK' else T['cb_hi']
            box(c, 'poly', gx, a[2]-GATE_EXT, gx+POLY_W, nl+0.4); box(c, 'poly', gx, ph-0.4, gx+POLY_W, b[3]+GATE_EXT)
            padpoly(gx, nl); via(gx, nl); padpoly(gx, ph); via(gx, ph)
    padpoly(G[0], 9.0); m1v(G[0], 7.6, 14.0); via(G[0], T['CLK_lo']); via(G[0], T['CLK_hi'])
    padpoly(G[1], 9.0)
    for i in (4, 5): padpoly(G[i], T['mi']); via(G[i], T['mi'])
    padpoly(G[8], 9.0); m1v(G[8], 1.2, 9.4); via(G[8], T['Q'])
    cbx, mx, sx = bars['cb'], bars['m'], bars['s']
    for net, x in bars.items():
        y0 = min(v[2] for v in cn if v[0] == x); y1 = max(v[3] for v in cp if v[0] == x) if net != 's' else 18.4
        box(c, 'm1', x-ACT_ENC, y0, x+CONT+ACT_ENC, y1)
    via(cbx, T['cb_lo']); via(cbx, T['cb_hi']); via(mx, T['m']); via(sx, T['s'])
    for xi, cn_ in ((xI, 'INVX1'), (x0, 'NOR2X1'), (x1, 'NOR2X1')):
        c.insert(pya.DCellInstArray(ly.cell(cn_).cell_index(), pya.DTrans(pya.DTrans.R0, pya.DVector(xi, 0))))
    box(c, 'm1', WC, -RAIL/2, WT, RAIL/2); box(c, 'm1', WC, H-RAIL/2, WT, H+RAIL/2)
    # pin vias: INV.Y (rst), NORmi A=m B=rst Y=mi, NORQ A=rst B=s Y=Q
    ivy = (xI+2.4, 13.0)
    pv = dict(m=(x0+0.8, 7.0), rst_b=(x0+3.8, 7.0), mi=(x0+2.4, 5.0), rst_a=(x1+0.8, 7.0), s=(x1+3.8, 7.0), Q=(x1+2.4, 5.0))
    for p in [ivy] + list(pv.values()): m2via(c, name, *p)
    def st(x, ya, yb): m2rect(c, name, (x-0.4, min(ya, yb)-0.4, x+0.4, max(ya, yb)+0.4))
    def tk(y, xa, xb): m2rect(c, name, (min(xa, xb)-0.4, y-0.4, max(xa, xb)+0.4, y+0.4))
    def trunk_ext(k, xa, xb, ya, yb): box(c, 'm2', xa, T[k]-0.4, xb, yb)    # unused
    # core trunks (as in DFFPOSX1) + extensions to the new gate pins
    for k, xa, xb in (('cb_lo', cbx, G[7]), ('CLK_lo', G[0], G[6]), ('cb_hi', cbx, G[6]), ('CLK_hi', G[0], G[7])):
        lo, hi = min(xa, xb), max(xa, xb); m2rect(c, name, (lo-0.2, T[k]-0.4, hi+0.6, T[k]+0.4))
    tk(T['m'], mx+0.2, pv['m'][0]); st(pv['m'][0], pv['m'][1], T['m'])
    m2rect(c, name, (G[4]-0.2, T['mi']-0.4, pv['mi'][0]+0.4, T['mi']+0.4)); st(pv['mi'][0], pv['mi'][1], T['mi'])
    tk(T['s'], sx+0.2, pv['s'][0]); st(pv['s'][0], pv['s'][1], T['s'])
    m2rect(c, name, (G[8]-0.2, T['Q']-0.4, pv['Q'][0]+0.4, T['Q']+0.4)); st(pv['Q'][0], pv['Q'][1], T['Q'])
    st(ivy[0], ivy[1], T['rst']); tk(T['rst'], ivy[0], pv['rst_a'][0]); st(pv['rst_b'][0], pv['rst_b'][1], T['rst']); st(pv['rst_a'][0], pv['rst_a'][1], T['rst'])
    box(c, 'm1', G[1]-0.2, 8.6, G[1]+0.6, 9.8)
    meta[name]['W'] = WT
    pin(name, c, 'CLK', G[0]-0.2, 7.6, G[0]+0.6, 10.0, 'INPUT'); pin(name, c, 'D', G[1]-0.2, 8.6, G[1]+0.6, 9.8, 'INPUT')
    pin(name, c, 'RN', xI+0.4, 7.8, xI+1.2, 9.0, 'INPUT'); pin(name, c, 'Q', x1+2.0, 4.0, x1+2.8, 8.2, 'OUTPUT')
    sp = DFF_SPICE.replace('DFFPOSX1', name).replace('CLK D Q vdd gnd', 'CLK D RN Q vdd gnd')
    sp = '\n'.join(l for l in sp.split('\n') if not l.startswith(('M5 ', 'M16 ', 'M11 ', 'M21 ')))
    sp = sp.replace('.ends', 'X0 m rst mi vdd gnd NOR2X1\nX1 rst s Q vdd gnd NOR2X1\nX2 RN rst vdd gnd INVX1\n.ends')
    spice.append(sp)

for k in (1, 2): fill(k)
tie(True); tie(False); inv(1); inv(2); nand2(); nor2(); bufx2()
if ALL: nand3(); nor3(); oai21(); aoi21(); mux2()
if ALL: xor2(); xor2(True)
NC = os.environ.get('NCELLS', '').split(',')
if ALL: dff('a'); dff('s'); dffr()
if not ALL and 'DFFPOSX1' in NC: dff('a')
CLK_N1 = float(os.environ.get('CLK_N1', 2)); CLK_P1 = float(os.environ.get('CLK_P1', 6.4))
# ---- drive-strength variants (2026-12-24): INVX4/X8, BUFX4/X8, NAND2X2, NOR2X2, CLKBUFX2/X4 ------------------------------------
def _width(N, x0=0.4):
    tmp = ly.create_cell('tmp_w'); _, _, xe = dstrip(tmp, 'n', N, x0, 3.2); ly.delete_cell(tmp.cell_index())
    return (int((xe+0.4)/SITE_W - 1e-9) + 1)*SITE_W
def inv_t(f):
    """INVX4 (f=2) / INVX8 (f=4): tall fingers N 4 u / P 8 u (BUFX2 output-stage geometry), f fingers, gates joined by a poly bar, drains by m1."""
    name = f'INVX{2*f}'
    N = [('c','gnd',None,0)]; P = [('c','vdd',None,0)]
    for i in range(f):
        N += [('g','A',4,0), ('c','Y' if i % 2 == 0 else 'gnd',None,0)]; P += [('g','A',8,0), ('c','Y' if i % 2 == 0 else 'vdd',None,0)]
    c = new(name, _width(N), well_y0=9.2)
    NY, PY = 3.2, 18.4
    cn, gn, _ = dstrip(c, 'n', N, 0.4, NY, clip_hi={'gnd': 5.6}); cp, gp, _ = dstrip(c, 'p', P, 0.4, PY, clip={'vdd': 12.2})
    assert [round(g[0],4) for g in gn] == [round(g[0],4) for g in gp]
    for a, b in zip(gn, gp): gate_bar(c, a[0], a[2]-GATE_EXT, b[3]+GATE_EXT)
    box(c, 'poly', 0.4, 9.0, gn[-1][0]+POLY_W, 9.8); box(c, 'pcon', 0.6, 9.2, 0.6+CONT, 9.6)
    box(c, 'm1', 0.4, 9.0, 1.2, 9.8); pin(name, c, 'A', 0.4, 9.0, 1.2, 9.8, 'INPUT')
    ys = []
    for (cx, net, y0, y1) in cn:
        if net == 'gnd': cm1(c, cx, 0.0, 5.4)
        elif net == 'Y': cm1(c, cx, NY, PY); ys.append(cx)
    for (cx, net, y0, y1) in cp:
        if net == 'vdd': cm1(c, cx, 12.0, H)
    if len(ys) > 1: box(c, 'm1', ys[0]-ACT_ENC, 10.4, ys[-1]+CONT+ACT_ENC, 11.0)
    pin(name, c, 'Y', ys[0]-ACT_ENC, 10.4, ys[0]+CONT+ACT_ENC, PY, 'OUTPUT')
    spice.append(f".subckt {name} A Y vdd gnd\nM0 Y A vdd vdd pfet w={8*f}u l=0.4u\nM1 Y A gnd gnd nfet w={4*f}u l=0.4u\n.ends")

def buf_t(name, f2, n1, p1, n2, p2):
    """two-stage buffer: stage 1 = one finger N n1 / P p1 (A -> n), stage 2 = f2 fingers N n2 / P p2 each (n -> Y); BUFX2 conventions."""
    N = [('c','n',None,0), ('g','A',n1,0.6), ('c','gnd',None,0)]; P = [('c','n',None,0), ('g','A',p1,0.6), ('c','vdd',None,0)]
    for i in range(f2):
        N += [('g','n',n2,0), ('c','Y' if i % 2 == 0 else 'gnd',None,0.6 if i == 0 else 0)]
        P += [('g','n',p2,0), ('c','Y' if i % 2 == 0 else 'vdd',None,0.6 if i == 0 else 0)]
    c = new(name, _width(N), well_y0=9.2)
    NY, PY = 3.2, 18.4
    cn, gn, _ = dstrip(c, 'n', N, 0.4, NY, clip_hi={'gnd': 5.6}); cp, gp, _ = dstrip(c, 'p', P, 0.4, PY, clip={'vdd': 12.2})
    assert [round(g[0],4) for g in gn] == [round(g[0],4) for g in gp]
    for a, b in zip(gn, gp): gate_bar(c, a[0], a[2]-GATE_EXT, b[3]+GATE_EXT)
    xn = cn[0][0]; cm1(c, xn, NY, PY)
    ys = []
    for (cx, net, y0, y1) in cn:
        if net == 'gnd': cm1(c, cx, 0.0, 5.4)
        elif net == 'Y': cm1(c, cx, NY, PY); ys.append(cx)
    for (cx, net, y0, y1) in cp:
        if net == 'vdd': cm1(c, cx, 12.0, H)
    pin(name, c, 'Y', ys[0]-ACT_ENC, 10.4, ys[0]+CONT+ACT_ENC, PY, 'OUTPUT')
    onpad(c, gn[0][0], 7.4, name, 'A')
    g1 = gn[1][0]; gl = gn[-1][0]
    onpad(c, g1, 9.0); box(c, 'm1', xn-ACT_ENC, 9.0, g1+0.6, 9.8)
    if f2 > 1: box(c, 'poly', g1, 9.0, gl+POLY_W, 9.8)
    if len(ys) > 1: box(c, 'm1', ys[0]-ACT_ENC, 10.4, ys[-1]+CONT+ACT_ENC, 11.0)
    spice.append(f".subckt {name} A Y vdd gnd\nM0 n A vdd vdd pfet w={p1}u l=0.4u\nM1 Y n vdd vdd pfet w={round(p2*f2,3)}u l=0.4u\nM2 n A gnd gnd nfet w={n1}u l=0.4u\nM3 Y n gnd gnd nfet w={round(n2*f2,3)}u l=0.4u\n.ends")

def _m2_a_bar(c, name, xl, xr, yv, ytop, ybot_m1, ym2):
    """pin A on two poly columns: m1 pads (x xl / xr = pad m1 left edge, 0.8 wide) joined by a metal2 bar over the cell; via at yv"""
    for x in (xl, xr):
        box(c, 'm1', x, ybot_m1, x+0.8, ytop); m2via(c, name, x+0.4, ym2)
    r = (xl, ym2-0.4, xr+0.8, ym2+0.4); m2rect(c, name, r)
def nand2x2():
    name = 'NAND2X2'; NY0, NY1, PY0, PY1 = 4.0, 8.0, 12.0, 16.0
    N = [('c','gnd'), ('g','A'), ('g','B'), ('c','Y'), ('g','B'), ('g','A'), ('c','gnd')]
    P = [('c','vdd'), ('g','A'), ('c','Y'), ('g','B'), ('c','vdd'), ('g','B'), ('c','Y'), ('g','A'), ('c','vdd')]
    tmp = ly.create_cell('tmp_w'); cs_, _ = strip(tmp, 'n', NY0, NY1, N); ly.delete_cell(tmp.cell_index())
    c = new(name, (int((cs_[-1][0]+CONT+ACT_ENC+0.4)/SITE_W - 1e-9) + 1)*SITE_W)
    cn, gn = strip(c, 'n', NY0, NY1, N); cp, gp = strip(c, 'p', PY0, PY1, P)
    assert [round(g[0],4) for g in gn] == [round(g[0],4) for g in gp]
    for gx, _ in gn: gate_bar(c, gx, NY0-GATE_EXT, PY1+GATE_EXT)
    cm1(c, cn[0][0], 0.0, NY1); cm1(c, cn[2][0], 0.0, NY1)
    for k in (0, 2, 4): cm1(c, cp[k][0], PY0, H)
    yl, yr, yn = cp[1][0], cp[3][0], cn[1][0]
    cm1(c, yl, 10.4, PY1); cm1(c, yr, 10.4, PY1); box(c, 'm1', yl-ACT_ENC, 10.4, yr+CONT+ACT_ENC, 11.0)
    cm1(c, yn, NY0, NY1); box(c, 'm1', yn, NY1, yn+CONT+ACT_ENC, 11.0)
    pin(name, c, 'Y', yl-ACT_ENC, PY0, yl+CONT+ACT_ENC, PY1, 'OUTPUT')
    a1, b1, b2, a2 = [g[0] for g in gn]
    py0, py1 = 8.6, 9.4
    # A: left pad (poly bar to gate A1) and right bump on A2, m1 pads extended up to a metal2 bar at y 10.4
    box(c, 'poly', 0.4, py0, a1+POLY_W, py1); box(c, 'pcon', 0.6, py0+POLY_ENC, 0.6+CONT, py0+POLY_ENC+CONT)
    box(c, 'poly', a2, py0, a2+1.2, py1); box(c, 'pcon', a2+0.6, py0+POLY_ENC, a2+0.6+CONT, py0+POLY_ENC+CONT)
    _m2_a_bar(c, name, 0.4, a2+0.4, None, 10.8, 8.6, 10.4)
    pin(name, c, 'A', 0.4, py0, 1.2, 10.8, 'INPUT')
    # B: bump left of B1, poly bar B1..B2 under the Y column
    box(c, 'poly', b1-0.6, py0, b2+POLY_W, py1); box(c, 'pcon', b1-0.4, py0+POLY_ENC, b1-0.4+CONT, py0+POLY_ENC+CONT)
    box(c, 'm1', b1-0.6, py0, b1+0.2, py1); pin(name, c, 'B', b1-0.6, py0, b1+0.2, py1, 'INPUT')
    spice.append(".subckt NAND2X2 A B Y vdd gnd\nM0 Y A vdd vdd pfet w=8u l=0.4u\nM1 Y B vdd vdd pfet w=8u l=0.4u\nM2 n1 A gnd gnd nfet w=4u l=0.4u\nM3 Y B n1 gnd nfet w=4u l=0.4u\nM4 n2 A gnd gnd nfet w=4u l=0.4u\nM5 Y B n2 gnd nfet w=4u l=0.4u\n.ends")
def nor2x2():
    name = 'NOR2X2'; NY0, NY1, PY0, PY1 = 4.0, 6.0, 10.4, 16.0
    N = [('c','gnd'), ('g','A'), ('c','Y'), ('g','B'), ('c','gnd'), ('g','B'), ('c','Y'), ('g','A'), ('c','gnd')]
    P = [('c','vdd'), ('g','A'), ('g','B'), ('c','Y'), ('g','B'), ('g','A'), ('c','vdd')]
    tmp = ly.create_cell('tmp_w'); cs_, _ = strip(tmp, 'n', NY0, NY1, N); ly.delete_cell(tmp.cell_index())
    c = new(name, (int((cs_[-1][0]+CONT+ACT_ENC+0.4)/SITE_W - 1e-9) + 1)*SITE_W, well_y0=9.2)
    cn, gn = strip(c, 'n', NY0, NY1, N); cp, gp = strip(c, 'p', PY0, PY1, P)
    assert [round(g[0],4) for g in gn] == [round(g[0],4) for g in gp]
    for gx, _ in gn: gate_bar(c, gx, NY0-GATE_EXT, PY1+GATE_EXT)
    for k in (0, 2, 4): cm1(c, cn[k][0], 0.0, NY1)
    cm1(c, cp[0][0], PY0, H); cm1(c, cp[2][0], PY0, H)
    yl, yr, yp = cn[1][0], cn[3][0], cp[1][0]
    cm1(c, yl, NY0, 8.8); cm1(c, yr, NY0, 8.8); box(c, 'm1', yl-ACT_ENC, 8.2, yr+CONT+ACT_ENC, 8.8); cm1(c, yp, 8.2, PY1)
    pin(name, c, 'Y', yp-ACT_ENC, PY0, yp+CONT+ACT_ENC, PY1, 'OUTPUT')
    a1, b1, b2, a2 = [g[0] for g in gn]
    py0, py1 = 6.6, 7.4
    # A: left pad on A1, right bump on A2; m1 pads up to y 8.2.., metal2 bar at y 9.4 (over the Y bar, clear of B)
    box(c, 'poly', 0.4, py0, a1+POLY_W, py1); box(c, 'pcon', 0.6, py0+POLY_ENC, 0.6+CONT, py0+POLY_ENC+CONT)
    box(c, 'poly', a2, py0, a2+1.2, py1); box(c, 'pcon', a2+0.6, py0+POLY_ENC, a2+0.6+CONT, py0+POLY_ENC+CONT)
    _m2_a_bar(c, name, 0.4, a2+0.4, None, 9.8, 6.6, 9.4)
    pin(name, c, 'A', 0.4, py0, 1.2, 9.8, 'INPUT')
    # B: poly bar B1..B2 over the middle gnd contact column, pad in the gap
    gm = cn[2][0]
    box(c, 'poly', b1, py0, b2+POLY_W, py1); box(c, 'pcon', gm, py0+POLY_ENC, gm+CONT, py0+POLY_ENC+CONT)
    box(c, 'm1', gm-ACT_ENC, py0, gm+CONT+ACT_ENC, py1); pin(name, c, 'B', gm-ACT_ENC, py0, gm+CONT+ACT_ENC, py1, 'INPUT')
    spice.append(".subckt NOR2X2 A B Y vdd gnd\nM0 n1 A vdd vdd pfet w=5.6u l=0.4u\nM1 Y B n1 vdd pfet w=5.6u l=0.4u\nM4 n2 A vdd vdd pfet w=5.6u l=0.4u\nM5 Y B n2 vdd pfet w=5.6u l=0.4u\nM2 Y A gnd gnd nfet w=4u l=0.4u\nM3 Y B gnd gnd nfet w=4u l=0.4u\n.ends")
if ALL: inv_t(2); inv_t(4)
if ALL: buf_t('BUFX4', 2, 2, 4, 4, 8); buf_t('BUFX8', 4, 4, 8, 4, 8)
if ALL: nand2x2(); nor2x2()
if ALL: buf_t('CLKBUFX2', 2, CLK_N1, CLK_P1, 2, 5.6); buf_t('CLKBUFX4', 4, CLK_N1, CLK_P1, 2, 5.6)

# ==== 2026-12-24 L-batch: AND2X1 OR2X1 AOI22X1 OAI22X1 (L1) =====================================================================
def padL(c, gx, y0, name=None, p=None):
    """poly pad left of gate gx: poly gx-0.6..gx+0.4, pcon at gx-0.4, m1 gx-0.6..gx+0.2, height 0.8 (as NAND2X1 B)"""
    box(c, 'poly', gx-0.6, y0, gx+POLY_W, y0+0.8); box(c, 'pcon', gx-0.4, y0+0.2, gx, y0+0.6); box(c, 'm1', gx-0.6, y0, gx+0.2, y0+0.8)
    if p: pin(name, c, p, gx-0.6, y0, gx+0.2, y0+0.8, 'INPUT')
def padR(c, gx, y0, name=None, p=None):
    """poly pad right of gate gx: poly gx..gx+1.2, pcon at gx+0.6, m1 gx+0.4..gx+1.2 (as NOR2X1 B)"""
    box(c, 'poly', gx, y0, gx+1.2, y0+0.8); box(c, 'pcon', gx+0.6, y0+0.2, gx+1.0, y0+0.6); box(c, 'm1', gx+0.4, y0, gx+1.2, y0+0.8)
    if p: pin(name, c, p, gx+0.4, y0, gx+1.2, y0+0.8, 'INPUT')
def and_or(is_and):
    """AND2X1 = NAND2X1 + INVX1 / OR2X1 = NOR2X1 + INVX1, abutted, gate output -> INVX1.A over one metal2 trunk"""
    name = 'AND2X1' if is_and else 'OR2X1'; g = 'NAND2X1' if is_and else 'NOR2X1'; XI = meta[g]['W']
    c = compose(name, [(g, 0.0), ('INVX1', XI)], XI+meta['INVX1']['W'], None, None, None)
    ya, ra = pinc(name, g, 0.0, 'A'); yb, rb = pinc(name, g, 0.0, 'B'); gy, gr = pinc(name, g, 0.0, 'Y'); ia, _ = pinc(name, 'INVX1', XI, 'A'); iy, iyr = pinc(name, 'INVX1', XI, 'Y')
    gv = (gy[0], 14.0); iv = (ia[0], 8.4)
    m2via(c, name, *gv); m2via(c, name, *iv)
    YT = 14.0
    m2rect(c, name, (gv[0]-0.4, YT-0.4, iv[0]+0.4, YT+0.4)); m2rect(c, name, (iv[0]-0.4, iv[1]-0.4, iv[0]+0.4, YT+0.4))
    pin(name, c, 'A', *ra, 'INPUT'); pin(name, c, 'B', *rb, 'INPUT'); pin(name, c, 'Y', *iyr, 'OUTPUT')
    spice.append(f".subckt {name} A B Y vdd gnd\nX0 A B n vdd gnd {g}\nX1 n Y vdd gnd INVX1\n.ends")
def aoi22():
    """AOI22X1: Y = !(A B + C D).  One diffusion strip each, gates A B C D.  N: gnd A B Y C D gnd (series pairs); P: n A vdd B n C Y D n (n joined by a metal2 jumper).
    Y: N drain column goes up between gates B and C (0.4 extra gap) to a metal1 bar under the PMOS row that meets the P Y column."""
    name = 'AOI22X1'; c = new(name, 6*SITE_W, well_y0=9.2)
    NY0, NY1, PY0, PY1 = 4.0, 8.0, 11.2, 17.6
    cn, gn = strip(c, 'n', NY0, NY1, [('c','gnd'), ('g','A'), ('g','B'), ('c','Y',0.4), ('g','C'), ('g','D',0.4), ('c','gnd')])
    cp, gp = strip(c, 'p', PY0, PY1, [('c','n'), ('g','A'), ('c','vdd'), ('g','B'), ('c','n',0.4), ('g','C'), ('c','Y'), ('g','D',0.4), ('c','n')])
    assert [round(g[0],4) for g in gn] == [round(g[0],4) for g in gp]
    for gx, _ in gn: gate_bar(c, gx, NY0-GATE_EXT, PY1+GATE_EXT)
    cm1(c, cn[0][0], 0.0, NY1); cm1(c, cn[2][0], 0.0, NY1); cm1(c, cp[1][0], PY0, H)
    yn, yp = cn[1][0], cp[3][0]
    cm1(c, yn, NY0, 10.6); box(c, 'm1', yn-ACT_ENC, 10.0, yp+CONT+ACT_ENC, 10.6); cm1(c, yp, 10.0, PY1)
    pin(name, c, 'Y', yp-ACT_ENC, PY0, yp+CONT+ACT_ENC, PY1, 'OUTPUT')
    ns = [cp[0][0], cp[2][0], cp[4][0]]
    for x in ns: cm1(c, x, PY0, PY1)
    r = (ns[0]-ACT_ENC, 14.6, ns[2]+CONT+ACT_ENC, 15.4)
    for x in ns: m2via(c, name, x+0.2, 15.0)
    m2rect(c, name, r)
    a, b, cc_, d = [g[0] for g in gn]
    padL(c, a, 8.6, name, 'A'); padL(c, b, 8.6, name, 'B'); padR(c, cc_, 8.6, name, 'C'); padR(c, d, 8.6, name, 'D')
    spice.append(".subckt AOI22X1 A B C D Y vdd gnd\nM0 n A vdd vdd pfet w=6.4u l=0.4u\nM1 n B vdd vdd pfet w=6.4u l=0.4u\nM2 Y C n vdd pfet w=6.4u l=0.4u\nM3 Y D n vdd pfet w=6.4u l=0.4u\n"
                 "M4 na A gnd gnd nfet w=4u l=0.4u\nM5 Y B na gnd nfet w=4u l=0.4u\nM6 Y C nc gnd nfet w=4u l=0.4u\nM7 nc D gnd gnd nfet w=4u l=0.4u\n.ends")
def oai22():
    """OAI22X1: Y = !((A+B)(C+D)).  N: n A gnd B n C Y D n (n joined by a metal2 jumper); P: vdd A B Y C D vdd.
    P Y column runs down between gates B and C (0.4 extra gap) to a metal1 bar above the NMOS row that meets the N Y column."""
    name = 'OAI22X1'; c = new(name, 6*SITE_W, well_y0=9.2)
    NY0, NY1, PY0, PY1 = 3.2, 7.2, 10.4, 16.0
    cn, gn = strip(c, 'n', NY0, NY1, [('c','n'), ('g','A'), ('c','gnd'), ('g','B'), ('c','n',0.4), ('g','C'), ('c','Y'), ('g','D',0.4), ('c','n')])
    cp, gp = strip(c, 'p', PY0, PY1, [('c','vdd'), ('g','A'), ('g','B'), ('c','Y',0.4), ('g','C'), ('g','D',0.4), ('c','vdd')])
    assert [round(g[0],4) for g in gn] == [round(g[0],4) for g in gp]
    for gx, _ in gn: gate_bar(c, gx, NY0-GATE_EXT, PY1+GATE_EXT)
    cm1(c, cp[0][0], PY0, H); cm1(c, cp[2][0], PY0, H); cm1(c, cn[1][0], 0.0, NY1)
    yn, yp = cn[3][0], cp[1][0]
    cm1(c, yp, 7.8, PY1); box(c, 'm1', yp-ACT_ENC, 7.8, yn+CONT+ACT_ENC, 8.4); cm1(c, yn, NY0, 8.4)
    pin(name, c, 'Y', yp-ACT_ENC, PY0, yp+CONT+ACT_ENC, PY1, 'OUTPUT')
    ns = [cn[0][0], cn[2][0], cn[4][0]]
    for x in ns: cm1(c, x, NY0, NY1)
    r = (ns[0]-ACT_ENC, 5.2, ns[2]+CONT+ACT_ENC, 6.0)
    for x in ns: m2via(c, name, x+0.2, 5.6)
    m2rect(c, name, r)
    a, b, cc_, d = [g[0] for g in gn]
    padL(c, a, 9.0, name, 'A'); padL(c, b, 9.0, name, 'B'); padR(c, cc_, 9.0, name, 'D'); padR(c, d, 9.0, name, 'C')  # P chain is vdd-A-B-Y-C'-D'-vdd (C' next to Y): schematic has C next to vdd, so the 4th pad is C, the 3rd is D (fixed 2026-12-24 LVS diag)
    spice.append(".subckt OAI22X1 A B C D Y vdd gnd\nM0 n1 A vdd vdd pfet w=5.6u l=0.4u\nM1 Y B n1 vdd pfet w=5.6u l=0.4u\nM2 n2 C vdd vdd pfet w=5.6u l=0.4u\nM3 Y D n2 vdd pfet w=5.6u l=0.4u\n"
                 "M4 n A gnd gnd nfet w=4u l=0.4u\nM5 n B gnd gnd nfet w=4u l=0.4u\nM6 Y C n gnd nfet w=4u l=0.4u\nM7 Y D n gnd nfet w=4u l=0.4u\n.ends")
if ALL: and_or(True); and_or(False); aoi22(); oai22()

# ==== L2: DFFSX1 (async active-low set) and LATCHX1 (positive-level D latch) ==================================================
def dffs():
    """DFFSX1 = DFFRX1 core (no mi / Q inverters) + NAND2X1(m, SN) -> mi + NAND2X1(s, SN) -> Q.  SN=0 forces mi=1 (master keeper: m=0) and Q=1 (slave keeper: s=0):
    Q=1 for SN=0 in every CLK/D state; both forcing gates are plain inverters of m / s while SN=1, so no static contention. No RN-style inverter is needed (SN is active low)."""
    name = 'DFFSX1'; NY, PY = 3.2, 18.4; EX = 0.6; aw, ap = 4, 8
    def g(n, w, ex=EX): return ('g', n, w, ex)
    def cc(n, ex=EX): return ('c', n, None, ex)
    E = [0, .6, .6, 0, 0, .6, .6, 0, 0, 0, 0, .6, .6, 0, .6]
    N1 = [cc('cb', 0), g('CLK', aw), cc('gnd'), g('D', 2), g('cb', 2), cc('m'), g('CLK', 2), g('mi', 2), cc('gnd'), g('mi', 2), g('CLK', 2), cc('s'), g('cb', 2), g('Q', 2), cc('gnd')]
    P1 = [cc('cb', 0), g('CLK', ap), cc('vdd'), g('D', 4), g('CLK', 4), cc('m'), g('cb', 4), g('mi', 4), cc('vdd'), g('mi', 4), g('cb', 4), cc('s'), g('CLK', 2), g('Q', 2), cc('vdd')]
    N1 = [it[:3] + (e,) for it, e in zip(N1, E)]; P1 = [it[:3] + (e,) for it, e in zip(P1, E)]
    tmp = ly.create_cell('tmp_dffs'); _, _, xe1 = dstrip(tmp, 'n', N1, 0.4, NY); ly.delete_cell(tmp.cell_index())
    WC = (int((xe1+0.4)/SITE_W - 1e-9) + 1)*SITE_W
    WN = meta['NAND2X1']['W']; x0 = WC; x1 = x0+WN; WT = x1+WN
    c = new(name, WC, well_y0=9.2)
    cn, gn, _ = dstrip(c, 'n', N1, 0.4, NY); cp, gp, _ = dstrip(c, 'p', P1, 0.4, PY)
    for (cx, net, y0, y1) in cn:
        if net == 'gnd': box(c, 'm1', cx-ACT_ENC, 0.0, cx+CONT+ACT_ENC, y1)
    for (cx, net, y0, y1) in cp:
        if net == 'vdd': box(c, 'm1', cx-ACT_ENC, y0, cx+CONT+ACT_ENC, H)
    bars = {}
    for (a, b) in zip(cn, cp):
        if a[1] == b[1] and a[1] not in ('gnd', 'vdd') and abs(a[0]-b[0]) < 1e-6: bars[a[1]] = a[0]
    T = dict(Q=1.6, cb_lo=6.4, CLK_lo=8.0, m=9.4, mi=10.8, cb_hi=12.2, CLK_hi=13.6, s=17.8)
    def padpoly(gx, yc): box(c, 'poly', gx-0.2, yc-0.4, gx+0.6, yc+0.4); box(c, 'pcon', gx, yc-0.2, gx+CONT, yc+0.2); box(c, 'm1', gx-0.2, yc-0.4, gx+0.6, yc+0.4)
    def via(x, yc): box(c, 'v1', x, yc-0.2, x+CONT, yc+0.2); box(c, 'm1', x-0.2, yc-0.4, x+0.6, yc+0.4)
    def m1v(gx, y0, y1): box(c, 'm1', gx-0.2, y0, gx+0.6, y1)
    G = [x[0] for x in gn]
    for i, (a, b) in enumerate(zip(gn, gp)):
        gx = a[0]
        if a[1] == b[1]: box(c, 'poly', gx, a[2]-GATE_EXT, gx+POLY_W, b[3]+GATE_EXT)
        else:
            nl = T['cb_lo'] if a[1] == 'cb' else T['CLK_lo']; ph = T['CLK_hi'] if b[1] == 'CLK' else T['cb_hi']
            box(c, 'poly', gx, a[2]-GATE_EXT, gx+POLY_W, nl+0.4); box(c, 'poly', gx, ph-0.4, gx+POLY_W, b[3]+GATE_EXT)
            padpoly(gx, nl); via(gx, nl); padpoly(gx, ph); via(gx, ph)
    padpoly(G[0], 9.0); m1v(G[0], 7.6, 14.0); via(G[0], T['CLK_lo']); via(G[0], T['CLK_hi'])
    padpoly(G[1], 9.0)
    for i in (4, 5): padpoly(G[i], T['mi']); via(G[i], T['mi'])
    padpoly(G[8], 9.0); m1v(G[8], 1.2, 9.4); via(G[8], T['Q'])
    cbx, mx, sx = bars['cb'], bars['m'], bars['s']
    for net, x in bars.items():
        y0 = min(v[2] for v in cn if v[0] == x); y1 = max(v[3] for v in cp if v[0] == x) if net != 's' else 18.4
        box(c, 'm1', x-ACT_ENC, y0, x+CONT+ACT_ENC, y1)
    via(cbx, T['cb_lo']); via(cbx, T['cb_hi']); via(mx, T['m']); via(sx, T['s'])
    for xi in (x0, x1):
        c.insert(pya.DCellInstArray(ly.cell('NAND2X1').cell_index(), pya.DTrans(pya.DTrans.R0, pya.DVector(xi, 0))))
    box(c, 'm1', WC, -RAIL/2, WT, RAIL/2); box(c, 'm1', WC, H-RAIL/2, WT, H+RAIL/2)
    meta[name]['W'] = WT
    # NAND2X1 pins: A pad (x+0.8, 9.0), B pad (x+2.8, 9.0), Y P-drain column x+2.0..3.0 (y 10.4-16) and N-drain column x+3.6..4.4 (y 4-8)
    pv = dict(m=(x0+0.8, 9.0), sn_a=(x0+2.8, 9.0), mi=(x0+2.4, 11.4), s=(x1+0.8, 9.0), sn_b=(x1+2.8, 9.0), Q=(x1+4.0, 5.0))
    for p in pv.values(): m2via(c, name, *p)
    def st(x, ya, yb): m2rect(c, name, (x-0.4, min(ya, yb)-0.4, x+0.4, max(ya, yb)+0.4))
    def tk(y, xa, xb): m2rect(c, name, (min(xa, xb)-0.4, y-0.4, max(xa, xb)+0.4, y+0.4))
    for k, xa, xb in (('cb_lo', cbx, G[7]), ('CLK_lo', G[0], G[6]), ('cb_hi', cbx, G[6]), ('CLK_hi', G[0], G[7])):
        lo, hi = min(xa, xb), max(xa, xb); m2rect(c, name, (lo-0.2, T[k]-0.4, hi+0.6, T[k]+0.4))
    tk(T['m'], mx+0.2, pv['m'][0]); st(pv['m'][0], pv['m'][1], T['m'])
    m2rect(c, name, (G[4]-0.2, T['mi']-0.4, pv['mi'][0]+0.4, T['mi']+0.4)); st(pv['mi'][0], pv['mi'][1], T['mi'])
    tk(T['s'], sx+0.2, pv['s'][0]); st(pv['s'][0], pv['s'][1], T['s'])
    m2rect(c, name, (G[8]-0.2, T['Q']-0.4, pv['Q'][0]+0.4, T['Q']+0.4)); st(pv['Q'][0], pv['Q'][1], T['Q'])
    YSN = 7.0                                                                  # SN: one trunk under the pads, stubs down from both B pads
    tk(YSN, pv['sn_a'][0], pv['sn_b'][0]); st(pv['sn_a'][0], pv['sn_a'][1], YSN); st(pv['sn_b'][0], pv['sn_b'][1], YSN)
    box(c, 'm1', G[1]-0.2, 8.6, G[1]+0.6, 9.8)
    pin(name, c, 'CLK', G[0]-0.2, 7.6, G[0]+0.6, 10.0, 'INPUT'); pin(name, c, 'D', G[1]-0.2, 8.6, G[1]+0.6, 9.8, 'INPUT')
    pin(name, c, 'SN', x0+2.4, 8.6, x0+3.2, 9.4, 'INPUT'); pin(name, c, 'Q', x1+3.6, 4.0, x1+4.4, 8.0, 'OUTPUT')
    sp = DFF_SPICE.replace('DFFPOSX1', name).replace('CLK D Q vdd gnd', 'CLK D SN Q vdd gnd')
    sp = '\n'.join(l for l in sp.split('\n') if not l.startswith(('M5 ', 'M16 ', 'M11 ', 'M21 ')))
    sp = sp.replace('.ends', 'X0 m SN mi vdd gnd NAND2X1\nX1 s SN Q vdd gnd NAND2X1\n.ends')
    spice.append(sp)
def latch():
    """LATCHX1: positive-level D latch (transparent for CLK=1).  Clock inverter (cb), clocked-inverter input stage D -> s (on for CLK=1), clocked keeper Q -> s (on for CLK=0), Q = INV(s).
    DFFPOSX1 slave-stage geometry (gate columns with metal2 trunks for the N/P clock mismatch), 12 transistors."""
    name = 'LATCHX1'; NY, PY = 3.2, 18.4; EX = 0.6; aw, ap = 2, 4
    def g(n, w, ex=EX): return ('g', n, w, ex)
    def cc(n, ex=EX): return ('c', n, None, ex)
    E = [0, .6, .6, 0, 0, .6, .6, 0, .6, .6, .6]
    N1 = [cc('cb', 0), g('CLK', aw), cc('gnd'), g('D', 2), g('CLK', 2), cc('s'), g('cb', 2), g('Q', 2), cc('gnd'), g('s', 4), cc('Q')]
    P1 = [cc('cb', 0), g('CLK', ap), cc('vdd'), g('D', 4), g('cb', 4), cc('s'), g('CLK', 2), g('Q', 2), cc('vdd'), g('s', 8), cc('Q')]
    N1 = [it[:3] + (e,) for it, e in zip(N1, E)]; P1 = [it[:3] + (e,) for it, e in zip(P1, E)]
    tmp = ly.create_cell('tmp_lat'); _, _, xe1 = dstrip(tmp, 'n', N1, 0.4, NY); ly.delete_cell(tmp.cell_index())
    W = (int((xe1+0.4)/SITE_W - 1e-9) + 1)*SITE_W
    c = new(name, W, well_y0=9.2)
    cn, gn, _ = dstrip(c, 'n', N1, 0.4, NY); cp, gp, _ = dstrip(c, 'p', P1, 0.4, PY)
    for (cx, net, y0, y1) in cn:
        if net == 'gnd': box(c, 'm1', cx-ACT_ENC, 0.0, cx+CONT+ACT_ENC, y1)
    for (cx, net, y0, y1) in cp:
        if net == 'vdd': box(c, 'm1', cx-ACT_ENC, y0, cx+CONT+ACT_ENC, H)
    bars = {}
    for (a, b) in zip(cn, cp):
        if a[1] == b[1] and a[1] not in ('gnd', 'vdd') and abs(a[0]-b[0]) < 1e-6: bars[a[1]] = a[0]
    T = dict(Q=1.6, cb_lo=6.4, CLK_lo=8.0, cb_hi=12.2, CLK_hi=13.6, s=17.8)
    def padpoly(gx, yc): box(c, 'poly', gx-0.2, yc-0.4, gx+0.6, yc+0.4); box(c, 'pcon', gx, yc-0.2, gx+CONT, yc+0.2); box(c, 'm1', gx-0.2, yc-0.4, gx+0.6, yc+0.4)
    def via(x, yc): box(c, 'v1', x, yc-0.2, x+CONT, yc+0.2); box(c, 'm1', x-0.2, yc-0.4, x+0.6, yc+0.4)
    def m1v(gx, y0, y1): box(c, 'm1', gx-0.2, y0, gx+0.6, y1)
    G = [x[0] for x in gn]                     # 0 CLK (inverter), 1 D, 2 N CLK / P cb, 3 N cb / P CLK, 4 Q, 5 s
    for i, (a, b) in enumerate(zip(gn, gp)):
        gx = a[0]
        if a[1] == b[1]: box(c, 'poly', gx, a[2]-GATE_EXT, gx+POLY_W, b[3]+GATE_EXT)
        else:
            nl = T['cb_lo'] if a[1] == 'cb' else T['CLK_lo']; ph = T['CLK_hi'] if b[1] == 'CLK' else T['cb_hi']
            box(c, 'poly', gx, a[2]-GATE_EXT, gx+POLY_W, nl+0.4); box(c, 'poly', gx, ph-0.4, gx+POLY_W, b[3]+GATE_EXT)
            padpoly(gx, nl); via(gx, nl); padpoly(gx, ph); via(gx, ph)
    padpoly(G[0], 9.0); m1v(G[0], 7.6, 14.0); via(G[0], T['CLK_lo']); via(G[0], T['CLK_hi'])
    padpoly(G[1], 9.0)
    padpoly(G[4], 9.0); m1v(G[4], 1.2, 9.4); via(G[4], T['Q'])
    padpoly(G[5], 9.0); m1v(G[5], 8.6, 18.2); via(G[5], T['s'])
    cbx, sx, qx = bars['cb'], bars['s'], bars['Q']
    for net, x in bars.items():
        y0 = 1.2 if net == 'Q' else min(v[2] for v in cn if v[0] == x); y1 = max(v[3] for v in cp if v[0] == x) if net != 's' else 18.4
        box(c, 'm1', x-ACT_ENC, y0, x+CONT+ACT_ENC, y1)
    via(cbx, T['cb_lo']); via(cbx, T['cb_hi']); via(sx, T['s']); via(qx, T['Q'])
    tr = {'cb_lo': (cbx, G[3]), 'CLK_lo': (G[0], G[2]), 'cb_hi': (cbx, G[2]), 'CLK_hi': (G[0], G[3]), 'Q': (G[4], qx), 's': (sx, G[5])}
    rects = []
    for k, (xa, xb) in tr.items():
        lo, hi = min(xa, xb), max(xa, xb); r = (lo-0.2, T[k]-0.4, hi+0.6, T[k]+0.4); box(c, 'm2', *r); rects.append(r)
    obs[name] = rects
    box(c, 'm1', G[1]-0.2, 8.6, G[1]+0.6, 9.8)
    pin(name, c, 'CLK', G[0]-0.2, 7.6, G[0]+0.6, 10.0, 'INPUT'); pin(name, c, 'D', G[1]-0.2, 8.6, G[1]+0.6, 9.8, 'INPUT')
    pin(name, c, 'Q', qx-ACT_ENC, 7.6, qx+CONT+ACT_ENC, 16.4, 'OUTPUT')
    spice.append(""".subckt LATCHX1 CLK D Q vdd gnd
M0 vdd CLK cb vdd pfet w=4u l=0.4u
M1 a61 D vdd vdd pfet w=4u l=0.4u
M2 s cb a61 vdd pfet w=4u l=0.4u
M3 a76 CLK s vdd pfet w=2u l=0.4u
M4 vdd Q a76 vdd pfet w=2u l=0.4u
M5 Q s vdd vdd pfet w=8u l=0.4u
M6 gnd CLK cb gnd nfet w=2u l=0.4u
M7 b61 D gnd gnd nfet w=2u l=0.4u
M8 s CLK b61 gnd nfet w=2u l=0.4u
M9 b76 cb s gnd nfet w=2u l=0.4u
M10 gnd Q b76 gnd nfet w=2u l=0.4u
M11 Q s gnd gnd nfet w=4u l=0.4u
.ends""")
if ALL: dffs(); latch()
if not ALL and 'LATCHX1' in NC: latch()

# ==== L3: HAX1, FAX1 (composed from XOR2X1 / AND2X1 / AOI22X1 / INVX1, bottom/top metal2 tracks chosen by a small backtracking router) ====
def route_nets(c, name, nets, tracks=tuple(round(1.2+0.2*i, 2) for i in range(27)) + (16.6, 17.0, 17.4, 17.8, 18.2, 18.6)):
    """nets = {net: [(x, y, newvia)]}: vertical metal2 stub from each terminal to one horizontal trunk per net; trunk y picked from `tracks` by backtracking so that
    no two nets (and no foreign already-drawn metal2 of the sub-cells) come closer than 0.6 um. Terminals with newvia=False sit on an existing via/stub of the sub-cell."""
    m2 = LY['m2']; inner = pya.Region(c.begin_shapes_rec(m2)).merged()
    def R(r): return pya.Region(pya.Box(round(r[0]*1000), round(r[1]*1000), round(r[2]*1000), round(r[3]*1000)))
    opts = {}; own = {}
    for n, terms in nets.items():
        pts = pya.Region()
        for (x, y, nv) in terms: pts.insert(pya.Box(round(x*1000)-5, round(y*1000)-5, round(x*1000)+5, round(y*1000)+5))
        own[n] = inner.interacting(pts); opts[n] = []
    for n, terms in nets.items():
        foreign = inner - own[n]
        for ty in tracks:
            rects = [(x-0.4, min(y, ty)-0.4, x+0.4, max(y, ty)+0.4) for (x, y, nv) in terms]
            xs = [t[0] for t in terms]; rects.append((min(xs)-0.4, ty-0.4, max(xs)+0.4, ty+0.4))
            reg = pya.Region()
            for r in rects: reg.insert(R(r))
            reg = reg.merged()
            if not (reg.sized(600) & foreign).is_empty(): continue
            opts[n].append((ty, rects, reg))
    names = list(nets); pick = {}
    def bt(i):
        if i == len(names): return True
        for o in opts[names[i]]:
            if all((o[2].sized(600) & pick[m][2]).is_empty() for m in pick):
                pick[names[i]] = o
                if bt(i+1): return True
                del pick[names[i]]
        return False
    if not bt(0): print('ROUTE FAIL', name, {n: [o[0] for o in opts[n]] for n in names}, flush=True); raise SystemExit(f'{name}: no metal2 track assignment found: ' + str({n: [o[0] for o in opts[n]] for n in names}))
    for n, (ty, rects, reg) in pick.items():
        for (x, y, nv) in nets[n]:
            if nv: m2via(c, name, x, y)
        for r in rects: m2rect(c, name, r)
    return {n: o[0] for n, o in pick.items()}
def xor_pts(X): return dict(A=(X+0.8, 7.0, False), B=(X+3.8, 7.0, False), Y=(X+8.8, 5.0, True))
def aoi22_pts(X): return dict(A=(X+1.2, 9.0, True), B=(X+2.8, 9.0, True), C=(X+5.8, 9.0, True), D=(X+7.8, 9.0, True), Y=(X+4.4, 5.0, True))
def ha():
    """HAX1: YS = A^B (XOR2X1), YC = A&B (AND2X1), abutted; A and B each tied to both gates through metal2."""
    name = 'HAX1'; WX, WA = meta['XOR2X1']['W'], meta['AND2X1']['W']
    c = compose(name, [('XOR2X1', 0.0), ('AND2X1', WX)], WX+WA, None, None, None)
    ap = (WX+0.8, 9.0, True); bp = (WX+2.8, 9.0, True)
    t = route_nets(c, name, {'A': [xor_pts(0)['A'], ap], 'B': [xor_pts(0)['B'], bp]})
    _, ra = pinc(name, 'XOR2X1', 0.0, 'A'); _, rb = pinc(name, 'XOR2X1', 0.0, 'B'); _, ry = pinc(name, 'XOR2X1', 0.0, 'Y'); _, rc = pinc(name, 'AND2X1', WX, 'Y')
    pin(name, c, 'A', *ra, 'INPUT'); pin(name, c, 'B', *rb, 'INPUT'); pin(name, c, 'YS', *ry, 'OUTPUT'); pin(name, c, 'YC', *rc, 'OUTPUT')
    spice.append(".subckt HAX1 A B YS YC vdd gnd\nX0 A B YS vdd gnd XOR2X1\nX1 A B YC vdd gnd AND2X1\n.ends")
    return t
def fax1_composed(name='FAX1'):
    """(old, kept for reference) FAX1: t = A^B, YS = t^C (two XOR2X1), YC = !AOI22(A,B,C,t) (AOI22X1 + INVX1)."""
    WX, WO, WI = meta['XOR2X1']['W'], meta['AOI22X1']['W'], meta['INVX1']['W']
    X1, X2, XO, XI = 0.0, WX, 2*WX, 2*WX+WO
    c = compose(name, [('XOR2X1', X1), ('XOR2X1', X2), ('AOI22X1', XO), ('INVX1', XI)], XI+WI, None, None, None)
    o = aoi22_pts(XO)
    # AOI22 pad order chosen so that the four input nets nest (A outermost ... C innermost) and can share one channel below the cells; cn goes over the top
    nets = {'A': [xor_pts(X1)['A'], o['D']], 'B': [xor_pts(X1)['B'], o['C']], 'C': [xor_pts(X2)['B'], o['A']],
            't': [xor_pts(X1)['Y'], xor_pts(X2)['A'], o['B']], 'cn': [(XO+6.0, 16.6, True), (XI+0.8, 8.4, True)]}
    t = route_nets(c, name, nets)
    _, ra = pinc(name, 'XOR2X1', X1, 'A'); _, rb = pinc(name, 'XOR2X1', X1, 'B'); _, rcc = pinc(name, 'XOR2X1', X2, 'B'); _, rs = pinc(name, 'XOR2X1', X2, 'Y'); _, ry = pinc(name, 'INVX1', XI, 'Y')
    pin(name, c, 'A', *ra, 'INPUT'); pin(name, c, 'B', *rb, 'INPUT'); pin(name, c, 'C', *rcc, 'INPUT'); pin(name, c, 'YS', *rs, 'OUTPUT'); pin(name, c, 'YC', *ry, 'OUTPUT')
    spice.append(f".subckt {name} A B C YS YC vdd gnd\nX0 A B t vdd gnd XOR2X1\nX1 t C YS vdd gnd XOR2X1\nX2 C t B A cn vdd gnd AOI22X1\nX3 cn YC vdd gnd INVX1\n.ends")
    return t
def grid_route(c, name, W, fixed, nets, y_lim=(1.2, 18.8), seed=1, tries=6, adaptive=False, PREF=0):
    """two-layer (m1/m2) maze router on a 0.2 um grid for the mirror adder. fixed = [(layer 0|1, (x0,y0,x1,y1), net|None)] existing shapes (None = blocks every net);
    nets = {net: [terminal rects (m1)]}. Wires 0.6 wide, via landings 0.8; edge keep-out 0.3 from the cell boundary. Draws wires/vias into c, returns {net: n_nodes}."""
    import numpy as np, heapq, random
    G = 0.2; NX = int(round(W/G)) + 1; NY = int(round(H/G)) + 1
    def ix(x): return int(round(x/G))
    def mask_of(shapes, infl, nets_ex=None):
        m = np.zeros((NX, NY), bool)
        for (r, n) in shapes:
            if n is not None and n == nets_ex: continue
            x0 = ix(r[0]-infl) ; x1 = ix(r[2]+infl); y0 = ix(r[1]-infl); y1 = ix(r[3]+infl)
            # strictly inside the inflated rect is blocked: nodes at x0 and x1 (exactly infl away) are free
            m[max(x0+1, 0):max(min(x1, NX), 0), max(y0+1, 0):max(min(y1, NY), 0)] = True
        return m
    routed = {n: [] for n in nets}      # per net: list of (layer, rect) drawn
    def shapes_of(layer, ex):
        out = [(r, n) for (l, r, n) in fixed if l == layer and n != ex]
        for n2, lst in routed.items():
            if n2 == ex: continue
            out += [(r, n2) for (l, r) in lst if l == layer]
        return out
    edge = np.zeros((NX, NY), bool)
    xm = ix(0.8); ym0 = ix(y_lim[0]); ym1 = ix(y_lim[1])
    edge[:xm, :] = True; edge[NX-xm:, :] = True
    for L in (0, 1):
        pass
    def attempt(order):
        nonlocal routed
        routed = {n: [] for n in nets}
        stats = {}
        for n in order:
            b = [mask_of(shapes_of(l, n), 1.0) | edge for l in (0, 1)]
            bv = [mask_of(shapes_of(l, n), 1.0) | edge for l in (0, 1)]
            vedge = np.zeros((NX, NY), bool); vedge[:ix(0.8), :] = True; vedge[NX-ix(0.8):, :] = True
            bvia = bv[0] | bv[1] | vedge
            # y limits on m2 (m1 is limited by the rails through the mask)
            ylim = np.zeros((NX, NY), bool); ylim[:, :ym0] = True; ylim[:, ym1+1:] = True
            b[1] = b[1] | ylim; bvia = bvia | ylim; b[0] = b[0] | ylim
            terms = nets[n]
            def seeds(r):
                s = set()
                i = ix((r[0]+r[2])/2)          # centre column only: a 0.8 wire then lies fully inside the 0.8 wide terminal (no stubs/slivers)
                for j in range(ix(r[1]+0.4), ix(r[3]-0.4)+1):
                    s.add((0, i, j))
                return s
            tsets = [seeds(r) for r in terms]
            tree = set(tsets[0]); done = {0}
            drawn = []
            while len(done) < len(terms):
                goal = {}
                for k, s in enumerate(tsets):
                    if k not in done:
                        for nd in s: goal[nd] = k
                # A* from tree to nearest goal
                dist = {}; prev = {}; pq = []
                for nd in tree:
                    dist[nd] = 0; heapq.heappush(pq, (0, nd))
                hit = None
                while pq:
                    d, nd = heapq.heappop(pq)
                    if d > dist.get(nd, 1e9): continue
                    if nd in goal: hit = nd; break
                    l, i, j = nd
                    nb = []
                    for di, dj in ((1,0),(-1,0),(0,1),(0,-1)):
                        a, bb = i+di, j+dj
                        if 0 <= a < NX and 0 <= bb < NY and (not b[l][a, bb] or (l, a, bb) in tree or (l, a, bb) in goal): nb.append(((l, a, bb), 1 + (PREF if ((l == 0) == (dj == 0)) else 0)))      # PREF > 0: m1 vertical / m2 horizontal preferred (C-batch flat cells only)
                    ol = 1-l
                    if not bvia[i, j] or (l == 0 and False): nb.append(((ol, i, j), 6))
                    for nn, cst in nb:
                        nd2 = d + cst
                        if nd2 < dist.get(nn, 1e9): dist[nn] = nd2; prev[nn] = nd; heapq.heappush(pq, (nd2, nn))
                if hit is None:
                    _fail[0] = n
                    if os.environ.get('FM_DBG'): print('  route fail net', n, 'terms', len(terms), 'done', len(done), 'tree', len(tree), 'missing', [terms[k] for k in range(len(terms)) if k not in done], flush=True)
                    if os.environ.get('FM_DBG') and len(tree) <= 8:
                        for nd in list(tree)[:2]:
                            l0, i0, j0 = nd
                            print('    seed', nd, 'xy', i0*G, j0*G, 'viablk', bool(bvia[i0, j0]), 'bv0', bool(bv[0][i0, j0]), 'bv1', bool(bv[1][i0, j0]), 'ylim', bool(ylim[i0, j0]), 'edge', bool(vedge[i0, j0]),
                                  'nbrs', [(di, dj, bool(b[l0][i0+di, j0+dj])) for di, dj in ((1,0),(-1,0),(0,1),(0,-1))], flush=True)
                    return None
                if False:
                    print('  dbg', [(round((r[0]+r[2])/2,1), round((r[1]+r[3])/2,1), bool(bvia[ix((r[0]+r[2])/2), ix((r[1]+r[3])/2)]), bool(b[1][ix((r[0]+r[2])/2), ix((r[1]+r[3])/2)]), bool(bv[0][ix((r[0]+r[2])/2), ix((r[1]+r[3])/2)]), bool(bv[1][ix((r[0]+r[2])/2), ix((r[1]+r[3])/2)])) for r in terms]); print('  fail', n, 'tree', len(tree), 'reached', len(dist), 'terms', terms, 'done', done, flush=True); return None
                path = [hit]
                while path[-1] in prev and path[-1] not in tree: path.append(prev[path[-1]])
                for nd in path: tree.add(nd)
                done.add(goal[hit]); tree |= tsets[goal[hit]]
                for a, bb in zip(path, path[1:]):
                    drawn.append((a, bb))
            # materialise
            for a, bb in drawn:
                if a[0] != bb[0]:
                    x, y = a[1]*G, a[2]*G
                    routed[n].append((0, (x-0.4, y-0.4, x+0.4, y+0.4))); routed[n].append((1, (x-0.4, y-0.4, x+0.4, y+0.4))); routed[n].append(('v', (x-0.2, y-0.2, x+0.2, y+0.2)))
                else:
                    x0, y0 = a[1]*G, a[2]*G; x1, y1 = bb[1]*G, bb[2]*G
                    routed[n].append((a[0], (min(x0, x1)-0.4, min(y0, y1)-0.4, max(x0, x1)+0.4, max(y0, y1)+0.4)))
            stats[n] = len(drawn)
        return stats
    _fail = [None]
    rnd = random.Random(seed); names = list(nets)
    names.sort(key=lambda n: -len(nets[n]))
    for t in range(tries):
        st = attempt(names)
        if st is not None: break
        if adaptive and _fail[0] in names:                   # C-batch: move the failed net to the front (rip-up by re-ordering), keep the rest
            names.remove(_fail[0]); names.insert(0, _fail[0])
        else: rnd.shuffle(names)
    else:
        return None
    return st, t, routed

def fax_mirror(name='FAX1'):
    """FAX1 as a 28-transistor mirror adder: carry stage cb = !(AB + C(A+B)) (10 T), sum stage sb = !(ABC + cb(A+B+C)) (14 T), output inverters YC = !cb, YS = !sb (4 T).
    Two diffusion strips (Euler paths; N and P strips have identical gate sequences so every gate is one poly bar through both):
      carry: y B rail A y C cb A B rail          sum (+ both output inverters): YC cb rail C B A sb cb z A rail B z C rail sb YS
    One centred poly pad per gate in the middle zone; all signal wiring (incl. the N/P internal nodes) by a two-layer grid router (grid_route).
    The schematic is generated from the strip item order (device = gate + its neighbouring diffusion nodes): layout and schematic order agree by construction."""
    NY0, NY1, PY0, PY1 = 2.0, 6.0, 12.0, 17.6
    PADROWS = (6.8, 8.4, 10.0); GG = 0.8      # series gate-gate diffusion gap 0.8 (pitch 1.2; pads of such neighbours sit in different rows)
    def items(kind, which):
        rl = 'gnd' if kind == 'n' else 'vdd'; k = kind
        if which == 1: return [('c','y'+k), ('g','B'), ('c',rl), ('g','A'), ('c','y'+k), ('g','C'), ('c','cb'), ('g','A'), ('g','B'), ('c',rl)]
        return [('c','YC'), ('g','cb'), ('c',rl), ('g','C'), ('g','B'), ('g','A'), ('c','sb'), ('g','cb'), ('c','z'+k), ('g','A'), ('c',rl), ('g','B'), ('c','z'+k), ('g','C'), ('c',rl), ('g','sb'), ('c','YS')]
    def xend(seq, x0):
        x = x0 + ACT_ENC; prev = None
        for k, net in seq:
            if prev == 'c' and k == 'g' or prev == 'g' and k == 'c': x += CONT_GATE
            elif prev == 'g' and k == 'g': x += GG
            x += CONT if k == 'c' else POLY_W; prev = k
        return x + ACT_ENC
    X1 = 0.4; XE1 = xend(items('n', 1), X1); X2 = round(XE1 + 0.6, 4); XE2 = xend(items('n', 2), X2)
    W = (int((XE2 + 0.4)/SITE_W - 1e-9) + 1)*SITE_W
    c = new(name, W, well_y0=10.8)
    strips = {}
    for kind, y0, y1 in (('n', NY0, NY1), ('p', PY0, PY1)):
        for which, x0 in ((1, X1), (2, X2)):
            strips[(kind, which)] = strip(c, kind, y0, y1, items(kind, which), x0, GG)
    fixed = [(0, (0, -0.6, W, 0.6), None), (0, (0, H-0.6, W, H+0.6), None)]
    nets = {}
    def term(net, r): nets.setdefault(net, []).append(tuple(round(v, 4) for v in r))
    for which in (1, 2):
        for kind, y0, y1 in (('n', NY0, NY1), ('p', PY0, PY1)):
            for cx, net in strips[(kind, which)][0]:
                r = (cx-ACT_ENC, y0, cx+CONT+ACT_ENC, y1)
                if net in ('gnd', 'vdd'):
                    r = (r[0], 0.0, r[2], y1) if net == 'gnd' else (r[0], y0, r[2], H)
                    box(c, 'm1', *r); fixed.append((0, r, net)); continue
                box(c, 'm1', *r); fixed.append((0, r, net + (kind if net[0] in 'yz' else '') if net not in ('cb', 'sb', 'YC', 'YS') else net)); term(net + (kind if net[0] in 'yz' else '') if net not in ('cb', 'sb', 'YC', 'YS') else net, r)
    # gates: poly bar through both rows, centred pad in the middle zone
    gates = []
    for which in (1, 2):
        gn = strips[('n', which)][1]; gp = strips[('p', which)][1]
        assert [round(g[0], 4) for g in gn] == [round(g[0], 4) for g in gp] and [g[1] for g in gn] == [g[1] for g in gp]
        gates += gn
    for gx, net in gates: gate_bar(c, gx, NY0-GATE_EXT, PY1+GATE_EXT)
    import random as _r, time as _t
    rr = _r.Random(11); t0 = _t.time(); res = None; ntry = 0
    while res is None and _t.time() - t0 < 600:
        ntry += 1
        rows = [PADROWS[i % 2 * 2] if ntry == 1 else rr.choice(PADROWS) for i in range(len(gates))]
        if any(rows[i] == rows[i+1] for i in range(len(gates)-1) if gates[i+1][0] - gates[i][0] < 1.5): continue
        pf = list(fixed); pn = {k: list(v) for k, v in nets.items()}; pads = []
        for (gx, net), y0 in zip(gates, rows):
            r = (round(gx-0.2, 4), y0, round(gx+0.6, 4), round(y0+0.8, 4)); pf.append((0, r, net)); pn.setdefault(net, []).append(r); pads.append((gx, y0, net, r))
        res = grid_route(c, name, W, pf, pn, seed=ntry)
    if res is None: raise SystemExit(f'{name}: grid router failed ({ntry} pad-row assignments)')
    st, t, routed = res
    if os.environ.get('FM_DUMP'):
        for n, lst in routed.items(): print('ROUTED', n, [(l, tuple(round(v, 3) for v in r)) for l, r in lst], flush=True)
    print('FAX mirror: pad assignments tried', ntry, 'rows', [p[1] for p in pads], flush=True)
    first = {}
    for gx, y0, net, r in pads:
        box(c, 'poly', gx-0.2, y0, gx+0.6, y0+0.8); box(c, 'pcon', gx, y0+0.2, gx+CONT, y0+0.6); box(c, 'm1', *r); first.setdefault(net, r)
    for n, lst in routed.items():
        for (l, r) in lst: box(c, 'm1' if l == 0 else 'm2' if l == 1 else 'v1', *r)
    for lay in ('m1', 'm2'):      # close same-net notches / slivers (< 0.6) left by the router (different nets are >= 0.6 apart by construction)
        R = pya.Region(c.shapes(LY[lay])).merged(); c.shapes(LY[lay]).insert(R.sized(300, 5).sized(-300, 5) - R) if os.environ.get('FM_CLOSE') else None
    for net in ('A', 'B', 'C'): pin(name, c, net, *first[net], 'INPUT')
    for net in ('YC', 'YS'): pin(name, c, net, *nets[net][0], 'OUTPUT')
    # ---- schematic from the strips ----
    lines = [f'.subckt {name} A B C YS YC vdd gnd']; mi = 0
    for kind in ('p', 'n'):
        for which in (1, 2):
            sq = items(kind, which)
            def node(idx, step):
                j = idx + step
                if j < 0 or j >= len(sq): raise SystemExit('strip end at a gate')
                k, n = sq[j]
                if k == 'c': return n if n in ('gnd', 'vdd', 'cb', 'sb', 'YC', 'YS') else f'{n}{kind}'
                return f'{kind}s{which}_{min(idx, j)}'
            for idx, (k, n) in enumerate(sq):
                if k != 'g': continue
                mi += 1
                lines.append(f'M{mi} {node(idx, -1)} {n} {node(idx, +1)} {"vdd pfet w=5.6u" if kind == "p" else "gnd nfet w=4u"} l=0.4u')
    lines.append('.ends'); spice.append('\n'.join(lines))
    return t

if ALL: print('HAX1 tracks', ha()); print('FAX1 tracks', fax_mirror())

# ==== L4: TBUFX1 (Y = A when EN else Z): INVX1(A)->ab, INVX1(EN)->enb, tri-state inverter ab/enb/EN stack (custom strip) ======================
def tbuf():
    name = 'TBUFX1'; NY, PY = 3.2, 18.4
    N1 = [('c', 'gnd', None, 0), ('g', 'ab', 4, 0.6), ('g', 'EN', 4, 0), ('c', 'Y', None, 0.6)]
    P1 = [('c', 'vdd', None, 0), ('g', 'ab', 8, 0.6), ('g', 'enb', 8, 0), ('c', 'Y', None, 0.6)]
    tmp = ly.create_cell('tmp_tb'); _, _, xe1 = dstrip(tmp, 'n', N1, 0.4, NY); ly.delete_cell(tmp.cell_index())
    WT = (int((xe1+0.4)/SITE_W - 1e-9) + 1)*SITE_W
    sc = ly.create_cell('TBUFX1_tri'); frame(sc, WT, well_y0=9.2)
    cn, gn, _ = dstrip(sc, 'n', N1, 0.4, NY); cp, gp, _ = dstrip(sc, 'p', P1, 0.4, PY)
    for (cx, net, y0, y1) in cn:
        if net == 'gnd': box(sc, 'm1', cx-ACT_ENC, 0.0, cx+CONT+ACT_ENC, y1)
    for (cx, net, y0, y1) in cp:
        if net == 'vdd': box(sc, 'm1', cx-ACT_ENC, y0, cx+CONT+ACT_ENC, H)
    yx = [v for v in cn if v[1] == 'Y'][0][0]; box(sc, 'm1', yx-ACT_ENC, NY, yx+CONT+ACT_ENC, PY)
    def padpoly(gx, yc): box(sc, 'poly', gx-0.2, yc-0.4, gx+0.6, yc+0.4); box(sc, 'pcon', gx, yc-0.2, gx+CONT, yc+0.2); box(sc, 'm1', gx-0.2, yc-0.4, gx+0.6, yc+0.4)
    def via(x, yc): box(sc, 'v1', x, yc-0.2, x+CONT, yc+0.2); box(sc, 'm1', x-0.2, yc-0.4, x+0.6, yc+0.4)
    G = [g[0] for g in gn]
    a0, b0 = gn[0], gp[0]; box(sc, 'poly', G[0], a0[2]-GATE_EXT, G[0]+POLY_W, b0[3]+GATE_EXT); padpoly(G[0], 9.0); via(G[0], 9.0)
    a1, b1 = gn[1], gp[1]; NL, PH = 8.0, 9.4
    box(sc, 'poly', G[1], a1[2]-GATE_EXT, G[1]+POLY_W, NL+0.4); box(sc, 'poly', G[1], PH-0.4, G[1]+POLY_W, b1[3]+GATE_EXT)
    padpoly(G[1], NL); via(G[1], NL); padpoly(G[1], PH); via(G[1], PH)
    XT = 2*meta['INVX1']['W']
    c = compose(name, [('INVX1', 0.0), ('INVX1', meta['INVX1']['W']), ('TBUFX1_tri', XT)], XT+WT, None, None, None)
    WI = meta['INVX1']['W']
    nets = {'EN': [(0.8, 8.4, True), (XT+G[1]+0.2, NL, False)], 'enb': [(2.4, 5.0, True), (XT+G[1]+0.2, PH, False)], 'ab': [(WI+2.4, 5.0, True), (XT+G[0]+0.2, 9.0, False)]}
    t = route_nets(c, name, nets)
    _, ra = pinc(name, 'INVX1', WI, 'A'); _, re_ = pinc(name, 'INVX1', 0.0, 'A')
    pin(name, c, 'A', *ra, 'INPUT'); pin(name, c, 'EN', *re_, 'INPUT'); pin(name, c, 'Y', XT+yx-ACT_ENC, 7.6, XT+yx+CONT+ACT_ENC, 16.4, 'OUTPUT')
    spice.append(".subckt TBUFX1 A EN Y vdd gnd\nX0 EN enb vdd gnd INVX1\nX1 A ab vdd gnd INVX1\nM0 x1 ab vdd vdd pfet w=8u l=0.4u\nM1 Y enb x1 vdd pfet w=8u l=0.4u\n"
                 "M2 y1 ab gnd gnd nfet w=4u l=0.4u\nM3 Y EN y1 gnd nfet w=4u l=0.4u\n.ends")
    return t
if ALL: print('TBUFX1 tracks', tbuf())

OWNBAD = bool(int(os.environ.get('OWNBAD', 0)))
def grid_route2(c, name, W, fixed, nets, y_lim=(1.2, 18.8), seed=1, max_iter=400, PREF=2, vcost=6, tmax=120):
    """C-batch router: same grid / rules as grid_route (0.2 um grid, 0.8 wide wires, 0.8 landings, 1.0 centre-to-edge keep-out), but nets are routed from a queue and a failed net
    RIPS UP the nets whose wires sit next to its unreached terminals (random subset) and goes to the queue front; ripped nets are re-queued. Returns (stats, iterations, routed) or None."""
    import numpy as np, heapq, random, time
    G = 0.2; NX = int(round(W/G)) + 1; NY = int(round(H/G)) + 1
    def ix(x): return int(round(x/G))
    def mask_of(shapes, infl):
        m = np.zeros((NX, NY), bool)
        for (r, n) in shapes:
            x0 = ix(r[0]-infl); x1 = ix(r[2]+infl); y0 = ix(r[1]-infl); y1 = ix(r[3]+infl)
            m[max(x0+1, 0):max(min(x1, NX), 0), max(y0+1, 0):max(min(y1, NY), 0)] = True
        return m
    routed = {n: [] for n in nets}
    def shapes_of(layer, ex):
        out = [(r, n) for (l, r, n) in fixed if l == layer and n != ex]
        for n2, lst in routed.items():
            if n2 == ex: continue
            out += [(r, n2) for (l, r) in lst if l == layer]
        return out
    edge = np.zeros((NX, NY), bool); xm = ix(0.8); ym0 = ix(y_lim[0]); ym1 = ix(y_lim[1])
    edge[:xm, :] = True; edge[NX-xm:, :] = True
    vedge = np.zeros((NX, NY), bool); vedge[:xm, :] = True; vedge[NX-xm:, :] = True
    ylim = np.zeros((NX, NY), bool); ylim[:, :ym0] = True; ylim[:, ym1+1:] = True
    def seeds(r):
        s = set(); i = ix((r[0]+r[2])/2)
        for j in range(ix(r[1]+0.4), ix(r[3]-0.4)+1): s.add((0, i, j))
        return s
    def route_net(n):
        bv = [mask_of(shapes_of(l, n), 1.0) | edge for l in (0, 1)]
        b = [bv[0] | ylim, bv[1] | ylim]; bvia = bv[0] | bv[1] | vedge | ylim
        terms = nets[n]; tsets = [seeds(r) for r in terms]; tree = set(tsets[0]); done = {0}; drawn = []
        own = [[], []]       # own routed wires of this net: no 0.2 / 0.4 um gaps to them (same-net notches / slivers); terminals are exempt
        def badmask(lay): return (mask_of(own[lay], 1.0) & ~mask_of(own[lay], 0.5)) if (own[lay] and OWNBAD) else np.zeros((NX, NY), bool)
        bad = [badmask(0), badmask(1)]
        while len(done) < len(terms):
            goal = {}
            for k, s in enumerate(tsets):
                if k not in done:
                    for nd in s: goal[nd] = k
            dist = {}; prev = {}; pq = []
            for nd in tree: dist[nd] = 0; heapq.heappush(pq, (0, nd))
            hit = None
            while pq:
                d, nd = heapq.heappop(pq)
                if d > dist.get(nd, 1e9): continue
                if nd in goal: hit = nd; break
                l, i, j = nd; nb = []
                for di, dj in ((1,0),(-1,0),(0,1),(0,-1)):
                    a, bb = i+di, j+dj
                    if 0 <= a < NX and 0 <= bb < NY and ((not b[l][a, bb] and not bad[l][a, bb]) or (l, a, bb) in tree or (l, a, bb) in goal): nb.append(((l, a, bb), 1 + (PREF if ((l == 0) == (dj == 0)) else 0)))
                if not bvia[i, j]: nb.append(((1-l, i, j), vcost))
                for nn, cst in nb:
                    nd2 = d + cst
                    if nd2 < dist.get(nn, 1e9): dist[nn] = nd2; prev[nn] = nd; heapq.heappush(pq, (nd2, nn))
            if hit is None: return None, [terms[k] for k in range(len(terms)) if k not in done], [terms[k] for k in done]
            path = [hit]
            while path[-1] in prev and path[-1] not in tree: path.append(prev[path[-1]])
            for a, bb in zip(path, path[1:]):          # own-net via spacing (0.6 edge to edge): block new via sites within 1.0 of a via of this net, keep the via itself usable
                if a[0] != bb[0]:
                    vi, vj = a[1], a[2]; keep = bvia[vi, vj]
                    bvia[max(vi-4, 0):vi+5, max(vj-4, 0):vj+5] = True; bvia[vi, vj] = keep
            for nd in path: tree.add(nd)
            done.add(goal[hit]); tree |= tsets[goal[hit]]
            for a, bb in zip(path, path[1:]):
                drawn.append((a, bb))
                if a[0] != bb[0]:
                    x, y = a[1]*G, a[2]*G; rr_ = (x-0.4, y-0.4, x+0.4, y+0.4); own[0].append((rr_, n)); own[1].append((rr_, n))
                else:
                    x0, y0 = a[1]*G, a[2]*G; x1, y1 = bb[1]*G, bb[2]*G; own[a[0]].append(((min(x0, x1)-0.4, min(y0, y1)-0.4, max(x0, x1)+0.4, max(y0, y1)+0.4), n))
            bad = [badmask(0), badmask(1)]
        out = []
        for a, bb in drawn:
            if a[0] != bb[0]:
                x, y = a[1]*G, a[2]*G
                out.append((0, (x-0.4, y-0.4, x+0.4, y+0.4))); out.append((1, (x-0.4, y-0.4, x+0.4, y+0.4))); out.append(('v', (x-0.2, y-0.2, x+0.2, y+0.2)))
            else:
                x0, y0 = a[1]*G, a[2]*G; x1, y1 = bb[1]*G, bb[2]*G
                out.append((a[0], (min(x0, x1)-0.4, min(y0, y1)-0.4, max(x0, x1)+0.4, max(y0, y1)+0.4)))
        return out, None, None
    rnd = random.Random(seed); t0 = time.time()
    queue = sorted(nets, key=lambda n: -len(nets[n]) + (rnd.random()*2.5 if seed > 1 else 0)); it = 0; nrip = 0; failcnt = {}
    while queue:
        it += 1
        if it > max_iter or time.time() - t0 > tmax: return None
        n = queue.pop(0)
        out, miss, have = route_net(n)
        if out is not None: routed[n] = out; continue
        # rip up neighbours of the unreached terminals (and of the tree if it is tiny)
        zone = [tuple(v) for v in miss] + (have if sum(1 for _ in have) <= 2 else [])
        cand = {}
        for n2, lst in routed.items():
            if n2 == n or not lst: continue
            dmin = min(max(max(r[0]-t[2], t[0]-r[2], 0), max(r[1]-t[3], t[1]-r[3], 0)) for (l, r) in lst for t in zone)
            if dmin < 3.0: cand[n2] = dmin
        if not cand:
            if os.environ.get('FM_DBG'): print('  rip: net', n, 'blocked by fixed shapes only, miss', miss, flush=True)
            return None
        failcnt[n] = failcnt.get(n, 0) + 1
        vic = [v for v in cand if rnd.random() < 0.6] or [min(cand, key=cand.get)]
        for v in vic: routed[v] = []; nrip += 1
        queue = [n] + vic + [q for q in queue if q not in vic]
        if os.environ.get('FM_DBG'): print(f'  rip it={it}: net {n} fails -> rip {vic}', flush=True)
    return {n: len(v) for n, v in routed.items()}, it, routed

# ==== C-batch (2026-12-25): flat strip cells (generic builder: diffusion strips -> poly stubs/pads -> grid_route) ================================
def _xend(items, x0, gg):
    x = x0 + ACT_ENC; prev = None
    for it in items:
        k = it[0]
        if len(it) > 2: x += it[2]
        if prev == 'c' and k == 'g' or prev == 'g' and k == 'c': x += CONT_GATE
        elif prev == 'g' and k == 'g': x += 2*CONT_GATE + CONT if gg is None else gg
        x += CONT if k == 'c' else POLY_W; prev = k
    return x + ACT_ENC
def _rsp(a, b):
    """True if two rects (x0,y0,x1,y1) are closer than 0.6 (or overlap) in both axes"""
    dx = max(a[0]-b[2], b[0]-a[2], 0); dy = max(a[1]-b[3], b[1]-a[3], 0)
    return dx < 0.6-1e-6 and dy < 0.6-1e-6
def _lite_drc(fixed, routed):
    """in-memory width / space check of the routed result (m1, m2 width+space 0.6, via1 exactly 0.4 square + space 0.6); returns number of violations"""
    def reg(layer, extra=()):
        R = pya.Region()
        for (l, r, n) in fixed:
            if l == layer: R.insert(pya.Box(round(r[0]*1000), round(r[1]*1000), round(r[2]*1000), round(r[3]*1000)))
        for lst in routed.values():
            for (l, r) in lst:
                if l == layer: R.insert(pya.Box(round(r[0]*1000), round(r[1]*1000), round(r[2]*1000), round(r[3]*1000)))
        return R.merged()
    bad = 0; det = []
    for lay in (0, 1):
        R = reg(lay); a, b_ = R.space_check(600).count(), R.width_check(600).count(); bad += a + b_; det.append((lay, 'sp', a, 'w', b_))
    V = reg('v'); a = V.space_check(600).count(); b_ = sum(1 for p in V.each() if not (p.bbox().width() == 400 and p.bbox().height() == 400 and p.is_box())); bad += a + b_; det.append(('v', a, b_))
    if os.environ.get('FM_DBG') and bad: print('   lite detail', det, flush=True)
    return bad
def _repair_notches(fixed, routed, passes=3):
    """close same-net notches (m1 / m2 gaps < 0.6 between routed pieces): fill the gap box, widened by 0.4 on both sides along the facing edges so that the new neck is >= 0.6 wide
    (anchored on both pieces). Pieces of different nets are >= 0.6 apart by construction, so any gap < 0.6 is a same-net notch. Result is re-checked by _lite_drc."""
    for _ in range(passes):
        nfix = 0
        for lay in (0, 1):
            R = pya.Region()
            for (l, r, n) in fixed:
                if l == lay: R.insert(pya.Box(round(r[0]*1000), round(r[1]*1000), round(r[2]*1000), round(r[3]*1000)))
            for lst in routed.values():
                for (l, r) in lst:
                    if l == lay: R.insert(pya.Box(round(r[0]*1000), round(r[1]*1000), round(r[2]*1000), round(r[3]*1000)))
            R = R.merged()
            for ep in R.space_check(600, False, pya.Region.Projection).each():
                e1, e2 = ep.first, ep.second
                xs = [e1.p1.x, e1.p2.x, e2.p1.x, e2.p2.x]; ys = [e1.p1.y, e1.p2.y, e2.p1.y, e2.p2.y]
                x0, x1, y0, y1 = min(xs)/1000, max(xs)/1000, min(ys)/1000, max(ys)/1000
                if e1.dy() == 0 and e2.dy() == 0: ext = max(0.0, (0.6 - (x1-x0))/2 + 1e-9); ext = -(-ext*10//1)/10; x0 -= ext; x1 += ext          # horizontal facing edges: widen along x (neck >= 0.6)
                elif e1.dx() == 0 and e2.dx() == 0: ext = max(0.0, (0.6 - (y1-y0))/2 + 1e-9); ext = -(-ext*10//1)/10; y0 -= ext; y1 += ext
                else: continue
                if os.environ.get('FM_DBG'): print('    notch', lay, ep, '-> fill', (x0, y0, x1, y1), flush=True)
                routed.setdefault('__fill', []).append((lay, (x0, y0, x1, y1))); nfix += 1
        if not nfix: break
    return routed
def _post_landing(fixed, routed, ins, outs, pads, nets):
    """pin access (OpenROAD DRT needs a via-able pin shape): give every signal pin a metal2 landing (0.8 x 0.8) + via1, on its first pad / contact bar or, if that spot is blocked,
    on a metal1 stub (0.8 wide) from the pad / bar to the nearest free spot (|d| <= 3 um, vertical or horizontal). Free = >= 0.6 to every foreign metal1 / metal2 shape.
    Returns [(net, stub rect | None, landing rect)] or None. Landings are appended to routed['__land'] so later pins see them."""
    def rd(a, b): return max(max(a[0]-b[2], b[0]-a[2], 0), max(a[1]-b[3], b[1]-a[3], 0)) if False else (max(a[0]-b[2], b[0]-a[2], 0), max(a[1]-b[3], b[1]-a[3], 0))
    def clear(r, lay, net):
        for (l, q, n) in fixed:
            if l == lay and n != net:
                dx, dy = rd(r, q)
                if dx < 0.6-1e-6 and dy < 0.6-1e-6: return False
        for n2, lst in routed.items():
            if n2 == net: continue
            for (l, q) in lst:
                if l == lay:
                    dx, dy = rd(r, q)
                    if dx < 0.6-1e-6 and dy < 0.6-1e-6: return False
        return True
    out = []; W_ = max(q[2] for (l, q, n) in fixed if l == 0)
    todo = [(net, [p for (g, r, p) in pads if g['net'] == net][0], False) for net in ins] + [(net, nets[net][0], True) for net in outs]
    for net, base, is_out in todo:
        cx = round((base[0]+base[2])/2, 4); cy0 = round((base[1]+base[3])/2/0.2)*0.2
        if is_out: cy0 = min(max(cy0, base[1]+0.4), base[3]-0.4)
        cands = [(0.0, 0.0)] + [(sgn*d, 0.0) for d in [round(0.2*k, 1) for k in range(1, 16)] for sgn in (1, -1)] + [(0.0, sgn*d) for d in [round(0.2*k, 1) for k in range(1, 16)] for sgn in (1, -1)]
        cands.sort(key=lambda t: abs(t[0]) + abs(t[1]))
        done = None
        for (dy, dx) in cands:
            if is_out and (dy or dx) and False: continue
            lx, ly_ = round(cx+dx, 4), round(cy0+dy, 4); L = (round(lx-0.4, 4), round(ly_-0.4, 4), round(lx+0.4, 4), round(ly_+0.4, 4))
            if L[0] < 0.4 or L[2] > W_-0.4 or L[1] < 1.4 or L[3] > 18.6: continue
            stub = None
            if dy or dx:
                stub = (min(base[0], L[0]) if dx else base[0], min(base[1], L[1]), max(base[2], L[2]) if dx else base[2], max(base[3], L[3]))
                if dx: stub = (min(base[0], L[0]), base[1], max(base[2], L[2]), base[3]) if abs(dx) > 0 else stub
                if dy: stub = (base[0], min(base[1], L[1]), base[2], max(base[3], L[3]))
                if not clear(stub, 0, net): continue
            if not clear(L, 1, net) or not clear(L, 0, net): continue
            done = (net, stub, L); break
        if done is None:
            if os.environ.get('FM_DBG'): print(f'   landing fail net {net} base {base}', flush=True)
            return None
        out.append(done); routed.setdefault('__land', []).append((1, done[2]))
        if done[1]: routed['__land'].append((0, done[1]))
        else: routed['__land'].append((0, done[2]))
        routed['__land'] = routed['__land']
    return out
def flat_cell(name, N, P, ins, outs, GG=0.8, well_y0=None, NY0=2.0, PY1=17.6, padrows=(6.8, 8.4, 10.0), tmax=900, seed=1, pin_first=None, strip_gap=0.6, nplace=None, pplace=None, rtries=40, pref=2, landing=os.environ.get('LANDING', 'in'), max_iter=400):
    """generic flat cell. N / P = lists of strips (h, items) (N strips bottom-aligned at NY0, P strips top-aligned at PY1; items as strip()).
    Strips of one row are placed left to right (gap strip_gap; nplace/pplace = explicit x0 lists). A gate of an N and a P strip at the same x with the same net shares one poly bar,
    every other gate gets a poly stub to a pad row in the channel. Signal nets by grid_route. Schematic from the strip order."""
    def place(strips, pl):
        xs = []; x = 0.4
        for i, (h, items) in enumerate(strips):
            if pl and pl[i] is not None: x = pl[i]
            xs.append(x); x = round(_xend(items, x, GG) + strip_gap, 4)
        return xs
    NX, PX = place(N, nplace), place(P, pplace)
    xe = max([_xend(s[1], x, GG) for s, x in zip(N, NX)] + [_xend(s[1], x, GG) for s, x in zip(P, PX)])
    W = (int((xe + 0.4)/SITE_W - 1e-9) + 1)*SITE_W
    if well_y0 is None: well_y0 = round(PY1 - max(h for h, _ in P) - 1.2, 4)
    c = new(name, W, well_y0=well_y0)
    S = {}                                   # (kind, idx) -> (cs, gs, y0, y1)
    for kind, strips, xs in (('n', N, NX), ('p', P, PX)):
        for i, ((h, items), x0) in enumerate(zip(strips, xs)):
            y0, y1 = (NY0, NY0+h) if kind == 'n' else (PY1-h, PY1)
            cs, gs = strip(c, kind, y0, y1, items, x0, GG); S[(kind, i)] = (cs, gs, y0, y1)
    fixed = [(0, (0, -0.6, W, 0.6), None), (0, (0, H-0.6, W, H+0.6), None)]
    nets = {}
    def term(net, r): nets.setdefault(net, []).append(tuple(round(v, 4) for v in r))
    for (kind, i), (cs, gs, y0, y1) in S.items():
        for cx, net in cs:
            r = (cx-ACT_ENC, y0, cx+CONT+ACT_ENC, y1)
            if net in ('gnd', 'vdd'):
                r = (r[0], 0.0, r[2], y1) if net == 'gnd' else (r[0], y0, r[2], H)
                box(c, 'm1', *r); fixed.append((0, r, net)); continue
            box(c, 'm1', *r); fixed.append((0, r, net)); term(net, r)
    # gates
    ng = [(g[0], g[1], S[k][2], S[k][3]) for k in S if k[0] == 'n' for g in S[k][1]]
    pg = [(g[0], g[1], S[k][2], S[k][3]) for k in S if k[0] == 'p' for g in S[k][1]]
    G = []                                   # dict(x, net, kind: 'bar'|'n'|'p', polys: row -> [rects], rows: allowed rows)
    used = set()
    for a in ng:
        m = [j for j, b in enumerate(pg) if j not in used and abs(a[0]-b[0]) < 1e-6 and a[1] == b[1]]
        if m:
            b = pg[m[0]]; used.add(m[0])
            G.append(dict(x=a[0], net=a[1], kind='bar', y0=a[2]-GATE_EXT, y1=b[3]+GATE_EXT, lo=a[3]+0.8, hi=b[2]-1.6))
        else: G.append(dict(x=a[0], net=a[1], kind='n', y0=a[2]-GATE_EXT, lo=a[3]+0.8, hi=None))
    for j, b in enumerate(pg):
        if j not in used: G.append(dict(x=b[0], net=b[1], kind='p', y1=b[3]+GATE_EXT, lo=None, hi=b[2]-1.6))
    def _xr(k):
        cs_, gs_, y0_, y1_ = S[k]; items = (N if k[0] == 'n' else P)[k[1]][1]; x0_ = (NX if k[0] == 'n' else PX)[k[1]]
        return x0_ - 0.8, _xend(items, x0_, GG) + 0.8
    def ntop_at(x): return max([S[k][3] for k in S if k[0] == 'n' and _xr(k)[0] <= x <= _xr(k)[1]] or [-9])
    def pbot_at(x): return min([S[k][2] for k in S if k[0] == 'p' and _xr(k)[0] <= x <= _xr(k)[1]] or [99])
    def rows_of(g):
        lo = max(ntop_at(g['x']) + 0.8, g['lo'] or -9); hi = min(pbot_at(g['x']) - 1.6, g['hi'] or 99)
        return [r for r in padrows if lo-1e-6 <= r <= hi+1e-6]
    def geom(g, r):
        """(poly rects, m1 pad rect) of gate g with its pad at row r"""
        gx = g['x']; pad = (round(gx-0.2, 4), r, round(gx+0.6, 4), round(r+0.8, 4))
        if g['kind'] == 'bar': polys = [(gx, g['y0'], gx+POLY_W, g['y1']), pad]
        elif g['kind'] == 'n': polys = [(gx, g['y0'], gx+POLY_W, r+0.8), pad]
        else: polys = [(gx, r, gx+POLY_W, g['y1']), pad]
        return polys, pad
    for g in G:
        g['rows'] = rows_of(g)
        if not g['rows']: raise SystemExit(f'{name}: no pad row for gate {g["net"]} at x={g["x"]}')
    def okpair(g1, r1, g2, r2):
        if g1['net'] == g2['net']: return True
        p1, m1_ = geom(g1, r1); p2, m2_ = geom(g2, r2)
        if any(_rsp(a, b) for a in p1 for b in p2): return False
        return not _rsp(m1_, m2_)
    import random as _r, time as _t
    rr = _r.Random(seed); t0 = _t.time(); res = None; ntry = 0
    order = sorted(range(len(G)), key=lambda i: G[i]['x'])
    def assign():
        asg = {}
        def rec(k):
            if k == len(order): return True
            i = order[k]; g = G[i]; rows = list(g['rows']); rr.shuffle(rows)
            for r in rows:
                if all(okpair(g, r, G[j], asg[j]) for j in asg if abs(G[j]['x']-g['x']) < 2.6):
                    asg[i] = r
                    if rec(k+1): return True
                    del asg[i]
            return False
        return asg if rec(0) else None
    while res is None and _t.time() - t0 < tmax:
        ntry += 1; ta = _t.time(); asg = assign()
        if os.environ.get('FM_DBG'): print(f'  {name}: assign try {ntry} {_t.time()-ta:.1f}s ok={asg is not None}', flush=True)
        if asg is None: raise SystemExit(f'{name}: no pad row assignment exists')
        pf = list(fixed); pn = {k: list(v) for k, v in nets.items()}; pads = []
        for i, g in enumerate(G):
            polys, pad = geom(g, asg[i]); pf.append((0, pad, g['net'])); pn.setdefault(g['net'], []).append(pad); pads.append((g, asg[i], pad))
        ta = _t.time(); res = grid_route2(c, name, W, pf, pn, seed=ntry, PREF=pref, max_iter=max_iter)
        if os.environ.get('FM_DBG'): print(f'  {name}: route try {ntry} {_t.time()-ta:.1f}s ok={res is not None}', flush=True)
        if res is not None:
            nbad = _lite_drc(pf, res[2])
            if nbad: _repair_notches(pf, res[2]); nbad = _lite_drc(pf, res[2])
            if os.environ.get('FM_DBG'): print(f'  {name}: lite drc {nbad}', flush=True)
            if nbad: res = None
        if res is not None:
            land = _post_landing(pf, res[2], ins, outs, pads, nets)
            if land is None:
                if os.environ.get('FM_DBG'): print(f'  {name}: no free pin landing, retry', flush=True)
                res = None
    if res is None: raise SystemExit(f'{name}: grid router failed ({ntry} pad-row assignments, {tmax} s)')
    st, t, routed = res
    print(f'{name}: pad assignments tried {ntry}, W={W:.1f}, gates {len(G)}', flush=True)
    first = {}
    for g, r, pad in pads:
        polys, _ = geom(g, r)
        for pr in polys: box(c, 'poly', *pr)
        box(c, 'pcon', g['x'], r+0.2, g['x']+CONT, r+0.6); box(c, 'm1', *pad); first.setdefault(g['net'], pad)
    for n, lst in routed.items():
        for (l, rr_) in lst: box(c, 'm1' if l == 0 else 'm2' if l == 1 else 'v1', *rr_)
    for lay in (('m1', 'm2') if os.environ.get('FM_CLOSE') else ()):      # close same-net notches / slivers (< 0.6) left by the router (different nets are >= 0.6 apart by construction)
        Rg = pya.Region(c.shapes(LY[lay])).merged(); add = Rg.sized(299, 5).sized(-299, 5) - Rg
        if not add.is_empty(): c.shapes(LY[lay]).insert(add)
    for net, stub, r in land:
        if stub: box(c, 'm1', *stub)
        box(c, 'm2', *r); box(c, 'v1', (r[0]+r[2])/2-0.2, (r[1]+r[3])/2-0.2, (r[0]+r[2])/2+0.2, (r[1]+r[3])/2+0.2)
    pf_ = pin_first or {}
    for net in ins: pin(name, c, net, *first[net], 'INPUT')
    for net in outs:
        pin(name, c, net, *(pf_.get(net) or nets[net][0]), 'OUTPUT')
    # schematic from the strips
    lines = [f'.subckt {name} {" ".join(ins + outs)} vdd gnd']; mi = 0
    for kind, strips in (('p', P), ('n', N)):
        for si, (h, items) in enumerate(strips):
            def node(idx, step):
                j = idx + step
                if j < 0 or j >= len(items): raise SystemExit(f'{name}: strip end at a gate ({kind}{si})')
                k, n = items[j][0], items[j][1]
                return n if k == 'c' else f'{kind}s{si}_{min(idx, j)}'
            for idx, it in enumerate(items):
                if it[0] != 'g': continue
                mi += 1
                lines.append(f'M{mi} {node(idx, -1)} {it[1]} {node(idx, +1)} {"vdd pfet" if kind == "p" else "gnd nfet"} w={h:g}u l=0.4u')
    lines.append('.ends'); spice.append('\n'.join(lines))
    return ntry


# ---- C1: DFFRSX1 (async reset + async set, reset dominates) and EDFFX1 (enable flip-flop Q <= E ? D : Q) ------------------------------------
def c1_cells():
    CH = (5.2, 6.8, 8.4, 10.0, 11.6)
    # DFFRSX1: DFFPOSX1 core (no mi / Q inverters) + AOI21(m,SN,rst)->mi + AOI21(s,SN,rst)->Q + INV(RN)->rst.  Y = !(A*B + C): rst=1 forces mi=0 / Q=0 (reset wins over set),
    # rst=0 & SN=0 forces mi=1 / Q=1, both inactive: plain inverters of m / s (no static contention, as DFFRX1 / DFFSX1).
    N = [(4, [('c','gnd'), ('g','CLK'), ('c','cb')]),
         (2, [('c','gnd'), ('g','D'), ('g','cb'), ('c','m'), ('g','CLK'), ('g','mi'), ('c','gnd'), ('g','mi'), ('g','CLK'), ('c','s'), ('g','cb'), ('g','Q'), ('c','gnd')]),
         (4, [('c','gnd'), ('g','SN'), ('g','m'), ('c','mi'), ('g','rst'), ('c','gnd')]),
         (4, [('c','gnd'), ('g','SN'), ('g','s'), ('c','Q'), ('g','rst'), ('c','gnd')]),
         (2, [('c','gnd'), ('g','RN'), ('c','rst')])]
    P = [(8, [('c','vdd'), ('g','CLK'), ('c','cb')]),
         (4, [('c','vdd'), ('g','D'), ('g','CLK'), ('c','m'), ('g','cb'), ('g','mi'), ('c','vdd'), ('g','mi'), ('g','cb'), ('c','s'), ('g','CLK'), ('g','Q'), ('c','vdd')]),
         (4.6, [('c','p1'), ('g','SN'), ('c','vdd'), ('g','m'), ('c','p1'), ('g','rst'), ('c','mi')]),
         (4.6, [('c','p2'), ('g','SN'), ('c','vdd'), ('g','s'), ('c','p2'), ('g','rst'), ('c','Q')]),
         (4, [('c','vdd'), ('g','RN'), ('c','rst')])]
    flat_cell('DFFRSX1', N, P, ['CLK', 'D', 'SN', 'RN'], ['Q'], GG=None, padrows=CH, tmax=1200)

    # EDFFX1: DFFPOSX1 topology whose master input stage is a clocked mux: pull-down cb*(E*D + eb*Q), pull-up CLK*((E|D)*(eb|Q)) (dual); eb = !E.  Q is fed back from the output inverter.
    # Gate orders of the N and P diffusion rows were chosen by an exhaustive Euler-trail search (euler.py) so that every gate sits in one poly column shared by N and P
    # (master: cb CLK | E D | mi Q eb, slave: cb CLK | mi Q): no crossed clock columns, 2 breaks in the master, 1 in the slave.
    N = [(4, [('c','gnd'), ('g','CLK'), ('c','cb')]),
         (2, [('c','gnd'), ('g','E'), ('c','eb')]),
         (3, [('c','n1'), ('g','cb'), ('c','m'), ('g','CLK'), ('c','bk')]),
         (3, [('c','n1'), ('g','E'), ('g','D'), ('c','gnd')]),
         (3, [('c','bk'), ('g','mi'), ('c','gnd'), ('g','Q'), ('g','eb'), ('c','n1')]),
         (2, [('c','gnd'), ('g','m'), ('c','mi')]),
         (2, [('c','sb2'), ('g','cb'), ('c','s'), ('g','CLK'), ('c','sb1')]),
         (2, [('c','sb1'), ('g','mi'), ('c','gnd'), ('g','Q'), ('c','sb2')]),
         (4, [('c','gnd'), ('g','s'), ('c','Q')])]
    P = [(8, [('c','vdd'), ('g','CLK'), ('c','cb')]),
         (4, [('c','vdd'), ('g','E'), ('c','eb')]),
         (6, [('c','pc'), ('g','cb'), ('c','m'), ('g','CLK'), ('c','pa')]),
         (6, [('c','pa'), ('g','E'), ('c','py'), ('g','D'), ('c','pa')]),
         (6, [('c','pc'), ('g','mi'), ('c','vdd'), ('g','Q'), ('c','py'), ('g','eb'), ('c','vdd')]),
         (4, [('c','vdd'), ('g','m'), ('c','mi')]),
         (4, [('c','pa1'), ('g','cb'), ('c','s'), ('g','CLK'), ('c','pa2')]),
         (4, [('c','pa1'), ('g','mi'), ('c','vdd'), ('g','Q'), ('c','pa2')]),
         (8, [('c','vdd'), ('g','s'), ('c','Q')])]
    flat_cell('EDFFX1', N, P, ['CLK', 'D', 'E'], ['Q'], GG=None, padrows=CH, tmax=1500)

# ---- C2 cells -----------------------------------------------------------------------------------------------------------------------
def c2_cells():
    G4 = None
    flat_cell('NAND4X1', [(8, [('c','gnd'), ('g','A'), ('g','B'), ('g','C'), ('g','D'), ('c','Y')])],
              [(4, [('c','vdd'), ('g','A'), ('c','Y'), ('g','B'), ('c','vdd'), ('g','C'), ('c','Y'), ('g','D'), ('c','vdd')])], ['A','B','C','D'], ['Y'], GG=G4, padrows=(11.2,))
    flat_cell('NOR4X1', [(2, [('c','gnd'), ('g','A'), ('c','Y'), ('g','B'), ('c','gnd'), ('g','C'), ('c','Y'), ('g','D'), ('c','gnd')])],
              [(8, [('c','vdd'), ('g','A'), ('g','B'), ('g','C'), ('g','D'), ('c','Y')])], ['A','B','C','D'], ['Y'], GG=G4, padrows=(5.6, 7.2))
    flat_cell('AOI211X1', [(4, [('c','gnd'), ('g','A'), ('g','B'), ('c','Y'), ('g','C'), ('c','gnd'), ('g','D'), ('c','Y')])],
              [(6.4, [('c','p1'), ('g','A'), ('c','vdd'), ('g','B'), ('c','p1'), ('g','C'), ('g','D'), ('c','Y')])], ['A','B','C','D'], ['Y'], GG=G4, padrows=(6.8, 8.4))
    flat_cell('OAI211X1', [(6, [('c','n1'), ('g','A'), ('c','gnd'), ('g','B'), ('c','n1'), ('g','C'), ('g','D'), ('c','Y')])],
              [(6.4, [('c','vdd'), ('g','A'), ('g','B'), ('c','Y'), ('g','C'), ('c','vdd'), ('g','D'), ('c','Y')])], ['A','B','C','D'], ['Y'], GG=G4, padrows=(9.0,))

# C-batch cells, added step by step (CSTEP env limits the build to the first n steps; default = all)
CSTEP = int(os.environ.get('CSTEP', 5 if ALL else 0))
if CSTEP >= 1: c1_cells()
if CSTEP >= 2: c2_cells()

here = os.path.dirname(os.path.abspath(globals().get('__file__', 'x')))
outd = globals().get('out', here)
# ---- scale design space (lambda 0.2) -> FP5 (lambda 0.3) -----------------------------------------------------------------
import re
for ci in ly.each_cell():
    ci.transform_into(pya.ICplxTrans(K))
for m in meta.values():
    m['W'] = m['W']*K; m['pins'] = [(t, d, tuple(v*K for v in r)) for t, d, r in m['pins']]
for n in obs: obs[n] = [tuple(v*K for v in r) for r in obs[n]]
H *= K; RAIL *= K
def _sc(mm):
    f = lambda v: ('%g' % round(float(v)*K, 4))
    return 'w=' + f(mm[1]) + 'u l=' + f(mm[2]) + 'u'
spice[:] = [re.sub(r'w=([\d.]+)u l=([\d.]+)u', _sc, sp_) for sp_ in spice]
ly.write(os.path.join(outd, 'fp5n_cells.gds'))
open(os.path.join(outd, 'fp5n_cells.spice'), 'w').write('* FP5 native cells fp5n (schematic of the generated layouts)\n' + '\n'.join(spice) + '\n')
lef = ['# FP5 native cells fp5n - LEF skeleton from gen_cells.py (signal pins only)', 'VERSION 5.8 ;']
for n, m in meta.items():
    lef += [f"MACRO {n}", "  CLASS CORE ;", f"  ORIGIN 0 0 ;", f"  SIZE {m['W']:.3f} BY {H:.3f} ;", "  SYMMETRY X Y ;", "  SITE core ;"]
    for t, d, r in m['pins']:
        lef += [f"  PIN {t}", f"    DIRECTION {d} ;", "    PORT", "      LAYER metal1 ;", f"        RECT {r[0]:.3f} {r[1]:.3f} {r[2]:.3f} {r[3]:.3f} ;", "    END", f"  END {t}"]
    for t, y, u in (('gnd', 0.0, 'GROUND'), ('vdd', H, 'POWER')):
        lef += [f"  PIN {t}", "    DIRECTION INOUT ;", f"    USE {u} ;", "    SHAPE ABUTMENT ;", "    PORT", "      LAYER metal1 ;", f"        RECT 0.000 {y-RAIL/2:.3f} {m['W']:.3f} {y+RAIL/2:.3f} ;", "    END", f"  END {t}"]
    if n in obs:
        lef += ['  OBS', '    LAYER metal2 ;'] + [f'      RECT {r[0]:.3f} {r[1]:.3f} {r[2]:.3f} {r[3]:.3f} ;' for r in obs[n]] + ['  END']
    lef.append(f"END {n}\n")
open(os.path.join(outd, 'fp5n_cells.lef'), 'w').write('\n'.join(lef) + '\nEND LIBRARY\n')
print('cells:', {n: m['W'] for n, m in meta.items()})
# lefchk: rebuild pin ports (full metal1 + connected metal2) and OBS (metal1+metal2) from the GDS connectivity
_l = os.path.join(outd, 'fp5n_cells.lef'); _g = os.path.join(outd, 'fp5n_cells.gds')
if os.system(f'klayout -b -zz -r {here}/lefchk/lef_from_gds.py -rd gds={_g} -rd lef={_l} -rd out={_l}.new') == 0: os.replace(_l + '.new', _l)
