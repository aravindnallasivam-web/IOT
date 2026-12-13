"""LAMPLAB universal cable clip: tape-on hook clip for 2-core alarm cable.

One size holds round cable from about 2.5 to 4.5 mm, and flat twin cable up to 8 x 4.5 mm.
The cable goes in from the side under a springy arm, so the exact cable size does not matter.
Printed lying on its side: layers run along the arm, so the arm bends without snapping.
"""
import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold

BASE_T = 1.6       # tape pad thickness
PAD_EXTRA = 4.5    # extra tape pad on the closed side
SIDE_WALL = 1.8    # closed side wall (the hinge of the arm)
CAV_W = 8.5        # cavity width
CAV_H = 4.6        # cavity height
ARM_T = 1.0        # springy top arm thickness
TIP_W = 1.4        # width of the hanging tip
GAP = 1.8          # entry gap under the tip (cable squeezes through)
CLIP_LEN = 8.0     # length along the cable = print height
R = 1.6            # outer corner radius

W_OUT = SIDE_WALL + CAV_W + TIP_W
H_OUT = BASE_T + CAV_H + ARM_T


def profile():
    body = CrossSection.batch_hull([
        CrossSection.square([W_OUT, H_OUT - R]),
        CrossSection.circle(R, 48).translate([R, H_OUT - R]),
        CrossSection.circle(R, 48).translate([W_OUT - R, H_OUT - R]),
    ])
    pad = CrossSection.square([W_OUT + PAD_EXTRA, BASE_T]).translate([-PAD_EXTRA, 0])
    cavity = CrossSection.square([CAV_W, CAV_H]).translate([SIDE_WALL, BASE_T])
    # round the inside corner at the hinge so stress does not concentrate there
    entry = CrossSection.square([TIP_W + 1, GAP]).translate([SIDE_WALL + CAV_W - 0.01, BASE_T])
    x1 = W_OUT
    lead = CrossSection([[(x1 - TIP_W, BASE_T + GAP - 0.01), (x1 + 0.1, BASE_T + GAP - 0.01),
                          (x1 + 0.1, BASE_T + GAP + 1.6)]])
    return (body + pad) - cavity - entry - lead


def clip():
    return Manifold.extrude(profile(), CLIP_LEN)


def to_mesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3],
                           faces=np.asarray(mesh.tri_verts), process=True)


if __name__ == "__main__":
    one = clip()
    tm = to_mesh(one)
    assert tm.is_watertight
    tm.export("cable_clip_universal.stl")
    print("one clip:", tm.extents.round(1), f"{tm.volume * 1.27 / 1000:.2f} g PETG")
    plate = None
    for i in range(12):
        p = one.translate([(i % 4) * (W_OUT + PAD_EXTRA + 4), (i // 4) * (H_OUT + 4), 0])
        plate = p if plate is None else plate + p
    pm = to_mesh(plate)
    pm.export("cable_clip_universal_x12.stl")
    print("plate of 12:", pm.extents.round(1), f"{pm.volume * 1.27 / 1000:.1f} g PETG")
