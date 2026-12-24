#!/usr/bin/env python3
"""Split the 282 mm ventilated edge in two for a Prusa MK3S (250x210 bed).

Cut in the solid band between the end flange (y<14) and the hex grid (y>30),
with a dovetail running along Z. Needs: pip install trimesh manifold3d shapely
"""
from pathlib import Path
import numpy as np
import trimesh
from shapely.geometry import Polygon

CUT = 25.0            # shoulder plane (mm along Y)
LENGTH = 8.0          # tail length, towards the flange
NECK, HEAD = 9.5, 15.0
CLEARANCE = 0.10      # per flank; raise if the joint is too tight
TIP_GAP = 0.25        # so that the shoulders close before the tail bottoms out
FOOT = 0.4            # chamfer on the tail's first layers (elephant's foot)
BED = (250, 210)

here = Path(__file__).resolve().parent
mesh = trimesh.load(here / "Ventilated+Horizontal+Edge.stl")
cx = 30.55            # centre of the 18 mm wide, 13 mm high central block


def tail(clear, tip, z0=-1.0, z1=50.0):
    """Dovetail prism, overlapping the long part by 1 mm past the shoulder."""
    slope = (HEAD - NECK) / 2 / LENGTH
    off = clear * np.hypot(1, slope)
    n, h = NECK / 2 - off, HEAD / 2 - off - slope * tip
    y = CUT - LENGTH + tip
    p = Polygon([(cx - n, CUT + 1), (cx - n, CUT), (cx - h, y),
                 (cx + h, y), (cx + n, CUT), (cx + n, CUT + 1)])
    m = trimesh.creation.extrude_polygon(p, z1 - z0)
    m.apply_translation([0, 0, z0])
    return m


def box(y0, y1):
    return trimesh.creation.box(bounds=[[-10, y0, -10], [80, y1, 60]])


# Tail: full section above FOOT, tapering in by FOOT at z=0
upper = tail(CLEARANCE, TIP_GAP, z0=FOOT)
low = [tail(CLEARANCE + FOOT, TIP_GAP + FOOT, 0, 0.001), tail(CLEARANCE, TIP_GAP, FOOT, FOOT + 0.001)]
foot = trimesh.convex.convex_hull(np.vstack([
    v.vertices[v.vertices[:, 1] <= CUT + 1e-6] for v in low]))
tail_solid = trimesh.boolean.union([upper, foot])

long_part = trimesh.boolean.intersection(
    [mesh, trimesh.boolean.union([box(CUT, 400), tail_solid])])
short_part = trimesh.boolean.difference(
    [trimesh.boolean.intersection([mesh, box(-10, CUT)]), tail(0, 0)])

if __name__ == "__main__":
    # Turn the long part so that it fits diagonally, with the largest margin
    def margin(a):
        r = np.radians(a)
        v = long_part.vertices[:, :2] @ np.array([[np.cos(r), np.sin(r)], [-np.sin(r), np.cos(r)]])
        return min((np.array(BED) - np.ptp(v, axis=0)) / 2)
    angle = max(np.arange(0, 180, 0.25), key=margin)
    print(f"long part: rotated {angle} deg, {margin(angle):.1f} mm margin to the bed edge")
    for name, part, a in (("long", long_part, angle), ("short", short_part, 0)):
        p = part.copy()
        p.apply_transform(trimesh.transformations.rotation_matrix(np.radians(a), [0, 0, 1]))
        lo, hi = p.bounds
        p.apply_translation([BED[0] / 2 - (lo[0] + hi[0]) / 2, BED[1] / 2 - (lo[1] + hi[1]) / 2, -lo[2]])
        print(name, p.extents.round(2), "watertight", p.is_watertight, "bodies", p.body_count)
        p.export(here / f"Ventilated+Horizontal+Edge-{name}.stl")
