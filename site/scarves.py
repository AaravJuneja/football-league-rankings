"""Knit one scarf per league: uv run --with numpy==2.5.5 --with pillow==12.3.0 site/scarves.py"""
from math import cos, pi, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PUBLIC = Path(__file__).parent / 'public'
WIDTH, HEIGHT, FRINGE, STITCH = 292, 46, 9, 5
# Ground, letters and trim follow the colours in site.css, in alphabetical order.
SCARVES = [
    ('bundesliga', 'BUNDESLIGA', '#fc2816', '#ffc5e1', '#220c29', 8),
    ('championship', 'CHAMPIONSHIP', '#2618ec', '#fff6da', '#ff5118', 5),
    ('eredivisie', 'EREDIVISIE', '#006340', '#e5ff19', '#fff6da', 6),
    ('la-liga', 'LA LIGA', '#ff8acf', '#230f73', '#ff5118', 12),
    ('ligue-1', 'LIGUE 1', '#151064', '#ffcc19', '#fd3624', 4),
    ('premier-league', 'PREMIER LEAGUE', '#ba4bfa', '#21073e', '#fff6b0', 10),
    ('primeira-liga', 'PRIMEIRA LIGA', '#ff8026', '#191298', '#ffc5e1', 7),
    ('segunda', 'SEGUNDA', '#70f8da', '#132b44', '#ed1477', 9),
    ('serie-a', 'SERIE A', '#610c44', '#ffabdb', '#ffed98', 11),
]


def noise(rng, width, height, size):
    cells = rng.standard_normal((int(height / size) + 2, int(width / size) + 2), dtype='f')
    return np.asarray(Image.fromarray(cells).resize((width, height), Image.Resampling.BICUBIC))


def star(draw, x, y, points, radius, colour):
    draw.polygon([(x + sin(a * pi / points) * radius * (.5 if a % 2 else 1),
                   y - cos(a * pi / points) * radius * (.5 if a % 2 else 1)) for a in range(2 * points)], colour)


def pattern(index, name, ground, letters, trim, points):
    image = Image.new('RGB', (WIDTH, HEIGHT), ground)
    draw = ImageDraw.Draw(image)
    for y in range(HEIGHT):
        for x in range(WIDTH):
            edge = min(x, WIDTH - x - 1)
            if edge < 24:
                stripe = (x + (y // 2 if index % 2 else -(y // 2))) // 6 if index % 3 else edge // 4
                draw.point((x, y), trim if stripe % 2 else letters)
            elif min(y, HEIGHT - y - 1) < 4:
                draw.point((x, y), letters if (x // 4 + y // 2) % 2 else trim)
    for x in (42, WIDTH - 43):
        star(draw, x, HEIGHT // 2, points, 14, trim)
        draw.ellipse((x - 6, HEIGHT // 2 - 6, x + 6, HEIGHT // 2 + 6), letters)
        star(draw, x, HEIGHT // 2, 5, 4, ground)
    font = ImageFont.truetype(str(PUBLIC / 'fonts/barlowcondensed0.ttf'), 180)
    text = Image.new('L', (2000, 280))
    pen = 20
    for letter in name:
        ImageDraw.Draw(text).text((pen, 10), letter, font=font, fill='white')
        pen += font.getlength(letter) + 9
    text = text.crop(text.getbbox())
    tall = 28
    wide = round(min(172, text.width * tall / text.height * 1.45))
    text = text.resize((wide, tall)).point(lambda value: 255 * (value > 127))
    left, top = (WIDTH - wide) // 2, (HEIGHT - tall) // 2
    image.paste(trim, (left + 2, top + 1), text)
    image.paste(letters, (left, top), text)
    return np.asarray(image)


def knit(index, name, ground, letters, trim, points):
    rng = np.random.default_rng(100 + index)
    cloth = pattern(index, name, ground, letters, trim, points)
    width, height = (WIDTH + 2 * FRINGE) * STITCH, HEIGHT * STITCH
    y, x = np.mgrid[:height, :width].astype('f')
    u = x / STITCH - FRINGE + noise(rng, width, height, 38) * .08
    v = y / STITCH + noise(rng, width, height, 47) * .12
    v -= .53 - np.abs(u % 1 - .5) * 1.1
    rows, columns = v.astype(int).clip(0, HEIGHT - 1), np.floor(u).astype(int).clip(0, WIDTH - 1)
    colour = cloth[rows, columns].astype('f')
    stitch = .9 + .12 * np.sin((v + .12) * 2 * pi) + .09 * np.cos((u - .24) * 4 * pi)
    fold = 1 + .045 * np.sin(u / 17 + index) + .05 * noise(rng, width, height, 90)

    # Loose threads hang from both ends in the two end colours.
    outside = np.maximum(-u, u - WIDTH)
    thread = (y + np.sin(outside * .55 + np.floor(y / 11)) * 2.2) / 11
    strand = np.abs(thread % 1 - .5)
    length = FRINGE * (.72 + .24 * np.sin(np.floor(thread) * 2.4))
    fringe = outside > 0
    ends = np.where((np.floor(thread) % 2 == 0)[..., None], *(np.array(Image.new('RGB', (1, 1), c))[0, 0] for c in (letters, trim)))
    colour = np.where(fringe[..., None], ends, colour)
    shade = np.where(fringe, 1.05 - strand * .9 + .08 * np.sin(outside * 7 + thread * 9), stitch * fold)
    alpha = np.where(fringe, ((.36 - strand) * 11).clip(0, 1) * ((length - outside) * 3).clip(0, 1), 1) * 255
    pixels = np.dstack([colour * shade[..., None] + 6, alpha]).clip(0, 255).astype('uint8')
    return Image.fromarray(pixels)


for index, (league, *design) in enumerate(SCARVES):
    knit(index, *design).save(PUBLIC / f'art/scarf-{league}.webp', quality=72, method=6)
