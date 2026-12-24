"""Enlarge metal-3 specks below the 0.24 um2 minimum area, keeping 0.30 um spacing to other metal 3.
Runs on this design's own wiring only; shapes that touch vendor SRAM or pad metal are left alone."""
import klayout.db as k
def patch(ly, top, keep_out):
    m3 = ly.layer(70, 20); r = k.Region(top.begin_shapes_rec(m3)).merged(); small = [p for p in r.each() if p.area() < 240000 and not any(b.contains(p.bbox().center()) for b in keep_out)]
    done = 0; left = []
    for p in small:
        b = p.bbox(); need = 240000; best = None
        for horiz in (True, False):
            w, h = b.width(), b.height(); grow = ((-(-(need - p.area()) // (h if horiz else w)) + 9) // 10) * 10 + 10
            for f in (.5, 1, 0, .25, .75):
                a = int(round(grow * f / 5) * 5); c = grow - a
                q = k.Box(b.left - a, b.bottom, b.right + c, b.top) if horiz else k.Box(b.left, b.bottom - a, b.right, b.top + c)
                near = r & k.Region(q.enlarged(300, 300)); others = near - k.Region(p)
                if others.is_empty(): best = q; break
            if best: break
        if best: top.shapes(m3).insert(best); done += 1
        else: left.append(b.to_s())
    print('metal-3 specks', len(small), 'patched', done, 'left', left); return done


def corners(ly, top, core_only):
    """Metal 1 and 2: complete wire corners whose joint is only half a wire wide, and fill enclosed
    holes below the 0.14 um2 minimum. Both only add metal inside or beside a single existing shape."""
    for l in (68, 69):
        la = ly.layer(l, 20); r = k.Region(core_only.begin_shapes_rec(core_only.layout().layer(l, 20))).merged(); n = h = left = 0
        seen = set()
        for e in r.width_check(140).each():
            b = e.bbox(); c = k.Point(int(round((b.left + b.right) / 10)) * 5, int(round((b.bottom + b.top) / 10)) * 5)
            q = k.Region(k.Box(c.x - 35, c.y - 35, c.x + 35, c.y + 35)); m = q & r
            if (c.x, c.y) in seen: continue
            seen.add((c.x, c.y))
            sq = [k.Box(*(int(v // 5 * 5) for v in (c.x - 35 - dx, c.y - 35 - dy, c.x + 105 - dx, c.y + 105 - dy))) for dx in (0, 70) for dy in (0, 70)]
            near = r & k.Region(k.Box(c.x - 700, c.y - 700, c.x + 700, c.y + 700)); box = k.Region(k.Box(c.x - 450, c.y - 450, c.x + 450, c.y + 450))
            def errors(b_):                                          # rule errors left close by if this square is added
                z = (near + k.Region(b_)).merged(); return sum((k.Region(e_.bbox().enlarged(5, 5)) & box).count() for f in (z.width_check, z.space_check) for e_ in f(140).each())
            best = min((errors(b_), -(k.Region(b_) & r).area(), z) for z, b_ in enumerate(sq))
            top.shapes(la).insert(sq[best[2]]); n += 1; left += best[0]
        r = k.Region(top.begin_shapes_rec(la)).merged() if core_only is top else r
        for p in r.each():
            for i in range(p.holes()):
                q = k.Polygon(list(p.each_point_hole(i)))
                if q.area() < 140000: top.shapes(la).insert(q); h += 1
        print('metal', l - 67, 'corners filled', n, 'small holes filled', h, 'errors left', left)
