"""AA and AAA pegboard magazines on the peg-connectors-v1 pair.

Usage: build.py PEG_PAIR_UPRIGHT_STL OUT_DIR

PEG_PAIR_UPRIGHT_STL is the released peg-pair-upright__v1__pf02c9-hoop5__nub120.stl. Its bytes are
used unchanged: the script only translates it to each mounting column and unions it with the body.

Frame = peg frame: X horizontal, Y from the board toward the user, Z up; the holder's rear contact
plane is Y = 0.15 and the upper hole axis is Z = 0.12.

Concept: cells lie with their axis pointing out from the board and stack in vertical shafts, one
shaft per 15-16 mm of width, so a two-column (48.8 mm) body holds two AA shafts or three AAA shafts.
The body is one piece: a 5.4 mm rear wall, full-depth divider walls and a front wall. The lowest
cell rests on two 45 degree ledges with an open slot between them and stands slightly proud of the
underside; a thumb under it lifts it over a 1 mm sill and slides it out of the front opening.

Print pose: upside down on the flat top face. Every wall is then vertical and every surface that
faces up in use (ledges, sills, lead-ins) is a 45 degree slope, so the body needs no support; the
lower hoop peg does.

Requires numpy and manifold3d. Everything reported here is a CAD check. Nothing has been sliced or
printed.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import manifold3d as m3

peg_stl, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)

VERSION = "v1"
FIT = "fit-pf02c9-hoop5"
POSE = "inverted-flat-top"
STL_RECORD = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])


def read_stl(path):
    """Binary STL -> (vertices, faces) with exact-duplicate vertices merged."""
    raw = open(path, "rb").read()
    n = int(np.frombuffer(raw, "<u4", 1, 80)[0])
    rec = np.frombuffer(raw, STL_RECORD, n, 84)
    v, inv = np.unique(rec["v"].reshape(-1, 3), axis=0, return_inverse=True)
    return v.astype(float), inv.reshape(-1, 3)


def write_stl(path, solid, label):
    v, f = from_manifold(solid)
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    rec = np.zeros(len(f), STL_RECORD)
    rec["v"] = tri
    rec["n"] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    with open(path, "wb") as fh:
        fh.write(label.encode().ljust(80, b" ")[:80])
        fh.write(np.uint32(len(f)).tobytes())
        fh.write(rec.tobytes())
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def to_manifold(v, f):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32)))


def from_manifold(m):
    mesh = m.to_mesh()
    return np.asarray(mesh.vert_properties, float)[:, :3], np.asarray(mesh.tri_verts, np.int64)


def box(lo, hi):
    """Axis-aligned box whose corner coordinates are exactly the numbers given."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    return m3.Manifold.hull_points([(float(x), float(y), float(z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])


PITCH = 25.4
# Holder rear contact plane in the peg frame. The released peg mesh stores its shoulder at the float32
# nearest 0.15; the same value puts the body's rear face exactly in that plane.
REAR = float(np.float32(0.15))
AXIS_Z = 0.12         # upper hole axis in the peg frame
REAR_WALL = 5.4       # house receiver wall
FRONT_WALL = 3.0
TOP_BAND = 8.0        # front wall stays closed this far below the top so the shaft walls are tied
SILL = 1.0            # lift needed before the lowest cell clears the front
LEAD_IN = 1.2         # 45 degree chamfer round each shaft mouth
TOP_RELIEF = 1.2      # rear top edge chamfer: keeps the contact face under the 5.00 mm tilt-in limit

# IEC 60086 envelope: LR6 (AA) 13.5-14.5 x 49.2-50.5, LR03 (AAA) 9.5-10.5 x 43.3-44.5
SPECS = {
    "aa": dict(d_max=14.5, d_min=13.5, l_max=50.5, l_min=49.2, shafts=2, cells=10, view=6.0, tip=0.5),
    "aaa": dict(d_max=10.5, d_min=9.5, l_max=44.5, l_min=43.3, shafts=3, cells=12, view=4.5, tip=0.4),
}
GRID_CELLS = 2
PROUD = 0.5           # how far the largest cell stands below the underside
DIA_CLEAR = 0.9
LEN_CLEAR = 1.0
JOIN = 0.5            # how far added solids reach into the wall they join


