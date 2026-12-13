"""LAMPLAB door sensor lid clip: a separate band that clips over the closed case and locks the lid on.

It goes over the lid, down both sides, and two hooks catch under the bottom edges of the base.
Printed lying on its side, so the layers run all the way round the band: the arms bend like a spring
and do not snap the way the earlier upright clips did. No change to the case is needed.
"""
import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold

CASE_W = 26.0      # closed case width
CASE_H = 25.6      # closed case height (base + lid)
SQUEEZE = 0.2      # the clip is this much smaller than the case, so it clamps
T = 2.0            # band thickness
REACH = 1.5        # how far each hook reaches under the base
HOOK_DROP = 2.2    # height of the hook's sloped lead-in
BAND = 8.0         # width of the band along the case = print height
R = 1.5            # outer corner radius at the top

W = CASE_W - SQUEEZE
H = CASE_H - SQUEEZE


def profile():
    top = CrossSection.batch_hull([
        CrossSection.circle(R, 48).translate([-T + R, H + T - R]),
        CrossSection.circle(R, 48).translate([W + T - R, H + T - R]),
        CrossSection.square([W + 2 * T, 0.01]).translate([-T, H]),
    ])
    left = CrossSection.square([T, H + HOOK_DROP + 0.01]).translate([-T, -HOOK_DROP])
    right = CrossSection.square([T, H + HOOK_DROP + 0.01]).translate([W, -HOOK_DROP])
    hook_l = CrossSection([[(0, 0), (REACH, 0), (0, -HOOK_DROP)]])
    hook_r = CrossSection([[(W, 0), (W, -HOOK_DROP), (W - REACH, 0)]])
    return top + left + right + hook_l + hook_r


def to_mesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3],
                           faces=np.asarray(mesh.tri_verts), process=True)


if __name__ == "__main__":
    clip = Manifold.extrude(profile(), BAND)
    tm = to_mesh(clip)
    assert tm.is_watertight
    tm.export("door_sensor_lid_clip.stl")
    print("clip:", tm.extents.round(1), f"{tm.volume * 1.27 / 1000:.2f} g PETG")
