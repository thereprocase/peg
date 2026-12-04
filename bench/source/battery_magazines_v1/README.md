# Battery magazines v1 (AA and AAA)

Two gravity-fed magazines on the peg-connectors-v1 pair (PF02 #9 upper hook, PF07 #5 lower hoop).
Part IDs `BATT-AA-V1` and `BATT-AAA-V1`. CAD prototypes: unsliced and unprinted.

Downloads: [release battery-magazines-v1-2026-12-04](https://github.com/thereprocase/peg/releases/tag/battery-magazines-v1-2026-12-04)
(four STL files and one source bundle).

| AA, installed | AAA, installed |
|---|---|
| ![AA battery magazine, installed view](part-battery-aa-magazine__v1__inverted-flat-top__fit-pf02c9-hoop5__preview.png) | ![AAA battery magazine, installed view](part-battery-aaa-magazine__v1__inverted-flat-top__fit-pf02c9-hoop5__preview.png) |
| ![AA battery magazine, print orientation](part-battery-aa-magazine__v1__inverted-flat-top__fit-pf02c9-hoop5__print-preview.png) | ![AAA battery magazine, print orientation](part-battery-aaa-magazine__v1__inverted-flat-top__fit-pf02c9-hoop5__print-preview.png) |

| | AA | AAA |
|---|---|---|
| Cells | 2 shafts x 10 = 20 | 3 shafts x 12 = 36 |
| Size, W x D x H | 48.8 x 59.9 x 148.5 mm | 48.8 x 53.9 x 129.5 mm |
| Shaft, W x D | 15.4 x 51.5 mm | 11.4 x 45.5 mm |
| Divider and side walls | 6.0 mm | 3.65 mm |
| Cell envelope used (IEC 60086) | LR6: 13.5-14.5 dia x 49.2-50.5 mm | LR03: 9.5-10.5 dia x 43.3-44.5 mm |

Both bodies span two mounting columns (X = +/-12.7 mm), have a 5.4 mm rear wall and a 3.0 mm front
wall, and put the flat top at the hook crown (Z = 5.445 mm).

## How it works

Cells lie with their axis pointing out from the board and stack in vertical shafts. Load them
through the open top. The lowest cell rests on two 45 degree ledges with a slot between them and
stands 0.5 mm proud of the underside. A thumb under it lifts it 1.2 mm over a 1 mm sill and slides
it out of the front opening; the front wall holds the next cell back until the first one has left.

## Files

- `build.py PEG_PAIR_UPRIGHT_STL OUT_DIR`: generator (numpy, manifold3d). It reads the released
  `peg-pair-upright__v1__pf02c9-hoop5__nub120.stl`, translates it to each column and unions it with
  the body. Board-side peg geometry is used unchanged. It writes installed and print-pose STL files
  and `report.json`.
- `render_previews.py BUILD_DIR`: the four preview images in this folder, drawn from the exported
  STL files (numpy, Pillow).
- `report.json`: the checks from the published build, with the SHA-256 of the peg input and of each
  STL.
- `mesh-checks.json`: a second check of each exported STL with trimesh: closed, consistent
  winding, one body, volume and bounds.
- `../../../publication/package_battery_magazines.py BUILD_DIR RELEASE_DIR`: writes
  `mesh-checks.json`, the release files and their receipts in `publication/release-assets.json`.

The bodies are built as meshes (manifold3d), so there is no STEP or native solid for them. The pegs
remain available as native solids in the peg-connectors-v1 release.

## Print

Upside down on the flat top face; the print STL is already in that pose. Every body wall is then
vertical and every ledge, sill and lead-in is a 45 degree slope. The pegs project over the bed and
need local support.

## What the checks cover

CAD only: one closed solid per part, no body material behind the rear plane, the rear contact face
ends 4.125 mm above the upper hole axis (tilt-in limit 5.00 mm), cells at both IEC size limits rest
without interference, an unlifted cell is stopped by the sill, a lifted cell slides out clear, and
the next cell is stopped by the front wall. The generator also rounds each mesh to the float32
coordinates an STL stores and stops unless it finds no zero-area triangle and every edge shared by
exactly two triangles (`stl_export` in `report.json`).

Nothing has been sliced or printed. Fit on a board, dispensing feel, retention under vibration and
peg loads are untested. A full AA magazine carries about 460 g of alkaline cells and a full AAA
magazine about 414 g.
