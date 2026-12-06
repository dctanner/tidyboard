"""Correct the J610 title on a private inspection render; leave native pixels/records intact."""
import hashlib
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

here = Path(__file__).resolve().parent
index = json.loads((here / 'models/images.json').read_text())
row, = [r for r in index['views'] if r['refs'] == ['J610']]
source = Path(sys.argv[1]) / row['image']
target = source.with_name('service-detail-J610.png')
if hashlib.sha256(source.read_bytes()).hexdigest() != row['sha256']:
    raise ValueError('Source image differs from reviewed image')
im = Image.open(source).convert('RGB')
band = max(48, im.width // 31)
# Only replace the title row above the board/hash legend, not the rendered assembly.
draw = ImageDraw.Draw(im)
draw.rectangle((0, 0, im.width - 1, band // 2 - 1), fill=(21, 31, 40))
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', max(14, band // 3))
draw.text((band // 3, band // 7), index['label'] + '  |  SERVICE DETAIL J610', fill='white', font=font)
im.save(target)
print(hashlib.sha256(target.read_bytes()).hexdigest() + '  ' + target.name)
