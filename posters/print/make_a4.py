"""Scale a ChatGPT poster to A4 at 300 dpi and optionally drop in the real menu QR."""
import sys
import segno
from PIL import Image, ImageDraw, ImageFilter

MENU = 'https://purrfectdigital.online/clients/purrfect-hokkaido/menu/'
W, H = 2480, 3508                                   # A4 at 300 dpi

def a4(src, out, qr_card=None):
    im = Image.open(src).convert('RGB')
    s = H / im.height
    big = im.resize((round(im.width * s), H), Image.LANCZOS)
    x0 = (big.width - W) // 2
    big = big.crop((x0, 0, x0 + W, H)).filter(ImageFilter.UnsharpMask(radius=2.2, percent=70, threshold=2))
    if qr_card:                                     # (x0, y0, x1, y1) of the QR's white card, in source px
        cx0, cy0, cx1, cy1 = [round(v * s) - (x0 if i % 2 == 0 else 0) for i, v in enumerate(qr_card)]
        d = ImageDraw.Draw(big)
        d.rounded_rectangle((cx0, cy0, cx1, cy1), radius=round((cx1 - cx0) * .09), fill='white')
        q = segno.make(MENU, error='m', boost_error=False)   # fewer, bigger modules: the card is small
        n = q.symbol_size(border=1)[0]
        scale = (min(cx1 - cx0, cy1 - cy0) - 10) // n
        tmp = out + '.qr.png'
        q.save(tmp, scale=scale, border=1, dark='#122565', light='#ffffff')
        qi = Image.open(tmp).convert('RGB')
        big.paste(qi, ((cx0 + cx1 - qi.width) // 2, (cy0 + cy1 - qi.height) // 2))
        import os; os.remove(tmp)
    big.save(out + '.jpg', quality=95, dpi=(300, 300))
    big.save(out + '.pdf', resolution=300)
    return big

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    card = tuple(map(int, sys.argv[3].split(','))) if len(sys.argv) > 3 else None
    a4(src, out, card)
