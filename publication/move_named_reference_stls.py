"""Move the named download copies of the Pegstr reference STL files to a GitHub Release.

Usage: move_named_reference_stls.py RELEASE_DIR

docs/gallery/downloads/named/*__reference-original.stl are download-name copies of files that stay on the
site under their family folders (for example arrays/P01-12/reference-original.stl). This script copies each
named file to RELEASE_DIR for upload as an asset of the release tagged TAG, records its receipt in
publication/release-assets.json, maps downloads/named/NAME to the release address in
publication/release-downloads.json and docs/gallery/release-downloads.js, and removes the docs copy.
The bytes are unchanged: every receipt must equal the one in publication/gallery-source-manifest.json.
A second run with the docs copies already removed re-checks RELEASE_DIR and rewrites the same maps.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
GALLERY = ROOT / 'docs/gallery'
TAG = 'reference-stl-download-names-2026-12-04'
BASE = f'https://github.com/thereprocase/peg/releases/download/{TAG}/'
SUFFIX = '__reference-original.stl'


def digest(path):
    return {'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'bytes': path.stat().st_size}


def main(release):
    source = json.loads((ROOT / 'publication/gallery-source-manifest.json').read_text())['files']
    names = json.loads((GALLERY / 'download-filenames.json').read_text())
    receipts = json.loads((ROOT / 'publication/release-assets.json').read_text())
    moves = json.loads((ROOT / 'publication/release-downloads.json').read_text())
    routes = sorted(route for route in source if route.startswith('downloads/named/') and route.endswith(SUFFIX))
    assert len(routes) == 19, len(routes)
    release.mkdir(parents=True, exist_ok=True)
    for route in routes:
        name = route.rsplit('/', 1)[1]
        family = [path for path, target in names.items() if target == route]
        assert family, route
        for path in family:   # the copy that stays on the site
            assert digest(GALLERY / path) == source[route], (path, route)
        docs_copy = GALLERY / route
        if docs_copy.exists():
            assert digest(docs_copy) == source[route], route
            shutil.copy2(docs_copy, release / name)
        assert digest(release / name) == source[route], name
        assert receipts.get(name, source[route]) == source[route], name
        assert moves.get(route, BASE + name) == BASE + name, route
        receipts[name] = source[route]
        moves[route] = BASE + name
        docs_copy.unlink(missing_ok=True)
    (ROOT / 'publication/release-assets.json').write_text(json.dumps(receipts, indent=2) + '\n')
    (ROOT / 'publication/release-downloads.json').write_text(json.dumps(moves, indent=2) + '\n')
    script = GALLERY / 'release-downloads.js'
    before, tail = script.read_text().split('const links=', 1)
    _, end = json.JSONDecoder().raw_decode(tail)
    script.write_text(before + 'const links=' + json.dumps(moves, separators=(',', ':')) + tail[end:])
    (release / 'release-files.json').write_text(
        json.dumps({'tag': TAG, 'files': [route.rsplit('/', 1)[1] for route in routes]}, indent=2) + '\n')
    print('Moved', len(routes), 'named reference STL files to', TAG,
          'freeing', sum(source[route]['bytes'] for route in routes), 'bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('release', type=Path)
    main(parser.parse_args().release)
