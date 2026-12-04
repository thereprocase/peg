"""
Parametric FreeCAD builder and verifier for pegboard AA and AAA gravity-fed
battery magazines with integral top and bottom spring latches.

Run with freecadcmd: build_aa.py or build_aaa.py. Inputs are the two peg BREP
files in pegs/ (PEG_BREP_DIR overrides the folder); outputs go to out/
(J_CHUTE_OUT_DIR overrides it): STEP, STL and a checks JSON per size.

Coordinate system (installed pose, mm):
  X: horizontal along pegboard (centered at 0)
  Y: normal to pegboard toward user (rear face at Y = 0.15)
  Z: vertical up (upper peg hole axis at Z = 0.12)

Print orientation:
  Bed face: left outer cheek (X = -W/2), bed normal along +X.
  Uses upper-hook + lower-hoop-cheek (matching pair-cheek orientation).
"""

import json
import math
import os
import FreeCAD
import MeshPart
import Part

ROOT = os.path.dirname(os.path.abspath(__file__))
PEGS_DIR = os.environ.get("PEG_BREP_DIR") or os.path.join(ROOT, "pegs")
OUT_DIR = os.environ.get("J_CHUTE_OUT_DIR") or os.path.join(ROOT, "out")

UPPER_HOOK_BREP = os.path.join(PEGS_DIR, "peg-upper-hook__v1__pf02c9-hoop5__nub120.brep")
LOWER_HOOP_CHEEK_BREP = os.path.join(PEGS_DIR, "peg-lower-hoop-cheek__v1__pf02c9-hoop5__nub120.brep")

Y_REAR = 0.15
Z_HOOK_AXIS = 0.12
GRID_PITCH = 25.4


def aa_params():
    return dict(
        id="aa",
        name="AA (LR6)",
        out_prefix="aa-holder",
        d_min=13.5,
        d_max=14.5,
        l_min=49.2,
        l_max=50.5,
        d_clear=0.60,        # >= 0.40 mm required on max diameter
        l_clear=1.00,        # >= 0.70 mm required on max length
        grid_cells=3,        # W = 3 * 25.4 - 2.0 = 74.2 mm
        col_pitches=2,       # 2 columns at X = +/-25.4 mm (spacing 50.8 mm)
        peg_rows_down=5,     # lower-hoop-cheek at Z = 0.12 - 5*25.4 = -126.88 mm
        n_cells=10,          # 10 AA cells
        back_wall=5.40,      # house receiver wall thickness behind pegs
        front_wall=2.80,     # rigid chute front wall (>= 2.4 mm)
        floor_wall=3.20,     # rigid cradle floor & lip (>= 2.4 mm)
        arm_t=2.00,          # compliant spring leaf thickness (>= 1.6 mm)
        arm_gap=2.20,        # air gap behind flexing arm
        r_elbow_in=8.00,     # inner bend radius of J-chute elbow
        ramp_deg=30.0,       # downward feed ramp angle
        y_pocket_offset=20.0,  # Y_p - Y_chute_c (clean elbow clearance + front access)
        top_interf_min=1.80, # min-cell deflection at top one-way loading nose
        bot_interf_min=2.00, # min-cell deflection at bottom dispensing throat
        scoop_half_w=10.0,   # center finger/thumb scoop half-width in lower lip
        sight_w=8.0,         # diamond sight window X width
        sight_h=5.6,         # diamond sight window Z height
        cell_mass_g=24.0,
    )


def aaa_params():
    return dict(
        id="aaa",
        name="AAA (LR03)",
        out_prefix="aaa-holder",
        d_min=9.5,
        d_max=10.5,
        l_min=43.3,
        l_max=44.5,
        d_clear=0.60,        # >= 0.40 mm required on max diameter
        l_clear=1.00,        # >= 0.70 mm required on max length
        grid_cells=3,        # W = 3 * 25.4 - 2.0 = 74.2 mm (matched pair with AA)
        col_pitches=2,       # 2 columns at X = +/-25.4 mm (spacing 50.8 mm)
        peg_rows_down=5,     # lower-hoop-cheek at Z = 0.12 - 5*25.4 = -126.88 mm
        n_cells=14,          # 14 AAA cells
        back_wall=5.40,      # house receiver wall thickness behind pegs
        front_wall=2.80,     # rigid chute front wall (>= 2.4 mm)
        floor_wall=3.20,     # rigid cradle floor & lip (>= 2.4 mm)
        arm_t=2.00,          # compliant spring leaf thickness (>= 1.6 mm)
        arm_gap=2.20,        # air gap behind flexing arm
        r_elbow_in=6.00,     # inner bend radius of J-chute elbow
        ramp_deg=30.0,       # downward feed ramp angle
        y_pocket_offset=17.0,  # Y_p - Y_chute_c
        top_interf_min=1.40, # min-cell deflection at top one-way loading nose
        bot_interf_min=1.50, # min-cell deflection at bottom dispensing throat
        scoop_half_w=9.0,    # center finger/thumb scoop half-width in lower lip
        sight_w=7.0,         # diamond sight window X width
        sight_h=4.6,         # diamond sight window Z height
        cell_mass_g=11.5,
    )


