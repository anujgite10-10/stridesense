"""Count DRC results by rule and by where they sit: inside vendor SRAM / pads, or in this design's own area."""
import sys, collections, klayout.rdb as r, klayout.db as k
sys.path.insert(0, __file__.rsplit('/', 1)[0]); import floorplan as fp
d = r.ReportDatabase('x'); d.load(sys.argv[1]); C = collections.defaultdict(collections.Counter); ex = {}
S = [k.DBox(x, y, x + fp.SR[0], y + fp.SR[1]) for x, y in fp.SRAM.values()]; P = [k.DBox(x, y, x + w, y + h) for _, _, _, x, y, w, h in fp.pads()]
g = k.Layout(); g.read(sys.argv[2]); top = g.top_cell(); inst = collections.defaultdict(list)
def paths(c, seen={}):
    if c.is_top(): return [k.DCplxTrans()]
    if c.name in seen: return seen[c.name]
    o = []
    for pi in c.each_parent_inst():
        p = g.cell(pi.inst().cell_index if False else pi.parent_cell_index())
        for q in p.each_inst():
            if q.cell_index == c.cell_index():
                for t in paths(p): o.append(t * q.dcplx_trans)
        break_ = 0
    seen[c.name] = o; return o
for it in d.each_item():
    cat = d.category_by_id(it.category_id()); cn = d.cell_by_id(it.cell_id()).name()
    for v in it.each_value():
        b = (v.polygon().bbox() if v.is_polygon() else v.edge_pair().bbox() if v.is_edge_pair() else v.edge().bbox() if v.is_edge() else v.box() if v.is_box() else None); break
    if b is None: continue
    c = g.cell(cn); w = 'own'
    if c is not None and not c.is_top():
        w = 'SRAM' if cn.startswith('sky130_sram') or 'sram' in cn.lower() or 'openram' in cn.lower() else 'pad' if '_io_' in cn or 's8' in cn else 'cell ' + cn
    if w == 'own':
        if any(s.contains(b.center()) for s in S): w = 'SRAM'
        elif any(p.contains(b.center()) for p in P): w = 'pad'
    C[w][cat.name()] += 1; ex.setdefault((w, cat.name()), (cat.description, b.to_s()))
for w in C:
    print(f'== {w}: {sum(C[w].values())}')
    for n, c in C[w].most_common(12): print('  ', c, n, '|', ex[w, n][0][:90], ex[w, n][1])
