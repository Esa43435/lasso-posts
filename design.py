#!/usr/bin/env python3
"""Designs one fresh 1080x1350 Instagram picture for Lasso.

Usage: python3 design.py spec.json
spec.json fields:
  kind      "tip" | "type" | "feature" | "quote"   (required)
  headline  big text (required)
  sub       smaller line under the headline (optional)
  typed     for kind "type": what the person types, e.g. "dentist tuesday 3pm every 6 months"
  task      for kind "type": the task name Lasso makes, e.g. "Dentist"
  chips     for kind "type": up to 3 short labels, e.g. ["Tue, Dec 1", "3:00 PM", "Every 6 months"]
  screen    for kind "feature": one of type, today, week, focus, school, shopping, lock, widgets
  seed      any text, usually today's date; changes colors and layout
  out       where to save the JPEG, e.g. posts/2026-12-18.jpg
"""
import json, math, random, sys, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1350
FONT = os.path.join(HERE, 'fonts', 'InterTight.ttf')

PALETTES = [
    ('#0c0c10', '#1c1c27', '#a9b4ff'),  # graphite and periwinkle
    ('#0d0a10', '#26121e', '#ff7ab2'),  # rose
    ('#090f0c', '#10261d', '#58d6a0'),  # mint
    ('#0f0b07', '#2b1d0d', '#ffb35c'),  # sunset
    ('#0a0d12', '#0e2233', '#6fdcf0'),  # lagoon
    ('#0e0a12', '#21153a', '#b897ff'),  # violet
    ('#f4f2ed', '#e4e0d6', '#1b1b1f'),  # paper, light
]


def font(size, weight='Bold'):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def wrap(draw, text, fnt, maxw):
    words, lines, cur = text.split(), [], ''
    for w in words:
        test = (cur + ' ' + w).strip()
        if draw.textlength(test, font=fnt) <= maxw or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit(draw, text, maxw, maxh, start, low, weight='Bold', lh=1.04):
    size = start
    while size > low:
        f = font(size, weight)
        lines = wrap(draw, text, f, maxw)
        if len(lines) * size * lh <= maxh and all(draw.textlength(l, font=f) <= maxw for l in lines):
            return f, lines, size
        size -= 4
    f = font(low, weight)
    return f, wrap(draw, text, f, maxw), low


def background(rng, pal):
    bg1, bg2, acc = (hexrgb(c) for c in pal)
    img = Image.new('RGB', (W, H))
    px = img.load()
    for y in range(H):
        c = mix(bg1, bg2, (y / H) ** 1.3)
        for x in range(W):
            px[x, y] = c
    glow = Image.new('L', (W, H), 0)
    gd = ImageDraw.Draw(glow)
    for _ in range(2):
        cx, cy = rng.randint(100, W - 100), rng.randint(200, H - 200)
        r = rng.randint(260, 420)
        gd.ellipse((cx - r, cy - r * 0.8, cx + r, cy + r * 0.8), fill=rng.randint(70, 120))
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    layer = Image.new('RGB', (W, H), acc)
    img = Image.composite(layer, img, glow.point(lambda v: int(v * 0.55)))
    noise = Image.effect_noise((W, H), 18).convert('L')
    img = Image.blend(img, Image.merge('RGB', (noise, noise, noise)), 0.035)
    return img, bg1, bg2, acc


def rounded(im, r):
    m = Image.new('L', im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, im.size[0] - 1, im.size[1] - 1), r, fill=255)
    out = im.convert('RGBA')
    out.putalpha(m)
    return out


def footer(img, ink, soft):
    d = ImageDraw.Draw(img)
    icon = Image.open(os.path.join(HERE, 'assets', 'icon.jpg')).convert('RGB').resize((76, 76))
    img.paste(rounded(icon, 18), (72, H - 76 - 64), rounded(icon, 18))
    d.text((168, H - 64 - 76 + 6), 'Lasso List', font=font(34, 'Bold'), fill=ink)
    d.text((168, H - 64 - 76 + 46), 'Free on the App Store', font=font(26, 'Medium'), fill=soft)


