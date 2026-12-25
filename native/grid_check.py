# every vertex of fp5n_cells.gds on the 0.15 um LEF MANUFACTURINGGRID (fp5_osu.lef line 24)
import pya, os
D = os.path.dirname(os.path.abspath(globals().get('__file__', 'x')))
ly = pya.Layout(); ly.read(D + '/fp5n_cells.gds'); bad = 0; n = 0
for c in ly.each_cell():
    for li in ly.layer_indexes():
        for s in c.shapes(li).each():
            if s.is_text(): continue
            for p in s.polygon.each_point_hull():
                n += 1
                if p.x % 150 or p.y % 150: bad += 1
print(f'grid check: {n} vertices, {bad} off the 0.15 um grid')