# Every primitive is the convex hull of explicit corner points, so two faces meant to share a plane
# carry the same coordinate and the Booleans see them as exactly coplanar. Building the same shapes
# from cube().translate() or an extruded CrossSection moves coordinates by rounding-size amounts and
# leaves sliver triangles that collapse to zero area in a float32 STL.
def prism_y(points_xz, y0, y1):
    """Convex (x, z) outline extruded from y0 to y1."""
    return m3.Manifold.hull_points([(float(x), float(y), float(z)) for x, z in points_xz for y in (y0, y1)])


def prism_x(points_yz, x0, x1):
    """Convex (y, z) outline extruded from x0 to x1."""
    return m3.Manifold.hull_points([(float(x), float(y), float(z)) for y, z in points_yz for x in (x0, x1)])


def export_mesh_check(solid):
    """What a float32 STL of `solid` contains: zero-area triangles and edges not shared by exactly two."""
    v, f = from_manifold(solid)
    u, inv = np.unique(v.astype(np.float32), axis=0, return_inverse=True)
    g = inv.reshape(-1)[f]
    tri = u[g].astype(float)
    area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2
    edges = np.sort(np.concatenate([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 0]]]), axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    return {"zero_area_triangles": int((area < 1e-9).sum()), "edges_not_shared_by_two": int((counts != 2).sum())}


def cell(d, length, x, y_rear, z_bottom):
    c = m3.Manifold.cylinder(length, d / 2, d / 2, 96).transform([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]])
    return c.translate((x, y_rear, z_bottom + d / 2))


pv, pf = read_stl(peg_stl)
peg = to_manifold(pv, pf)
z_top = float(pv[:, 2].max())                         # hook crown; the flat top face sits here
report = {"version": VERSION, "units": "mm", "frame": "X horizontal, Y from the board toward the user, Z up",
          "peg_input": {"file": Path(peg_stl).name, "sha256": hashlib.sha256(Path(peg_stl).read_bytes()).hexdigest()},
          "scope": "CAD checks only. Not sliced, not printed; dispensing, fit force and retention are untested.",
          "parts": {}}