def compute_layout(p):
    g = dict(p)
    g["W"] = GRID_PITCH * p["grid_cells"] - 2.0
    g["col_spacing"] = GRID_PITCH * p["col_pitches"]
    g["peg_xs"] = [-0.5 * g["col_spacing"], +0.5 * g["col_spacing"]]
    g["Z_hook"] = Z_HOOK_AXIS
    g["Z_hoop"] = Z_HOOK_AXIS - p["peg_rows_down"] * GRID_PITCH

    g["cav_len"] = p["l_max"] + p["l_clear"]
    g["cheek_t"] = 0.5 * (g["W"] - g["cav_len"])
    g["d_chute"] = p["d_max"] + p["d_clear"]
    g["r_chute"] = 0.5 * g["d_chute"]

    g["Y_rear"] = Y_REAR
    g["Y_back"] = Y_REAR + p["back_wall"]
    g["Y_front_in"] = g["Y_back"] + g["d_chute"]
    g["Y_front_out"] = g["Y_front_in"] + p["front_wall"]
    g["Y_chute_c"] = g["Y_back"] + g["r_chute"]

    g["Z_top"] = 5.00  # strictly <= 5.12 mm max top lip rule

    alpha = math.radians(p["ramp_deg"])
    theta_turn = 0.5 * math.pi - alpha  # 60 deg
    g["alpha"] = alpha
    g["theta_turn"] = theta_turn

    R_in = p["r_elbow_in"]
    R_c = R_in + g["r_chute"]
    R_out = R_in + g["d_chute"]
    g["R_in"] = R_in
    g["R_c"] = R_c
    g["R_out"] = R_out

    Y_arc = g["Y_front_in"] + R_in
    g["Y_arc"] = Y_arc

    Y_p = g["Y_chute_c"] + p["y_pocket_offset"]
    g["Y_p"] = Y_p

    dy_arc = R_c * (1.0 - math.cos(theta_turn))
    dz_arc = R_c * math.sin(theta_turn)
    dy_ramp = Y_p - (g["Y_chute_c"] + dy_arc)
    assert dy_ramp > 1.0, f"y_pocket_offset too small: dy_ramp={dy_ramp:.2f}"
    dz_ramp = dy_ramp * math.tan(alpha)
    L_ramp = dy_ramp / math.cos(alpha)
    g["dy_arc"] = dy_arc
    g["dz_arc"] = dz_arc
    g["dy_ramp"] = dy_ramp
    g["dz_ramp"] = dz_ramp
    g["L_ramp"] = L_ramp

    def track_point_rel(s):
        Z_p_rel = -(dz_arc + dz_ramp)
        if s <= L_ramp:
            return (Y_p - s * math.cos(alpha), Z_p_rel + s * math.sin(alpha))
        s2 = s - L_ramp
        arc_len = R_c * theta_turn
        if s2 <= arc_len:
            phi = theta_turn - s2 / R_c
            return (g["Y_chute_c"] + R_c * (1.0 - math.cos(phi)), -R_c * math.sin(phi))
        s3 = s2 - arc_len
        return (g["Y_chute_c"], s3)

    def stack_cells(d_cell, n):
        pts = [track_point_rel(0.0)]
        s_cur = 0.0
        for _ in range(n - 1):
            lo, hi = s_cur + 0.9 * d_cell, s_cur + 1.5 * d_cell
            for _ in range(44):
                mid = 0.5 * (lo + hi)
                pm = track_point_rel(mid)
                if math.hypot(pm[0] - pts[-1][0], pm[1] - pts[-1][1]) < d_cell:
                    lo = mid
                else:
                    hi = mid
            s_cur = 0.5 * (lo + hi)
            pts.append(track_point_rel(s_cur))
        return pts

    pts_max_rel = stack_cells(p["d_max"], p["n_cells"])
    pts_min_rel = stack_cells(p["d_min"], p["n_cells"])

    # Place top cell #N with generous headroom below top latch underside (Z_nose_bot ~ -4.8)
    Z_top_cell_top_target = -7.50
    Z_elbow_start = Z_top_cell_top_target - (pts_max_rel[-1][1] + 0.5 * p["d_max"])
    g["Z_elbow_start"] = Z_elbow_start
    g["Z_arc"] = Z_elbow_start
    g["Z_p"] = Z_elbow_start - (dz_arc + dz_ramp)
    g["Z_bot"] = g["Z_p"] - g["r_chute"] - p["floor_wall"]

    g["cells_max"] = [(y, z + Z_elbow_start) for (y, z) in pts_max_rel]
    g["cells_min"] = [(y, z + Z_elbow_start) for (y, z) in pts_min_rel]

    # Top one-way loading latch nose:
    g["top_throat"] = p["d_min"] - p["top_interf_min"]
    g["Y_top_nose"] = g["Y_back"] + g["top_throat"]
    g["Z_top_nose"] = -2.20 if p["d_max"] > 12.0 else -1.00

    # Top slope: runs from (Y_back, Z_top) down-forward to (Y_front_out, Z_front_top_out),
    # ensuring >= 2.2 mm perpendicular clearance below the top latch nose underside!
    z_ft_45 = g["Z_top"] - (g["d_chute"] + p["front_wall"])
    if p["d_max"] > 12.0:
        g["Z_front_top_out"] = z_ft_45
    else:
        g["Z_front_top_out"] = min(z_ft_45, -14.50)
    # Corresponding Z where slope crosses Y_front_in:
    slope_ratio = g["d_chute"] / (g["d_chute"] + p["front_wall"])
    g["Z_front_top_in"] = g["Z_top"] + slope_ratio * (g["Z_front_top_out"] - g["Z_top"])

    # Exterior compliant arm X-Z plane:
    g["Y_arm_in"] = g["Y_front_out"] + p["arm_gap"]
    g["Y_arm_out"] = g["Y_arm_in"] + p["arm_t"]
    g["Y_arm_c"] = 0.5 * (g["Y_arm_in"] + g["Y_arm_out"])

    # Top & bottom arm roots (solid spine between them):
    g["Z_top_root"] = -60.0
    g["Z_bot_root"] = g["Z_p"] + 64.0
    assert g["Z_top_root"] - g["Z_bot_root"] >= 8.0, (
        f"Spine too short: top_root={g['Z_top_root']:.2f}, bot_root={g['Z_bot_root']:.2f}"
    )

    # Bottom dispensing cradle lip & compliant L-arm nose:
    # Both tangent to the seated pocket circle (Y_p, Z_p, r_chute) -> full running clearance when seated!
    target_bot_throat = p["d_min"] - p["bot_interf_min"]
    half_span = math.asin(min(0.95, target_bot_throat / g["d_chute"]))
    g["lip_ang"] = -(half_span + math.radians(3.0))
    g["nose_ang"] = +(half_span - math.radians(3.0))

    g["Y_lip_in"] = Y_p + g["r_chute"] * math.cos(g["lip_ang"])
    g["Z_lip_in"] = g["Z_p"] + g["r_chute"] * math.sin(g["lip_ang"])
    g["Y_bot_nose"] = Y_p + g["r_chute"] * math.cos(g["nose_ang"])
    g["Z_bot_nose"] = g["Z_p"] + g["r_chute"] * math.sin(g["nose_ang"])
    g["bot_throat"] = math.hypot(g["Y_bot_nose"] - g["Y_lip_in"], g["Z_bot_nose"] - g["Z_lip_in"])

    # Check elbow ceiling termination above pocket:
    # Straight inner ceiling of ramp has slope -tan(alpha), tangent to pocket circle at angle (90 - ramp_deg) = 60 deg!
    ceil_ang = math.radians(90.0 - p["ramp_deg"])
    g["ceil_ang"] = ceil_ang
    # Inner ceiling meets pocket circle at:
    g["Y_ceil_tan"] = Y_p + g["r_chute"] * math.cos(ceil_ang)
    g["Z_ceil_tan"] = g["Z_p"] + g["r_chute"] * math.sin(ceil_ang)

    return g


def vec_yz(y, z, x=0.0):
    return FreeCAD.Vector(x, y, z)


def make_face_from_edges(edges):
    wire = Part.Wire(edges)
    if not wire.isClosed():
        raise RuntimeError(f"Wire not closed! Edges={len(edges)}")
    face = Part.Face(wire)
    if not face.isValid():
        face.fix(1e-6, 1e-6, 1e-6)
    return face


def arc_yz(cy, cz, r, a0, a1, x=0.0):
    """Circular arc in YZ plane from angle a0 to a1 (radians, 0=+Y, +pi/2=+Z)."""
    am = 0.5 * (a0 + a1)
    p0 = vec_yz(cy + r * math.cos(a0), cz + r * math.sin(a0), x)
    pm = vec_yz(cy + r * math.cos(am), cz + r * math.sin(am), x)
    p1 = vec_yz(cy + r * math.cos(a1), cz + r * math.sin(a1), x)
    return Part.Arc(p0, pm, p1).toShape()


def line_yz(p0, p1, x=0.0):
    return Part.makeLine(vec_yz(p0[0], p0[1], x), vec_yz(p1[0], p1[1], x))


def rounded_polygon_face_yz(pts, radii, x=0.0):
    """Build a closed YZ face from polygon vertices with optional per-vertex fillet radii."""
    n = len(pts)
    assert len(radii) == n
    # Compute trimmed start/end points and fillet arcs at each corner with r > 0
    corners = []
    for i in range(n):
        p_prev = pts[(i - 1) % n]
        p_curr = pts[i]
        p_next = pts[(i + 1) % n]
        r = radii[i]
        if r <= 1e-6:
            corners.append((p_curr, p_curr, None))
            continue
        v1 = (p_prev[0] - p_curr[0], p_prev[1] - p_curr[1])
        v2 = (p_next[0] - p_curr[0], p_next[1] - p_curr[1])
        l1 = math.hypot(*v1)
        l2 = math.hypot(*v2)
        u1 = (v1[0] / l1, v1[1] / l1)
        u2 = (v2[0] / l2, v2[1] / l2)
        dot = max(-1.0, min(1.0, u1[0] * u2[0] + u1[1] * u2[1]))
        ang = math.acos(dot)
        half = 0.5 * ang
        d = r / math.tan(half)
        if d > 0.45 * min(l1, l2):
            d = 0.45 * min(l1, l2)
            r = d * math.tan(half)
        t1 = (p_curr[0] + u1[0] * d, p_curr[1] + u1[1] * d)
        t2 = (p_curr[0] + u2[0] * d, p_curr[1] + u2[1] * d)
        # Bisector direction
        bx, bz = u1[0] + u2[0], u1[1] + u2[1]
        bl = math.hypot(bx, bz)
        bx, bz = bx / bl, bz / bl
        dist_c = r / math.sin(half)
        cy = p_curr[0] + bx * dist_c
        cz = p_curr[1] + bz * dist_c
        # Midpoint on arc is along -b from center
        pm = (cy - bx * r, cz - bz * r)
        arc = Part.Arc(vec_yz(t1[0], t1[1], x), vec_yz(pm[0], pm[1], x), vec_yz(t2[0], t2[1], x)).toShape()
        corners.append((t1, t2, arc))

    edges = []
    for i in range(n):
        _, end_prev, _ = corners[i]
        start_next, _, _ = corners[(i + 1) % n]
        if math.hypot(start_next[0] - end_prev[0], start_next[1] - end_prev[1]) > 1e-5:
            edges.append(line_yz(end_prev, start_next, x))
        arc_next = corners[(i + 1) % n][2]
        if arc_next is not None:
            edges.append(arc_next)
    return make_face_from_edges(edges)


