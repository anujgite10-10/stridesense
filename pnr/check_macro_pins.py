"""Connectivity check for SRAM and pad pins, done on the final GDS geometry.
Each pin must sit on the same piece of metal as the logic pins of its net, and on no other net's."""
import sys, collections, klayout.db as k
ly = k.Layout(); ly.read(sys.argv[1]); top = ly.top_cell(); L = {'li1': 67, 'met1': 68, 'met2': 69, 'met3': 70, 'met4': 71, 'met5': 72}
O = {'R0': lambda x, y: (x, y), 'R90': lambda x, y: (-y, x), 'R180': lambda x, y: (-x, -y), 'R270': lambda x, y: (y, -x), 'MX': lambda x, y: (x, -y), 'MY': lambda x, y: (-x, y), 'MXR90': lambda x, y: (y, x), 'MYR90': lambda x, y: (-y, -x)}
def place(p):                                           # pin shape from cell to chip coordinates
    a, b, c, d = map(int, p[5:9]); f = O[p[9]]; dx, dy = int(p[10]), int(p[11]); q, w = f(a, b), f(c, d)
    return p[:5] + [min(q[0], w[0]) + dx, min(q[1], w[1]) + dy, max(q[0], w[0]) + dx, max(q[1], w[1]) + dy]
rows = [place(l.split()) for l in open('/tmp/pins.txt')]
for r in rows:
    if r[0] == 'M' and r[4] in L: top.shapes(ly.layer(L[r[4]], 20)).insert(k.Box(*map(int, r[5:9])))
top.flatten(True)
n = k.LayoutToNetlist(k.RecursiveShapeIterator(ly, top, [])); reg = {}; prev = None
for m, d in (('li1', (67, 20)), ('mcon', (67, 44)), ('met1', (68, 20)), ('via', (68, 44)), ('met2', (69, 20)), ('via2', (69, 44)), ('met3', (70, 20)), ('via3', (70, 44)), ('met4', (71, 20)), ('via4', (71, 44)), ('met5', (72, 20))):
    reg[m] = n.make_polygon_layer(ly.layer(*d), m); n.connect(reg[m])
    if prev: n.connect(prev, reg[m])
    prev = reg[m]
n.extract_netlist(); pins = {}; bad = []; own = {}; cnt = collections.Counter()
def probe(l, b):
    q = n.probe_net(reg[l], k.Point((b[0] + b[2]) // 2, (b[1] + b[3]) // 2))
    if q is None: return None
    return (q.circuit().name, q.cluster_id, )
for r in rows:
    if r[4] not in L: continue
    if r[3] in ('VDD', 'VSS', 'VDDIO', 'VSSIO', 'VDDA', 'VSSA'):      # supplies: SRAM rings only, pad interiors are vendor metal
        if 'sram' not in r[1]: continue
    c = probe(r[4], list(map(int, r[5:9])))
    if c is None: bad.append(('no metal', *r[1:5])); continue
    pins.setdefault(r[3], {}).setdefault((r[1], r[2]), set()).add(c); own.setdefault(c, set()).add(r[3]); cnt[r[0]] += 1
# A pin may consist of several metal pieces joined inside its cell, so one connected piece is enough.
opens = {}
for net, ps in pins.items():
    main = collections.Counter(c for q in ps.values() for c in q).most_common(1)[0][0]; o = [p for p, q in ps.items() if main not in q]
    if o: opens[net] = o
at = pins; shorts = {c: s for c, s in own.items() if len(s) > 1}
print('pins checked', sum(len(p) for p in pins.values()), '| pin shapes: macro', cnt['M'], 'logic', cnt['C'], '| nets', len(at), '| open nets', len(opens), '| shorted groups', len(shorts), '| no metal', len(bad))
for a, b in list(opens.items())[:12]: print('  open', a, b[:4])
for c, s in list(shorts.items())[:8]: print('  short', c, sorted(s)[:6])
print(bad[:5])
