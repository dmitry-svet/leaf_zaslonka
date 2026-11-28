"""Plate with an oval-to-round 45 degree duct for a parking heater hose.

Print orientation: plate flat on the bed, tube pointing up. The body-side rib
is a separate part (zaslonka_frame), so the plate needs no supports under it.
"""
import math

import cadquery as cq

# ============================================================
# PARAMETERS - Edit these to customize the model
# ============================================================
# Plate outline (X = length, Y = width), derived from the openings + margins.
edge_margin = 10.0      # mm - openings to the long edges
end_margin_near = 20.0  # mm - oval to the short edge at the tube end
end_margin_far = 10.0   # mm - window to the short edge at the far end
plate_t = 3.0           # mm - plate thickness (2 or 3)
corner_r_near = 7.0     # mm - corners at the oval end (covered by the ears)
corner_r_far = 10.0     # mm - corners at the far end and on the taper

# Oval (stadium) where the tube meets the plate, outer size of the tube
oval_h = 40.0           # mm - across plate width (2 x R20)
oval_straight = 28.6    # mm - straight part between the two R20 arcs

# Tube
tube_od = 59.5          # mm - round outlet outer diameter (hose slides on)
tube_wall = 3.0         # mm - grows inward: outer size stays
rise_len = 0.0          # mm - straight oval part above the plate
bend_angle = 45.0       # deg - tilt toward +X (far end of the plate)
bend_r = 40.0           # mm - centreline bend radius (min ~36: half oval length)
outlet_len = 30.0       # mm - free round part for the hose, above the sensor seat

# Perimeter ribs
rib_in_w, rib_in_h = 3.0, 2.0     # mm - tube side
rib_out_w, rib_out_h = 3.0, 4.0   # mm - opposite side (mounts to the car body)

stiff_gap = 14.0        # mm - gap between the two cross ribs (tube side, between the openings)

# Mounting holes
hole_d = 6.0            # mm
ear_r = 7.0             # mm - ear half-size: ears at all four corners, flush with the plate ends
ear_out = 6.0           # mm - ear hole centre outside the long edge
ear_extra = 6.0         # mm - extra ear length towards the plate centre (makes the ears rectangular)
ear_from_end = 8.0      # mm - ear hole centre from the plate end
head_d = 14.0           # mm - free diameter for the screw head inside the tube-side ring
ear_corner_r = 2.0      # mm - outer (convex) corner radius of the ears
ear_blend_r = 3.0       # mm - concave blend between ear and plate

# Window + sliding shutter (tube side). Estimated from the photo: CHECK.
win_gap = 44.0          # mm - oval end to window
win_len = 90.0          # mm - window along X
win_w = 58.5            # mm - window along Y (one long side in line with the oval)
win_r = 10.0            # mm - window corner radius
win_overlap = 5.0       # mm - shutter overlap around the window
shutter_t = 3.0         # mm - shutter thickness
shutter_r = 10.0        # mm - shutter corner radius (plan view)
rail_w = 4.7            # mm - rail width at the plate (win_overlap + fit_clearance + rail_w = edge_margin)
fit_clearance = 0.3     # mm - shutter to rails, per side
grip_w, grip_h = 3.0, 4.0   # mm - pull ridge on the shutter
loop_t = 3.0            # mm - loop (eye) thickness; stands along the travel, at the edge opposite the pull ridge
loop_hole_d = 4.0       # mm - hole for a wire hook
loop_wall = 3.0         # mm - material around the hole
loop_from_edge = 5.0    # mm - gap from the shutter edge to the loop

# Clamp bar: goes inside the heater opening, the middle hole screw pulls it to the plate
clamp_t = 3.0           # mm - bar thickness (length = plate width at the middle hole,
                        #      width = stiff_gap + both ribs, edge ribs = rib_in)
nut_af = 10.0           # mm - M6 nut across flats (DIN 934)
nut_h = 5.0             # mm - nut pocket depth = boss height above the bar

# Seat for a KSD302 thermostat on the outlet, below the hose zone (both plate
# versions; zaslonka_rev has the tube bent away from the plate centre)
sensor_zone = 12.0      # mm - extra straight outlet below the hose zone; the seat pad ends here
                        #      and its lower part sits on the end of the bend