def build_outer_body_face(g, x0):
    """Exact YZ cross-section of the solid outer envelope of the magazine body."""
    Y_rear = g["Y_rear"]
    Y_back = g["Y_back"]
    Y_front_out = g["Y_front_out"]
    Z_top = g["Z_top"]
    Z_bot = g["Z_bot"]
    Z_arc = g["Z_arc"]
    Y_arc = g["Y_arc"]
    Y_p = g["Y_p"]
    Z_p = g["Z_p"]
    alpha = g["alpha"]
    fw = g["front_wall"]
    flw = g["floor_wall"]
    r_chute = g["r_chute"]
    R_in = g["R_in"]

    # Outer bend radius of rigid front wall (inner elbow minus front wall thickness):
    R_front_out = R_in - fw
    assert R_front_out >= 1.5, f"R_front_out too small: {R_front_out}"

    # Top of outer rigid front wall (where 45-deg top slope meets Y_front_out):
    Z_ft_out = g["Z_front_top_out"]

    # Outer elbow arc runs from angle pi (left, at Y_front_out, Z_arc) to pi + theta_turn (bottom-left of arc):
    # Wait: arc center is at (Y_arc, Z_arc), and the rigid front wall inner face is at Y_front_in = Y_arc - R_in.
    # Its outer face is at Y_front_out = Y_arc - R_front_out!
    # Wait: Y_front_out = Y_front_in + fw -> so Y_front_out is CLOSER to Y_arc!
    # Check: Y_arc - Y_front_out = R_in - fw = R_front_out! YES!
    # Angle on circle around (Y_arc, Z_arc):
    # At vertical start (Y = Y_front_out, Z = Z_arc): angle = pi (cos=-1, sin=0).
    # Turning downward-forward around (Y_arc, Z_arc): angle goes from pi -> pi + theta_turn = 3*pi/2 - alpha!
    # Wait: let's check sin(pi + theta): sin(pi + 60°) = -0.866 (down in -Z!), cos(pi + 60°) = -0.5 (moving +Y from -1 to -0.5!). YES!
    a_start = math.pi
    a_end = math.pi + g["theta_turn"]  # 240 deg (4*pi/3 for alpha=30 deg)

    # Outer ceiling straight segment tangent to outer elbow arc at a_end,
    # ending at a clean point above pocket that clears the bottom L-arm by >= 2.2 mm!
    # Inner ceiling is at distance R_in from (Y_arc, Z_arc); outer ceiling is at R_front_out = R_in - fw.
    # Along ramp direction (cos(alpha), -sin(alpha)), outer ceiling runs from arc end to Y_ceil_end:
    # Inner ceiling tangent to pocket circle is at (Y_ceil_tan, Z_ceil_tan).
    # Normal outward from inner ceiling is (+sin(alpha), +cos(alpha)).
    # So outer ceiling point directly above (Y_ceil_tan, Z_ceil_tan) is:
    #   Y_c_out = Y_ceil_tan + fw * sin(alpha)
    #   Z_c_out = Z_ceil_tan + fw * cos(alpha)
    # Stop the rigid elbow ceiling cleanly before the pocket mouth (pull_back = 0.52 * d_chute)
    # so the bottom compliant L-arm and nose have generous >= 2.0 mm air gap to cheeks & elbow!
    pull_back = 0.52 * g["d_chute"]
    p_ceil_out = (
        g["Y_ceil_tan"] + fw * math.sin(alpha) - pull_back * math.cos(alpha),
        g["Z_ceil_tan"] + fw * math.cos(alpha) + pull_back * math.sin(alpha),
    )

    # Outer front cradle lip:
    # Pocket circle radius = r_chute; outer floor circle radius = r_outer_p = r_chute + flw.
    # At lip_ang, inner lip point is (Y_lip_in, Z_lip_in).
    # Make a smooth rounded lip tip of radius r_lip_tip = 0.5 * flw centered at:
    #   r_mid = r_chute + 0.5 * flw, angle = lip_ang!
    r_outer_p = r_chute + flw
    r_lip_tip = 0.5 * flw  # 1.6 mm radius -> full 3.2 mm wall thickness right to the lip tip!
    lip_ang = g["lip_ang"]
    cy_tip = Y_p + (r_chute + r_lip_tip) * math.cos(lip_ang)
    cz_tip = Z_p + (r_chute + r_lip_tip) * math.sin(lip_ang)

    p_lip_crest = (
        cy_tip - r_lip_tip * math.sin(lip_ang),
        cz_tip + r_lip_tip * math.cos(lip_ang),
    )

    # Cheek front contour across the pocket mouth:
    # Steps cleanly behind the bottom L-arm nose (keeping >= 2.0 mm air gap to the flexing nose!)
    # while wrapping through the pocket center (Y_p, Z_p - 1.2) to retain Cell #1 laterally!
    p_cheek_mid = (Y_p, Z_p - 1.2)

    # Bottom outer cradle arc from lip_ang down to -pi/2 (bottom flat at Z_bot):
    p_bot_start = (Y_p, Z_bot)

    edges = []
    # 1. Rear face: (Y_rear, Z_bot) -> (Y_rear, Z_top)
    edges.append(line_yz((Y_rear, Z_bot), (Y_rear, Z_top), x0))
    # 2. Top edge of back wall: (Y_rear, Z_top) -> (Y_back, Z_top)
    edges.append(line_yz((Y_rear, Z_top), (Y_back, Z_top), x0))
    # 3. 45-deg top slope down to outer rigid front wall: (Y_back, Z_top) -> (Y_front_out, Z_ft_out)
    edges.append(line_yz((Y_back, Z_top), (Y_front_out, Z_ft_out), x0))
    # 4. Straight outer rigid front wall: (Y_front_out, Z_ft_out) -> (Y_front_out, Z_arc)
    edges.append(line_yz((Y_front_out, Z_ft_out), (Y_front_out, Z_arc), x0))
    # 5. Outer elbow arc: a_start (pi) -> a_end (pi + theta_turn)
    edges.append(arc_yz(Y_arc, Z_arc, R_front_out, a_start, a_end, x0))
    # 6. Straight outer elbow ceiling: arc end -> p_ceil_out
    p_arc_end = (Y_arc + R_front_out * math.cos(a_end), Z_arc + R_front_out * math.sin(a_end))
    edges.append(line_yz(p_arc_end, p_ceil_out, x0))
    # 7. Recessed cheek front contour across pocket mouth: p_ceil_out -> p_cheek_mid -> p_lip_crest
    edges.append(line_yz(p_ceil_out, p_cheek_mid, x0))
    edges.append(line_yz(p_cheek_mid, p_lip_crest, x0))
    # 8. Rounded lip tip arc (90 deg from crest to outer circle at lip_ang):
    edges.append(arc_yz(cy_tip, cz_tip, r_lip_tip, lip_ang + 0.5 * math.pi, lip_ang, x0))
    # 9. Outer bottom cradle arc: lip_ang -> -pi/2
    edges.append(arc_yz(Y_p, Z_p, r_outer_p, lip_ang, -0.5 * math.pi, x0))
    # 10. Flat bottom back to rear plane: (Y_p, Z_bot) -> (Y_rear, Z_bot)
    edges.append(line_yz(p_bot_start, (Y_rear, Z_bot), x0))

    return make_face_from_edges(edges), p_ceil_out, p_lip_crest, (cy_tip, cz_tip, r_lip_tip)


