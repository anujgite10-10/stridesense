"""Place OpenROAD's own images (layout/openroad, drawn by pnr/9_openroad_images.tcl) side by side with labels."""
from PIL import Image, ImageDraw, ImageFont
import matplotlib, os
f = lambda s, b=False: ImageFont.truetype(os.path.join(matplotlib.get_data_path(), 'fonts/ttf', 'DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf'), s)
P = [('a', 'Floorplan: power stripes, two SRAMs, I/O pads', 'a_floorplan_power.png'),
     ('b', 'Clock tree: clock wires, buffers, flip-flops', 'b_clock_tree.png'),
     ('c', 'Cell density, 10 µm bins (OpenROAD heat map)', 'c_cell_density.png')]
H, G, T = 1700, 40, 110
im = [Image.open('layout/openroad/' + n).convert('RGB') for *_, n in P]
im = [i.resize((round(i.width * H / i.height), H), Image.LANCZOS) for i in im]
W = Image.new('RGB', (sum(i.width for i in im) + G * 4, H + T + G), 'white'); d = ImageDraw.Draw(W); x = G
for (a, t, _), i in zip(P, im):
    d.text((x, 34), a, font=f(48, 1), fill='#111'); d.text((x + 56, 44), t, font=f(36), fill='#111'); W.paste(i, (x, T)); x += i.width + G
W.save('figures/fig9_openroad_views.png')
