#!/usr/bin/env python3
"""Image -> color-traced SVG at true millimetre size with panel seams."""
import argparse, re, sys
from PIL import Image
import vtracer

p = argparse.ArgumentParser()
p.add_argument("input"); p.add_argument("output")
p.add_argument("--width-mm", type=float, required=True)
p.add_argument("--height-mm", type=float, default=0)
p.add_argument("--panel-max-mm", type=float, default=1200)
p.add_argument("--colors", type=int, default=16)
a = p.parse_args()

im = Image.open(a.input).convert("RGB")
w, h = im.size
scale = 2 if max(w, h) < 2000 else 1
if scale > 1:
    im = im.resize((w*scale, h*scale), Image.LANCZOS)
    tmp = "/tmp/trace_in.png"; im.save(tmp)
else:
    tmp = a.input

cfg = vtracer.Config()
cfg.hierarchical = "stacked"; cfg.mode = "spline"
cfg.filter_speckle = 2; cfg.color_precision = 8; cfg.layer_difference = 16
cfg.corner_threshold = 30; cfg.length_threshold = 3.0; cfg.max_iterations = 10
cfg.splice_threshold = 30; cfg.path_precision = 2; cfg.max_colors = a.colors
vtracer.convert_file(tmp, "/tmp/trace_raw.svg", cfg)
svg = open("/tmp/trace_raw.svg").read()

m = re.search(r'width="([\d.]+)" height="([\d.]+)"', svg)
vw, vh = float(m.group(1)), float(m.group(2))
W = a.width_mm
H = a.height_mm or W * vh / vw

# panel seams
seams, x, i = [], a.panel_max_mm, 1
while x < W:
    seams.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{H}" stroke="#e33" stroke-width="2" stroke-dasharray="18 12"/>'
                 f'<text x="{x+8}" y="{H-10}" font-size="36" fill="#e33">分板缝{i}</text>')
    x += a.panel_max_mm; i += 1
guide = '<g id="guide-do-not-print">' + "".join(seams) + "</g>"

svg = re.sub(r'<svg[^>]*>',
             f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">',
             svg, count=1)
svg = re.sub(r'(<svg[^>]*>)', r'\1<g transform="scale(%f %f)">' % (W/vw, H/vh), svg, count=1)
svg = svg.replace("</svg>", "</g>" + guide + "</svg>")
open(a.output, "w").write(svg)
print(f"{a.output}: {W}x{H:.0f}mm panels={i}")
