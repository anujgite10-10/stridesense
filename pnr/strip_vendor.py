"""Remove the insides of vendor macros (SRAM, pads) so DRC covers the logic, wiring and power grid."""
import sys, klayout.db as k
l = k.Layout(); l.read(sys.argv[1]); t = l.top_cell(); ti = t.cell_index(); n = 0
for c in list(l.each_cell()):
    if c.name.startswith(('sky130_sram_', 'sky130_ef_io')) and ti in list(c.each_parent_cell()): c.clear(); n += 1
for c in list(l.top_cells()):
    if c.cell_index() != ti: l.prune_cell(c.cell_index(), -1)
print('emptied', n, 'tops', [c.name for c in l.top_cells()]); l.write(sys.argv[2])
