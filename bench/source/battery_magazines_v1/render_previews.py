"""Preview images for the battery magazines: orthographic z-buffer renders of the exported STL files.

Usage: render_previews.py BUILD_DIR

Reads report.json and the STL files written by build.py; writes PREFIX__preview.png (installed) and
PREFIX__print-preview.png (print pose) beside them. Requires numpy and Pillow.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

build = Path(sys.argv[1])
SIZE = (800, 650)
SS = 2                                   # supersampling factor
BACKGROUND = (35, 47, 58)
PART = np.array([72, 182, 222]) / 255.0  # the display color used by the gallery GLB files
STL_RECORD = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
FONT = "/usr/share/fonts/TTF/DejaVuSans.ttf"


def read_triangles(path):
    raw = open(path, "rb").read()
    n = int(np.frombuffer(raw, "<u4", 1, 80)[0])
    return np.frombuffer(raw, STL_RECORD, n, 84)["v"].astype(float)


def camera(direction, up=(0, 0, 1)):
    """Right and up vectors for a camera placed along `direction` from the part."""
    d = np.array(direction, float); d /= np.linalg.norm(d)
    r = np.cross(up, d); r /= np.linalg.norm(r)
    return r, np.cross(d, r)


def render(tri, direction, box_w, box_h, light=(0.35, 0.55, 0.75)):
    right, up = camera(direction)
    toward = np.cross(right, up)
    pts = tri.reshape(-1, 3)
    x, y, z = pts @ right, pts @ up, pts @ toward
    scale = min(box_w / (x.max() - x.min()), box_h / (y.max() - y.min()))
    w, h = int(np.ceil((x.max() - x.min()) * scale)) + 2, int(np.ceil((y.max() - y.min()) * scale)) + 2
    px = ((x - x.min()) * scale + 1).reshape(-1, 3)
    py = ((y - y.min()) * scale + 1).reshape(-1, 3)
    pz = z.reshape(-1, 3)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    length = np.linalg.norm(n, axis=1); length[length == 0] = 1
    n /= length[:, None]
    cam_n = np.stack([n @ right, n @ up, n @ toward], 1)
    lv = np.array(light, float); lv /= np.linalg.norm(lv)
    shade = 0.42 + 0.58 * np.clip(cam_n @ lv, 0, 1)
    depth = np.full((h, w), -np.inf)
    value = np.zeros((h, w))
    for i in np.nonzero(cam_n[:, 2] > 0)[0]:
        X, Y, Z = px[i], py[i], pz[i]
        xa, xb = max(int(np.floor(X.min())), 0), min(int(np.ceil(X.max())) + 1, w)
        ya, yb = max(int(np.floor(Y.min())), 0), min(int(np.ceil(Y.max())) + 1, h)
        det = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2])
        if xb <= xa or yb <= ya or abs(det) < 1e-12:
            continue
        gx, gy = np.meshgrid(np.arange(xa, xb) + 0.5, np.arange(ya, yb) + 0.5)
        a = ((Y[1] - Y[2]) * (gx - X[2]) + (X[2] - X[1]) * (gy - Y[2])) / det
        b = ((Y[2] - Y[0]) * (gx - X[2]) + (X[0] - X[2]) * (gy - Y[2])) / det
        c = 1 - a - b
        zz = a * Z[0] + b * Z[1] + c * Z[2]
        sub = depth[ya:yb, xa:xb]
        hit = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6) & (zz > sub)
        sub[hit] = zz[hit]
        value[ya:yb, xa:xb][hit] = shade[i]
    return value[::-1], np.isfinite(depth[::-1])


def picture(tri, direction, title, caption, target):
    w, h = SIZE[0] * SS, SIZE[1] * SS
    canvas = np.empty((h, w, 3)); canvas[:] = np.array(BACKGROUND) / 255.0
    value, mask = render(tri, direction, w * 0.62, h * 0.72)
    y0, x0 = (h - value.shape[0]) // 2 + 6 * SS, (w - value.shape[1]) // 2
    region = canvas[y0:y0 + value.shape[0], x0:x0 + value.shape[1]]
    region[mask] = PART * value[mask][:, None]
    image = Image.fromarray((canvas * 255).astype(np.uint8)).resize(SIZE, Image.LANCZOS)
    draw = ImageDraw.Draw(image)
    draw.text((30, 24), title, fill=(255, 255, 255), font=ImageFont.truetype(FONT, 19))
    draw.text((30, SIZE[1] - 40), caption, fill=(214, 224, 230), font=ImageFont.truetype(FONT, 12))
    image.save(target, optimize=True)


report = json.loads((build / "report.json").read_text())
for name, part in report["parts"].items():
    label = name.upper()
    size = f"{part['width']:.1f} x {part['depth']:.1f} x {part['height']:.1f} mm"
    installed = read_triangles(build / part["assets"]["installed_stl"]["file"])
    picture(installed, (0.62, 0.66, 0.42), f"{label} battery magazine {report['version']}, installed",
            f"{part['shafts']} shafts of {part['cells_per_shaft']} cells, {size}. Cells load at the top and leave at the lower front.",
            build / (part["prefix"] + "__preview.png"))
    printed = read_triangles(build / part["assets"]["print_stl"]["file"])
    picture(printed, (0.62, 0.66, 0.42), f"{label} battery magazine {report['version']}, print orientation",
            "Upside down on the flat top face. The pegs overhang the bed and need support.",
            build / (part["prefix"] + "__print-preview.png"))
    print(name, "previews written", flush=True)
