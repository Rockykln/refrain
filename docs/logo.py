"""Draw the Refrain app icon.

refrain.svg        full icon: white monoline R on an orange squircle with
                   faint record grooves; for 64 px and up
refrain-small.svg  same R with a heavier stroke and no grooves; below 64 px

The output is deterministic: running this again gives byte-identical files.

python docs/logo.py src/refrain/assets/icons
python docs/logo.py --card docs/discord-card-icon.png
"""

import math
import os
import sys


def squircle(cx, cy, a, n=4.6, steps=720):
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        c, s = math.cos(t), math.sin(t)
        x = cx + a * math.copysign(abs(c) ** (2 / n), c)
        y = cy + a * math.copysign(abs(s) ** (2 / n), s)
        pts.append(f"{x:.2f},{y:.2f}")
    return "M" + " L".join(pts) + " Z"


# How far past the bowl the leg reaches, as a share of the bowl's width. The
# glyph is centred on this, not on the bowl, or it sits to the right.
_LEG_END = 1.20


def r_paths(x0, top, h, bowl_w):
    """Monoline R: stem, round bowl over the top half, straight leg.

    The leg starts on the round part of the bowl, not on the flat bar that
    closes it, and its foot lands past the bowl's right edge.
    """
    mid = top + h / 2
    rad = (mid - top) / 2
    bx = x0 + bowl_w - rad
    stem = f"M{x0:.1f},{top:.1f} L{x0:.1f},{top + h:.1f}"
    bowl = f"M{x0:.1f},{top:.1f} H{bx:.1f} A{rad:.1f},{rad:.1f} 0 0 1 {bx:.1f},{mid:.1f} H{x0:.1f}"
    leg = f"M{x0 + bowl_w * 0.70:.1f},{mid:.1f} L{x0 + bowl_w * _LEG_END:.1f},{top + h:.1f}"
    return stem, bowl, leg


