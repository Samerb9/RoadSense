#!/usr/bin/env python3
"""Generate every app icon and logo from one mark and one size setting.

    python3 scripts/generate-app-icons.py

The mark is scripts/icon-source/mark-mask.png (white where the mark is). The look is a subtle
vertical light blue gradient with the white mark centred. Change MARK_HEIGHT to make the mark
larger or smaller everywhere, then rerun. Needs Pillow (`pip install Pillow`). Writes into assets/:

  icon.png                       iOS app icon, 1024, opaque
  favicon.png                    web favicon
  splash-icon.png                splash mark, white on transparent
  android-icon-background.png    adaptive icon background (gradient)
  android-icon-foreground.png    adaptive icon mark, transparent
  android-icon-monochrome.png    themed icon mark, transparent
  brand/mark.png                 in-app mark, white on transparent
  brand/mark-blue.png            in-app mark, brand blue on transparent
"""
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASK = os.path.join(ROOT, 'scripts', 'icon-source', 'mark-mask.png')
ASSETS = os.path.join(ROOT, 'assets')

MARK_HEIGHT = 0.62
ANDROID_MARK_HEIGHT = 0.50

TOP = (126, 203, 250)    # #7ECBFA
BOTTOM = (60, 160, 235)  # #3CA0EB
BRAND = (91, 184, 245)   # #5BB8F5, the app's accent


def gradient(size):
    img = Image.new('RGB', (size, size))
    px = img.load()
    for y in range(size):
        t = y / (size - 1)
        row = tuple(round(TOP[i] * (1 - t) + BOTTOM[i] * t) for i in range(3))
        for x in range(size):
            px[x, y] = row
    return img


def bbox_mask():
    mask = Image.open(MASK).convert('L')
    return mask.crop(mask.getbbox())


def scaled(size, height_share):
    m = bbox_mask()
    w, h = m.size
    k = height_share * size / h
    return m.resize((round(w * k), round(h * k)), Image.LANCZOS)


def colored(mask, rgb):
    out = Image.new('RGBA', mask.size, rgb + (0,))
    out.putalpha(mask)
    return out


def centred(layer, size):
    canvas = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    canvas.paste(layer, ((size - layer.width) // 2, (size - layer.height) // 2), layer)
    return canvas


def save(img, *parts):
    path = os.path.join(ASSETS, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)
    print('wrote', os.path.relpath(path, ROOT))


def main():
    white = (255, 255, 255)
    icon = gradient(1024).convert('RGBA')
    m = scaled(1024, MARK_HEIGHT)
    icon.alpha_composite(centred(colored(m, white), 1024))
    save(icon.convert('RGB'), 'icon.png')
    save(icon.convert('RGB').resize((48, 48), Image.LANCZOS), 'favicon.png')

    save(gradient(1024), 'android-icon-background.png')
    am = scaled(1024, ANDROID_MARK_HEIGHT)
    save(centred(colored(am, white), 1024), 'android-icon-foreground.png')
    save(centred(colored(am, (0, 0, 0)), 1024), 'android-icon-monochrome.png')

    save(centred(colored(scaled(1024, 0.55), white), 1024), 'splash-icon.png')

    inapp = bbox_mask().resize((512, round(512 * bbox_mask().height / bbox_mask().width)), Image.LANCZOS)
    save(colored(inapp, white), 'brand', 'mark.png')
    save(colored(inapp, BRAND), 'brand', 'mark-blue.png')


if __name__ == '__main__':
    main()
