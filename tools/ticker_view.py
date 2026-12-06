"""ticker_view.py RAM.bin OUT.png: show the news ticker buffer (256x32 4bpp at 0x801C1900) from a RAM dump, 3x."""
import sys
from PIL import Image

ram = open(sys.argv[1], 'rb').read()
buf = ram[0x1C1900:0x1C1900 + 0x1000]
img = Image.new('L', (256, 32))
img.putdata([255 * bool((b >> s) & 15) for b in buf for s in (0, 4)])
img.resize((768, 96), Image.NEAREST).save(sys.argv[2])
