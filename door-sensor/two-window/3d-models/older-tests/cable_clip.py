"""LAMPLAB cable clip: tape-on snap clip for the reed switch cable.

Printed lying on its side, so the layers run all the way around the C shape.
That is what makes it strong: the springy part bends along the layers, not across them.
"""
import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold

BASE_W = 14.0      # tape pad width (across the cable)
BASE_T = 1.6       # tape pad thickness
CLIP_LEN = 8.0     # length along the cable (this is the print height)
WALL = 1.4         # thickness of the C ring
FIT = -0.1         # ring is slightly smaller than the cable, so it squeezes and grips
MOUTH = 0.72       # mouth opening as a fraction of cable diameter
SIZES = [2.5, 3.0, 3.5, 4.0, 4.5, 5.0]   # cable outer diameters, mm


def profile(cable_d):
    r_in = (cable_d + FIT) / 2
    r_out = r_in + WALL
    cy = BASE_T + r_in
    g = MOUTH * cable_d
    base = CrossSection.square([BASE_W, BASE_T]).translate([-BASE_W / 2, 0])
    # widen the foot under the ring so the ring grows out of the pad smoothly
    foot = CrossSection.square([2 * r_out, cy]).translate([-r_out, 0])
    ring = CrossSection.circle(r_out, 96).translate([0, cy])
    hole = CrossSection.circle(r_in, 96).translate([0, cy])
    slot = CrossSection.square([g, r_out + 2]).translate([-g / 2, cy])
    top = cy + r_out + 0.2
    lead = CrossSection([[(-g / 2 - 1.0, top), (-g / 2, cy + r_in * 0.75),
                          (g / 2, cy + r_in * 0.75), (g / 2 + 1.0, top)]])
    return (base + foot + ring) - hole - slot - lead


def clip(cable_d):
    return Manifold.extrude(profile(cable_d), CLIP_LEN)


def to_mesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3],
                           faces=np.asarray(mesh.tri_verts), process=True)


if __name__ == "__main__":
    parts = []
    for i, d in enumerate(SIZES):
        c = clip(d)
        tm = to_mesh(c)
        assert tm.is_watertight
        tm.export(f"cable_clip_{d:.1f}mm.stl")
        parts.append(c.translate([i * (BASE_W + 4), 0, 0]))
        print(f"{d:.1f} mm: {tm.extents.round(1)}  {tm.volume * 1.27 / 1000:.2f} g PETG")
    strip = parts[0]
    for p in parts[1:]:
        strip = strip + p
    to_mesh(strip).export("cable_clip_test_set.stl")
    print("test set:", to_mesh(strip).extents.round(1))
