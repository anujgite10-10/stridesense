"""Make the chip file for the 3D viewer: the final GDS, drawing layers only.
The logic, routing and power grid are complete, down to the transistors. Vendor blocks are thinned so the viewer
runs on an ordinary computer: contact/via dots are left out of the SRAMs and I/O pads, and the SRAMs show only
metal 1 and up (their bit cells alone are millions of boxes below that)."""
import sys, klayout.db as k
src, dst = sys.argv[1:3]
ly = k.Layout(); ly.read(src); top = ly.top_cell()
keep = {(64,20),(65,20),(66,20),(66,44),(67,20),(67,44),(68,20),(68,44),(69,20),(69,44),(70,20),(70,44),(71,20),(71,44),(72,20)}
dots = {(66,44),(67,44),(68,44),(69,44),(70,44),(71,44)}
below_m1 = {(64,20),(65,20),(66,20),(67,20)}
def vendor(n): return n != top.name and not n.startswith('sky130_fd_sc_hd') and not n.lower().startswith('via')
# cells reachable from the vendor macros placed directly in the chip
v, ram = set(), set()
for i in top.each_inst():
    c = i.cell
    if vendor(c.name): v.add(c.cell_index()); v |= set(c.called_cells())
    if c.name.startswith('sky130_sram'): ram.add(c.cell_index()); ram |= set(c.called_cells())
for li in ly.layer_indexes():
    info = ly.get_info(li); key = (info.layer, info.datatype)
    if key not in keep: ly.clear_layer(li); continue
    for c in ly.each_cell():
        s = c.shapes(li)
        if s.is_empty(): continue
        if (c.cell_index() in v and key in dots) or (c.cell_index() in ram and key in below_m1): s.clear(); continue
        r = k.Region(s); r.merge(); s.clear(); s.insert(r)
top.shapes(ly.layer(235, 4)).insert(top.bbox())
o = k.SaveLayoutOptions(); o.format = 'OASIS'; o.oasis_compression_level = 10
o.oasis_write_std_properties = 0
ly.write(dst, o)
