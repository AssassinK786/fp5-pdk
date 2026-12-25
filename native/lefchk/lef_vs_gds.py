# usage: klayout -b -zz -r lef_vs_gds.py   -> prints per-cell LEF-vs-GDS table
import pya, re, os
D=os.path.dirname(os.path.abspath(__file__))+'/..'
ly=pya.Layout(); ly.read(D+'/fp5n_cells.gds')
L={n:ly.layer(g,0) for n,g in dict(m1=49,m2=51).items()}
txt=open(D+'/fp5n_cells.lef').read()
for m in re.finditer(r'MACRO (\S+)(.*?)END \1\n',txt,re.S):
    name,body=m.groups(); c=ly.cell(name)
    sz=re.search(r'SIZE ([\d.]+) BY ([\d.]+)',body); w,h=float(sz[1]),float(sz[2])
    # boundary: bbox of nwell/active? use cell bbox minus rail overhang: compare x-extent only
    bb=c.dbbox(); 
    res=[]
    reg={k:pya.Region(c.begin_shapes_rec(L[k])).merged() for k in L}
    texts=[(sh.text.string,sh.text.x*ly.dbu,sh.text.y*ly.dbu) for sh in c.shapes(L['m1']).each() if sh.is_text()]
    pins={}
    for pm in re.finditer(r'PIN (\S+)(.*?)END \1\n',body,re.S):
        pn,pb=pm.groups()
        if pn in('vdd','gnd'): continue
        rects=[tuple(map(float,r)) for r in re.findall(r'RECT ([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+)',pb.split('LAYER metal2')[0])]
        ok=True; lab=True
        for r in rects:
            rr=pya.Region(pya.Box(*[round(v*1000) for v in r]))
            if not (rr-reg['m1']).is_empty(): ok=False
        # label of the pin inside its rect
        inl=[t for t in texts if t[0]==pn and any(r[0]-1e-6<=t[1]<=r[2]+1e-6 and r[1]-1e-6<=t[2]<=r[3]+1e-6 for r in rects)]
        # other-net labels on same merged m1 polygon
        bad=[]
        for poly in reg['m1'].each_merged():
            pr=pya.Region(poly)
            if any(not (pya.Region(pya.Box(*[round(v*1000) for v in r]))&pr).is_empty() for r in rects):
                for t in texts:
                    if pr.interacting(pya.Region(pya.Box(round(t[1]*1000),round(t[2]*1000),round(t[1]*1000),round(t[2]*1000)).enlarged(1,1))).is_empty()==False and t[0]!=pn: bad.append(t[0])
        res.append((pn,ok,bool(inl),sorted(set(bad))))
    # OBS m2 covers GDS m2
    obs2=pya.Region()
    for om in re.finditer(r'OBS(.*?)END\n',body,re.S):
        cur=None
        for ln in om[1].splitlines():
            if 'LAYER' in ln: cur=ln.split()[1]
            r=re.search(r'RECT ([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+)',ln)
            if r and cur=='metal2': obs2.insert(pya.Box(*[round(float(v)*1000) for v in r.groups()]))
    m2_unc=(reg['m2']-obs2.merged()).area()/1e6
    # pins on m2 in GDS?
    pinregs=pya.Region()
    for pm in re.finditer(r'PIN (\S+)(.*?)END \1\n',body,re.S):
        for r in re.findall(r'RECT ([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+)',pm[2]): pinregs.insert(pya.Box(*[round(float(v)*1000) for v in r]))
    m1_unc=(reg['m1']-pinregs.merged()).area()/1e6
    m1obs=bool(re.search(r'OBS.*?LAYER metal1',body,re.S))
    # GDS extent
    wx=(bb.right-bb.left)
    print(f"{name} SIZE={w}x{h} gdsbbox={bb.left:.2f}..{bb.right:.2f} x {bb.bottom:.2f}..{bb.top:.2f} m2_uncovered_by_OBS={m2_unc:.3f}um2 m1_not_in_pins={m1_unc:.2f}um2 OBS_m1={m1obs}")
    for p in res: print("   pin",p[0],"on_gds_m1=",p[1],"label_in_rect=",p[2],"other_labels_on_shape=",p[3])