def shadow_filter(fid, color, opacity, blur, dy, pad):
    # Flood + composite rather than feComponentTransfer: Qt's SVG renderer
    # draws this chain the same way librsvg and browsers do.
    return (
        f'<filter id="{fid}" x="-{pad}%" y="-{pad}%" width="{100 + 2 * pad}%" height="{100 + 2 * pad + 5}%">'
        f'<feFlood flood-color="{color}" flood-opacity="{opacity}" result="c"/>'
        '<feComposite in="c" in2="SourceAlpha" operator="in" result="s"/>'
        f'<feGaussianBlur in="s" stdDeviation="{blur:.1f}" result="b"/>'
        f'<feOffset in="b" dy="{dy:.1f}" result="o"/>'
        '<feMerge><feMergeNode in="o"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    )


def grooves(size, c, sq, out):
    """Record grooves around a centre just off the lower right corner, so only
    long arcs cross the icon; a mask lifts them along one diagonal band.

    The mask is cut to the icon's own shape, which is what keeps the rings
    inside it. A clip-path would say the same, but Qt's SVG renderer ignores
    clip-path on a group and the rings then show in the transparent margin."""
    gx, gy = c + size * 0.50, c + size * 0.52
    step, sw = size * 0.018, size * 0.0038
    rings = []
    r, i = size * 0.10, 0
    while r < size * 1.6:
        op = 0.15 if i % 3 == 0 else 0.09
        rings.append(
            f'<circle cx="{gx:.1f}" cy="{gy:.1f}" r="{r:.1f}" fill="none" '
            f'stroke="#FFFFFF" stroke-opacity="{op}" stroke-width="{sw:.1f}"/>'
        )
        r += step
        i += 1
    ang = math.atan2(c - gy, c - gx)
    px, py = -math.sin(ang), math.cos(ang)
    span = size * 0.62
    out.append(
        f'<defs><linearGradient id="sheengrad" gradientUnits="userSpaceOnUse" '
        f'x1="{c - px * span:.1f}" y1="{c - py * span:.1f}" x2="{c + px * span:.1f}" y2="{c + py * span:.1f}">'
        '<stop offset="0" stop-color="#2a2a2a"/><stop offset="0.5" stop-color="#FFFFFF"/>'
        '<stop offset="1" stop-color="#2a2a2a"/></linearGradient>'
        f'<mask id="sheen" maskUnits="userSpaceOnUse" x="0" y="0" width="{size}" height="{size}">'
        f'<path d="{sq}" fill="url(#sheengrad)"/></mask></defs>'
    )
    out.append('<g mask="url(#sheen)">' + "".join(rings) + "</g>")


def icon(size=1024, stroke=88, with_grooves=True, full_bleed=False):
    margin = 0 if full_bleed else size * 0.055  # room for the drop shadow
    a = (size - 2 * margin) / 2
    c = size / 2
    sq = f"M0,0 H{size} V{size} H0 Z" if full_bleed else squircle(c, c - size * 0.004, a)
    s = stroke * size / 1024
    h = size * 0.44
    bowl_w = size * 0.30
    top = c - h / 2
    x0 = c - bowl_w * _LEG_END / 2
    paths = r_paths(x0, top, h, bowl_w)
    drop = "" if full_bleed else ' filter="url(#drop)"'

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">',
        "<defs>",
        '<linearGradient id="bg" x1="0.15" y1="0.05" x2="0.85" y2="0.95">'
        '<stop offset="0" stop-color="#FFB340"/><stop offset="0.55" stop-color="#FF7A1F"/>'
        '<stop offset="1" stop-color="#EE4A0E"/></linearGradient>',
        '<radialGradient id="shine" cx="0.28" cy="0.18" r="0.75">'
        '<stop offset="0" stop-color="#FFFFFF" stop-opacity="0.16"/>'
        '<stop offset="0.6" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>',
        '<linearGradient id="shade" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0.55" stop-color="#7A1E00" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#7A1E00" stop-opacity="0.14"/></linearGradient>',
        shadow_filter("drop", "#000000", 0.26, size * 0.016, size * 0.012, 10),
        shadow_filter("glyphshadow", "#8A2300", 0.30, size * 0.012, size * 0.010, 20),
        "</defs>",
        f'<g{drop}><path d="{sq}" fill="url(#bg)"/>'
        f'<path d="{sq}" fill="url(#shine)"/><path d="{sq}" fill="url(#shade)"/></g>',
    ]
    if with_grooves:
        grooves(size, c, sq, out)
    out.append(
        f'<g filter="url(#glyphshadow)"><path d="{" ".join(paths)}" fill="none" stroke="#FFFFFF" '
        f'stroke-width="{s:.1f}" stroke-linecap="round" stroke-linejoin="round"/></g>'
    )
    out.append("</svg>")
    return "\n".join(out) + "\n"


def write_png(svg_text, path, px=256):
    """Rasterise, for the places that cannot show an SVG: the notification
    fallback icon and the Discord presence card."""
    from PySide6.QtCore import QByteArray
    from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    # Qt needs an application object alive while it paints.
    app = QGuiApplication.instance() or QGuiApplication([])
    image = QImage(px, px, QImage.Format.Format_ARGB32)
    image.fill(QColor(0, 0, 0, 0))
    painter = QPainter(image)
    QSvgRenderer(QByteArray(svg_text.encode())).render(painter)
    painter.end()
    written = image.save(path)
    del app
    if not written:
        raise SystemExit(f"could not write {path}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--card"]:
        write_png(icon(1024, stroke=88, with_grooves=True, full_bleed=True), sys.argv[2])
        raise SystemExit
    dest = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(dest, exist_ok=True)
    full = icon(1024, stroke=88, with_grooves=True)
    with open(os.path.join(dest, "refrain.svg"), "w") as f:
        f.write(full)
    with open(os.path.join(dest, "refrain-small.svg"), "w") as f:
        f.write(icon(1024, stroke=128, with_grooves=False))
    write_png(full, os.path.join(dest, "refrain.png"))