def build_cavity_face(g, x0, lip_tip_info):
    """Exact YZ cross-section of the internal chute + pocket + open loading/dispensing mouths."""
    Y_back = g["Y_back"]
    Y_front_in = g["Y_front_in"]
    Z_top = g["Z_top"]
    Z_arc = g["Z_arc"]
    Y_arc = g["Y_arc"]
    Y_p = g["Y_p"]
    Z_p = g["Z_p"]
    R_in = g["R_in"]
    R_out = g["R_out"]
    r_chute = g["r_chute"]
    lip_ang = g["lip_ang"]
    ceil_ang = g["ceil_ang"]
    cy_tip, cz_tip, r_lip_tip = lip_tip_info

    a_start = math.pi
    a_end = math.pi + g["theta_turn"]

    # Back ramp runs straight from outer elbow arc end down at alpha to tangent point on pocket circle!
    # Outer elbow arc around (Y_arc, Z_arc) of radius R_out = R_in + d_chute:
    # At a_end = pi + theta_turn = 3*pi/2 - alpha:
    #   point on outer arc = (Y_arc + R_out*cos(a_end), Z_arc + R_out*sin(a_end))
    # Tangent point on bottom of pocket circle at angle a_end (= -90 - 30 = -120 deg):
    #   point on pocket circle = (Y_p + r_chute*cos(a_end), Z_p + r_chute*sin(a_end))
    # Check: vector from arc end to pocket tangent has direction (+cos(alpha), -sin(alpha)) — EXACT TANGENCY!
    p_back_arc_end = (Y_arc + R_out * math.cos(a_end), Z_arc + R_out * math.sin(a_end))
    p_back_poc_tan = (Y_p + r_chute * math.cos(a_end), Z_p + r_chute * math.sin(a_end))

    p_front_arc_end = (Y_arc + R_in * math.cos(a_end), Z_arc + R_in * math.sin(a_end))
    p_front_poc_tan = (Y_p + r_chute * math.cos(ceil_ang), Z_p + r_chute * math.sin(ceil_ang))

    # Lip crest (inner side of rounded lip tip):
    # Rounded lip tip circle (cy_tip, cz_tip, r_lip_tip) is tangent to pocket circle at lip_ang!
    # Pocket arc runs from a_end (-120 deg = 240 deg) counterclockwise to lip_ang (-52 deg = 308 deg)!
    # Wait: normalize angles so pocket arc sweeps cleanly counterclockwise from a_end_neg to lip_ang:
    a_end_neg = a_end - 2.0 * math.pi  # -2*pi/3 (-120 deg)

    # From inner lip point (lip_ang on pocket circle), wrap 90 deg around the rounded lip tip
    # (from angle lip_ang + pi on lip_tip circle to lip_ang + pi/2 = p_lip_crest), then exit straight forward (+Y)
    # to Y_far so the cavity cleanly cuts the dispensing mouth open!
    p_lip_crest = (
        cy_tip - r_lip_tip * math.sin(lip_ang),
        cz_tip + r_lip_tip * math.cos(lip_ang),
    )
    Y_far = Y_p + r_chute + 30.0
    Z_open_top = Z_top + 10.0

    # Upper ceiling exit: from p_front_poc_tan, step slightly back along ceiling or exit smoothly forward-up
    # along the cheek cut line so the rigid ceiling stops cleanly at p_ceil_out!
    # Wait: our outer body stops the upper ceiling at p_ceil_out (1.0 mm back along ramp from Y_ceil_tan)!
    # Let's make the cavity cut cleanly perpendicular to the ramp at pull_back = 1.0 mm before Y_ceil_tan!
    alpha = g["alpha"]
    pull_back = 0.52 * g["d_chute"]
    p_ceil_in_end = (
        p_front_poc_tan[0] - pull_back * math.cos(alpha),
        p_front_poc_tan[1] + pull_back * math.sin(alpha),
    )
    # Exit from p_ceil_in_end outward perpendicular to ramp (through p_ceil_out) up-forward to Y_far:
    # Direction perpendicular outward from ceiling is (+sin(alpha), +cos(alpha)), or simply toward (Y_far, Z_ceil + 8):
    # Wait: make sure the cavity cut does NOT touch the outer rigid front wall or back wall!
    # Direction (+sin(alpha), +cos(alpha)) goes up-and-right at 60 deg, which is AWAY from the front wall!
    # Actually even cleaner: go from p_ceil_in_end through p_ceil_out (with a small 1.0 mm radius at inner corner)
    # to a point 2 mm past p_ceil_out, then straight horizontal to Y_far!
    fw = g["front_wall"]
    p_ceil_cut = (
        p_ceil_in_end[0] + (fw + 1.5) * math.sin(alpha),
        p_ceil_in_end[1] + (fw + 1.5) * math.cos(alpha),
    )

    # Top back-wall loading funnel chamfer (2.0 mm at 45 deg at top of back wall, keeping >= 3.4 mm wall!):
    ch = 2.0
    p_back_ch_bot = (Y_back, Z_top - ch)
    p_back_ch_top = (Y_back - ch, Z_top)
    p_back_open_top = (Y_back - ch, Z_open_top)

    edges = []
    # Start at top-back above holder:
    edges.append(line_yz(p_back_open_top, p_back_ch_top, x0))
    edges.append(line_yz(p_back_ch_top, p_back_ch_bot, x0))
    # Back vertical chute wall down to Z_arc:
    edges.append(line_yz(p_back_ch_bot, (Y_back, Z_arc), x0))
    # Outer elbow arc along back: a_start (pi) -> a_end (4*pi/3)
    edges.append(arc_yz(Y_arc, Z_arc, R_out, a_start, a_end, x0))
    # Straight 30-deg back ramp to pocket bottom tangent:
    edges.append(line_yz(p_back_arc_end, p_back_poc_tan, x0))
    # Pocket bottom arc: a_end_neg (-120 deg) -> lip_ang (~-52 deg)
    edges.append(arc_yz(Y_p, Z_p, r_chute, a_end_neg, lip_ang, x0))
    # Rounded lip inner-to-crest arc (90 deg counterclockwise? Check!):
    # Center (cy_tip, cz_tip): inner lip point is at angle (lip_ang + pi), crest is at (lip_ang + pi/2).
    # Sweeping from (lip_ang + pi) down to (lip_ang + pi/2) keeps the lip solid outside the cavity!
    edges.append(arc_yz(cy_tip, cz_tip, r_lip_tip, lip_ang + math.pi, lip_ang + 0.5 * math.pi, x0))
    # Exit mouth bottom edge to Y_far:
    edges.append(line_yz(p_lip_crest, (Y_far, p_lip_crest[1]), x0))
    # Close mouth up at Y_far:
    edges.append(line_yz((Y_far, p_lip_crest[1]), (Y_far, p_ceil_cut[1]), x0))
    # Back to p_ceil_cut -> p_ceil_in_end:
    edges.append(line_yz((Y_far, p_ceil_cut[1]), p_ceil_cut, x0))
    edges.append(line_yz(p_ceil_cut, p_ceil_in_end, x0))
    # Straight inner ceiling back up to inner elbow arc end:
    edges.append(line_yz(p_ceil_in_end, p_front_arc_end, x0))
    # Inner elbow arc back up to vertical front wall: a_end -> a_start
    edges.append(arc_yz(Y_arc, Z_arc, R_in, a_end, a_start, x0))
    # Vertical inner front wall straight up past top of holder:
    edges.append(line_yz((Y_front_in, Z_arc), (Y_front_in, Z_open_top), x0))
    # Close top above holder:
    edges.append(line_yz((Y_front_in, Z_open_top), p_back_open_top, x0))

    return make_face_from_edges(edges)