sensor_cap_d = 16.0     # mm - thermostat cap diameter
sensor_fit = 0.2        # mm - cap to hole, per side
sensor_pitch = 24.0     # mm - flange screw spacing (KSD301/302 standard: CHECK)
sensor_screw_d = 2.5    # mm - pilot holes for M3 screws
sensor_screw_depth = 5.0    # mm - blind, does not reach the air channel
sensor_pad_len = 34.0   # mm - seat pad around the tube
sensor_pad_w = 20.0     # mm - seat pad along the tube
sensor_face = 0.5       # mm - flat seat face above the tube surface
sensor_skin = tube_wall # mm - wall left under the cap hole (full tube wall): cut it out to fit the sensor
sensor_side = -1        # which side of the tube: -1 = towards y = 0 (the straight long edge), +1 = opposite

# Material
shrinkage = 0.02        # print shrinkage: print_*.stl are scaled up by 1/(1-shrinkage). Nominal files stay 1:1

# Internal
n_pts = 48              # points per tube section
n_bend = 10             # sections along the bend
eps = 0.01

# ============================================================
# MODEL
# ============================================================
plate_w = oval_h + 2 * edge_margin
oval_len = oval_straight + oval_h
oval_cx = end_margin_near + oval_len / 2
oval_cy = plate_w / 2
plate_len = end_margin_near + oval_len + win_gap + win_len + end_margin_far
widen = win_w - oval_h                  # far part is wider on the +Y side
win_cy = edge_margin + win_w / 2
z_plate = rib_out_h                 # plate bottom
z_top = z_plate + plate_t           # plate top


def base_outline():
    x1 = end_margin_near + oval_len                 # slope runs from oval end to window start
    x2 = x1 + win_gap
    pts = [(0, 0), (plate_len, 0), (plate_len, plate_w + widen),
           (x2, plate_w + widen), (x1, plate_w), (0, plate_w)]
    radii = [corner_r_near, corner_r_far, corner_r_far,
             corner_r_far, corner_r_far, corner_r_near]
    wp = cq.Workplane("XY")
    n = len(pts)
    segs = []
    for i in range(n):
        p, a, b = cq.Vector(*pts[i]), cq.Vector(*pts[i - 1]), cq.Vector(*pts[(i + 1) % n])
        da, db = (a - p).normalized(), (b - p).normalized()
        half = math.acos(max(-1, min(1, da.dot(db)))) / 2
        d = radii[i] / math.tan(half)
        mid = p + (da + db).normalized() * (radii[i] / math.sin(half) - radii[i])
        segs.append((p + da * d, mid, p + db * d))
    wp = wp.moveTo(segs[0][2].x, segs[0][2].y)
    for s, m, e in segs[1:] + segs[:1]:
        wp = wp.lineTo(s.x, s.y).threePointArc((m.x, m.y), (e.x, e.y))
    return wp.close()


_ear_len = ear_from_end + ear_r + ear_extra     # along the plate, from the plate end
ear_pts = [(plate_len - ear_from_end, -ear_out), (plate_len - ear_from_end, plate_w + widen + ear_out),
           (ear_from_end, -ear_out), (ear_from_end, plate_w + ear_out)]


def ear_bands(inset, height):
    """Rectangular ears at both plate ends: a band across each end sticking out
    past the long edges, with the middle (inset from the plate edges) removed."""
    out = ear_out + ear_r
    bands = None
    for x0, width in ((plate_len - _ear_len, plate_w + widen), (0, plate_w)):
        band = (cq.Workplane("XY").moveTo(x0, -out).rect(_ear_len, width + 2 * out, centered=False).extrude(height)
                .cut(cq.Workplane("XY").moveTo(x0 - 1, inset)
                     .rect(_ear_len + 2, width - 2 * inset, centered=False).extrude(height)))
        bands = band if bands is None else bands.union(band)
    return bands


# Ears reach the plate ends, so they add nothing to the length
_ears = ear_bands(max(corner_r_near, corner_r_far), 1)
_body = base_outline().extrude(1).union(_ears)
# offset out then in: rounds the concave ear-to-plate junctions, keeps the rest;
# then in and out: rounds the convex ear corners
outline_wire = (cq.Workplane("XY").add(_body.faces("<Z").wires().vals()[0]).toPending()
                .offset2D(ear_blend_r).offset2D(-ear_blend_r)
                .offset2D(-ear_corner_r).offset2D(ear_corner_r).val())


def outline():
    """Plate outline including the ears."""
    return cq.Workplane("XY").add(outline_wire).toPending()


def rib(width, height, z):
    outer = outline().extrude(height)
    inner = outline().offset2D(-width).extrude(height)
    return outer.cut(inner).translate((0, 0, z))