for name, s in SPECS.items():
    r_max = s["d_max"] / 2
    width = PITCH * GRID_CELLS - 2.0
    shaft_w = s["d_max"] + DIA_CLEAR
    shaft_d = s["l_max"] + LEN_CLEAR
    wall = (width - s["shafts"] * shaft_w) / (s["shafts"] + 1)
    y_r, y_s0 = REAR, REAR + REAR_WALL                # rear plane, shaft rear
    y_s1 = y_s0 + shaft_d                             # shaft front = inside of the front wall
    y_f = y_s1 + FRONT_WALL
    # Heights, measured from the bottom of the largest lowest cell (z_b).
    z_b = z_top - (s["cells"] * s["d_max"] + 4.0)
    z_apex = z_b - (np.sqrt(2) - 1) * r_max           # where the two 45 degree ledge planes would meet
    z_under = z_b + PROUD                             # flat underside
    slot_half = (z_under + s["tip"]) - z_apex         # ledge tip is `tip` thick at the slot edge
    z_exit = z_b + s["d_max"] + SILL + 0.6            # lower edge of the front wall above the opening
    xs = [(-width / 2 + wall + shaft_w / 2) + i * (shaft_w + wall) for i in range(s["shafts"])]

    body = box([-width / 2, y_r, z_under], [width / 2, y_f, z_top])
    for xc in xs:
        x0, x1 = xc - shaft_w / 2, xc + shaft_w / 2
        body -= box([x0, y_s0, z_under - 1], [x1, y_s1, z_top + 1])                       # shaft
        body -= box([x0, y_s1 - 0.1, z_under - 1], [x1, y_f + 1, z_exit])                  # exit opening
        body -= box([xc - s["view"] / 2, y_s1 - 0.1, z_exit - 0.1],
                    [xc + s["view"] / 2, y_f + 1, z_top - TOP_BAND])                       # viewing slot
        # Ledges: 45 degree flanks from each shaft wall down to the slot; raised by SILL inside the front wall.
        # Each ledge reaches JOIN into the shaft wall beside it. The rear pair also reaches into the rear
        # wall and into the taller front pair, so every joint is a volume overlap.
        for (ya, yb, lift) in ((y_s0 - JOIN, y_s1 + JOIN, 0.0), (y_s1, y_f, SILL)):
            za = z_apex + lift
            for sgn in (-1, 1):
                xw = xc + sgn * shaft_w / 2
                xt = xc + sgn * slot_half
                xj = xw + sgn * JOIN
                body += prism_y([(xj, z_under), (xt, z_under), (xt, za + slot_half), (xw, za + shaft_w / 2),
                                 (xj, za + shaft_w / 2)], ya, yb)
    # Lead-in chamfers round each shaft mouth, cut as four wedges (kept explicit so they are easy to audit).
    c = LEAD_IN
    for xc in xs:
        x0, x1 = xc - shaft_w / 2, xc + shaft_w / 2
        body -= prism_y([(x0 - c, z_top + 0.01), (x0 + 0.01, z_top + 0.01), (x0 + 0.01, z_top - c)], y_s0, y_s1)
        body -= prism_y([(x1 + c, z_top + 0.01), (x1 - 0.01, z_top + 0.01), (x1 - 0.01, z_top - c)], y_s0, y_s1)
        body -= prism_x([(y_s0 - c, z_top + 0.01), (y_s0 + 0.01, z_top + 0.01), (y_s0 + 0.01, z_top - c)], x0, x1)
        body -= prism_x([(y_s1 + c, z_top + 0.01), (y_s1 - 0.01, z_top + 0.01), (y_s1 - 0.01, z_top - c)], x0, x1)
    # Rear top relief so the flat contact face stops below the tilt-in limit.
    body -= prism_x([(y_r - 0.01, z_top + 0.01), (y_r + TOP_RELIEF, z_top + 0.01), (y_r - 0.01, z_top - TOP_RELIEF)],
                    -width / 2 - 1, width / 2 + 1)

    holder = body
    for xp in (-PITCH / 2, PITCH / 2):
        holder += peg.translate((xp, 0, 0))
    assert holder.status() == m3.Error.NoError
    printed = holder.transform([[1, 0, 0, 0], [0, -1, 0, 0], [0, 0, -1, z_top]])   # 180 degrees about X
    export = {"installed": export_mesh_check(holder), "print": export_mesh_check(printed)}
    assert not any(n for pose in export.values() for n in pose.values()), export

    # --- checks -------------------------------------------------------------------------------
    pegs_only = peg.translate((-PITCH / 2, 0, 0)) + peg.translate((PITCH / 2, 0, 0))
    behind = (holder - pegs_only) ^ box([-200, -50, -400], [200, y_r - 1e-3, 50])
    rear_top = z_top - TOP_RELIEF
    chk = {}
    for tag, d, length in (("max", s["d_max"], s["l_max"]), ("min", s["d_min"], s["l_min"])):
        x = xs[0]
        y0 = y_s0 + (shaft_d - length) / 2
        # Rest height in the V: centre is r*sqrt(2) above the apex.
        zb = z_apex + (np.sqrt(2) - 1) * d / 2
        stack = [cell(d, length, x, y0, zb + i * d) for i in range(s["cells"])]
        rest = sum(((c ^ holder).volume() for c in stack))
        low, second = stack[0], stack[1]
        gap_rest = min(c.min_gap(holder, 5.0) for c in stack[:3])
        # Pull the lowest cell straight forward without lifting: it must hit the sill.
        blocked = max((low.translate((0, dy, 0)) ^ holder).volume() for dy in (2.0, 4.0, 8.0))
        # Lift by the sill height plus 0.2 mm and pull: it must pass.
        lift = SILL + 0.2
        passing = max((low.translate((0, dy, lift)) ^ holder).volume() for dy in np.arange(0, length + 6, 1.0))
        # The second cell rides forward with it: the front wall must stop it.
        held = min((second.translate((0, dy, lift)) ^ holder).volume() for dy in (FRONT_WALL + 2.0, 8.0))
        # Seated cell seen from below.
        chk[tag] = dict(interference_at_rest_mm3=round(rest, 4), min_gap_at_rest=round(gap_rest, 3),
                        unlifted_pull_overlap_mm3=round(blocked, 3), lifted_pull_overlap_mm3=round(passing, 4),
                        second_cell_stop_overlap_mm3=round(held, 3),
                        proud_of_underside=round(z_under - zb, 3),
                        ledge_contact_x=round(d / 2 / np.sqrt(2), 3),
                        ledge_thickness_at_contact=round(z_apex + d / 2 / np.sqrt(2) - z_under, 3))
    # Print pose check: holder flipped onto its top face. Faces whose outward normal points up in use
    # become downward-facing in print; report the area steeper than 45 degrees that is off the bed.
    v, f = from_manifold(holder)
    tri = v[f]; n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(n, axis=1) / 2; nz = n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-12)
    on_bed = np.all(np.abs(tri[:, :, 2] - z_top) < 1e-3, axis=1)
    body_side = tri[:, :, 1].min(axis=1) >= y_r - 1e-3
    steep = (nz > np.cos(np.radians(44.0))) & ~on_bed
    report["parts"][name] = dict(
        width=round(width, 2), depth=round(y_f - y_r, 2), height=round(z_top - z_under, 2),
        shafts=s["shafts"], cells_per_shaft=s["cells"], capacity=s["shafts"] * s["cells"],
        shaft_width=round(shaft_w, 2), shaft_depth=round(shaft_d, 2), wall=round(wall, 3),
        slot_width=round(2 * slot_half, 2), peg_columns_x=[-PITCH / 2, PITCH / 2],
        top_face_z=round(z_top, 3), rear_face_top_above_hole=round(rear_top - AXIS_Z, 3),
        volume=round(holder.volume(), 1), bodies=len(holder.decompose()), genus=holder.genus(),
        triangles=int(len(f)), bed_contact_area=round(float(area[on_bed].sum()), 1),
        material_behind_rear_plane_outside_pegs=round(behind.volume(), 4),
        print_overhang_area_body=round(float(area[steep & body_side].sum()), 2),
        print_overhang_area_pegs=round(float(area[steep & ~body_side].sum()), 2),
        rear_face_tilt_in_limit_above_hole=5.0, stl_export=export, cells=chk)
    # Outputs: installed pose (peg frame) and print pose (rotated 180 degrees about X, flat top on Z = 0).
    prefix = f"part-battery-{name}-magazine__{VERSION}__{POSE}__{FIT}"
    pv_, _ = from_manifold(printed)
    part = report["parts"][name]
    part["prefix"] = prefix
    part["print_bounds_mm"] = [round(float(a), 3) for a in (pv_.max(axis=0) - pv_.min(axis=0))]
    part["print_min_z"] = round(float(pv_[:, 2].min()), 4)
    part["assets"] = {
        "installed_stl": {"file": prefix + "__installed.stl"},
        "print_stl": {"file": prefix + "__print-" + POSE + ".stl"},
    }
    part["assets"]["installed_stl"]["sha256"] = write_stl(out / part["assets"]["installed_stl"]["file"], holder,
                                                          f"{name} battery magazine {VERSION} installed")
    part["assets"]["print_stl"]["sha256"] = write_stl(out / part["assets"]["print_stl"]["file"], printed,
                                                      f"{name} battery magazine {VERSION} print pose")
    print(name, json.dumps(part))

(out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