def build_compliant_latches_face(g, x0, p_ceil_out):
    """
    Build the single connected YZ profile of:
      - Central anchor spine (fused solidly into rigid front wall)
      - Top one-way loading latch (leaf t=arm_t, 35-deg top funnel, 80-deg anti-ejection underside)
      - Bottom dispensing L-arm latch (leaf t=arm_t, curved around elbow, rounded nose at nose_ang)
    """
    Y_fo = g["Y_front_out"]
    Y_ai = g["Y_arm_in"]
    Y_ao = g["Y_arm_out"]
    Z_top = g["Z_top"]
    Z_tr = g["Z_top_root"]
    Z_br = g["Z_bot_root"]
    t = g["arm_t"]
    gap = g["arm_gap"]
    Y_p = g["Y_p"]
    Z_p = g["Z_p"]
    r_chute = g["r_chute"]
    nose_ang = g["nose_ang"]

    # Overlap 1.2 mm into the rigid front wall at the central spine for a rock-solid Boolean fusion:
    Y_weld = Y_fo - 1.2

    # --- Top one-way loading nose ---
    # Apex at (Y_top_nose, Z_top_nose), rounded with R = 1.4 mm.
    # Top funnel ramp runs from (Y_ao, Z_top) straight down-back to apex (Y_top_nose, Z_top_nose).
    # Underside runs at ~80 deg (almost horizontal, rising 0.6 mm as it goes back out to Y_ai)
    # so upward battery jolts are 100% self-locking!
    Y_tn = g["Y_top_nose"]
    Z_tn = g["Z_top_nose"]
    # Nose vertical thickness at Y_ai: make sure nose neck is >= 2.8 mm!
    # At Y_ai, top funnel line Z is:
    #   slope = (Z_top - Z_tn) / (Y_ao - Y_tn)
    #   Z_funnel_at_ai = Z_tn + slope * (Y_ai - Y_tn)
    slope_top = (Z_top - Z_tn) / (Y_ao - Y_tn)
    Z_top_under_inner = Z_tn - 1.4   # bottom of rounded nose apex
    Z_top_under_ai = Z_top_under_inner - 0.6  # gentle 8-deg downward slant toward Y_ai -> self-locking!

    # --- Bottom dispensing L-arm ---
    # Vertical leg runs down from Z_br at Y=[Y_ai, Y_ao] to elbow turn point Z_arm_bend,
    # staying >= 2.2 mm clear of the rigid outer elbow ceiling (p_ceil_out)!
    # Let's place the inner corner of the L-arm bend cleanly above & in front of p_ceil_out!
    # Nose contact point on pocket circle: (Y_bot_nose, Z_bot_nose) at angle nose_ang (~43-46 deg).
    Y_bn = g["Y_bot_nose"]
    Z_bn = g["Z_bot_nose"]

    # Build a smooth rounded nose tangent to the pocket circle at (Y_bn, Z_bn)!
    # Nose thickness = 2.8 mm (>= 2.4 mm where cell bears!).
    # Nose tip center (for rounded tip radius r_nt = 1.4 mm):
    # Offset outward from (Y_bn, Z_bn) along normal (cos(nose_ang), sin(nose_ang)) by r_nt!
    r_nt = 1.4
    c_n, s_n = math.cos(nose_ang), math.sin(nose_ang)
    # Actually, to make the nose act as a crisp rounded cam bump pointing INWARD toward the pocket center:
    # Center of rounded nose tip is at (Y_bn + r_nt * c_n, Z_bn + r_nt * s_n)!
    # Wait: check! At (Y_bn + r_nt*c_n, Z_bn + r_nt*s_n), the circle of radius r_nt touches the pocket circle
    # EXACTLY at (Y_bn, Z_bn) from the OUTSIDE! So it NEVER intrudes inside the r_chute seated circle!
    cy_n = Y_bn + r_nt * c_n
    cz_n = Z_bn + r_nt * s_n

    # Outer front flare of the nose (extends 2.2 mm forward-upward from the nose tip at +35 deg
    # so pulling the cell out or pushing it in cams smoothly):
    p_nose_front = (cy_n + r_nt * 0.95 + 1.6, cz_n + r_nt * 0.3 + 1.8)
    # Inner bottom of the L-arm horizontal hood connecting from vertical arm (Y_ai) to the nose:
    # Must stay >= 2.2 mm perpendicular distance clear of p_ceil_out!
    Z_hood_in = max(p_ceil_out[1] + 3.6, cz_n + 2.6)
    if Y_bn > Y_ai + 0.5:
        frac = (p_ceil_out[0] - Y_ai) / (Y_bn - Y_ai)
        frac = max(0.0, min(0.85, frac))
        z_line_at_ceil = Z_hood_in + frac * (Z_bn - Z_hood_in)
        if z_line_at_ceil < p_ceil_out[1] + 4.0:
            Z_hood_in += (p_ceil_out[1] + 4.0 - z_line_at_ceil) / max(0.20, 1.0 - frac)

    # Outer bend of L-arm (maintaining uniform thickness >= t around the elbow!):
    Z_hood_out = Z_hood_in + t + 0.8

    # Approach point on inner hood just behind the nose apex (tangent to pocket circle outside r_chute):
    p_hood_app = (Y_bn - 0.8 * s_n + 0.4 * c_n, Z_bn + 0.8 * c_n + 0.4 * s_n)

    # Assemble clean polygon with smooth fillets at every bend!
    # Trace counterclockwise starting at bottom-left of spine (Y_weld, Z_br):
    pts = [
        (Y_weld, Z_br),                # 0: spine bottom-left (inside front wall)
        (Y_ai, Z_br),                  # 1: bottom leaf inner root
        (Y_ai, Z_hood_in),             # 2: L-arm inner bend
        p_hood_app,                    # 3: hood inner approach to nose
        (Y_bn, Z_bn),                  # 4: nose contact apex (on pocket circle!)
        (Y_bn + 2.0, Z_bn + 0.3),      # 5: nose front exit bevel
        (Y_bn + 3.2, Z_bn + 2.6),      # 6: nose outer top-front
        (Y_ao, Z_hood_out),            # 7: L-arm outer bend
        (Y_ao, Z_top),                 # 8: top outer corner (Z = 5.00!)
        (Y_tn - 0.2, Z_tn + 0.3),      # 9: top nose funnel lead-in
        (Y_tn, Z_tn - 0.6),            # 10: top nose apex (throat!)
        (Y_tn + 1.2, Z_top_under_inner),  # 11: top nose underside start
        (Y_ai, Z_top_under_ai),        # 12: top leaf inner neck
        (Y_ai, Z_tr),                  # 13: top leaf inner root
        (Y_weld, Z_tr),                # 14: spine top-left (inside front wall)
    ]
    radii = [
        0.0,   # 0: weld
        1.8,   # 1: generous bottom root fillet (low stress concentration!)
        2.0,   # 2: inner L-arm bend fillet
        1.2,   # 3: approach blend
        1.2,   # 4: rounded bottom nose apex (smooth cam!)
        1.0,   # 5: front bevel blend
        1.4,   # 6: outer nose top rounding
        2.5,   # 7: outer L-arm bend fillet
        1.0,   # 8: top outer corner rounding
        1.0,   # 9: top nose upper blend
        1.2,   # 10: top nose apex rounding
        0.8,   # 11: top nose underside edge (crisp anti-ejection shoulder)
        1.5,   # 12: top inner neck fillet
        1.8,   # 13: generous top root fillet (low stress concentration!)
        0.0,   # 14: weld
    ]
    return rounded_polygon_face_yz(pts, radii, x0)