def section(origin, theta, h, s):
    """Stadium (h tall, s straight) on a plane tilted theta toward +X."""
    r, a = h / 2, s / 2
    perim = 2 * s + 2 * math.pi * r
    xdir = cq.Vector(math.cos(theta), 0, -math.sin(theta))
    ydir = cq.Vector(0, 1, 0)
    pts = []
    for k in range(n_pts):
        d = perim * k / n_pts
        if d < a:                                   # top straight, first half
            u, v = d, r
        elif d < a + math.pi * r:                   # +u arc
            ang = math.pi / 2 - (d - a) / r
            u, v = a + r * math.cos(ang), r * math.sin(ang)
        elif d < 3 * a + math.pi * r:               # bottom straight
            u, v = a - (d - a - math.pi * r), -r
        elif d < 3 * a + 2 * math.pi * r:           # -u arc
            ang = -math.pi / 2 - (d - 3 * a - math.pi * r) / r
            u, v = -a + r * math.cos(ang), r * math.sin(ang)
        else:                                       # top straight, second half
            u, v = -a + (d - 3 * a - 2 * math.pi * r), r
        pts.append(origin + xdir * u + ydir * v)
    return cq.Wire.assembleEdges([cq.Edge.makeSpline(pts, periodic=True)])


def tube_frame(sign, along):
    """Point on the outlet axis, `along` mm past the bend end, and the axis direction."""
    ang = math.radians(bend_angle)
    end_dir = cq.Vector(sign * math.sin(ang), 0, math.cos(ang))
    bend_end = cq.Vector(oval_cx + sign * bend_r * (1 - math.cos(ang)), oval_cy,
                         z_top + rise_len + bend_r * math.sin(ang))
    return bend_end + end_dir * along, end_dir


def tube(shrink, extend, sign=1, out_len=outlet_len):
    """Loft along rise -> bend -> outlet. shrink: wall offset, extend: overshoot,
    sign: +1 bends towards the window, -1 away from it."""
    base = cq.Vector(oval_cx, oval_cy, z_plate)
    rise_top = z_top + rise_len
    ang = math.radians(bend_angle)
    step = bend_r * ang / n_bend                    # even spacing: no loft ripple
    n_rise = max(1, round((rise_top - base.z + extend) / step))
    stations = [(cq.Vector(oval_cx, oval_cy, rise_top - (rise_top - base.z + extend) * (1 - i / n_rise)), 0, 0.0)
                for i in range(n_rise + 1)]
    for i in range(1, n_bend + 1):
        t = i / n_bend
        th = ang * t
        pos = cq.Vector(oval_cx + sign * bend_r * (1 - math.cos(th)), oval_cy,
                        rise_top + bend_r * math.sin(th))
        stations.append((pos, sign * th, t))
    end_dir = cq.Vector(sign * math.sin(ang), 0, math.cos(ang))
    bend_end = stations[-1][0]
    n_out = max(1, round((out_len + extend) / step))
    for i in range(1, n_out + 1):
        stations.append((bend_end + end_dir * ((out_len + extend) * i / n_out), sign * ang, 1.0))
    wires = []
    for pos, th, t in stations:
        blend = t * t * (3 - 2 * t)                 # smooth oval -> round
        h = oval_h + (tube_od - oval_h) * blend - 2 * shrink
        s = oval_straight * (1 - blend)
        wires.append(section(pos, th, h, s))
    return cq.Workplane(obj=cq.Solid.makeLoft(wires))


plate = outline().extrude(plate_t).translate((0, 0, z_plate))
# Shutter zone: 45 degree dovetail rails (print without supports), open at the
# far end so the shutter slides out there. No tube-side rib in this zone.
win_x0 = end_margin_near + oval_len + win_gap
rail_x0 = win_x0 - win_overlap
shutter_w = win_w + 2 * win_overlap             # bottom (wide) face
shutter_len = win_len + 2 * win_overlap
rail_h = shutter_t + fit_clearance
rail_in = shutter_w / 2 + fit_clearance         # rail inner edge at the plate, from win_cy

open_end = (cq.Workplane("XY").box(plate_len - rail_x0 + eps, plate_w + widen + 100, rib_in_h + 2, centered=False)
            .translate((rail_x0, -50, z_top + eps)))
window = (cq.Workplane("XY").box(win_len, win_w, plate_t + 2, centered=(False, True, False))
          .edges("|Z").fillet(win_r).translate((win_x0, win_cy, z_plate - 1)))


