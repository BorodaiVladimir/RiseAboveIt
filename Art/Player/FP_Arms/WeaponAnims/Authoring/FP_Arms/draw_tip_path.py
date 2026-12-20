# Рисует путь острия по экрану (данные из analyze_attacks.py): python draw_tip_path.py '<json>' out.png
import json, sys
from PIL import Image, ImageDraw, ImageFont
FONT = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 13)
d, out = json.loads(sys.argv[1]), sys.argv[2]
W, H = 854, 480
im = Image.new("RGB", (W, H), (40, 40, 46))
dr = ImageDraw.Draw(im)
dr.rectangle((0, 0, W - 1, H - 1), outline=(90, 90, 100))
dr.line((W / 2 - 12, H / 2, W / 2 + 12, H / 2), fill=(220, 220, 220)); dr.line((W / 2, H / 2 - 12, W / 2, H / 2 + 12), fill=(220, 220, 220))
xy = [((x + 1) / 2 * W, (1 - y) / 2 * H) for x, y in d["pts"]]
dr.line(xy, fill=(120, 180, 255), width=2)
for i, (x, y) in enumerate(xy):
    f = d["f0"] + i
    c = (255, 70, 70) if f == d["hit"] else (255, 230, 90)
    dr.ellipse((x - 4, y - 4, x + 4, y + 4), fill=c)
    dr.text((x + 6, y - 7), str(f), fill=(230, 230, 230), font=FONT)
dr.text((8, 8), f"{d['name']}: путь острия по экрану, красная — кадр урона", fill=(255, 255, 255), font=FONT)
im.save(out)