def build_finger_scoop_cutter(g):
    """
    45-degree self-supporting center thumb/finger pinch scoop cut into the
    lower rigid cradle lip so thumb and index finger pinch the ready cell directly.
    Build direction is +X, so the +X side ramps back out at exact 45 deg!
    """
    Y_p = g["Y_p"]
    Z_p = g["Z_p"]
    r_chute = g["r_chute"]
    flw = g["floor_wall"]
    sw = g["scoop_half_w"]  # flat bottom half-width of scoop in X

    # Cut removes the front of the lower cradle lip from Y = Y_p + 0.5 forward to Y_p + r_chute + 10,
    # and from Z = Z_p - r_chute - flw - 1 up to Z_p + 1.0?
    # Keep at least 2.6 mm of the bottom floor under the cell at Y <= Y_p,
    # and only scoop away the protruding FRONT LIP (Y >= Y_p + 0.8 mm) so the cell still rests solidly
    # on a continuous rigid floor while your thumb slips cleanly underneath the front-bottom of the cell!
    y_cut_back = Y_p + 0.8
    y_cut_front = Y_p + r_chute + flw + 5.0
    depth_y = y_cut_front - y_cut_back
    z_cut_bot = g["Z_bot"] - 2.0
    z_cut_top = Z_p - 1.0  # stays well below upper nose

    # Trapezoidal prism in XY extruded along Z:
    # At Y = y_cut_back: X in [-sw, +sw]
    # At Y = y_cut_front: X in [-(sw + depth_y), +(sw + depth_y)] -> exact 45-deg side walls!
    # Wait: check that at the lip crest (Y_lip_in ~ Y_p + 4.5, so dy ~ 3.7 mm from y_cut_back),
    # the scoop half-width at the lip is sw + 3.7 = 13.7 mm (AA) / 12.2 mm (AAA).
    # Remaining full lip on EACH end of the cavity:
    #   AA: 25.75 - 13.7 = 12.05 mm on left AND 12.05 mm on right!
    #   AAA: 22.75 - 12.2 = 10.55 mm on left AND 10.55 mm on right!
    # Plenty of lip on both ends of the cell to retain it rock-solidly!
    p0 = FreeCAD.Vector(-sw, y_cut_back, z_cut_bot)
    p1 = FreeCAD.Vector(+sw, y_cut_back, z_cut_bot)
    p2 = FreeCAD.Vector(+(sw + depth_y), y_cut_front, z_cut_bot)
    p3 = FreeCAD.Vector(-(sw + depth_y), y_cut_front, z_cut_bot)
    wire = Part.makePolygon([p0, p1, p2, p3, p0])
    face = Part.Face(wire)
    return face.extrude(FreeCAD.Vector(0, 0, z_cut_top - z_cut_bot))


def build_sight_window_cutters(g):
    """
    Self-supporting 45-degree diamond peek windows cut cleanly through BOTH the
    rigid front wall AND the exterior spring arm leaves so battery count is visible
    at a glance from the front. Keeps >= 10 mm clear of high-stress arm roots!
    In +X build direction, wide diamonds (hw > hh) have < 36 deg overhang -> zero support!
    """
    Y_in = g["Y_front_in"] - 1.0
    Y_out = g["Y_arm_out"] + 2.0
    hw = 0.5 * g["sight_w"]
    hh = 0.5 * g["sight_h"]
    cutters = []
    z_min_win = g["Z_elbow_start"] + 6.0
    z_max_win = g["Z_front_top_out"] - 5.0
    for (cy, cz) in g["cells_max"]:
        if cz < z_min_win or cz > z_max_win:
            continue
        # Keep >= 10 mm clear of high-stress bending roots and solid central spine:
        if (g["Z_bot_root"] - 10.0) <= cz <= (g["Z_top_root"] + 10.0):
            continue
        pts = [
            FreeCAD.Vector(-hw, Y_in, cz),
            FreeCAD.Vector(0.0, Y_in, cz + hh),
            FreeCAD.Vector(+hw, Y_in, cz),
            FreeCAD.Vector(0.0, Y_in, cz - hh),
            FreeCAD.Vector(-hw, Y_in, cz),
        ]
        face = Part.Face(Part.makePolygon(pts))
        cutters.append(face.extrude(FreeCAD.Vector(0, Y_out - Y_in, 0)))
    return cutters


def load_pegs_compound(g):
    hook = Part.Shape()
    hook.read(UPPER_HOOK_BREP)
    hoop = Part.Shape()
    hoop.read(LOWER_HOOP_CHEEK_BREP)

    dz_hoop = g["Z_hoop"] - Z_HOOK_AXIS  # exact -5 * 25.4 = -127.0 mm
    peg_solids = []
    peg_meta = []
    for x in g["peg_xs"]:
        h1 = hook.copy()
        h1.translate(FreeCAD.Vector(x, 0.0, 0.0))
        peg_solids.append(h1)
        peg_meta.append(("upper-hook", x, Z_HOOK_AXIS))

        h2 = hoop.copy()
        h2.translate(FreeCAD.Vector(x, 0.0, dz_hoop))
        peg_solids.append(h2)
        peg_meta.append(("lower-hoop-cheek", x, g["Z_hoop"]))
    return peg_solids, peg_meta


def build_holder(p):
    g = compute_layout(p)
    W = g["W"]
    cav_len = g["cav_len"]
    x_left = -0.5 * W

    # 1. Outer body envelope across full width W:
    outer_face, p_ceil_out, p_lip_crest, lip_tip_info = build_outer_body_face(g, x_left)
    body = outer_face.extrude(FreeCAD.Vector(W, 0, 0))

    # 2. Subtract internal chute + pocket + loading/dispensing cavity across cav_len:
    cav_face = build_cavity_face(g, -0.5 * cav_len, lip_tip_info)
    cavity = cav_face.extrude(FreeCAD.Vector(cav_len, 0, 0))
    body = body.cut(cavity)

    # 3. Subtract 45-deg self-supporting center thumb/finger pinch scoop from lower cradle lip:
    scoop = build_finger_scoop_cutter(g)
    body_shell = body.cut(scoop)

    # 4. Build integral exterior compliant latches (top loading + bottom dispensing L-arm):
    latches_face = build_compliant_latches_face(g, x_left, p_ceil_out)
    latches = latches_face.extrude(FreeCAD.Vector(W, 0, 0))

    # 5. Fuse latches to shell and cut aligned 45-deg diamond battery-level sight windows:
    body = body_shell.fuse(latches)
    for win in build_sight_window_cutters(g):
        body = body.cut(win)
    body = body.removeSplitter()

    # 6. Load exact supplied pegs and Boolean-fuse nubs into solid receiver wall:
    peg_solids, peg_meta = load_pegs_compound(g)
    final_shape = body
    for ps in peg_solids:
        final_shape = final_shape.fuse(ps)
    final_shape = final_shape.removeSplitter()

    return final_shape, body, body_shell, latches, peg_solids, peg_meta, g