def rail(sign):
    prof = [(sign * rail_in, 0), (sign * (rail_in + rail_w), 0),
            (sign * (rail_in + rail_w), rail_h), (sign * (rail_in - rail_h), rail_h)]
    return (cq.Workplane("YZ").polyline(prof).close().extrude(plate_len - rail_x0)
            .translate((rail_x0, win_cy, z_top))
            .intersect(outline().extrude(rail_h).translate((0, 0, z_top))))   # trim at rounded corners


stop = (cq.Workplane("XY").box(rib_in_w, 2 * rail_in, rail_h, centered=(False, True, False))
        .translate((rail_x0 - rib_in_w, win_cy, z_top)))

# Two cross ribs (same profile as the tube-side rib); the one nearer the window
# sits under the shutter stop. A mounting hole goes between them.
stiff_cx = rail_x0 - rib_in_w - stiff_gap / 2
stiff = (cq.Workplane("XY").rect(stiff_gap + 2 * rib_in_w, 2 * (plate_w + widen)).extrude(rib_in_h)
         .cut(cq.Workplane("XY").rect(stiff_gap, 2 * (plate_w + widen)).extrude(rib_in_h))
         .translate((stiff_cx, 0, 0)).intersect(outline().extrude(rib_in_h)).translate((0, 0, z_top)))

mid_w = plate_w + widen * (stiff_cx - end_margin_near - oval_len) / win_gap    # plate width on the slope
hole_pts = ear_pts + [(stiff_cx, mid_w / 2)]
holes = cq.Workplane("XY").pushPoints(hole_pts).circle(hole_d / 2).extrude(z_top + rail_h + 2).translate((0, 0, -1))

# Rings around the in-plate (middle) hole: body side like the ears (plate rests
# on it when screwed down), tube side around the screw head
ring_pts = hole_pts[len(ear_pts):]
rings = (
    cq.Workplane("XY").pushPoints(ring_pts).circle(ear_r).circle(ear_r - rib_out_w).extrude(rib_out_h)
    .intersect(outline().extrude(rib_out_h))
    .union(cq.Workplane("XY").pushPoints(ring_pts).circle(head_d / 2 + rib_in_w).circle(head_d / 2).extrude(rib_in_h)
           .intersect(outline().extrude(rib_in_h)).translate((0, 0, z_top)))
)
# Free space for the screw heads: the middle ring bore, and no tube-side rib
# on the tube-end ears (1 mm into the plate: a 14 mm head reaches that far)
head_clear = cq.Workplane("XY").pushPoints(ring_pts).circle(head_d / 2).extrude(rib_in_h + rail_h)
for _y in (-50, plate_w - 1):
    head_clear = head_clear.union(cq.Workplane("XY").moveTo(-1, _y)
                                  .rect(_ear_len + ear_blend_r + 2, 51, centered=False).extrude(rib_in_h + rail_h))
head_clear = head_clear.translate((0, 0, z_top))

half = shutter_w / 2
shutter = (
    cq.Workplane("YZ")
    .polyline([(-half, 0), (half, 0), (half - shutter_t, shutter_t), (-half + shutter_t, shutter_t)])
    .close().extrude(shutter_len)
    .union(cq.Workplane("XY").box(grip_w, shutter_w - 2 * shutter_t - 2 * rail_h, shutter_t + grip_h,
                                  centered=(False, True, False)).translate((shutter_len - grip_w, 0, 0)))
)
# Eye for a wire hook: fin along the travel, hole across. Sits near the edge
# opposite the pull ridge (mid-shutter it would break out of the thin plate)
loop_r = loop_hole_d / 2 + loop_wall
loop_x = loop_from_edge + loop_r
loop = (
    cq.Workplane("XZ").center(loop_x, shutter_t)
    .moveTo(-loop_r, -eps).lineTo(-loop_r, loop_r).threePointArc((0, 2 * loop_r), (loop_r, loop_r))
    .lineTo(loop_r, -eps).close().extrude(loop_t / 2, both=True)
    .cut(cq.Workplane("XZ").center(loop_x, shutter_t + loop_r).circle(loop_hole_d / 2)
         .extrude(loop_t, both=True))
)
shutter = shutter.intersect(
    cq.Workplane("XY").box(shutter_len, shutter_w, shutter_t + grip_h + 1, centered=(False, True, False))
    .edges("|Z").fillet(shutter_r)
).union(loop)
# Frame ears: bridge along the plate edge closes each ear, the cell is filled
# around a round hole (same bore as the body-side rings)
ear_fill = (
    ear_bands(rib_out_w, rib_out_h)
    .cut(cq.Workplane("XY").pushPoints(ear_pts).circle(ear_r - rib_out_w).extrude(rib_out_h))
    .intersect(outline().extrude(rib_out_h))
)


