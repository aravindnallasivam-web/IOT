"""Magnet case + lid for beside the main case. Height with lid = main case height - 10.3 mm,
so the two tops are level when the main case sits 10.3 mm lower. The magnet lies flat.
Print the case open side up and the lid with its flat face on the bed. No supports.
Run:  pip install manifold3d trimesh ; python door_sensor_magnet8_case.py      All dimensions in mm."""
import numpy as np, trimesh
from manifold3d import Manifold, CrossSection, JoinType

MAG_L, MAG_W, MAG_T = 27.6, 8.0, 8.8      # magnet lying flat: length, width, thickness
CASE_H, STEP = 25.6 + 2.0, 10.3           # main case on its 2 mm stand plate; how much lower the main case side sits
HEIGHT = CASE_H - STEP                     # 15.3 with the lid on
LID_T, FLOOR, SIDE, END = 1.6, 4.4, 1.2, 1.6
GAP, R, CRUSH = 0.2, 2.0, 0.25

slot_l, slot_w = MAG_L + 2 * GAP, MAG_W + 2 * GAP
L, W = slot_l + 2 * END, slot_w + 2 * SIDE
body_h = HEIGHT - LID_T
plug_h = body_h - FLOOR - MAG_T - 0.2      # the lid's plug fills the space above the magnet

def box(x, y, z, sx, sy, sz):
    return Manifold.cube([sx, sy, sz]).translate([x, y, z])
def rounded(l, w, h):
    return CrossSection.square([l - 2 * R, w - 2 * R]).translate([R, R]).offset(R, JoinType.Round, 2.0, 48).extrude(h)

case = rounded(L, W, body_h) - box(END, SIDE, FLOOR, slot_l, slot_w, body_h)
case -= box(L / 2 - 4, -1, body_h - 1.0, 8, SIDE + 1.5, 2)                 # thumbnail notch to lift the lid
# lid, modelled as printed: plate on the bed, plug pointing up
lid = rounded(L, W, LID_T)
plug = box(END + 0.15, SIDE + 0.15, LID_T, slot_l - 0.3, slot_w - 0.3, plug_h)
plug -= box(END + 2.0, SIDE + 2.0, LID_T, slot_l - 4.0, slot_w - 4.0, plug_h + 1)   # hollow, so the rim can give
for x in (END + 5, L / 2, L - END - 5):
    for y in (SIDE + 0.15, W - SIDE - 0.15):
        plug += Manifold.cylinder(plug_h, CRUSH + 0.15, CRUSH + 0.15, 16).translate([x, y, LID_T])
lid += plug

# logo and a small direction arrow engraved in the outside face of the lid.
# The arrow sits at the top-left edge, like the arrow on the main case lid, and points at the long
# side that must face the switch (the main case / switch box).
LOGO_H, LABEL_DEPTH = 8.0, 0.5
def rect(w, h, cu, cv):
    return CrossSection.square([w, h]).translate([cu - w / 2, cv - h / 2])
d = rect(6.4, 1.1, -1.2, 0.55) + rect(1.3, 7.6, -2.6, 4.6)                # desk lamp: base and upright
d += rect(5.0, 1.3, 2.3, 0).rotate(20).translate([-2.8, 7.9])             # arm
d += (rect(1.8, 0.5, 2.6, 9.6) + rect(5.2, 0.5, 2.6, 7.0)).hull()         # shade
for du, ang in ((-1.7, 14), (0, 0), (1.7, -14)):                          # light
    d += rect(0.9, 1.6, 0, 0).rotate(ang).translate([2.6 + du, 5.2])
bx0, by0, bx1, by1 = d.bounds()
k = LOGO_H / (by1 - by0)
art = d.translate([-(bx0 + bx1) / 2, -(by0 + by1) / 2]).scale([k, k]).translate([L / 2, W / 2])
ARROW_W, ARROW_H, ARROW_U = 3.0, 1.8, 5.5
art += CrossSection([np.array([[ARROW_U - ARROW_W / 2, W - 1.0 - ARROW_H], [ARROW_U + ARROW_W / 2, W - 1.0 - ARROW_H], [ARROW_U, W - 1.0]])])
# the outside face is seen from below on the print bed, so the artwork is flipped across the lid to read correctly
art = art.mirror([0, 1]).translate([0, W])
lid -= art.extrude(LABEL_DEPTH + 1).translate([0, 0, -1])
print("logo", round((bx1 - bx0) * k, 1), "x", LOGO_H, "mm")

def mesh(m):
    mm = m.to_mesh(); return trimesh.Trimesh(np.asarray(mm.vert_properties)[:, :3], np.asarray(mm.tri_verts))
if __name__ == "__main__":
    magnet = box(END + GAP, SIDE + GAP, FLOOR, MAG_L, MAG_W, MAG_T)
    lid_on = lid.rotate([180, 0, 0]).translate([0, W, HEIGHT])
    print("size", round(L, 1), round(W, 1), HEIGHT, "| magnet", FLOOR, "to", FLOOR + MAG_T, "| plug", round(plug_h, 2))
    print("magnet vs case", round((magnet ^ case).volume(), 3), "magnet vs lid", round((magnet ^ lid_on).volume(), 3), "lid vs case (ribs)", round((lid_on ^ case).volume(), 3))
    for n, m in (("case", case), ("lid", lid)):
        t = mesh(m); t.export(f"door_sensor_magnet8_case_stand_{n}.stl".replace("stand_case", "stand")); print(n, t.is_watertight, t.body_count, t.extents.round(1))