def verify_holder(final_shape, body_only, body_shell, latches, peg_solids, peg_meta, g):
    results = {}

    # 1. One solid & valid shape
    n_solids = len(final_shape.Solids)
    is_valid = final_shape.isValid()
    results["solids"] = n_solids
    results["is_valid"] = is_valid
    assert n_solids == 1, f"Expected 1 solid, got {n_solids}"
    assert is_valid, "Final shape is NOT valid!"

    # 2. Bounding box & dimensions
    bb = final_shape.BoundBox
    bbb = body_only.BoundBox
    results["overall_bbox"] = dict(
        xmin=bb.XMin, xmax=bb.XMax, ymin=bb.YMin, ymax=bb.YMax, zmin=bb.ZMin, zmax=bb.ZMax,
        dx=bb.XLength, dy=bb.YLength, dz=bb.ZLength,
    )
    results["body_bbox"] = dict(
        xmin=bbb.XMin, xmax=bbb.XMax, ymin=bbb.YMin, ymax=bbb.YMax, zmin=bbb.ZMin, zmax=bbb.ZMax,
        dx=bbb.XLength, dy=bbb.YLength, dz=bbb.ZLength,
    )
    results["final_volume_mm3"] = final_shape.Volume
    results["body_volume_mm3"] = body_only.Volume

    # Width rule check: W == 25.4 * grid_cells - 2.0
    expected_w = GRID_PITCH * g["grid_cells"] - 2.0
    assert abs(bbb.XLength - expected_w) < 1e-4, f"Body width {bbb.XLength} != {expected_w}"

    # 3. Rear plane Y = 0.15 check: zero body material behind Y = 0.15
    behind_box = Part.makeBox(200.0, 50.0, 400.0, FreeCAD.Vector(-100.0, Y_REAR - 50.0, -300.0))
    body_behind = body_only.common(behind_box)
    results["body_behind_rear_mm3"] = body_behind.Volume
    assert body_behind.Volume < 1e-6, f"Body protrudes behind Y=0.15: vol={body_behind.Volume}"

    # Rear planar face check at Y = 0.15
    rear_faces = []
    for f in final_shape.Faces:
        if type(f.Surface).__name__ == "Plane":
            fbb = f.BoundBox
            if abs(fbb.YMin - Y_REAR) < 1e-4 and abs(fbb.YMax - Y_REAR) < 1e-4:
                rear_faces.append(f)
    rear_area = sum(f.Area for f in rear_faces)
    results["rear_plane_y_mm"] = bbb.YMin
    results["rear_plane_face_count"] = len(rear_faces)
    results["rear_plane_area_mm2"] = rear_area
    assert abs(bbb.YMin - Y_REAR) < 1e-4, f"Body YMin {bbb.YMin} != {Y_REAR}"
    assert rear_area > 5000.0, f"Rear plane area too small: {rear_area}"

    # 4. Exact peg preservation at Y < 0.15 (symmetric difference == 0)
    final_behind = final_shape.common(behind_box)
    pegs_compound = peg_solids[0]
    for ps in peg_solids[1:]:
        pegs_compound = pegs_compound.fuse(ps)
    pegs_behind = pegs_compound.common(behind_box)
    sym_diff_vol = final_behind.cut(pegs_behind).Volume + pegs_behind.cut(final_behind).Volume
    results["peg_board_side_sym_diff_mm3"] = sym_diff_vol
    assert sym_diff_vol < 1e-4, f"Working pegs modified at Y < 0.15! sym_diff={sym_diff_vol}"

    # Verify each peg nub has full overlap with body (positive fusion volume)
    nub_overlaps = []
    for ps, (kind, px, pz) in zip(peg_solids, peg_meta):
        ov = body_only.common(ps).Volume
        nub_overlaps.append(dict(kind=kind, x=px, z=pz, overlap_mm3=ov))
        assert ov > 65.0, f"Peg {kind} at ({px},{pz}) poor nub overlap: {ov}"
    results["peg_nub_overlaps"] = nub_overlaps

    # 5. Peg axes on 25.4 mm grid
    peg_grid_errors = []
    for kind, px, pz in peg_meta:
        ex = abs((px / GRID_PITCH) - round(px / GRID_PITCH)) * GRID_PITCH
        ez = abs(((pz - Z_HOOK_AXIS) / GRID_PITCH) - round((pz - Z_HOOK_AXIS) / GRID_PITCH)) * GRID_PITCH
        peg_grid_errors.append(max(ex, ez))
    results["peg_max_grid_error_mm"] = max(peg_grid_errors)
    assert results["peg_max_grid_error_mm"] < 1e-6

    # 6. Top lip height above upper hole axis Z = 0.12 (max 5.00 mm -> Z <= 5.12)
    top_lip_above_axis = bbb.ZMax - Z_HOOK_AXIS
    results["body_z_max_mm"] = bbb.ZMax
    results["top_lip_above_hook_axis_mm"] = top_lip_above_axis
    assert bbb.ZMax <= 5.12 + 1e-6, f"Top lip Z={bbb.ZMax} exceeds 5.12!"

    # 7. Cell clearance checks with virtual MAX-size IEC 60086 cells at EVERY seated position
    r_max = 0.5 * g["d_max"]
    l_max = g["l_max"]
    min_dist_all = 1e9
    max_overlap_all = 0.0
    for idx, (cy, cz) in enumerate(g["cells_max"]):
        cyl = Part.makeCylinder(
            r_max, l_max,
            FreeCAD.Vector(-0.5 * l_max, cy, cz),
            FreeCAD.Vector(1, 0, 0),
        )
        ov = final_shape.common(cyl).Volume
        dist = final_shape.distToShape(cyl)[0]
        max_overlap_all = max(max_overlap_all, ov)
        min_dist_all = min(min_dist_all, dist)
        assert ov < 1e-5, f"Max cell #{idx+1} interferes with holder! ov={ov:.5f} mm3"
    # Note: distToShape gives radial clearance (0.30 mm each side = 0.60 mm diameter clearance)
    # and axial clearance (0.50 mm each end = 1.00 mm length clearance).
    results["max_cell_overlap_mm3"] = max_overlap_all
    results["max_cell_min_surface_gap_mm"] = min_dist_all
    results["diameter_clearance_on_max_mm"] = g["d_chute"] - g["d_max"]
    results["length_clearance_on_max_mm"] = g["cav_len"] - g["l_max"]
    assert min_dist_all >= 0.199, f"Max cell radial gap {min_dist_all:.4f} < 0.20 mm (0.40 mm dia)!"

    # Also measure exact radial clearance around pocket cell #1 specifically (against full solid, ignoring ends):
    cy1, cz1 = g["cells_max"][0]
    cyl1_short = Part.makeCylinder(
        r_max, l_max - 4.0,
        FreeCAD.Vector(-0.5 * (l_max - 4.0), cy1, cz1),
        FreeCAD.Vector(1, 0, 0),
    )
    results["pocket_cell_radial_gap_mm"] = final_shape.distToShape(cyl1_short)[0]

    # Measure exact axial clearance using a slim rod of exact length l_max along chute centerline:
    cyl_axis = Part.makeCylinder(
        2.0, l_max,
        FreeCAD.Vector(-0.5 * l_max, g["Y_chute_c"], g["cells_max"][-2][1]),
        FreeCAD.Vector(1, 0, 0),
    )
    axial_gap_each_side = final_shape.distToShape(cyl_axis)[0]
    results["measured_axial_clearance_mm"] = 2.0 * axial_gap_each_side
    assert results["measured_axial_clearance_mm"] >= 0.70 - 1e-3

    # 8. Strict free-flex clearance check for BOTH compliant latches (must NOT touch cheeks or walls
    # anywhere outside the central anchor spine Z in [Z_bot_root, Z_top_root]!):
    top_clip_box = Part.makeBox(
        g["W"] + 4.0, 100.0, 200.0,
        FreeCAD.Vector(-0.5 * g["W"] - 2.0, -10.0, g["Z_top_root"] + 3.0),
    )
    bot_clip_box = Part.makeBox(
        g["W"] + 4.0, 100.0, 200.0,
        FreeCAD.Vector(-0.5 * g["W"] - 2.0, -10.0, g["Z_bot_root"] - 203.0),
    )
    top_arm_free = latches.common(top_clip_box)
    bot_arm_free = latches.common(bot_clip_box)
    top_arm_ov = top_arm_free.common(body_shell).Volume
    bot_arm_ov = bot_arm_free.common(body_shell).Volume
    top_arm_min_gap = top_arm_free.distToShape(body_shell)[0]
    bot_arm_min_gap = bot_arm_free.distToShape(body_shell)[0]
    results["top_arm_shell_overlap_mm3"] = top_arm_ov
    results["bot_arm_shell_overlap_mm3"] = bot_arm_ov
    results["top_arm_min_clearance_to_body_mm"] = top_arm_min_gap
    results["bot_arm_min_clearance_to_body_mm"] = bot_arm_min_gap
    assert top_arm_ov < 1e-6, f"Top latch overlaps shell/cheeks! vol={top_arm_ov}"
    assert bot_arm_ov < 1e-6, f"Bottom latch overlaps shell/cheeks! vol={bot_arm_ov}"
    assert top_arm_min_gap >= 1.80, f"Top latch too close to shell/cheeks: {top_arm_min_gap:.3f} mm"
    assert bot_arm_min_gap >= 1.80, f"Bottom latch too close to shell/cheeks: {bot_arm_min_gap:.3f} mm"

    # 9. Wall thickness measurements (direct solid section measurements at key cross-sections!)
    # Measure via 1D line intersections along Y at X=12 (clear of center sight windows) and along X for cheeks
    def measure_y_spans(x_val, z_val):
        line = Part.makeLine(FreeCAD.Vector(x_val, -15.0, z_val), FreeCAD.Vector(x_val, 60.0, z_val))
        sec = final_shape.common(line)
        spans = []
        for e in sec.Edges:
            ebb = e.BoundBox
            spans.append((round(ebb.YMin, 3), round(ebb.YMax, 3), round(ebb.YMax - ebb.YMin, 3)))
        spans.sort()
        return spans

    # Mid-chute section at Z = -40 (upper arm + rigid front wall + back wall):
    spans_upper = measure_y_spans(12.0, -40.0)
    # Lower-chute section at Z = -95 (lower arm + rigid front wall + back wall):
    spans_lower = measure_y_spans(12.0, -95.0)
    # Floor thickness under pocket center (along Z at X=0, Y=Y_p):
    zline = Part.makeLine(FreeCAD.Vector(0.0, g["Y_p"], g["Z_bot"] - 5.0), FreeCAD.Vector(0.0, g["Y_p"], g["Z_p"]))
    zsec = final_shape.common(zline)
    floor_spans = sorted((round(e.BoundBox.ZMin, 3), round(e.BoundBox.ZMax, 3), round(e.BoundBox.ZMax - e.BoundBox.ZMin, 3)) for e in zsec.Edges)

    # Cheek thickness along X at Y=Y_chute_c, Z=-40:
    xline = Part.makeLine(FreeCAD.Vector(-50.0, g["Y_chute_c"], -40.0), FreeCAD.Vector(50.0, g["Y_chute_c"], -40.0))
    xsec = final_shape.common(xline)
    cheek_spans = sorted((round(e.BoundBox.XMin, 3), round(e.BoundBox.XMax, 3), round(e.BoundBox.XMax - e.BoundBox.XMin, 3)) for e in xsec.Edges)

    results["wall_spans_z_m40"] = spans_upper
    results["wall_spans_z_m95"] = spans_lower
    results["floor_spans_pocket"] = floor_spans
    results["cheek_spans_x"] = cheek_spans

    all_measured_walls = (
        [s[2] for s in spans_upper]
        + [s[2] for s in spans_lower]
        + [s[2] for s in floor_spans]
        + [s[2] for s in cheek_spans]
    )
    results["smallest_measured_wall_mm"] = min(all_measured_walls)
    results["bearing_walls_min_mm"] = min(
        spans_upper[0][2],  # back wall
        spans_upper[1][2],  # front wall
        floor_spans[0][2],  # cradle floor
        cheek_spans[0][2],  # left cheek
        cheek_spans[-1][2], # right cheek
    )
    assert results["smallest_measured_wall_mm"] >= 1.60 - 1e-3
    assert results["bearing_walls_min_mm"] >= 2.40 - 1e-3

    # 10. Retention throat & mechanical estimates
    results["top_throat_mm"] = g["top_throat"]
    results["bot_throat_mm"] = g["bot_throat"]
    results["min_cell_top_deflection_mm"] = g["d_min"] - g["top_throat"]
    results["max_cell_top_deflection_mm"] = g["d_max"] - g["top_throat"]
    results["min_cell_bot_deflection_mm"] = g["d_min"] - g["bot_throat"]
    results["max_cell_bot_deflection_mm"] = g["d_max"] - g["bot_throat"]

    return results