def assemble(sign=1, out_len=outlet_len, extra=None, extra_cut=None):
    """Plate + frame as one solid. extra: solid added before the tube bore is cut,
    extra_cut: solid cut at the very end."""
    part = (
        plate
        .union(rib(rib_in_w, rib_in_h, z_top).cut(open_end))
        .union(rib(rib_out_w, rib_out_h, 0))
        .union(tube(0, 0, sign, out_len))
        .union(rail(1)).union(rail(-1)).union(stop).union(stiff).union(rings).union(ear_fill)
    )
    if extra is not None:
        part = part.union(extra)
    part = part.cut(window).cut(holes).cut(tube(tube_wall, 1.0, sign, out_len)).cut(head_clear)
    if extra_cut is not None:
        part = part.cut(extra_cut)
    return part


# Sensor seat: flat pad on the side of the outlet, long axis around the tube.
# Cap hole from the pad face down to a thin skin at the inner wall, two blind
# pilot holes for the flange screws. Both plate versions get it, so both
# outlets are longer by sensor_zone.
rev_len = sensor_zone + outlet_len
_face = tube_od / 2 + sensor_face
_pad_r = 2.0


def sensor(sign):
    """Seat pad and its cut for the tube bent to `sign`."""
    p, axis = tube_frame(sign, sensor_zone - sensor_pad_w / 2)
    n = cq.Vector(0, sensor_side, 0)
    seat = cq.Workplane(cq.Plane(origin=p + n * _face, xDir=axis.cross(n), normal=n))
    pad = (seat.polyline([(sensor_pad_len / 2 - _pad_r, 0), (0, sensor_pad_w / 2 - _pad_r),
                          (-sensor_pad_len / 2 + _pad_r, 0), (0, -sensor_pad_w / 2 + _pad_r)]).close()
           .offset2D(_pad_r).extrude(-_face))
    cut = (
        seat.circle(sensor_cap_d / 2 + sensor_fit).extrude(-_face)
        .cut(tube(tube_wall - sensor_skin, 1.0, sign, rev_len))
        .union(seat.pushPoints([(sensor_pitch / 2, 0), (-sensor_pitch / 2, 0)])
               .circle(sensor_screw_d / 2).extrude(-sensor_screw_depth))
    )
    return pad, cut


result = assemble(1, rev_len, *sensor(1))
result_rev = assemble(-1, rev_len, *sensor(-1))

# Clamp bar: flat strip with edge ribs along the long sides on both faces.
# Bottom face (towards the plate): ring around the hole. Top face: boss with a
# hex nut pocket; the ribs rise from rib_in_h at the ends to the boss top.
clamp_w = stiff_gap + 2 * rib_in_w
clamp_z = rib_in_h + clamp_t            # top face of the strip
clamp_h = clamp_z + nut_h
clamp_box = cq.Workplane("XY").rect(clamp_w, mid_w).extrude(clamp_h)
clamp_ribs = (
    cq.Workplane("YZ").polyline([(-mid_w / 2, 0), (-mid_w / 2, rib_in_h), (0, nut_h),
                                 (mid_w / 2, rib_in_h), (mid_w / 2, 0)]).close()
    .extrude(clamp_w).translate((-clamp_w / 2, 0, 0))
    .cut(cq.Workplane("XY").rect(stiff_gap, mid_w + 2).extrude(nut_h))
    .translate((0, 0, clamp_z))
)
clamp = (
    cq.Workplane("XY").rect(clamp_w, mid_w).extrude(clamp_z)
    .cut(cq.Workplane("XY").rect(stiff_gap, mid_w + 2).extrude(rib_in_h))
    .union(clamp_ribs)
    .union(cq.Workplane("XY").circle(head_d / 2 + rib_in_w).circle(head_d / 2).extrude(rib_in_h).intersect(clamp_box))
    .union(cq.Workplane("XY").circle(clamp_w / 2).extrude(nut_h).translate((0, 0, clamp_z)))
    .cut(cq.Workplane("XY").polygon(6, (nut_af + 2 * fit_clearance) / math.cos(math.pi / 6))
         .extrude(nut_h).translate((0, 0, clamp_z)))
    .cut(cq.Workplane("XY").circle(hole_d / 2).extrude(clamp_h))
)

