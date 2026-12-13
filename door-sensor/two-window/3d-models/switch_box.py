"""LAMPLAB remote reed-switch box: holds the second window's reed switch at the end of the cable.

The reed switch (27.2 x 9 x 8.6 mm) sits against one long wall, the sensing side. The flat cable
(5.5 x 3.3 mm) leaves through a notch in one end and is clamped by the lid, so a tug on the cable
does not reach the solder joints. Tape mount, no screws. Prints open side up, lid flat, no supports.
"""
import numpy as np, trimesh
from manifold3d import Manifold, CrossSection

SENS_L, SENS_W, SENS_T = 27.6, 9.0, 8.8     # reed switch, lying flat
CABLE_W, CABLE_T = 5.5, 3.3                 # flat 2-core cable
JOINT_ROOM = 18.0                           # space behind the switch for the two solder joints and heat shrink
WALL, FLOOR, LID_T = 1.6, 13.0, 1.6
FIT = 0.4                                   # play around the switch
PLUG_H, PLUG_GAP, CRUSH = 2.2, 0.15, 0.25   # lid plug depth, clearance, crush-rib size
R = 2.0                                     # outer corner radius

IN_L = SENS_L + FIT + JOINT_ROOM
IN_W = SENS_W + FIT
IN_H = SENS_T + PLUG_H + 0.3                 # the lid's plug sits above the switch, so the box is that much taller
OUT_L, OUT_W, OUT_H = IN_L + 2 * WALL, IN_W + 2 * WALL, FLOOR + IN_H

def box(x, y, z, l, w, h): return Manifold.cube([l, w, h]).translate([x, y, z])
def rounded(l, w, h, r):
    cs = CrossSection.batch_hull([CrossSection.circle(r, 32).translate([x, y]) for x in (r, l - r) for y in (r, w - r)])
    return Manifold.extrude(cs, h)
def to_mesh(m):
    q = m.to_mesh(); return trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=True)

# ---- base ----
base = rounded(OUT_L, OUT_W, OUT_H, R) - box(WALL, WALL, FLOOR, IN_L, IN_W, IN_H + 1)
# low stop behind the switch, with a gap in the middle for its two wires
sx = WALL + SENS_L + FIT
base += box(sx, WALL, FLOOR, 1.2, 2.6, 3.5) + box(sx, WALL + IN_W - 2.6, FLOOR, 1.2, 2.6, 3.5)
# connector pocket at the joint end (same 2-pin connector as the main case: 7.5 wide x 5.6 thick x 7 long).
# It drops in from above and is trapped by the lid. Its mating face is at the end of the box, behind a small sill,
# so the cable plugs straight in.
CONN_W, CONN_T, CONN_L = 7.5, 5.6, 7.0
CN_FIT, CN_SILL = 0.2, 0.5
pw = CONN_W + CN_FIT
cn_y0 = OUT_W / 2 - pw / 2
cn_x1 = OUT_L - 0.6                                # connector's front face, set back behind the sill
cn_x0 = cn_x1 - CONN_L - 0.1                       # its back face
cn_z0 = OUT_H - CONN_T - 1.0                       # pocket floor
xb = cn_x0 - 1.5                                   # back-stop block starts here
ny = cn_y0
base += box(xb, WALL, FLOOR, OUT_L - WALL - xb, IN_W, OUT_H - 0.15 - FLOOR)
base -= box(cn_x0, cn_y0, cn_z0, cn_x1 - cn_x0, pw, OUT_H)                       # the pocket, open at the top
base -= box(cn_x1 - 0.01, cn_y0, cn_z0 + CN_SILL, 3, pw, OUT_H)                  # mouth, above the sill
base -= box(xb - 0.5, OUT_W / 2 - 2.2, cn_z0 + 1.0, cn_x0 - xb + 0.6, 4.4, OUT_H)   # notch for the two wires
# small groove on the outside of the sensing wall, so you can see which side faces the magnet
base -= box(WALL + SENS_L / 2 - 1.0, -0.5, OUT_H - 4.0, 2.0, 0.5 + 0.5, 5.0)

# ---- lid: flat plate with a plug that pushes into the box ----
lid = rounded(OUT_L, OUT_W, LID_T, R)
plug = box(WALL + PLUG_GAP, WALL + PLUG_GAP, LID_T, IN_L - 2 * PLUG_GAP, IN_W - 2 * PLUG_GAP, PLUG_H)
plug -= box(WALL + 2.0, WALL + 1.6, LID_T, IN_L - 4.0, IN_W - 3.2, PLUG_H + 1)          # hollow, so the rim can give a little
# crush ribs on the long sides of the plug for a firm push fit
for x in (WALL + 6, WALL + IN_L / 2, WALL + IN_L - 6):
    for y in (WALL + PLUG_GAP, WALL + IN_W - PLUG_GAP):
        plug += Manifold.cylinder(PLUG_H, CRUSH + PLUG_GAP, CRUSH + PLUG_GAP, 16).translate([x, y, LID_T])
# clear the plug where the cable passes (the lid is flipped, so y mirrors; the notch is centred so it stays put)
plug -= box(xb - 0.3, -1, LID_T, OUT_L, OUT_W + 2, PLUG_H + 1)          # no plug over the connector block
lid += plug
# pad that clamps the connector down
lid += box(cn_x0 + 0.3, cn_y0 + 0.3, LID_T, CONN_L - 0.6, pw - 0.6, OUT_H - (cn_z0 + CONN_T))
# pad that holds the switch down
lid += box(WALL + 4, OUT_W / 2 - 2.5, LID_T, SENS_L - 8, 5.0, IN_H - SENS_T - 0.1)
# matching mark on the lid edge above the sensing wall (lid flips over, so it is at the far y edge here)
lid -= box(WALL + SENS_L / 2 - 1.0, OUT_W - 0.6, -0.5, 2.0, 1.2, LID_T + 1)

if __name__ == "__main__":
    for name, m in (("base", base), ("lid", lid)):
        t = to_mesh(m); t.export(f"door_sensor_switch_box_plug_{name}.stl")
        print(name, t.extents.round(1), "watertight", t.is_watertight, "bodies", len(t.split(only_watertight=False)), f"{t.volume*1.24/1000:.1f} g")
