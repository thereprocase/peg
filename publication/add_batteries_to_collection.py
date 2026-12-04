"""Register the four battery magazines in the holder collection page.

Usage: add_batteries_to_collection.py MAGAZINE_RELEASE_DIR J_CHUTE_RELEASE_DIR

The two folders hold the release files written by package_battery_magazines.py and
package_battery_j_chutes.py. STL, STEP and source bundles stay release assets; the catalog links them by
release address. This script writes only display files into docs/gallery/current-pegs: two compact GLB
files and two pictures per design (installed and print pose) and one checks file, then the four catalog
entries, the release-download map entries and the collection receipts. Re-runnable. Requires numpy and
Pillow.
"""
from pathlib import Path
import hashlib
import json
import struct
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / 'docs/gallery/current-pegs'
PUB = ROOT / 'publication'
RELEASES = 'https://github.com/thereprocase/peg/releases/download/'
FIT = 'PF02 #9 / PF07 #5'
STATUS = 'CAD checks only · unsliced · unprinted'
STL_RECORD = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
SIZE, SS = (800, 640), 2
BACKGROUND = np.array([245, 243, 233]) / 255.0
PART = np.array([126, 190, 185]) / 255.0
GLB_COLOR = [68 / 255, 151 / 255, 143 / 255, 1.0]          # same base color as the other new designs

DESIGNS = [
    dict(id='BATT-AA-V1', name='AA battery magazine, 20 cells', source='magazine', key='aa', pose='inverted-flat-top',
         tag='battery-magazines-v1-2026-12-04', bundle='battery-magazines__v1__cad-source-and-review.zip',
         prefix='part-battery-aa-magazine__v1__inverted-flat-top__fit-pf02c9-hoop5',
         notes=dict(
             orientation='Print upside down on the flat top face. Two enclosed vertical shafts of ten AA cells each; cells load at the top and leave through the lower front slot.',
             upper_pegs='Original PF02 #9 upper hooks retained, one upright peg pair per column at X = ±12.7 mm.',
             supports='Body overhang screen 0.0 mm². The pegs overhang the bed in this pose and need local support behind the mounting face.',
             mount='48.8 mm wide, two grid cells and two mounting columns. 59.9 mm deep and 148.5 mm tall with pegs.',
             qualification='CAD checks pass: one closed solid, nothing behind the rear plane, LR6 cells at both size limits rest without interference, the sill stops an unlifted cell and a lifted cell exits clear. Not sliced or printed; physical fit, dispensing, vibration retention and peg loads are untested.')),
    dict(id='BATT-AAA-V1', name='AAA battery magazine, 36 cells', source='magazine', key='aaa', pose='inverted-flat-top',
         tag='battery-magazines-v1-2026-12-04', bundle='battery-magazines__v1__cad-source-and-review.zip',
         prefix='part-battery-aaa-magazine__v1__inverted-flat-top__fit-pf02c9-hoop5',
         notes=dict(
             orientation='Print upside down on the flat top face. Three enclosed vertical shafts of twelve AAA cells each; cells load at the top and leave through the lower front slot.',
             upper_pegs='Original PF02 #9 upper hooks retained, one upright peg pair per column at X = ±12.7 mm.',
             supports='Body overhang screen 0.0 mm². The pegs overhang the bed in this pose and need local support behind the mounting face.',
             mount='48.8 mm wide, two grid cells and two mounting columns. 53.9 mm deep and 129.5 mm tall with pegs.',
             qualification='CAD checks pass: one closed solid, nothing behind the rear plane, LR03 cells at both size limits rest without interference, the sill stops an unlifted cell and a lifted cell exits clear. Not sliced or printed; physical fit, dispensing, vibration retention and peg loads are untested.')),
    dict(id='BATJ-AA-V1', name='AA J-chute battery magazine, 10 cells', source='j-chute', key='aa', pose='left-cheek',
         tag='battery-j-chutes-v1-2026-12-04', bundle='battery-j-chutes__v1__cad-source-and-review.zip',
         prefix='part-battery-aa-j-chute__v1__left-cheek__fit-pf02c9-hoop5',
         notes=dict(
             orientation='Print on the left cheek, so the chute section and both 2.0 mm spring leaves lie in the layer plane. Ten AA cells lie across the width, stack in one column and roll down a 30° ramp to a front cradle.',
             upper_pegs='Original PF02 #9 upper hooks retained at X = ±25.4 mm.',
             supports='Supports only under the four peg connectors. Keep them out of the chute, the 2.2 mm latch gaps and the sight windows. Four or more perimeters make the spring leaves solid.',
             mount='74.2 mm wide, three grid cells and two mounting columns. PF07 #5 cheek hoops sit five rows (127 mm) below the hooks and flex within the print layers.',
             qualification='CAD checks pass: one closed solid, board-side pegs unchanged, zero interference with seated cells at the largest size, latch air gaps of 1.8 mm or more, STEP round trip. Latch forces of about 2 to 5 N are beam estimates. Not sliced or printed; physical fit, the five-row span, latch feel and vibration retention are untested.')),
    dict(id='BATJ-AAA-V1', name='AAA J-chute battery magazine, 14 cells', source='j-chute', key='aaa', pose='left-cheek',
         tag='battery-j-chutes-v1-2026-12-04', bundle='battery-j-chutes__v1__cad-source-and-review.zip',
         prefix='part-battery-aaa-j-chute__v1__left-cheek__fit-pf02c9-hoop5',
         notes=dict(
             orientation='Print on the left cheek, so the chute section and both 2.0 mm spring leaves lie in the layer plane. Fourteen AAA cells lie across the width, stack in one column and roll down a 30° ramp to a front cradle.',
             upper_pegs='Original PF02 #9 upper hooks retained at X = ±25.4 mm.',
             supports='Supports only under the four peg connectors. Keep them out of the chute, the 2.2 mm latch gaps and the sight windows. Four or more perimeters make the spring leaves solid.',
             mount='74.2 mm wide, three grid cells and two mounting columns. PF07 #5 cheek hoops sit five rows (127 mm) below the hooks and flex within the print layers.',
             qualification='CAD checks pass: one closed solid, board-side pegs unchanged, zero interference with seated cells at the largest size, latch air gaps of 1.8 mm or more, STEP round trip. Latch forces of about 2 to 4 N are beam estimates. Not sliced or printed; physical fit, the five-row span, latch feel and vibration retention are untested.')),
]


