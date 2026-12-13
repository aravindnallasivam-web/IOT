"""Slim wall stand for the 26 mm door sensor case. It adds nothing to the width: the stand is a flat
back plate with a dovetail rail, and the case has a matching slot in its underside.
Fix the stand to the frame with two screws (or tape), then slide the case down onto the rail from
above until it rests on the stop. Lift it off to charge.
Print with the back plate flat on the bed, rail facing up, no supports.
Run:  pip install manifold3d trimesh ; python door_sensor_stand.py      All dimensions in mm."""
import numpy as np, trimesh
from manifold3d import Manifold

WIDTH = 26.0                       # same as the case, so the total width stays 26 mm
LENGTH = 80.0                      # the case's USB end sticks out above the stand
PLATE_T = 2.0
RAIL_L, RAIL_H = 70.0, 1.05        # dovetail rail: length and height
RAIL_W0, RAIL_W1 = 3.0, 5.0        # rail width at the plate and at its top (slot in the case is 3.5 / 5.5)
STOP_T, STOP_H = 2.0, 8.0          # stop at the bottom that the case rests on
SCREWS = False                     # True adds two countersunk screw holes; False = plain plate, fix it with tape
SCREW_D, SCREW_HEAD_D = 4.0, 8.0

def box(x, y, z, sx, sy, sz):
    return Manifold.cube([sx, sy, sz]).translate([x, y, z])

c = WIDTH / 2
stand = box(0, 0, 0, LENGTH, WIDTH, PLATE_T)
stand += box(0, 0, 0, STOP_T, WIDTH, PLATE_T + STOP_H)
stand += (box(STOP_T, c - RAIL_W0 / 2, PLATE_T - 0.05, RAIL_L, RAIL_W0, 0.05)
          + box(STOP_T, c - RAIL_W1 / 2, PLATE_T + RAIL_H - 0.05, RAIL_L - 1.5, RAIL_W1, 0.05)).hull()
for x, y in (((26, 6.0), (60, WIDTH - 6.0)) if SCREWS else ()):        # countersunk screw holes, either side of the rail
    stand -= Manifold.cylinder(PLATE_T + 2, SCREW_D / 2, SCREW_D / 2, 48).translate([x, y, -1])
    stand -= Manifold.cylinder(PLATE_T * 0.7, SCREW_D / 2, SCREW_HEAD_D / 2, 48).translate([x, y, PLATE_T * 0.3 + 0.01])

m = stand.to_mesh()
t = trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts))
t.export("door_sensor_stand.stl")
print("watertight:", t.is_watertight, "size:", np.round(t.extents, 1), "plastic g:", round(t.volume / 1000 * 1.24, 1))
