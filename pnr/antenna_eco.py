"""Last-mile antenna fixes on a finished route, without touching existing wires.
For each failing pin: replace a nearby filler with a diode and find a legal metal-1 path from the pin to it.
Writes Tcl for OpenROAD (pnr/antenna_eco.tcl). usage: antenna_eco.py <chip gds> <violation list>"""
import ast, sys, re, collections, klayout.db as k
GDS, LST = sys.argv[1:3]; P = 'tools/orfs/flow/platforms/sky130hd/lef/'
S = 85; HW, SP = 70, 140                                            # search step, half wire width, spacing (nm)
lef = open(P + 'sky130_fd_sc_hd_merged.lef').read()
def pin_rects(m, p):
    b = re.search(r'MACRO ' + m + r'\n.*?PIN ' + re.escape(p) + r'\n(.*?)END ' + re.escape(p) + r'\n', lef, re.S).group(1); b = b[b.index('LAYER li1'):]
    return [tuple(int(round(float(v) * 1000)) for v in r) for r in re.findall(r'RECT\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+) ;', b.split('LAYER met1')[0])]
def place(r, box, o):                                               # cell to chip, R0 / MX / MY / R180
    x0, y0, x1, y1 = box; a, b, c, d = r
    if o in ('MX', 'R180'): b, d = (y1 - y0) - d, (y1 - y0) - b
    if o in ('MY', 'R180'): a, c = (x1 - x0) - c, (x1 - x0) - a
    return (x0 + a, y0 + b, x0 + c, y0 + d)
g = k.Layout(); g.read(GDS); top = g.top_cell()
out = []; used = []
for ln in open(LST):
    inst, pin, master, net, orient, bx, fills, diodes = ast.literal_eval(ln); area = k.Box(bx[0] - 14000, bx[1] - 6000, bx[2] + 14000, bx[3] + 6000)
    it = k.RecursiveShapeIterator(g, top, g.layer(68, 20), area, True); m1 = k.Region(it).merged(); it = k.RecursiveShapeIterator(g, top, g.layer(67, 44), area, True); cut = k.Region(it).merged()
    li = k.Region(k.RecursiveShapeIterator(g, top, g.layer(67, 20), area, True)).merged()
    prs = [place(r, bx, orient) for r in pin_rects(master, pin)]; pinr = k.Region([k.Box(*r) for r in prs]).merged()
    # existing metal 1 sitting on this pin belongs to the net
    own = (m1).interacting(cut & pinr) ; obst = (m1 - own).merged(); free = k.Region(area) - obst.sized(SP + HW, 2)
    def ok(x, y, _c={}):
        q = (x, y)
        if q not in _c: _c[q] = not (free & k.Region(k.Box(x - 1, y - 1, x + 1, y + 1))).is_empty()
        return _c[q]
    def via_ok(x, y, lir):                                          # contact plus its metal pads
        v = k.Region(k.Box(x - 85, y - 85, x + 85, y + 85)); pad = k.Region(k.Box(x - 145, y - 115, x + 145, y + 115))
        if not (v - lir).is_empty(): return False
        if not (cut & v.sized(190)).is_empty() and (cut & k.Region(k.Box(x - 85, y - 85, x + 85, y + 85))).area() != 170 * 170: return False
        return (pad.sized(SP, 2) & obst).is_empty()
    tg = {}
    for db in diodes:                                               # diode of the same net already there
        r = place(pin_rects('sky130_fd_sc_hd__diode_2', 'DIODE')[0], db[0], db[1]); tg[r] = ('old', db)
    for fb, fo, fm, fn in fills:
        w = (fb[2] - fb[0]) // 460
        if w < 2: continue
        for off in ([0] if w == 2 else [0, w - 2] + ([2, 4] if w == 8 else [])):
            b = (fb[0] + off * 460, fb[1], fb[0] + (off + 2) * 460, fb[3]); tg[place(pin_rects('sky130_fd_sc_hd__diode_2', 'DIODE')[0], b, fo)] = ('new', (fb, fo, fn, off, w))
    # breadth-first search on metal 1 from every legal start on the pin
    q = collections.deque(); prev = {}
    for cb in (cut & pinr).each():                                  # the pin's existing contacts
        b = cb.bbox(); p = (b.center().x, b.center().y)
        if b.width() == 170 and b.height() == 170 and ok(*p): q.append(p); prev[p] = None
    v1 = k.Region(k.RecursiveShapeIterator(g, top, g.layer(68, 44), area, True)).merged()
    if not q:                                                        # otherwise the vias on the pin's own metal-1 wire
        for cb in (v1 & own).each():
            p = (cb.bbox().center().x, cb.bbox().center().y)
            if ok(*p): q.append(p); prev[p] = None
    for r in prs:
        for x in range((r[0] + 85) // 5 * 5, r[2] - 84, 5):
            if (x - bx[0]) % S: continue
            for y in range((r[1] + 85) // 5 * 5, r[3] - 84, 5):
                if (y - bx[1]) % S: continue
                if ok(x, y) and via_ok(x, y, pinr): q.append((x, y)); prev[x, y] = None
    seeds = {p for p in q if not (v1 & k.Region(k.Box(p[0] - 10, p[1] - 10, p[0] + 10, p[1] + 10))).is_empty()}; st = len(q); hit = None
    while q and not hit:
        x, y = q.popleft()
        for r, t in tg.items():
            if r[0] + 85 <= x <= r[2] - 85 and r[1] + 85 <= y <= r[3] - 85 and via_ok(x, y, k.Region(k.Box(*r))): hit = (x, y, t); break
        if hit: break
        for dx, dy in ((S, 0), (-S, 0), (0, S), (0, -S)):
            n = (x + dx, y + dy)
            if n not in prev and area.contains(k.Point(*n)) and ok(*n): prev[n] = (x, y); q.append(n)
    if not hit: print('NO PATH', inst, pin, 'starts', st, 'targets', len(tg), 'contacts', [c.bbox().to_s() for c in (cut & pinr).each()], 'pin', prs, 'own', [c.bbox().to_s() for c in own.each()]); continue
    pt = []; p = hit[:2]
    while p: pt.append(p); p = prev[p]
    pt = pt[::-1]; pts = [pt[0]] + [b for a, b, e in zip(pt, pt[1:], pt[2:]) if (b[0] - a[0], b[1] - a[1]) != (e[0] - b[0], e[1] - b[1])] + ([pt[-1]] if len(pt) > 1 else [])
    L = sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(pts, pts[1:])); print(inst, pin, '->', hit[2][0], 'diode, link', L / 1000, 'um,', len(pts) - 2, 'bends')
    exist = pts[0] in seeds or (cut & k.Region(k.Box(pts[0][0] - 85, pts[0][1] - 85, pts[0][0] + 85, pts[0][1] + 85))).area() == 170 * 170
    if hit[2][0] == 'new': fb, fo, fn, off, w = hit[2][1]; out.append('eco_diode {%s} {%s} %d %d %s %d %d' % (net, fn, fb[0], fb[1], fo, off, w))
    out.append('eco_wire {%s} {%s} %d' % (net, ' '.join('%d %d' % p for p in pts), exist))
    for a, b in zip(pts, pts[1:]): top.shapes(g.layer(68, 20)).insert(k.Box(min(a[0], b[0]) - 70, min(a[1], b[1]) - 70, max(a[0], b[0]) + 70, max(a[1], b[1]) + 70))
open('pnr/antenna_eco_cmds.tcl', 'w').write('\n'.join(out) + '\n')