def main():
    spec = json.load(open(sys.argv[1]))
    rng = random.Random(str(spec.get('seed', '')) + spec['headline'])
    pal = rng.choice(PALETTES)
    img, bg1, bg2, acc = background(rng, pal)
    light = sum(bg1) > 500
    ink = (20, 20, 24) if light else (246, 246, 248)
    soft = (90, 90, 100) if light else (170, 170, 182)
    d = ImageDraw.Draw(img)
    kind = spec['kind']
    M = 72

    if kind in ('tip', 'quote'):
        f, lines, size = fit(d, spec['headline'], W - 2 * M, 640, 124, 56)
        sf = font(42, 'Medium')
        sub = wrap(d, spec.get('sub', ''), sf, W - 2 * M)[:4] if spec.get('sub') else []
        head = 58 + 60 if kind == 'tip' else 150
        block = head + len(lines) * size * 1.04 + (40 + 58 * len(sub) if sub else 0)
        y = max(130, int((H - 200 - block) / 2))
        if kind == 'tip':
            lf = font(32, 'SemiBold')
            lw = d.textlength('Lasso tip', font=lf)
            d.rounded_rectangle((M, y, M + lw + 48, y + 62), 31, fill=acc)
            d.text((M + 24, y + 13), 'Lasso tip', font=lf, fill=(14, 14, 18) if sum(acc) > 380 else (250, 250, 250))
        else:
            d.text((M - 6, y - 50), '\u201c', font=font(230, 'Bold'), fill=acc)
        y += head
        for l in lines:
            d.text((M, y), l, font=f, fill=ink)
            y += size * 1.04
        if sub:
            y += 40
            for l in sub:
                d.text((M, y), l, font=sf, fill=soft)
                y += 58
        footer(img, ink, soft)

    elif kind == 'type':
        f, lines, size = fit(d, spec['headline'], W - 2 * M, 260, 96, 56)
        y = 130
        for l in lines:
            d.text((M, y), l, font=f, fill=ink)
            y += size * 1.04
        card = (30, 30, 38) if not light else (255, 255, 255)
        line = (60, 60, 72) if not light else (220, 218, 210)
        bx0, by0, bx1 = M, y + 70, W - M
        d.rounded_rectangle((bx0, by0, bx1, by0 + 150), 34, fill=card, outline=line, width=2)
        tf = font(42, 'Medium')
        typed = spec.get('typed', '')
        tl = wrap(d, typed, tf, bx1 - bx0 - 80)[:2]
        ty = by0 + (40 if len(tl) == 2 else 52)
        for t in tl:
            d.text((bx0 + 40, ty), t, font=tf, fill=ink)
            ty += 52
        cx = bx0 + 40 + d.textlength(tl[-1] if tl else '', font=tf) + 6
        d.rectangle((cx, ty - 52 + 4, cx + 4, ty - 6), fill=acc)
        ay = by0 + 190
        d.polygon([(W // 2 - 26, ay), (W // 2 + 26, ay), (W // 2, ay + 34)], fill=acc)
        ry = ay + 70
        d.rounded_rectangle((bx0, ry, bx1, ry + 230), 34, fill=card, outline=line, width=2)
        d.ellipse((bx0 + 40, ry + 44, bx0 + 84, ry + 88), outline=acc, width=5)
        d.text((bx0 + 110, ry + 38), spec.get('task', 'New task'), font=font(48, 'Bold'), fill=ink)
        chx, chy = bx0 + 40, ry + 130
        cf = font(30, 'SemiBold')
        for c in spec.get('chips', [])[:3]:
            cw = d.textlength(c, font=cf) + 44
            if chx + cw > bx1 - 30:
                break
            d.rounded_rectangle((chx, chy, chx + cw, chy + 60), 30, fill=mix(card, acc, 0.22))
            d.text((chx + 22, chy + 13), c, font=cf, fill=ink)
            chx += cw + 14
        if spec.get('sub'):
            d.text((M, ry + 290), spec['sub'], font=font(36, 'Medium'), fill=soft)
        footer(img, ink, soft)

    elif kind == 'feature':
        f, lines, size = fit(d, spec['headline'], W - 2 * M, 300, 100, 56)
        y = 120
        for l in lines:
            d.text((M, y), l, font=f, fill=ink)
            y += size * 1.04
        if spec.get('sub'):
            sf = font(38, 'Medium')
            y += 20
            for l in wrap(d, spec['sub'], sf, W - 2 * M)[:2]:
                d.text((M, y), l, font=sf, fill=soft)
                y += 50
        scr = Image.open(os.path.join(HERE, 'assets', 'screens', spec.get('screen', 'today') + '.jpg')).convert('RGB')
        sw = rng.choice([780, 820, 860])
        scr = scr.resize((sw, int(scr.size[1] * sw / scr.size[0])))
        top = max(int(y) + 50, 520)
        shadow = Image.new('L', (W, H), 0)
        ImageDraw.Draw(shadow).rounded_rectangle(((W - sw) // 2, top + 30, (W + sw) // 2, H + 200), 60, fill=150)
        shadow = shadow.filter(ImageFilter.GaussianBlur(50))
        img = Image.composite(Image.new('RGB', (W, H), mix(acc, (0, 0, 0), 0.35)), img, shadow)
        img.paste(scr, ((W - sw) // 2, top))
        d = ImageDraw.Draw(img)
        pill = 'Lasso List, free on the App Store'
        pf = font(28, 'SemiBold')
        pw = d.textlength(pill, font=pf) + 48
        d.rounded_rectangle((M, H - 112, M + pw, H - 56), 28, fill=(14, 14, 18))
        d.text((M + 24, H - 100), pill, font=pf, fill=(246, 246, 248))
    else:
        raise SystemExit('unknown kind: ' + kind)

    out = spec['out']
    os.makedirs(os.path.dirname(os.path.join(HERE, out)) or '.', exist_ok=True)
    img.convert('RGB').save(os.path.join(HERE, out), 'JPEG', quality=90)
    print(out)


if __name__ == '__main__':
    main()