# ============================================================
# EXPORT
# ============================================================
# The body-side rib and rings go into a separate frame, so the plate prints flat
# on the bed without supports. The mounting screws clamp the frame under the plate.
_slab = cq.Workplane("XY").rect(4 * plate_len, 4 * plate_len).extrude(rib_out_h)
frame = result.intersect(_slab)
body = result.cut(_slab).translate((0, 0, -rib_out_h))
body_rev = result_rev.cut(_slab).translate((0, 0, -rib_out_h))

# Split versions for a 220 mm bed: half-lap joint across the cross-rib zone,
# the middle screw goes through both tongues. The tube half keeps the lower
# tongue (prints flat), the window half the upper one with the cross ribs
# (needs support under the tongue). The window half is the same for both tubes.
lap_x0 = stiff_cx - stiff_gap / 2 - rib_in_w
lap_x1 = rail_x0
z_lap = z_plate + plate_t / 2
_big = 4 * plate_len


def _tube_side(gap):
    """Space taken by the tube half, grown by `gap` along X. Above the plate
    features it is everything: the tube end hangs over the window half."""
    def box(x1, z0):
        return cq.Workplane("XY").box(_big, _big, _big, centered=(False, True, False)).translate((x1 - _big, 0, z0))
    return (box(lap_x0 + gap, z_lap).union(box(lap_x1 + gap, z_lap - _big))
            .union(box(_big / 2, z_top + rail_h + 1)).translate((0, 0, -rib_out_h)))


split_tube = body.intersect(_tube_side(0))
split_rev_tube = body_rev.intersect(_tube_side(0))
split_win = body.cut(_tube_side(fit_clearance))
# Frame: butt cut at the lap start, the loose washer stays with the window half
_frame_cut = cq.Workplane("XY").box(_big, _big, _big, centered=(False, True, True)).translate((lap_x0 - _big, 0, 0))
frame_split_tube = frame.intersect(_frame_cut)
frame_split_win = frame.cut(_frame_cut)

# Nominal size: <name>.stl + <name>.step. For printing: print_<name>.stl, the
# nominal mesh scaled up for shrinkage (scaling the B-rep first gave a
# non-watertight mesh).
import numpy as np
import trimesh

scale = 1 / (1 - shrinkage)
for part, name in ((body, "zaslonka"), (body_rev, "zaslonka_rev"), (frame, "zaslonka_frame"), (shutter, "zaslonka_shutter"),
                   (clamp, "zaslonka_clamp"),
                   (split_tube, "zaslonka_split_tube"), (split_rev_tube, "zaslonka_rev_split_tube"),
                   (split_win, "zaslonka_split_win"),
                   (frame_split_tube, "zaslonka_frame_split_tube"), (frame_split_win, "zaslonka_frame_split_win")):
    cq.exporters.export(part, f"{name}.stl", tolerance=0.01, angularTolerance=0.1)
    cq.exporters.export(part, f"{name}.step")
    mesh = trimesh.load_mesh(f"{name}.stl")
    mesh.apply_scale(scale)
    # A sliver triangle can turn collinear after float32 rounding and open the
    # mesh: collapse its shortest edge (moves a vertex by < 0.01 mm)
    mesh.vertices = mesh.vertices.astype(np.float32).astype(float)    # STL precision
    for face in mesh.faces[~mesh.nondegenerate_faces()]:
        pts = mesh.vertices[face]
        k = min(range(3), key=lambda n: np.linalg.norm(pts[n] - pts[(n + 1) % 3]))
        mesh.vertices[face[k]] = pts[(k + 1) % 3]
    mesh.merge_vertices()
    mesh.update_faces(mesh.nondegenerate_faces())
    mesh.export(f"print_{name}.stl")

from mating import check_mating
# Closed position; rails must hold the shutter across (Y) and against lifting (Z)
check_mating(result, shutter.translate((rail_x0 + fit_clearance, win_cy, z_top)),
             clearance=fit_clearance, axes=("y", "z"))
bb = body.val().BoundingBox()
print(f"Exported: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm; "
      f"print_* x{scale:.4f}: {bb.xlen * scale:.1f} x {bb.ylen * scale:.1f} x {bb.zlen * scale:.1f} mm")