def export_and_check_roundtrip(final_shape, g, results):
    os.makedirs(OUT_DIR, exist_ok=True)
    step_path = os.path.join(OUT_DIR, f"{g['out_prefix']}.step")
    stl_path = os.path.join(OUT_DIR, f"{g['out_prefix']}.stl")
    meta_path = os.path.join(OUT_DIR, f"{g['out_prefix']}-checks.json")

    final_shape.exportStep(step_path)

    # Re-read STEP and verify round-trip
    rt = Part.Shape()
    rt.read(step_path)
    results["step_roundtrip_solids"] = len(rt.Solids)
    results["step_roundtrip_valid"] = rt.isValid()
    results["step_roundtrip_vol_diff_mm3"] = abs(rt.Volume - final_shape.Volume)
    assert len(rt.Solids) == 1, f"STEP roundtrip solids={len(rt.Solids)}"
    assert rt.isValid(), "STEP roundtrip invalid!"
    assert results["step_roundtrip_vol_diff_mm3"] < 0.05

    # Export high-quality STL mesh directly from analytic solid (matching pegs/BUILD.json tessellation)
    mesh = MeshPart.meshFromShape(Shape=final_shape, LinearDeflection=0.005, AngularDeflection=0.05, Relative=False)
    mesh.write(stl_path)
    results["stl_facets"] = mesh.CountFacets
    results["stl_points"] = mesh.CountPoints
    results["stl_is_solid"] = mesh.isSolid()
    results["stl_has_non_manifolds"] = mesh.hasNonManifolds()
    results["stl_has_self_intersections"] = mesh.hasSelfIntersections()
    results["stl_components"] = mesh.countComponents()
    results["stl_volume_mm3"] = mesh.Volume
    assert mesh.isSolid(), "Exported STL mesh is not watertight solid!"
    assert not mesh.hasNonManifolds(), "Exported STL mesh has non-manifold edges!"
    assert not mesh.hasSelfIntersections(), "Exported STL mesh has self-intersections!"
    assert mesh.countComponents() == 1, f"Expected 1 mesh component, got {mesh.countComponents()}"

    with open(meta_path, "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return step_path, stl_path, results


def run_build(params):
    print(f"=== Building {params['name']} ===")
    final_shape, body_only, body_shell, latches, peg_solids, peg_meta, g = build_holder(params)
    results = verify_holder(final_shape, body_only, body_shell, latches, peg_solids, peg_meta, g)
    step_path, stl_path, results = export_and_check_roundtrip(final_shape, g, results)
    print(f"Exported STEP: {step_path}")
    print(f"Exported STL:  {stl_path}")
    print("METRICS_JSON_START")
    print(json.dumps(results, indent=2))
    print("METRICS_JSON_END")
    return results
