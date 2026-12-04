## J-chute battery magazines v1: AA and AAA

Two new mounted designs, `BATJ-AA-V1` and `BATJ-AAA-V1`, published on 2026-12-04 as GitHub Release
`battery-j-chutes-v1-2026-12-04`: per size an installed STL, a print-pose STL (left cheek on the bed)
and an installed STEP, plus `battery-j-chutes__v1__cad-source-and-review.zip`. Source and design
notes: `bench/source/battery_j_chutes_v1/README.md`. Collection entries: family `batteries`,
registered by `publication/add_batteries_to_collection.py`.

Generator `holder_common.py` (FreeCAD 1.1) builds the body and fuses the released
`peg-upper-hook__v1__pf02c9-hoop5__nub120.brep` and
`peg-lower-hoop-cheek__v1__pf02c9-hoop5__nub120.brep` (release `peg-connectors-v1-2026-10-04`,
unchanged) at X = +/-25.4 mm, hoops five rows below the hooks. A rebuild on 2026-12-04 reproduced
both STL files byte for byte. `publication/package_battery_j_chutes.py` writes the release names, the
print-pose STL (a quarter turn of the installed mesh) and the receipts, and re-checks each mesh with
trimesh.

AA: 10 cells, 74.20 x 52.06 x 152.15 mm, 60,958 triangles. AAA: 14 cells, 74.20 x 45.96 x 155.22 mm,
60,988 triangles. Both: one closed solid, consistent winding.

CAD checks pass (values in `report.json`): board-side pegs unchanged (0.000 mm3 symmetric
difference), nothing else behind the rear plane, rear face top 4.88 mm above the hole axis (limit
5.00), zero interference with seated cells at the largest modeled size, latch air gaps of at least
1.8 mm, STEP round trip. Latch forces and stresses are beam estimates. Not sliced, not printed;
physical fit, the 127 mm hook-to-hoop span, latch feel, creep and vibration retention remain
untested. No job sent to a printer.
