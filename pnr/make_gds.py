"""Merge the routed design with the real SRAM, pad and standard-cell layouts into one GDS."""
import glob, os, sys, klayout.db as k
T = os.path.abspath('tools') + '/'; M = 'sky130_sram_1kbyte_1rw1r_32x256_8'; PL = T + 'orfs/flow/platforms/'
L = {'li1': 67, 'met1': 68, 'met2': 69, 'met3': 70, 'met4': 71, 'met5': 72}; V = {'mcon': 67, 'via': 68, 'via2': 69, 'via3': 70, 'via4': 71}
o = k.LoadLayoutOptions(); c = o.lefdef_config
c.lef_files = [PL + 'sky130hd/lef/sky130_fd_sc_hd.tlef', PL + 'sky130hd/lef/sky130_fd_sc_hd_merged.lef', T + f'efabless_sram/{M}/{M}.lef'] + sorted(glob.glob(PL + 'sky130io/lef/*.lef'))
c.read_lef_with_def = False; c.macro_resolution_mode = 1; c.dbu = .001; c.produce_regions = c.produce_blockages = c.produce_labels = False; c.produce_obstructions = False
c.via_cellname_prefix = 'VIA_'; lm = k.LayerMap()
c.create_other_layers = False; c.produce_cell_outlines = False; c.produce_placement_blockages = False; c.produce_lef_pins = c.produce_pins = c.produce_lef_labels = False; c.produce_fills = True
c.routing_suffix = c.special_routing_suffix = c.via_geometry_suffix = c.fills_suffix = ''; c.routing_datatype = c.special_routing_datatype = c.via_geometry_datatype = c.fills_datatype = 0
for n, l in L.items(): lm.map(k.LayerInfo.new(n), lm.mapping(0) if False else len(L)) if False else None
c.produce_cell_outlines = True; c.cell_outline_layer = 'OUTLINE'
for i, (n, l) in enumerate(L.items()): lm.map(k.LayerInfo(n), i, k.LayerInfo(l, 20))
for i, (n, l) in enumerate(V.items()): lm.map(k.LayerInfo(n), 20 + i, k.LayerInfo(l, 44))
lm.map(k.LayerInfo('OUTLINE'), 40, k.LayerInfo(235, 4)); c.layer_map = lm
ly = k.Layout(); ly.read(sys.argv[1], o); top = ly.top_cell(); print('top', top.name, top.dbbox(), 'layers', [ly.get_info(i).to_s() for i in ly.layer_indexes()])
files = [PL + 'sky130hd/gds/sky130_fd_sc_hd.gds', T + f'efabless_sram/{M}/{M}.gds'] + glob.glob(T + 'opdk/sky130/custom/sky130_fd_io/gds/sky130_ef_io.gds') + glob.glob(T + 'opdk/sky130/custom/sky130_fd_io/gds/sky130_ef_io__gpiov2_pad_wrapped.gds') + sorted(glob.glob(T + 'io/cells/*/*.gds'))
lib = k.Layout()
for f in files:                                       # first definition with real geometry wins
    q = k.Layout(); q.read(f)
    s = k.SaveLayoutOptions(); r = k.LoadLayoutOptions(); r.cell_conflict_resolution = k.LoadLayoutOptions.SkipNewCell
    lib.read(f, r)
    for a in q.each_cell():                            # a cell that was only a reference gets filled in
        b = lib.cell(a.name)
        if b is not None and b.is_empty() and not a.is_empty(): b.copy_tree(a)
miss = []
for a in list(ly.each_cell()):
    if a.is_top() or a.name.startswith('VIA_'): continue
    b = lib.cell(a.name)
    if b is None: miss.append(a.name); continue
    a.clear(); a.copy_tree(b)
print('cells without layout:', miss, '| still empty:', [a.name for a in ly.each_cell() if a.is_empty()][:20])
sys.path.insert(0, __file__.rsplit('/', 1)[0]); import floorplan as fp, metal_patch
u = lambda x, y, w, h: k.Box(int(x * 1000), int(y * 1000), int((x + w) * 1000), int((y + h) * 1000))
metal_patch.patch(ly, top, [u(x, y, *fp.SR) for x, y in fp.SRAM.values()] + [u(*p[3:7]) for p in fp.pads()])
own = ly.dup(); ot = own.cell(top.name)                                  # same chip with vendor SRAM and pad interiors removed
for c_ in list(own.each_cell()):
    if c_.name.startswith(('sky130_sram_', 'sky130_ef_io')) and ot.cell_index() in list(c_.each_parent_cell()): c_.clear()
metal_patch.corners(ly, top, ot)
txt = ly.layer(72, 5)
for i, m, o_, x, y, w, h in fp.pads():
    if i.startswith(('pad_', 'sup_')): top.shapes(txt).insert(k.DText(i.replace('/pad', '').replace('pad_', '').split('_hvc')[0].split('_lvc')[0].split('sup_')[-1][2 if i.startswith('sup') else 0:].upper(), k.DTrans(x + w / 2, y + h / 2)))
ly.write(sys.argv[2] if len(sys.argv) > 2 else 'layout/stridesense_chip.gds.gz'); print('written', top.dbbox(), 'cells', ly.cells())
