#!/usr/bin/env python3
"""Draws scripts/icon-source/mark-mask.png: a road in perspective with a dashed centre line
and a pothole cut into it (white where the mark is). Run once, then run generate-app-icons.py."""
import os
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mark-mask.png')
S = 2048          # draw big, then shrink for smooth edges
N = 1024

img = Image.new('L', (S, S), 0)
d = ImageDraw.Draw(img)

top_y, bot_y = 0.12 * S, 0.90 * S
cx = S / 2
top_half, bot_half = 0.055 * S, 0.40 * S

def half_at(y):
    t = (y - top_y) / (bot_y - top_y)
    return top_half + (bot_half - top_half) * t

# Road body.
d.polygon([(cx - top_half, top_y), (cx + top_half, top_y), (cx + bot_half, bot_y), (cx - bot_half, bot_y)], fill=255)

# Dashed centre line, cut out. Dashes grow toward the viewer.
y = top_y + 0.05 * S
gap_t = 0.045
dash_t = 0.075
t = 0.04
while t < 0.96:
    y0 = top_y + (bot_y - top_y) * t
    y1 = top_y + (bot_y - top_y) * min(t + dash_t * (0.5 + t), 0.98)
    w0, w1 = 0.006 * S + 0.022 * S * t, 0.006 * S + 0.022 * S * min(t + dash_t, 1)
    d.polygon([(cx - w0, y0), (cx + w0, y0), (cx + w1, y1), (cx - w1, y1)], fill=0)
    t += dash_t * (0.5 + t) + gap_t * (0.6 + t)

# Pothole: an ellipse cut into the left lane, with a thin rim left in the road.
px, py, rx, ry = cx - 0.155 * S, 0.70 * S, 0.085 * S, 0.045 * S
d.ellipse([px - rx, py - ry, px + rx, py + ry], fill=0)

# Round the corners a little, then shrink.
img = img.filter(ImageFilter.GaussianBlur(10)).point(lambda v: 255 if v > 128 else 0)
img = img.resize((N, N), Image.LANCZOS)
img.save(OUT)
print('wrote', OUT)
