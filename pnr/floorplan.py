"""Floorplan coordinates (microns) shared by the layout flow and the labelled picture."""
W, H = 1262.24, 1380.40
CORE = (265.88, 266.56, 996.36, 1113.84)
SR = (479.78, 397.5)
SRAM = {'core/u_sram_param': (277.0, 703.0), 'core/u_sram_state': (277.0, 280.0)}   # lower-left corners
LX0, LX1 = 800.0, 990.0                                                             # logic column
order = [('u_spi', .085), ('u_enc', .165), ('u_fifo', .170), ('u_ctl', .130), ('u_neu', .285), ('u_out', .165)]
ROW = 2.72
def regions():
    y1 = CORE[3]; tot = CORE[3] - CORE[1]; out = {}
    for n, f in order:
        y0 = max(CORE[1], y1 - round(tot * f / ROW) * ROW)
        out['core/' + n] = (LX0, y0, LX1, y1); y1 = y0
    n, r = list(out.items())[-1]; out[n] = (r[0], CORE[1], r[2], r[3]); return out
G, P = 'sky130_ef_io__gpiov2_pad_wrapped', 'sky130_ef_io__%s_pad'
SIDES = {'L': ['rst_n', 'vccd_lvc', 'clk', 'vssd_lvc', 'sck', 'vssio_hvc'],
         'R': ['cls0', 'vccd_lvc', 'cls1', 'vssd_lvc', 'event', 'vddio_hvc'],
         'T': ['cs_n', 'vssio_hvc', 'mosi', 'vddio_hvc', 'miso', 'vssa_hvc'],
         'B': ['cue', 'vssio_hvc', 'freeze', 'vdda_hvc', 'busy', 'vddio_hvc']}
def pads():
    """-> (instance, master, orient, x, y, w, h): placed lower-left corner and rotated size."""
    out = [('corner_tr', 'sky130_ef_io__corner_pad', 'R0', W - 200, H - 204, 200, 204), ('corner_tl', 'sky130_ef_io__corner_pad', 'R90', 0, H - 200, 204, 200),
           ('corner_bl', 'sky130_ef_io__corner_pad', 'R180', 0, 0, 200, 204), ('corner_br', 'sky130_ef_io__corner_pad', 'R270', W - 204, 0, 204, 200)]
    span = {'T': (204, W - 200, 'R0'), 'B': (200, W - 204, 'R180'), 'L': (204, H - 200, 'R90'), 'R': (200, H - 204, 'R270')}
    k = 0
    def put(side, inst, master, o, pos, wid, dep):
        x, y, w, h = {'T': (pos, H - dep, wid, dep), 'B': (pos, 0, wid, dep), 'L': (0, pos, dep, wid), 'R': (W - dep, pos, dep, wid)}[side]
        out.append((inst, master, o, x, y, w, h))
    for s, names in SIDES.items():
        a, b, o = span[s]; ws = [75 if '_' in n and n[0] == 'v' else 80 for n in names]
        gap = int((b - a - sum(ws)) / (len(ws) + 1)); pos = a
        def fill(p, q):
            nonlocal k
            for f in (20, 10, 5, 1):
                while q - p >= f - 1e-6:
                    put(s, f'io_fill_{k}', f'sky130_ef_io__com_bus_slice_{f}um', o, p, f, 197.965); k += 1; p += f
            return p
        for n, w in zip(names, ws):
            fill(pos, pos + gap); pos += gap
            pw = w == 75
            put(s, f'sup_{s}_{n}' if pw else f'pad_{n}/pad', P % n if pw else G, o, pos, w, 197.965 if pw else 210.965); pos += w
        fill(pos, b)
    return out
if __name__ == '__main__':
    with open('pnr/place.tcl', 'w') as f:
        for i, m, o, x, y, w, h in pads(): f.write(f'put_fixed {i} {m} {o} {x:.3f} {y:.3f}\n')
        for i, (x, y) in SRAM.items(): f.write(f'put_fixed {i} - MY {x} {y}\n')
        for n, r in regions().items(): f.write('set region(%s) {%.2f %.2f %.2f %.2f}\n' % (n, *r))
    print(regions())
