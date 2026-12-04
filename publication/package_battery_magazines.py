"""Package the AA and AAA battery magazines for a GitHub Release.

Usage: package_battery_magazines.py BUILD_DIR RELEASE_DIR

BUILD_DIR holds the output of bench/source/battery_magazines_v1/build.py. RELEASE_DIR receives the four
STL files and one source bundle, which are uploaded as assets of the release tagged TAG. The script
re-checks every mesh with trimesh, independently of the generator, writes those results to
bench/source/battery_magazines_v1/mesh-checks.json and records each release file in
publication/release-assets.json. It never changes modeled geometry. Requires trimesh.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import zipfile

import trimesh

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'bench/source/battery_magazines_v1'
TAG = 'battery-magazines-v1-2026-12-04'
BUNDLE = 'battery-magazines__v1__cad-source-and-review.zip'
PEG_RELEASE = 'https://github.com/thereprocase/peg/releases/download/peg-connectors-v1-2026-10-04/'


def digest(path):
    return {'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def mesh_check(stl):
    mesh = trimesh.load_mesh(stl, process=True)
    return {'sha256': digest(stl)['sha256'], 'watertight': bool(mesh.is_watertight),
            'winding_consistent': bool(mesh.is_winding_consistent), 'bodies': int(mesh.body_count),
            'triangles': int(len(mesh.faces)), 'volume_mm3': round(float(mesh.volume), 1),
            'bounds_mm': [[round(float(n), 3) for n in row] for row in mesh.bounds]}


def main(build, release):
    report = json.loads((build / 'report.json').read_text())
    assert report == json.loads((SOURCE / 'report.json').read_text()), 'commit the report that matches BUILD_DIR'
    receipts = json.loads((ROOT / 'publication/release-assets.json').read_text())
    release.mkdir(parents=True, exist_ok=True)
    checks, names = {}, []
    for key, part in report['parts'].items():
        checks[key] = {}
        for role in ('installed_stl', 'print_stl'):
            stl = build / part['assets'][role]['file']
            assert digest(stl)['sha256'] == part['assets'][role]['sha256'], stl
            record = mesh_check(stl)
            assert record['watertight'] and record['winding_consistent'] and record['bodies'] == 1, stl
            checks[key][role] = record
            shutil.copy2(stl, release / stl.name)
            names.append(stl.name)
        assert abs(checks[key]['print_stl']['bounds_mm'][0][2]) < 1e-3, key   # print pose sits on the bed
    (SOURCE / 'mesh-checks.json').write_text(json.dumps(checks, indent=2) + '\n')

    members = [(SOURCE / name, 'bench/source/battery_magazines_v1/' + name)
               for name in ('build.py', 'render_previews.py', 'README.md', 'report.json', 'mesh-checks.json')]
    members += [(path, 'bench/source/battery_magazines_v1/' + path.name) for path in sorted(SOURCE.glob('*.png'))]
    members += [(release / name, 'export/' + name) for name in names]
    readme = ('AA and AAA battery magazines v1\n\n'
              'CAD prototypes: unsliced and unprinted. Start at bench/source/battery_magazines_v1/README.md.\n'
              f"Peg input: {report['peg_input']['file']} (SHA-256 {report['peg_input']['sha256']}), "
              f"download {PEG_RELEASE}{report['peg_input']['file']}\n"
              'Rebuild: python build.py PEG_PAIR_UPRIGHT_STL OUT_DIR (numpy, manifold3d).\n'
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
