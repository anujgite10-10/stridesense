"""Put the built viewer and the chip into one HTML file: python3 make_page.py chip.oas out.html"""
import base64, glob, re, sys
html = open('dist/index.html').read()
js = open(glob.glob('dist/assets/*.js')[0]).read().replace('</script', '<\\/script')
html = re.sub(r'<script type="module"[^>]*></script>', '', html)
chip = base64.b64encode(open(sys.argv[1], 'rb').read()).decode()
html = html.replace('</body>', f'<script type="text/plain" id="chip">{chip}</script>\n<script type="module">{js}</script>\n</body>')
open(sys.argv[2], 'w').write(html)
