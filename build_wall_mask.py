#!/usr/bin/env python3
"""
Builds src/assets/images/wall-mask.png — the wall-only mask used by the colour
visualizer — from src/assets/images/room-after.jpg.

The mask is pure geometry: a polygon that follows the ceiling line, the corner,
the baseboard and the top edge of the sofa, plus a second quad for the shadowed
strip beside the sofa's right arm. The sconce is punched out because it is an
object on the wall, not wall.

Why geometry and not colour keying: the light cushion (V .76 / S .09) and the
curtain (V .80 / S .15) are the same colour as the wall (V .72 / S .13), so a
brightness/saturation test cannot separate them. The polygon can.

Run:  python3 tools/build_wall_mask.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'src/assets/images/room-after.jpg'
OUT = ROOT / 'src/assets/images/wall-mask.png'
W, H = 1500, 844   # the photograph's own 16:9 space

SHAPES = [
    # panelled wall: ceiling line -> right edge -> baseboard -> top edge of sofa
    [(786, 96), (1500, 18), (1500, 620), (1428, 616), (1428, 558), (1150, 556),
     (1010, 548), (1010, 602), (948, 602), (948, 532), (868, 528), (792, 538)],
    # shadowed strip between the sofa's right arm and the frame edge
    [(1438, 614), (1500, 618), (1500, 872), (1438, 866)],
]

# the wall light: an object standing on the wall, never painted
CUTOUTS = [(804, 272, 852, 442)]


def main():
    # The shapes were traced against a 1500 x 1000 reference of this photo, so
    # every y is scaled into the photograph's real 1500 x 844 space.
    sy = H / 1000.0
    mask = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(mask)
    for pts in SHAPES:
        d.polygon([(x, y * sy) for x, y in pts], fill=255)
    for x0, y0, x1, y1 in CUTOUTS:
        d.rectangle([x0, y0 * sy, x1, y1 * sy], fill=0)

    mask = mask.filter(ImageFilter.GaussianBlur(2.5))

    # Saved as white with alpha = the mask. SVG <image> masks and CSS mask-image
    # both key off alpha, so an alpha mask cannot be misread as a solid block.
    rgba = Image.new('RGBA', (W, H), (255, 255, 255, 0))
    rgba.putalpha(mask)
    rgba.save(OUT, optimize=True)
    print(f'{OUT.name}: {(OUT.stat().st_size / 1024):.0f} KB, '
          f'{sum(mask.histogram()[i] * i for i in range(256)) / 255 / (W * H) * 100:.1f}% coverage')

    # --- verification: tint the room and measure the change outside the walls
    room = Image.open(SRC).convert('RGB').resize((W, H), Image.LANCZOS)
    tint = Image.new('RGB', (W, H), (0x2F, 0x5D, 0xA8))
    tinted = Image.composite(ImageChops.multiply(room, tint), room, mask)

    import numpy as np
    a = np.asarray(room, dtype=np.int16)
    b = np.asarray(tinted, dtype=np.int16)
    delta = np.abs(a - b).mean(axis=2)

    def sc(b):
        x0, y0, x1, y1 = b
        return (x0, int(y0 * H / 1000), x1, int(y1 * H / 1000))

    boxes = {k: sc(v) for k, v in {
        'sofa':      (700, 560, 1420, 860),
        'cushions':  (700, 545, 1100, 700),
        'curtain':   (560, 180, 780, 780),
        'floor':     (300, 880, 1300, 990),
        'ceiling':   (100, 0, 1200, 60),
        'window':    (150, 150, 560, 700),
        'lamp':      (800, 265, 858, 450),
        'WALL lit':  (900, 150, 1400, 500),
    }.items()}
    for name, (x0, y0, x1, y1) in boxes.items():
        print(f'  {name:10s} mean pixel change {delta[y0:y1, x0:x1].mean():5.1f}')


if __name__ == '__main__':
    main()
