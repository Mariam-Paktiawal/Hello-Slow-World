#!/usr/bin/env python3

from PIL import Image, ImageDraw, ImageFont
import sys

W, H = 1920, 640
BG = (13, 17, 23)

img = Image.new('RGB', (W, H), BG)
d = ImageDraw.Draw(img)


def load_font(sz):
    for p in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/ubuntu/UbuntuMono-R.ttf",
        "/System/Library/Fonts/Menlo.ttc",
    ]:
        try:
            return ImageFont.truetype(p, sz)
        except (OSError, IOError):
            continue
    return ImageFont.load_default()


F_BOX   = load_font(38)
F_LABEL = load_font(38)
F_NULL  = load_font(32)

GREEN = (63, 185, 80)
RED   = (248, 81, 73)
FG    = (200, 210, 220)
DIM   = (110, 120, 130)

BOX_W  = 190
BOX_H  = 90
GAP    = 130
PAD    = 18
TIP    = 14
TIP_W  = 8
LW     = 3
WRAP_H = 50

LABELS = ["init", "p[0]", "p[1]", "p[2]"]
N = len(LABELS)
TOTAL_W = N * BOX_W + (N - 1) * GAP


def centered_text(y, text, font, color):
    tw = d.textlength(text, font=font)
    d.text(((W - tw) / 2, y), text, fill=color, font=font)


def draw_box(x, y, label, color):
    d.rectangle([x, y, x + BOX_W, y + BOX_H], outline=color, width=LW)
    tw = d.textlength(label, font=F_BOX)
    bbox = d.textbbox((0, 0), label, font=F_BOX)
    th = bbox[3] - bbox[1]
    lx = x + (BOX_W - tw) / 2
    ly = y + (BOX_H - th) / 2 - bbox[1]
    d.text((lx, ly), label, fill=FG, font=F_BOX)


def arrowhead_right(x, y, color):
    d.polygon([(x, y), (x - TIP, y - TIP_W), (x - TIP, y + TIP_W)], fill=color)


def arrowhead_left(x, y, color):
    d.polygon([(x, y), (x + TIP, y - TIP_W), (x + TIP, y + TIP_W)], fill=color)


def arrowhead_up(x, y, color):
    d.polygon([(x, y), (x - TIP_W, y + TIP), (x + TIP_W, y + TIP)], fill=color)


def draw_double_arrow(x1, x2, y, color):
    d.line([(x1 + PAD, y), (x2 - PAD, y)], fill=color, width=LW)
    arrowhead_right(x2 - PAD, y, color)
    arrowhead_left(x1 + PAD, y, color)


def draw_single_arrow(x1, x2, y, color):
    d.line([(x1 + PAD, y), (x2 - PAD, y)], fill=color, width=LW)
    arrowhead_right(x2 - PAD, y, color)


def draw_wrap_arrow_below(first_x, last_x, box_y, color, both=True):
    left_cx  = first_x + BOX_W / 2
    right_cx = last_x + BOX_W / 2
    top      = box_y + BOX_H + PAD
    bottom   = top + WRAP_H

    d.line([(left_cx, top), (left_cx, bottom)], fill=color, width=LW)
    d.line([(left_cx, bottom), (right_cx, bottom)], fill=color, width=LW)
    d.line([(right_cx, bottom), (right_cx, top)], fill=color, width=LW)

    arrowhead_up(left_cx, top, color)
    if both:
        arrowhead_up(right_cx, top, color)


def draw_null_label(last_x, box_y, color):
    sx = last_x + BOX_W
    mid_y = box_y + BOX_H / 2
    stub_end = sx + PAD + 44
    d.line([(sx + PAD, mid_y), (stub_end, mid_y)], fill=color, width=LW)
    arrowhead_right(stub_end, mid_y, color)
    bbox = d.textbbox((0, 0), "NULL", font=F_NULL)
    th = bbox[3] - bbox[1]
    d.text((stub_end + 12, mid_y - th / 2 - bbox[1]), "NULL",
           fill=DIM, font=F_NULL)


LABEL_H   = 46
LABEL_GAP = 10
BLOCK_SEP = 80

doubly_h  = LABEL_H + LABEL_GAP + BOX_H + PAD + WRAP_H
singly_h  = LABEL_H + LABEL_GAP + BOX_H + PAD + WRAP_H
total_h   = doubly_h + BLOCK_SEP + singly_h
y0        = (H - total_h) / 2

x0 = (W - TOTAL_W) / 2

doubly_label_y = y0
doubly_box_y   = y0 + LABEL_H + LABEL_GAP

centered_text(doubly_label_y, "struct list_head", F_LABEL, GREEN)
for i, label in enumerate(LABELS):
    bx = x0 + i * (BOX_W + GAP)
    draw_box(bx, doubly_box_y, label, GREEN)
    if i < N - 1:
        draw_double_arrow(bx + BOX_W, bx + BOX_W + GAP,
                          doubly_box_y + BOX_H / 2, GREEN)

draw_wrap_arrow_below(x0, x0 + (N - 1) * (BOX_W + GAP),
                      doubly_box_y, GREEN)

singly_label_y = y0 + doubly_h + BLOCK_SEP
singly_box_y   = singly_label_y + LABEL_H + LABEL_GAP

centered_text(singly_label_y, "struct slist_head", F_LABEL, RED)
for i, label in enumerate(LABELS):
    bx = x0 + i * (BOX_W + GAP)
    draw_box(bx, singly_box_y, label, RED)
    if i < N - 1:
        draw_single_arrow(bx + BOX_W, bx + BOX_W + GAP,
                          singly_box_y + BOX_H / 2, RED)

draw_wrap_arrow_below(x0, x0 + (N - 1) * (BOX_W + GAP),
                      singly_box_y, RED, both=False)

out = sys.argv[1] if len(sys.argv) > 1 else "title_card.png"
img.save(out, "PNG")
print(f"Saved {W}x{H} to {out}")
