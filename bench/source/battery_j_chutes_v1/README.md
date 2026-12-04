# AA and AAA J-chute battery magazines v1

Two single-file, gravity-fed battery magazines for 1/4 in pegboard on a 25.4 mm grid. Cells lie
horizontally across the 74.2 mm width, stack in one enclosed column and roll down a 30° ramp into a
front cradle. They are a second, independent design beside the lift-and-pull shaft magazines in
`../battery_magazines_v1/`.

**Status: CAD checks only. Neither part has been sliced, printed, mounted or loaded with cells.**

| | AA (LR6) | AAA (LR03) |
|---|---|---|
| Collection ID | BATJ-AA-V1 | BATJ-AAA-V1 |
| Capacity | 10 cells | 14 cells |
| Size installed, pegs included (X × Y × Z) | 74.20 × 52.06 × 152.15 mm | 74.20 × 45.96 × 155.22 mm |
| Cell envelope modeled (diameter, length) | 13.5–14.5 mm, 49.2–50.5 mm | 9.5–10.5 mm, 43.3–44.5 mm |
| Running clearance on the largest cell | 0.60 mm diameter, 1.00 mm length | 0.60 mm diameter, 1.00 mm length |
| Exit throat at rest | 11.50 mm | 8.00 mm |
| Latch travel to release a cell | 2.0–3.0 mm | 1.5–2.5 mm |
| Triangles, volume | 60,958, 186.9 cm³ | 60,988, 181.5 cm³ |

## Mount

Two columns at X = ±25.40 mm. Each column has one PF02 #9 upper hook (hole axis Z = +0.12 mm) and one
PF07 #5 cheek-oriented lower hoop five grid rows lower (Z = −126.88 mm), behind the dispensing cradle.
The board-side peg geometry is the released `peg-connectors-v1` hook and hoop, unchanged: the generator
measures a symmetric difference of 0.000 mm³ behind the rear plane Y = 0.15 mm. The rear face ends
4.88 mm above the upper hole axis, inside the 5.00 mm tilt-in limit.

The 127 mm span between hook and hoop asks the board to hold hole pitch within about 0.3% over five
rows. That tolerance is untested on real hardboard.

## Loading, holding, taking

- Load: press a cell down through the top funnel. It bends the 2.0 mm top spring leaf outward and
  drops into the column.
- Hold: the column is closed on five sides. The ready cell sits behind the rigid lower lip and the nose
  of the bottom spring arm, so a cell leaves only by bending a latch.
- Take: thumb in the center scoop under the ready cell, finger on its front, pull forward. The next cell
  rolls into the cradle.

Latch forces (about 2–5 N) and root stress (about 4–5 MPa) are beam estimates with E = 2000 MPa. They
are calculations, with no measurement behind them yet.

## Print pose

Left cheek on the bed, so the chute cross-section and both spring leaves lie in the layer plane and the
cheek hoops flex within layers. Print bounds 152.2 × 52.1 × 74.2 mm (AA) and 155.2 × 46.0 × 74.2 mm
(AAA). Supports only under the four peg connectors; keep them out of the chute, the 2.2 mm latch gaps
and the sight windows. Four or more perimeters make the 2.0 mm leaves solid.

## Files

- `holder_common.py`: parametric FreeCAD builder and its built-in checks. `build_aa.py` and
  `build_aaa.py` run it for each size.
- `report.json`: sizes, release file hashes and every generator check value.
- `mesh-checks.json`: an independent trimesh check of each released STL (closed, one body, consistent
  winding, triangle count, volume, bounds).

## Rebuild

1. Download the two peg inputs from the `peg-connectors-v1-2026-10-04` release into `pegs/` beside the
   scripts: `peg-upper-hook__v1__pf02c9-hoop5__nub120.brep` and
   `peg-lower-hoop-cheek__v1__pf02c9-hoop5__nub120.brep`.
2. Run `freecadcmd build_aa.py` and `freecadcmd build_aaa.py` (FreeCAD 1.1). Each writes
   `out/<size>-holder.step`, `.stl` and `-checks.json`, and stops on any failed check.
3. Run `python publication/package_battery_j_chutes.py bench/source/battery_j_chutes_v1/out RELEASE_DIR`
   from the repository root to make the release names, the print-pose STL and the source bundle.

A rebuild on 2026-12-04 reproduced both STL files byte for byte. STEP files differ only in the header
timestamp.

## What the checks cover

Solid count and validity, peg grid position, untouched board-side pegs, a single flat rear face, zero
interference with every seated largest cell, running clearances, latch air gaps of at least 1.8 mm,
STEP round trip and a closed single-body STL. An independent section check found the widest
undeflected exit at 11.57 mm (AA) and 7.98 mm (AAA).

Untested: fit in real board holes, the five-row span, bridge quality on the upper cheek, latch feel,
creep in a hot vehicle, rattle and retention under road vibration.
