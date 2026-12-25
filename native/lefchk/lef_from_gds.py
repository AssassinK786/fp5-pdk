# Post-process fp5n_cells.lef: signal PIN ports = full GDS metal1 + connected metal2 of that net (via v1 connectivity,
# labels), OBS = remaining metal1 (minus pin/rail rects) and metal2.  usage: klayout -b -zz -r lef_from_gds.py -rd gds=... -rd lef=... -rd out=...
import pya, re
gds=globals().get('gds'); lef=globals().get('lef'); out=globals().get('out')
ly=pya.Layout(); ly.read(gds); u=ly.dbu
LY={n:ly.layer(g,0) for n,g in dict(m1=49,v1=50,m2=51).items()}
def rects(reg):
    o=[]
    for p in reg.merged().each():
        for t in p.decompose_trapezoids(pya.Polygon.TD_simple): b=t.bbox(); o.append((b.left*u,b.bottom*u,b.right*u,b.top*u))
    return sorted(set(o),key=lambda r:(r[1],r[0]))
def fmt(layer,rs): return [f'    LAYER {layer} ;']+[f'      RECT {r[0]:.3f} {r[1]:.3f} {r[2]:.3f} {r[3]:.3f} ;' for r in rs]
txt=open(lef).read(); res=[]
def sub(m):
    name,body=m.groups(); c=ly.cell(name)
    m1=pya.Region(c.begin_shapes_rec(LY['m1'])).merged(); m2=pya.Region(c.begin_shapes_rec(LY['m2'])).merged(); v1=pya.Region(c.begin_shapes_rec(LY['v1']))
    texts=[(sh.text.string,sh.text.x,sh.text.y) for sh in c.shapes(LY['m1']).each() if sh.is_text()]
    m1p=list(m1.each()); m2p=list(m2.each()); par=list(range(len(m1p)+len(m2p)))
    def f(i):
        while par[i]!=i: par[i]=par[par[i]]; i=par[i]
        return i
    for v in v1.each():
        vr=pya.Region(v); a=[i for i,p in enumerate(m1p) if not (pya.Region(p)&vr).is_empty()]; b=[len(m1p)+i for i,p in enumerate(m2p) if not (pya.Region(p)&vr).is_empty()]
        for x in a+b: par[f(x)]=f(a[0]) if a else f(x)
    lab={}
    for s,x,y in texts:
        for i,p in enumerate(m1p):
            if p.bbox().contains(pya.Point(x,y)) and not (pya.Region(p)&pya.Region(pya.Box(x,y,x,y).enlarged(1,1))).is_empty(): lab.setdefault(f(i),set()).add(s)
    for k,v in lab.items():
        if len(v)>1: print('SHORT?',name,v)
    net={}  # label -> (m1 region, m2 region)
    for k,v in lab.items():
        for s in v: net.setdefault(s,[pya.Region(),pya.Region()])
        s=sorted(v)[0]
        for i,p in enumerate(m1p):
            if f(i)==k: net[s][0].insert(p)
        for i,p in enumerate(m2p):
            if f(len(m1p)+i)==k: net[s][1].insert(p)
    pinreg1=pya.Region(); pinreg2=pya.Region()
    def pinsub(pm):
        pn,pb=pm.groups()
        if pn in('vdd','gnd'):
            for r in re.findall(r'RECT ([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+)',pb): pinreg1.insert(pya.Box(*[round(float(v)*1000) for v in r]))
            return pm.group(0)
        r1,r2=net[pn]; pinreg1.insert(r1); pinreg2.insert(r2)
        d=re.search(r'DIRECTION \w+ ;',pb)[0]
        s=f'  PIN {pn}\n    {d}\n    PORT\n'+'\n'.join(fmt('metal1',rects(r1)))+'\n'
        if not r2.is_empty(): s+='\n'.join(fmt('metal2',rects(r2)))+'\n'
        return s+f'    END\n  END {pn}\n'
    body2=re.sub(r'  PIN (\S+)\n(.*?)  END \1\n',pinsub,body,flags=re.S)
    body2=re.sub(r'  OBS\n.*?  END\n','',body2,flags=re.S)
    o1=(m1-pinreg1.merged()); o2=(m2-pinreg2.merged()); obs=[]
    if not o1.is_empty(): obs+=fmt('metal1',rects(o1))
    if not o2.is_empty(): obs+=fmt('metal2',rects(o2))
    # P3: cut-layer OBS over every internal via1 so the router cannot place a cut on/abutting it (merged cut -> DRC 8.1)
    vr=rects(pya.Region(c.begin_shapes_rec(LY['v1'])))
    if vr: obs+=fmt('via',vr)
    if obs: body2=body2.rstrip('\n')+'\n  OBS\n'+'\n'.join(obs)+'\n  END\n'
    return f'MACRO {name}{body2}END {name}\n'
open(out,'w').write(re.sub(r'MACRO (\S+)(.*?)END \1\n',sub,txt,flags=re.S))
