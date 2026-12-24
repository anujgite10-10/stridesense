"""Write the LVS schematic (transistor-level CDL of all logic) and the matching layout.
SRAM and pad instances are left out on both sides; check_macro_pins.py covers their connections."""
import re, sys, klayout.db as k
CDL = 'tools/orfs/flow/platforms/sky130hd/cdl/sky130hd.cdl'
lib = open(CDL).read(); ports = {m.group(1).lower(): m.group(2).split() for m in re.finditer(r'^\.SUBCKT\s+(\S+)((?:\s+[^\n]*)(?:\n\+[^\n]*)*)', lib.replace('\n+', ' '), re.M | re.I)}
inst = []; cur = None
for l in open('/tmp/conn.txt'):
    p = l.rstrip('\n').split(' ')
    if p[0] == 'I': cur = (p[1], p[2], {}); inst.append(cur)
    else: cur[2][p[1]] = p[2]
nm = lambda s: re.sub(r'[^A-Za-z0-9_]', '_', s) ; ids = {}
def net(n):
    if n not in ids: ids[n] = n if n in ('VDD', 'VSS') else f'n{len(ids)}_{nm(n)}'
    return ids[n]
o = [lib, '.SUBCKT stridesense_chip VDD VSS']; used = 0; miss = set()
for j, (n, m, c) in enumerate(inst):
    if not m.startswith('sky130_fd_sc_hd'): continue
    if m not in ports: miss.add(m); continue
    o.append(f'X{j}_{nm(n)} ' + ' '.join(net(c[q]) if q in c else f'nc{j}_{q}' for q in ports[m]) + ' ' + m); used += 1
o.append('.ENDS'); open('/tmp/lvs.cdl', 'w').write('\n'.join(o) + '\n'); print('schematic instances', used, 'nets', len(ids), 'cells without CDL', miss)
l = k.Layout(); l.read(sys.argv[1]); t = l.top_cell()
for a, b in (('VDD', k.DText('VDD', k.DTrans(245.9, 700))), ('VSS', k.DText('VSS', k.DTrans(255.9, 700)))): t.shapes(l.layer(71, 5)).insert(b)
for c in t.each_inst(): pass
l.write('/tmp/lvs.gds')