def receipt(path):
    return {'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'bytes': path.stat().st_size}


def read_triangles(path):
    raw = path.read_bytes()
    count = int(np.frombuffer(raw, '<u4', 1, 80)[0])
    assert len(raw) == 84 + 50 * count, path
    return np.frombuffer(raw, STL_RECORD, count, 84)['v']


def write_glb(tri, target):
    """Indexed, vertex-merged mesh in meters, Y up, front of the part toward +Z like the other new designs."""
    vertices, index = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    position = (np.stack([-vertices[:, 0], vertices[:, 2], vertices[:, 1]], 1) * 0.001).astype('<f4')
    small = len(position) < 65536
    indices = index.reshape(-1).astype('<u2' if small else '<u4').tobytes()
    indices += b'\0' * (-len(indices) % 4)
    body = indices + position.tobytes()
    document = {
        'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': 'holder', 'mesh': 0}],
        'materials': [{'pbrMetallicRoughness': {'baseColorFactor': GLB_COLOR}}],
        'meshes': [{'primitives': [{'attributes': {'POSITION': 1}, 'indices': 0, 'material': 0, 'mode': 4}]}],
        'accessors': [
            {'bufferView': 0, 'componentType': 5123 if small else 5125, 'count': int(index.size), 'type': 'SCALAR'},
            {'bufferView': 1, 'componentType': 5126, 'count': len(position), 'type': 'VEC3',
             'min': [float(n) for n in position.min(0)], 'max': [float(n) for n in position.max(0)]}],
        'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': int(index.size) * (2 if small else 4), 'target': 34963},
                        {'buffer': 0, 'byteOffset': len(indices), 'byteLength': position.nbytes, 'target': 34962}],
        'buffers': [{'byteLength': len(body)}]}
    text = json.dumps(document, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    total = 12 + 8 + len(text) + 8 + len(body)
    target.write_bytes(struct.pack('<4sII', b'glTF', 2, total) + struct.pack('<I4s', len(text), b'JSON') + text
                       + struct.pack('<I4s', len(body), b'BIN\0') + body)


def write_picture(tri, direction, target):
    """Flat-shaded orthographic view with a depth buffer; deterministic, no text."""
    tri = tri.astype(float)
    toward = np.array(direction, float); toward /= np.linalg.norm(toward)
    right = np.cross((0, 0, 1), toward); right /= np.linalg.norm(right)
    up = np.cross(toward, right)
    w, h = SIZE[0] * SS, SIZE[1] * SS
    points = tri.reshape(-1, 3)
    x, y, z = points @ right, points @ up, points @ toward
    scale = min(w * 0.66 / (x.max() - x.min()), h * 0.80 / (y.max() - y.min()))
    px = ((x - (x.max() + x.min()) / 2) * scale + w / 2).reshape(-1, 3)
    py = ((y - (y.max() + y.min()) / 2) * scale + h / 2).reshape(-1, 3)
    pz = z.reshape(-1, 3)
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    length = np.linalg.norm(normal, axis=1); length[length == 0] = 1
    normal /= length[:, None]
    seen = np.stack([normal @ right, normal @ up, normal @ toward], 1)
    light = np.array((0.35, 0.55, 0.75)); light /= np.linalg.norm(light)
    shade = 0.50 + 0.62 * np.clip(seen @ light, 0, 1)
    depth = np.full((h, w), -np.inf)
    value = np.zeros((h, w))
    for i in np.nonzero(seen[:, 2] > 0)[0]:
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
    canvas = np.empty((h, w, 3)); canvas[:] = BACKGROUND
    mask = np.isfinite(depth)
    canvas[mask] = np.clip(PART * value[mask][:, None], 0, 1)
    Image.fromarray((canvas[::-1] * 255).astype(np.uint8)).resize(SIZE, Image.LANCZOS).save(target, optimize=True)


def main(magazine_release, j_chute_release):
    assets = json.loads((PUB / 'release-assets.json').read_text())
    moves = json.loads((PUB / 'release-downloads.json').read_text())
    additions = json.loads((PUB / 'current-pegs-v1-additions.json').read_text())
    magazine_report = json.loads((ROOT / 'bench/source/battery_magazines_v1/report.json').read_text())
    magazine_mesh = json.loads((ROOT / 'bench/source/battery_magazines_v1/mesh-checks.json').read_text())
    chute_report = json.loads((ROOT / 'bench/source/battery_j_chutes_v1/report.json').read_text())
    chute_mesh = json.loads((ROOT / 'bench/source/battery_j_chutes_v1/mesh-checks.json').read_text())
    parts = []
    for design in DESIGNS:
        prefix, base = design['prefix'], RELEASES + design['tag'] + '/'
        release = magazine_release if design['source'] == 'magazine' else j_chute_release
        report = (magazine_report if design['source'] == 'magazine' else chute_report)['parts'][design['key']]
        mesh = (magazine_mesh if design['source'] == 'magazine' else chute_mesh)[design['key']]
        remote = {'installed_stl': prefix + '__installed.stl', 'print_stl': f"{prefix}__print-{design['pose']}.stl",
                  'cad_bundle': design['bundle']}
        if design['source'] == 'j-chute':
            remote['installed_step'] = prefix + '__installed.step'
        for name in remote.values():
            assert receipt(release / name) == assets[name], name          # the staged file is the recorded release file
            moves['current-pegs/' + name] = base + name
        local = {}
        for role, stl, view in (('installed', remote['installed_stl'], (-0.50, 0.72, 0.40)),
                                ('print', remote['print_stl'], (0.62, 0.66, 0.50))):
            triangles = read_triangles(release / stl)
            local[role + '_glb'] = f'{prefix}__{role}.glb'
            local[role + '_png'] = f'{prefix}__{role}.png'
            write_glb(triangles, PAGE / local[role + '_glb'])
            write_picture(triangles, view, PAGE / local[role + '_png'])
        local['checks'] = prefix + '__checks.json'
        checks = {'id': design['id'], 'scope': 'CAD checks only. Unsliced and unprinted.', 'fit_label': FIT,
                  'release': design['tag'], 'release_files': {name: assets[name] for name in remote.values()},
                  'mesh_checks': mesh, 'report': report}
        (PAGE / local['checks']).write_text(json.dumps(checks, indent=2) + '\n')
        for name in local.values():
            additions[name] = receipt(PAGE / name)
        bounds = mesh['print_stl']['bounds_mm'] if 'bounds_mm' in mesh.get('print_stl', {}) else None
        print_bounds = [round(b - a, 2) for a, b in zip(*bounds)] if bounds else report['print_bounds_mm']
        parts.append(dict(
            id=design['id'], name=design['name'], family='batteries', version='v1', kind='mounted', new_design=True,
            fit_label=FIT, pose=design['pose'], installed_camera_orbit='-35deg 68deg auto', print_bounds_mm=print_bounds,
            assets=dict(installed_glb=local['installed_glb'], installed_stl=base + remote['installed_stl'],
                        installed_png=local['installed_png'], print_glb=local['print_glb'],
                        print_stl=base + remote['print_stl'], print_png=local['print_png'],
                        preview_png=local['installed_png'], checks=local['checks'],
                        **({'installed_step': base + remote['installed_step']} if 'installed_step' in remote else {}),
                        cad_bundle=base + remote['cad_bundle']),
            extra_downloads=[], notes=dict(design['notes'], status=STATUS), credit=''))
        print(design['id'], 'registered', flush=True)

    path = PAGE / 'catalog.json'
    catalog = json.loads(path.read_text())
    ids = {part['id'] for part in parts}
    catalog['parts'] = parts + [row for row in catalog['parts'] if row['id'] not in ids]
    catalog['expected_count'] = len(catalog['parts'])
    path.write_text(json.dumps(catalog, indent=2) + '\n')
    for name in ('catalog.json', 'current-pegs.js', 'index.html'):
        additions[name] = receipt(PAGE / name)
    (PUB / 'current-pegs-v1-additions.json').write_text(json.dumps(additions, indent=2) + '\n')
    (PUB / 'release-downloads.json').write_text(json.dumps(moves, indent=2) + '\n')
    script = ROOT / 'docs/gallery/release-downloads.js'
    before, tail = script.read_text().split('const links=', 1)
    _, end = json.JSONDecoder().raw_decode(tail)
    script.write_text(before + 'const links=' + json.dumps(moves, separators=(',', ':')) + tail[end:])
    print('Collection holds', catalog['expected_count'], 'designs')


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
