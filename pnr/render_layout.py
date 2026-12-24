"""Draw the real chip layout and mark every block with a labelled box.
usage: render_layout.py <gds> <out prefix>"""
import sys, klayout.db as k, klayout.lay as lay
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, __file__.rsplit('/', 1)[0]); import floorplan as fp
PX = 3000; H = round(PX * fp.H / fp.W); S = PX / fp.W
v = lay.LayoutView(); v.load_layout(sys.argv[1], True); v.max_hier(); v.clear_layers()
v.set_config('background-color', '#05070d'); v.set_config('grid-visible', 'false'); v.set_config('text-visible', 'false'); v.set_config('cell-box-visible', 'false')
for (l, d), c, p in [((64, 20), '#10203a', 9), ((65, 20), '#1f6f5c', 9), ((66, 20), '#a8483d', 9), ((67, 20), '#2a8f9e', 5), ((68, 20), '#3f7fd6', 5), ((69, 20), '#8a5bd1', 5), ((70, 20), '#2fae74', 6), ((71, 20), '#c9a227', 5), ((72, 20), '#c05a86', 9)]:
    n = lay.LayerPropertiesNode(); n.source = f'{l}/{d}'; q = int(c[1:], 16); n.fill_color = n.frame_color = q; n.dither_pattern = p; n.width = 1; n.transparent = True; v.insert_layer(v.end_layers(), n)
v.zoom_box(k.DBox(0, 0, fp.W, fp.H)); v.save_image_with_options(sys.argv[2] + '_plain.png', PX, H, 0, 2, 0, k.DBox(0, 0, fp.W, fp.H), False)
im = Image.open(sys.argv[2] + '_plain.png').convert('RGB'); ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
F = lambda s, b=True: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if b else ''), s)
X = lambda x: x * S; Y = lambda y: H - y * S
def box(r, col, w): d.rectangle([X(r[0]), Y(r[3]), X(r[2]), Y(r[1])], outline=col, width=w)
def label(cx, cy, lines, col=(255, 255, 255, 255)):
    hs = [f.size * 1.22 for _, f in lines]; y = cy - sum(hs) / 2; wd = max(d.textlength(t, font=f) for t, f in lines)
    d.rounded_rectangle([cx - wd / 2 - 16, y - 8, cx + wd / 2 + 16, y + sum(hs) + 8], 10, fill=(5, 7, 13, 185))
    for (t, f), h in zip(lines, hs): d.text((cx, y + h / 2), t, font=f, fill=col, anchor='mm'); y += h
W_ = (255, 255, 255, 255); C_ = (255, 196, 64, 255)
NM = {'core/u_spi': ('SPI PORT', ''), 'core/u_enc': ('SPIKE ENCODER', '9 sensor channels'), 'core/u_fifo': ('EVENT FIFO', '36 events'), 'core/u_ctl': ('SEQUENCER', 'control + registers'),
      'core/u_neu': ('RESONATOR CORE', '64 neurons, shift-add'), 'core/u_out': ('READOUT + CUE', 'walk / stand / freeze')}
for n, r in fp.regions().items():
    box(r, W_, 6); a, b = NM[n]; label(X((r[0] + r[2]) / 2), Y((r[1] + r[3]) / 2), [(a, F(37))] + ([(b, F(29, False))] if b else []))
for n, (x, y) in fp.SRAM.items():
    r = (x, y, x + fp.SR[0], y + fp.SR[1]); box(r, C_, 9); a = ('PARAMETER SRAM', '32 x 256', 'weights, tuning, thresholds') if 'param' in n else ('STATE SRAM', '32 x 256', 'neuron states')
    label(X((r[0] + r[2]) / 2), Y((r[1] + r[3]) / 2), [(a[0], F(62)), (a[1], F(54)), (a[2], F(36, False))], C_)
box((fp.CORE[0] - 26, fp.CORE[1] - 26, fp.CORE[2] + 26, fp.CORE[3] + 26), (120, 220, 255, 255), 5)
for i, m, o, x, y, w, h in fp.pads():
    if not i.startswith(('pad_', 'sup_')): continue
    box((x, y, x + w, y + h), (150, 235, 170, 255) if i[0] == 'p' else (255, 130, 130, 255), 4)
    t = i[4:-4].upper() if i[0] == 'p' else i.split('_')[2].upper(); f = F(34); tw = d.textlength(t, font=f) + 24; q = Image.new('RGBA', (int(tw), 48), (5, 7, 13, 215)); ImageDraw.Draw(q).text((tw / 2, 24), t, font=f, fill=W_, anchor='mm')
    if o in ('R0', 'R180'): q = q.rotate(90, expand=True)
    inner = 48                                                  # label sits between the bond pad and the core
    cx = {'R90': x + w - inner, 'R270': x + inner}.get(o, x + w / 2); cy = {'R0': y + inner, 'R180': y + h - inner}.get(o, y + h / 2)
    ov.alpha_composite(q, (int(X(cx) - q.width / 2), int(Y(cy) - q.height / 2)))
im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB'); im.save(sys.argv[2] + '_labelled.png')
