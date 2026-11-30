#!/usr/bin/env python3
"""Writes every app icon and logo from the SVG sources in this folder (pin-full, pin-foreground,
pin-background, pin-mask). Needs Google Chrome (headless, to draw the SVGs) and Pillow.

    python3 scripts/icon-source/make-pin-icons.py
"""
import os
import shutil
import subprocess
import tempfile
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'assets')
CHROME = shutil.which('google-chrome') or shutil.which('chromium') or 'google-chrome'
BRAND = (91, 184, 245)  # #5BB8F5


def render(name, transparent=False):
    out = os.path.join(tempfile.mkdtemp(), name + '.png')
    cmd = [CHROME, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--window-size=1024,1200', f'--screenshot={out}']
    if transparent:
        cmd.append('--default-background-color=00000000')
    subprocess.run(cmd + ['file://' + os.path.join(HERE, name + '.svg')], check=True, capture_output=True)
    return Image.open(out).convert('RGBA').crop((0, 0, 1024, 1024))


def fit(layer, share):
    """Scale to `share` of 1024 across its content, centred on a transparent 1024 canvas."""
    box = layer.getbbox()
    c = layer.crop(box)
    k = share * 1024 / max(c.size)
    c = c.resize((round(c.width * k), round(c.height * k)), Image.LANCZOS)
    out = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0))
    out.paste(c, ((1024 - c.width) // 2, (1024 - c.height) // 2), c)
    return out


def save(img, *parts):
    p = os.path.join(ASSETS, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    img.save(p)
    print('wrote', os.path.relpath(p, os.path.dirname(ASSETS)))


def tinted(mask_l, rgb):
    out = Image.new('RGBA', mask_l.size, rgb + (0,))
    out.putalpha(mask_l)
    return out


def main():
    full = render('pin-full')
    save(full.convert('RGB'), 'icon.png')
    save(full.convert('RGB').resize((48, 48), Image.LANCZOS), 'favicon.png')

    fg = render('pin-foreground', transparent=True)
    save(fit(fg, 0.80), 'splash-icon.png')
    save(fit(fg, 0.62), 'android-icon-foreground.png')
    save(render('pin-background').convert('RGB'), 'android-icon-background.png')

    mask = render('pin-mask').convert('L')
    save(fit(tinted(mask, (255, 255, 255)), 0.62), 'android-icon-monochrome.png')
    box = mask.getbbox()
    m = mask.crop(box)
    k = 512 / max(m.size)
    m = m.resize((round(m.width * k), round(m.height * k)), Image.LANCZOS)
    save(tinted(m, (255, 255, 255)), 'brand', 'mark.png')
    save(tinted(m, BRAND), 'brand', 'mark-blue.png')


if __name__ == '__main__':
    main()
