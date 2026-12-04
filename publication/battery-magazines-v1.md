## Battery magazines v1: AA and AAA

Two new mounted designs, `BATT-AA-V1` and `BATT-AAA-V1`, published on 2026-12-04 as GitHub Release
`battery-magazines-v1-2026-12-04`: four STL files (installed and print pose for each) and
`battery-magazines__v1__cad-source-and-review.zip`. Source, previews and concept:
`bench/source/battery_magazines_v1/README.md`. The front page and the repository README link to the
release.

Generator `build.py` unions a mesh body with the released
`peg-pair-upright__v1__pf02c9-hoop5__nub120.stl` (SHA-256 9d8961c2...9959, unchanged) at X = +/-12.7 mm.
`render_previews.py` draws the previews; `publication/package_battery_magazines.py` re-checks the
meshes with trimesh and writes the release files and their receipts.

AA: 2 x 10 cells, 48.8 x 59.9 x 148.5 mm, 194,979.6 mm3. AAA: 3 x 12 cells, 48.8 x 53.9 x 129.5 mm,
135,221.6 mm3. Print pose inverted flat top; body overhang screen 0.0 mm2, pegs 124.71 mm2 (local
support).

CAD checks pass: single closed solids (STL export: 0 zero-area triangles, every edge shared by two),
0.0 mm3 behind the rear plane, rear face top 4.125 mm above the hole axis (limit 5.00), IEC 60086
LR6 / LR03 cells at both size limits rest without interference, sill stops an unlifted cell, lifted
cell exits clear, front wall stops the next cell. Mesh-built: no STEP. Not sliced, not printed;
physical fit, dispensing, vibration retention and peg loads remain untested. No job sent to a printer.

### Collection page entry: pending a size decision

`docs` held 1,073,725,110 bytes before this change, 16,714 bytes under the 1 GiB limit that
`tools/check_final_racks.py` and five other checks assert. Two entries in `gallery/current-pegs`
need four STL files (11.4 MB) plus four display GLB files and previews, about 20 MB in total. The
magazines therefore ship as release assets, and `docs` grows only by the front-page link. Adding
them to the collection page needs about 20 MB moved out of `docs` first.
