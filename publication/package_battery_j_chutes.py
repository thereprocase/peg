"""Package the AA and AAA J-chute battery magazines for a GitHub Release.

Usage: package_battery_j_chutes.py BUILD_DIR RELEASE_DIR

BUILD_DIR holds the output of bench/source/battery_j_chutes_v1/build_aa.py and build_aaa.py (STEP, STL and
checks JSON per size, installed pose). RELEASE_DIR receives, per size, the installed STL and STEP under their
release names and a print-pose STL, plus one source bundle; they are uploaded as assets of the release
tagged TAG. The print pose is the installed mesh turned a quarter turn about Y (left cheek down) and moved
so the cheek sits on Z = 0; coordinates are permuted, so no vertex is re-rounded apart from that shift.
Every mesh is re-checked with trimesh, independently of the generator. The script writes report.json and
mesh-checks.json to the source folder and records each release file in publication/release-assets.json.
It never changes modeled geometry. Requires numpy and trimesh.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import zipfile

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'bench/source/battery_j_chutes_v1'
TAG = 'battery-j-chutes-v1-2026-12-04'
BUNDLE = 'battery-j-chutes__v1__cad-source-and-review.zip'
PEG_RELEASE = 'https://github.com/thereprocase/peg/releases/download/peg-connectors-v1-2026-10-04/'
PEG_INPUTS = ('peg-upper-hook__v1__pf02c9-hoop5__nub120.brep', 'peg-lower-hoop-cheek__v1__pf02c9-hoop5__nub120.brep')
PARTS = {'aa': dict(capacity=10, cell='AA (LR6)'), 'aaa': dict(capacity=14, cell='AAA (LR03)')}
STL_RECORD = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])


def digest(path):
    return {'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def mesh_check(stl):
    mesh = trimesh.load_mesh(stl, process=True)
    return {'sha256': digest(stl)['sha256'], 'watertight': bool(mesh.is_watertight),
            'winding_consistent': bool(mesh.is_winding_consistent), 'bodies': int(mesh.body_count),
            'triangles': int(len(mesh.faces)), 'volume_mm3': round(float(mesh.volume), 1),
            'bounds_mm': [[round(float(n), 3) for n in row] for row in mesh.bounds]}


def write_print_pose(installed, target):
    """Left cheek (X minimum) down: installed (x, y, z) becomes (-z, y, x - x_min)."""
    raw = installed.read_bytes()
    count = int(np.frombuffer(raw, '<u4', 1, 80)[0])
    assert len(raw) == 84 + 50 * count, installed
    records = np.frombuffer(raw, STL_RECORD, count, 84).copy()
    x_min = records['v'][:, :, 0].min()
    for field, shift in (('n', np.float32(0)), ('v', x_min)):
        x, z = records[field][..., 0].copy(), records[field][..., 2].copy()
        records[field][..., 0] = -z
        records[field][..., 2] = x - shift
    header = b'J-chute battery magazine, print pose: left cheek on Z = 0'.ljust(80, b' ')
    target.write_bytes(header + np.uint32(count).tobytes() + records.tobytes())


def main(build, release):
    receipts = json.loads((ROOT / 'publication/release-assets.json').read_text())
    release.mkdir(parents=True, exist_ok=True)
    report = {'version': 'battery-j-chutes-v1', 'units': 'mm',
              'frame': 'Installed pose: X along the board, Y out of the board (rear face Y = 0.15), Z up '
                       '(upper hole axis Z = 0.12). Print pose: left cheek on Z = 0.',
              'scope': 'CAD checks only. Unsliced and unprinted.',
              'peg_inputs': {name: receipts[name] for name in PEG_INPUTS}, 'parts': {}}
    checks, names = {}, []
    for key, facts in PARTS.items():
        prefix = f'part-battery-{key}-j-chute__v1__left-cheek__fit-pf02c9-hoop5'
        generator = json.loads((build / f'{key}-holder-checks.json').read_text())
        files = {'installed_stl': prefix + '__installed.stl', 'print_stl': prefix + '__print-left-cheek.stl',
                 'installed_step': prefix + '__installed.step'}
        shutil.copyfile(build / f'{key}-holder.stl', release / files['installed_stl'])
        shutil.copyfile(build / f'{key}-holder.step', release / files['installed_step'])
        write_print_pose(release / files['installed_stl'], release / files['print_stl'])
        checks[key] = {role: mesh_check(release / files[role]) for role in ('installed_stl', 'print_stl')}
        for role, record in checks[key].items():
            assert record['watertight'] and record['winding_consistent'] and record['bodies'] == 1, (key, role)
            assert record['triangles'] == generator['stl_facets'], (key, role)
        installed, printed = checks[key]['installed_stl'], checks[key]['print_stl']
        assert abs(installed['volume_mm3'] - printed['volume_mm3']) < 0.2, key
        assert abs(printed['bounds_mm'][0][2]) < 1e-3, key                      # print pose sits on the bed
        size = [round(b - a, 2) for a, b in zip(*installed['bounds_mm'])]
        report['parts'][key] = {
            'prefix': prefix, 'cell': facts['cell'], 'capacity': facts['capacity'],
            'width': size[0], 'depth': size[1], 'height': size[2],
            'print_bounds_mm': [round(b - a, 2) for a, b in zip(*printed['bounds_mm'])],
            'triangles': installed['triangles'], 'volume': installed['volume_mm3'],
            'assets': {role: {'file': name, 'sha256': digest(release / name)['sha256']}
                       for role, name in files.items()},
            'generator_checks': generator}
        names += list(files.values())
    (SOURCE / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    (SOURCE / 'mesh-checks.json').write_text(json.dumps(checks, indent=2) + '\n')

    members = [(SOURCE / name, 'bench/source/battery_j_chutes_v1/' + name)
               for name in ('build_aa.py', 'build_aaa.py', 'holder_common.py', 'README.md', 'report.json',
                            'mesh-checks.json')]
    members += [(path, 'bench/source/battery_j_chutes_v1/' + path.name) for path in sorted(SOURCE.glob('*.png'))]
    members += [(release / name, 'export/' + name) for name in names]
    readme = ('AA and AAA J-chute battery magazines v1\n\n'
              'CAD prototypes: unsliced and unprinted. Start at bench/source/battery_j_chutes_v1/README.md.\n'
              'Peg inputs (put both in bench/source/battery_j_chutes_v1/pegs/ to rebuild):\n'
              + ''.join(f"  {PEG_RELEASE}{name} (SHA-256 {receipts[name]['sha256']})\n" for name in PEG_INPUTS)
              + 'Rebuild: freecadcmd build_aa.py and freecadcmd build_aaa.py (FreeCAD 1.1).\n'
              'No sliced job, G-code or photo is included.\n')
    with zipfile.ZipFile(release / BUNDLE, 'w') as archive:
        for src, name in members + [(None, 'README.txt')]:
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 4, 0, 0, 0))   # fixed stamp: repeatable bytes
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, readme.encode() if src is None else src.read_bytes())
    names.append(BUNDLE)
    for name in names:
        receipts[name] = digest(release / name)
    (ROOT / 'publication/release-assets.json').write_text(json.dumps(receipts, indent=2) + '\n')
    (release / 'release-files.json').write_text(json.dumps({'tag': TAG, 'files': names}, indent=2) + '\n')
    print('Packaged', len(names), 'release files for', TAG)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('build', type=Path)
    parser.add_argument('release', type=Path)
    arguments = parser.parse_args()
    main(arguments.build, arguments.release)
