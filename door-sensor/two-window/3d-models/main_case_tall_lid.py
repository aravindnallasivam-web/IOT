"""Door sensor enclosure, stacked rack layout. No tape or glue: everything locks in the print.
Front of the case is a two-level rack: ESP32-C3 Super Mini below, TP4056 (USB-C) above.
Both boards slide into slots from the battery side, a small "gate" drops in behind them,
and the 18650 holder clicks in behind the gate (fixed tabs at its front, snap clip at its back).
The MC-38 sensor lies on a third level of the rack, above the TP4056, held down by the lid.
Parts: base, lid, gate.   Run:  pip install manifold3d trimesh ; python door_sensor_rack.py
All dimensions in mm. MEASURE YOUR PARTS and adjust the values below."""
import numpy as np, trimesh
from manifold3d import Manifold

# ---- parts (measure yours) ----
HOLDER_L, HOLDER_W = 77.0, 21.0                   # 18650 single-cell holder footprint
HOLDER_H = 20.0                                   # height to the TOP OF THE CELL when fitted
HOLDER_END_H = 14.9                               # height of the holder's plastic END WALLS
TP_L, TP_W, TP_T = 26.0, 17.2, 0.8                # TP4056 module: length, width, board thickness
TP_EDGE = 1.8                                     # tallest thing on the charger's long edge (board + LED); its slot must clear this
USB_SOCKET_H = 3.2                                # height of the charger's USB-C socket above its board
ESP_L, ESP_W, ESP_T = 24.0, 18.0, 0.8             # ESP32-C3 Super Mini: length, width, board thickness
USB_W, USB_H = 9.5, 3.5                           # USB-C opening through the wall, snug round the metal socket
PLUG_W, PLUG_H, PLUG_D = 13.0, 7.5, 0.6           # recess on the outside for the cable's plastic plug body: width, height, depth
SENS_L, SENS_W, SENS_T = 27.2, 9.0, 8.6           # MC-38 sensor, lying flat: length, width (re-measured: 9 mm), thickness
# ---- rack ----
ESP_Z, TP_Z = 1.5, 7.0                            # height of each board's underside above the floor
SHELF_T = 1.2                                     # sensor shelf thickness
SHELF_Z = TP_Z + TP_T + USB_SOCKET_H + 0.3        # shelf underside sits just above the USB-C socket, which holds the charger down
GRIP = 0.8                                        # how far the slots reach over each board edge
SLOT_FIT = 0.35                                   # slot height = board thickness + this
RACK_GRIP_L = 8.0                                 # length of the slotted pillars
GATE_T = 3.0                                      # thickness of the drop-in gate
# ---- case ----
WALL, FLOOR = 1.2, 2.0                            # slim walls for a 26 mm wide case; thicker floor for the stand's rail slot
LID_T, LIP_H, LIP_T = 1.6, 5.0, 0.8
FIT = 0.1                                         # lid looseness, raise if too tight
PART_GAP = 0.3                                    # clearance round the holder
HEADROOM = 2.0                                    # space above the cell
# ---- locks ----
POCKET_H = 6.0                                    # height of the rails round the holder
PRESS_GAP = 0.3                                   # gap between lid ribs and cell
SNAP_R, SNAP_L, SNAP_Z = 0.4, 40.0, 3.2           # lid snap ridge
CLIP_W, CLIP_T, CLIP_FLEX = 8.0, 1.2, 1.4         # holder snap clip: width, thickness, room to flex
CLIP_HOOK, TAB_REACH, TAB_L = 1.2, 1.5, 5.0       # reach of the clip hook / fixed tabs, tab length

LIP_CLEAR = FIT + LIP_T + 0.1
WIRE_ROOM = 0.0                                   # extra width on the left side: a channel for wires along the case
IN_W = HOLDER_W + 2 * PART_GAP + 2 * LIP_CLEAR + WIRE_ROOM
IN_H = HOLDER_H + HEADROOM
rack_rear = WALL + TP_L + 0.3                     # rear edge of both boards
gate_x = rack_rear + 0.2
hold_x0 = gate_x + GATE_T + 0.2                   # holder starts here
hold_x1 = hold_x0 + HOLDER_L
clip_x = hold_x1 + PART_GAP                       # snap clip sits behind the holder
IN_L = clip_x + CLIP_T + CLIP_FLEX - WALL
OUT_L, OUT_W, OUT_H = IN_L + 2 * WALL, IN_W + 2 * WALL, IN_H + FLOOR
cy = WALL + (IN_W - WIRE_ROOM) / 2                # centre line of the boards and battery (not of the case)
top = FLOOR + HOLDER_END_H + 0.2                  # just above the holder end walls

def box(x, y, z, sx, sy, sz):
    return Manifold.cube([sx, sy, sz]).translate([x, y, z])
def cyl_x(x, y, z, d, length):
    return Manifold.cylinder(length, d / 2, d / 2, 48).rotate([0, 90, 0]).translate([x, y, z])
def cyl_y(x, y, z, d, length):
    return Manifold.cylinder(length, d / 2, d / 2, 48).rotate([-90, 0, 0]).translate([x, y, z])
def mirror_y(m):                                  # copy to the other long side of the case
    return m + m.mirror([0, 1, 0]).translate([0, OUT_W, 0])
def mirror_c(m):                                  # copy to the other side of the boards/battery centre line
    return m + m.mirror([0, 1, 0]).translate([0, 2 * cy, 0])

snap_x = hold_x0 + HOLDER_L / 2 - SNAP_L / 2

# ---- base ----
base = box(0, 0, 0, OUT_L, OUT_W, OUT_H) - box(WALL, WALL, FLOOR, IN_L, IN_W, IN_H + 1)

# rack pillars with two slots each (lower = ESP32, upper = TP4056)
px = rack_rear - ESP_L                            # pillars start at the ESP32's front edge
esp_lip = FLOOR + ESP_Z + ESP_T + SLOT_FIT + 1.2
tp_lip = FLOOR + TP_Z + TP_EDGE + 0.3 + 1.2
def pillar(tp_slot_h):                             # one pillar on the y = WALL side, with a given charger slot height
    p = box(px, WALL, FLOOR, RACK_GRIP_L, cy - ESP_W / 2 + GRIP - WALL, esp_lip - FLOOR)
    p += box(px, WALL, esp_lip, RACK_GRIP_L, cy - TP_W / 2 + GRIP - WALL, FLOOR + SHELF_Z - esp_lip)
    p -= box(px - 1, cy - ESP_W / 2 - 0.25, FLOOR + ESP_Z, RACK_GRIP_L + 2, 5, ESP_T + SLOT_FIT)
    p -= box(px - 1, cy - TP_W / 2 - 0.25, FLOOR + TP_Z, RACK_GRIP_L + 2, 5, tp_slot_h)
    return p
# The charger's LED edge needs a tall slot; the other edge gets a tight slot that grips the bare board.
# "Right" means the right-hand side when the USB-C opening faces you and the open top is up.
LED_SIDE = "right"
tall, tight = pillar(TP_EDGE + 0.3), pillar(TP_T + SLOT_FIT)
right_p, left_p = (tall, tight) if LED_SIDE == "right" else (tight, tall)
base += right_p + left_p.mirror([0, 1, 0]).translate([0, 2 * cy, 0])
# front stop for the ESP32 (it is shorter than the TP4056) and a rear rest under it
base += box(WALL, cy - 6, FLOOR, px - 0.2 - WALL, 12, ESP_Z + ESP_T + 1.5)
base += box(rack_rear - 9, cy - 2.5, FLOOR, 4, 5, ESP_Z)

# battery pocket: side rails (also guide the gate), solid back stops, wire channel at the back
rail = box(rack_rear, WALL, FLOOR, hold_x1 + PART_GAP - rack_rear, LIP_CLEAR, POCKET_H)
base += mirror_c(rail)                            # the left rail stands free, with the wire channel behind it
back_l = WALL + IN_L - clip_x
# (clip moved to the other side of centre: the holder's wire comes out where the clip used to be)
base += box(clip_x, WALL, FLOOR, back_l, cy - CLIP_W - 2 - WALL, POCKET_H)
base += box(clip_x, cy + 5, FLOOR, back_l, WALL + IN_W - (cy + 5), POCKET_H)
# holder lock, front: two fixed tabs the holder slides under
tab = box(hold_x0 + 1, WALL, FLOOR, TAB_L, LIP_CLEAR, top + 1.2 - FLOOR)
tab += (box(hold_x0 + 1, WALL + LIP_CLEAR - 0.1, top, TAB_L, 0.1, 1.2)
        + box(hold_x0 + 1, WALL + LIP_CLEAR, top + 0.9, TAB_L, PART_GAP + TAB_REACH, 0.3)).hull()
base += mirror_c(tab)
# tie the free-standing left tab to the wall near its top; the wire channel stays open underneath
if WIRE_ROOM > 0.5:
    base += box(hold_x0 + 1, 2 * cy - WALL - 0.1, top - 2.0, TAB_L, WIRE_ROOM + 0.2, 3.2)
# holder lock, back: a springy clip that snaps over the holder's end wall (off-centre to clear the wire)
clip_y = cy - 1.5 - CLIP_W
base += box(clip_x, clip_y, FLOOR, CLIP_T, CLIP_W, top + 1.5 - FLOOR)
base += (box(clip_x, clip_y, top, CLIP_T, CLIP_W, 1.5)
         + box(clip_x - PART_GAP - CLIP_HOOK, clip_y, top, CLIP_HOOK + PART_GAP, CLIP_W, 0.3)).hull()

# USB-C opening in the front wall, lined up with the TP4056 on the upper level
usb_c = FLOOR + TP_Z + TP_T + USB_SOCKET_H / 2    # centre height of the socket
base -= box(-1, cy - USB_W / 2, usb_c - USB_H / 2, WALL + 2, USB_W, USB_H)
base -= box(-1, cy - PLUG_W / 2, usb_c - PLUG_H / 2, PLUG_D + 1, PLUG_W, PLUG_H)
# third level: a shelf for the MC-38, made of two bridges, with curbs so it cannot slide
shelf = FLOOR + SHELF_Z
sens_z = shelf + SHELF_T                          # underside of the sensor
# sensor sits against the LEFT long wall (left = USB-C end facing you, lid on top), which is the high-y wall
sx0 = WALL + LIP_CLEAR + 0.2
sy0 = WALL + IN_W - LIP_CLEAR - 0.2 - (SENS_W + 0.4)
sx1, sy1 = sx0 + SENS_L + 0.4, sy0 + SENS_W + 0.4
# Only the front strip is part of the base. The rear strip got in the way when sliding the boards in,
# so the back of the sensor now rests on a ledge on the gate, which goes in after the boards.
base += box(px, WALL, shelf, RACK_GRIP_L, IN_W, SHELF_T)
for bx, bl in ((px, RACK_GRIP_L),):
    base += box(bx, sy1 + 0.2, sens_z, bl, WALL + IN_W - sy1 - 0.2, 2.5)   # curb on the wall side
    base += box(bx, sy0 - 1.2, sens_z, bl, 1.2, 3.0)                 # curb on the inner side
# (rear stop removed: the gate leg stops the sensor sliding back)
# dovetail slot in the underside, open at the back end, for the rail on the wall stand
SLOT_L, SLOT_DEPTH = 78.0, 1.3
sc = OUT_W / 2
base -= (box(OUT_L - SLOT_L, sc - 1.75, -0.06, SLOT_L + 1, 3.5, 0.05)
         + box(OUT_L - SLOT_L, sc - 2.75, SLOT_DEPTH - 0.05, SLOT_L + 1, 5.5, 0.05)).hull()
# snap grooves in both long walls for the lid's snap ridges
for y in (WALL, WALL + IN_W):
    base -= cyl_x(snap_x - 1, y, OUT_H - SNAP_Z, 2 * (SNAP_R + 0.15), SNAP_L + 2)
base -= box(OUT_L - 1.0, cy - 6, OUT_H - 1.2, 2, 12, 2)
# grooves for the front snaps: across the front wall and on both sides beside the rack
base -= cyl_y(WALL, cy - 8, OUT_H - SNAP_Z, 2 * (SNAP_R + 0.15), 16)
for y in (WALL, WALL + IN_W):
    base -= cyl_x(WALL + 3, y, OUT_H - SNAP_Z, 2 * (SNAP_R + 0.15), 20)

# ---- gate: drops in behind the boards so they cannot slide back ----
# Upside-down T: a thin bar on the floor and one post in the centre, so both sides stay open for wires.
GATE_POST_W = 5.0                                 # width of the centre post
gate_w = HOLDER_W + 2 * PART_GAP - 0.4
gate_step = SHELF_Z + SHELF_T                      # above this height the post is thinner, leaving room for the sensor
gate = box(0, 0, 0, gate_w, 1.2, GATE_T)
gate += box(gate_w / 2 - GATE_POST_W / 2, 0, 0, GATE_POST_W, gate_step, GATE_T)
# (no post above bench level: the sensor is 27.2 mm long and needs that space; it rests on the ledge and holds the gate down)
# ledge on the boards' side of the gate, level with the bench, for the back of the sensor to rest on,
# with a small curb on the inner side so the sensor cannot slide sideways
LEDGE_REACH = 4.0
g_y0 = cy - gate_w / 2                             # case y of the gate's edge
lx0, lx1 = sy0 - g_y0 + 0.3, sy1 - g_y0
# (the gate is turned round when it goes into the case, so its width runs the opposite way to the case's y)
led0, led1 = sy0 - 1.2 - g_y0, sy1 - 0.3 - g_y0      # ledge span in case y, measured from the gate's edge
gate += box(gate_w - led1, SHELF_Z, GATE_T, led1 - led0, SHELF_T, LEDGE_REACH)
gate += box(gate_w - (led0 + 1.2), SHELF_Z, GATE_T, 1.2, SHELF_T + 3.0, LEDGE_REACH)   # curb on the inner side
# The gate prints with its flat face down. In the case, that flat face goes against the battery
# holder and the stepped face points toward the boards.

# ---- lid (printed flat, lip facing up; flips over onto the base) ----
lid = box(0, 0, 0, OUT_L, OUT_W, LID_T)
LID_FIT = 0.1                                     # gap between the lid's lip and the walls (smaller = tighter lid)
RIDGE_R = 0.6                                     # size of the snap ridge on the lid (bigger = firmer click)
lx, ly = WALL + LID_FIT, WALL + LID_FIT
ll, lw = IN_L - 2 * LID_FIT, IN_W - 2 * LID_FIT
lid += box(lx, ly, LID_T, ll, lw, LIP_H) - box(lx + LIP_T, ly + LIP_T, LID_T - 1, ll - 2 * LIP_T, lw - 2 * LIP_T, LIP_H + 2)
# gaps in the lip for the two fixed tabs and for the snap clip (y is mirrored because the lid flips)
lid -= mirror_y(box(hold_x0 + 0.3, ly - 0.5, LID_T, TAB_L + 1.4, LIP_T + 1, LIP_H + 1))
lid -= box(lx + ll - LIP_T - 1, OUT_W - (clip_y + CLIP_W + 1), LID_T, LIP_T + 2, CLIP_W + 2, LIP_H + 1)
for y in (ly, ly + lw):                            # snap ridges on both long sides of the lip
    lid += cyl_x(snap_x, y, LID_T + SNAP_Z, 2 * RIDGE_R, SNAP_L)
pad_h = IN_H - (SHELF_Z + SHELF_T + SENS_T) - PRESS_GAP           # pad that keeps the sensor down
if pad_h > 0.15:
    lid += box(sx0 + 5, OUT_W - sy1 + 2, LID_T, SENS_L - 10, SENS_W - 4, pad_h)
# crush ribs: thin vertical ribs on the lip that press against the walls, so the ends of the lid grip too
CRUSH_R = 0.3                                      # rib size (bigger = tighter); the lip clearance is LID_FIT
def rib_z(x, y):
    return Manifold.cylinder(LIP_H - 0.8, CRUSH_R, CRUSH_R, 24).translate([x, y, LID_T])
for dy in (-7, 0, 7):
    lid += rib_z(lx, OUT_W / 2 + dy)               # front (USB) end
for dy in (3, 8):
    lid += rib_z(lx + ll, OUT_W / 2 + dy)          # back end, clear of the clip notch
for y in (ly, ly + lw):
    lid += rib_z(WALL + 12, y)                     # both sides near the front
# extra snaps at the front: one across the USB end and one on each side beside the rack
lid += cyl_y(lx, OUT_W - cy - 7, LID_T + SNAP_Z, 2 * RIDGE_R, 14)
for y in (ly, ly + lw):
    lid += cyl_x(WALL + 4, y, LID_T + SNAP_Z, 2 * RIDGE_R, 18)
rib_h = IN_H - HOLDER_H - PRESS_GAP
for fx in (0.25, 0.75):
    lid += box(hold_x0 + HOLDER_L * fx - 1.5, OUT_W - cy - 7, LID_T, 3, 14, rib_h)

# ---- lid latches, solid hook style ----
# The thin loop latches cracked in PLA: a thin upright part that has to bend is the weakest thing a printer
# can make. Here nothing thin bends. Each latch is a short solid block on the lid, 2.2 mm thick with a buttress
# behind it, carrying a small wedge. The long side wall of the base is what springs outward (a tiny amount,
# over its whole height) to let the wedge past, and the wedge then sits in a window in that wall.
LATCH = True
LATCH_W, LATCH_T = 8.0, 2.2                        # block width and thickness
LATCH_D = 4.5                                      # depth of the catch below the rim of the base
LATCH_P, LATCH_RAMP = 0.7, 2.0                     # how far the wedge sticks out, and its lead-in ramp length
LATCH_H = LATCH_D + 0.4 + LATCH_RAMP + 0.3         # block height down into the base
LATCH_X = (hold_x0 + 12.5, hold_x0 + 64.0)         # centres along the case, clear of the tabs and the snap ridges
if LATCH:
    for xc in LATCH_X:
        x0 = xc - LATCH_W / 2
        t = box(x0, ly, LID_T, LATCH_W, LATCH_T, LATCH_H)
        # buttress behind the block, tying it into the lid plate
        t += (box(x0, ly + LATCH_T - 0.02, LID_T, LATCH_W, 2.0, 0.02) + box(x0, ly + LATCH_T - 0.02, LID_T, LATCH_W, 0.02, 4.0)).hull()
        # wedge: 45 degree hold face toward the lid, sloped lead-in toward the tip
        t += (box(x0 + 0.5, ly - 0.01, LID_T + LATCH_D - LATCH_P, LATCH_W - 1, 0.01, LATCH_P + 0.4 + LATCH_RAMP)
              + box(x0 + 0.5, ly - LATCH_P, LID_T + LATCH_D, LATCH_W - 1, 0.01, 0.4)).hull()
        lid += mirror_y(t)
        # window through each base wall for the wedge
        z_top = OUT_H - (LATCH_D - LATCH_P + 0.05)
        z_bot = OUT_H - (LATCH_D + 0.4 + LATCH_RAMP + 0.3)
        base -= mirror_y(box(xc - LATCH_W / 2 - 0.3, -1, z_bot, LATCH_W + 0.6, WALL + 1.01, z_top - z_bot))

# vents in the lid above the charger, styled as a neat row of slanted lines instead of plain slots
VENT_N, VENT_W, VENT_PITCH, VENT_LEN, VENT_ANG = 6, 1.2, 3.4, 13.0, 30    # count, line width, spacing, line length, slant
for i in range(VENT_N):
    vx = 7.5 + i * VENT_PITCH
    lid -= box(-VENT_W / 2, -VENT_LEN / 2, -1, VENT_W, VENT_LEN, LID_T + 3).rotate([0, 0, VENT_ANG]).translate([vx, OUT_W / 2, 0])

# ---- smooth rounded shape: a rounded cap is added to each end, and the outer edges are bevelled ----
ROUND_R = 6.0                                      # corner radius, and how much each end grows (0 = plain box)
EDGE_BEVEL = 0.8                                   # bevel on the bottom edge of the base and the top edge of the lid
if ROUND_R > 0:
    from manifold3d import CrossSection, JoinType
    outline = CrossSection.square([OUT_L, OUT_W - 2 * ROUND_R]).translate([0, ROUND_R]).offset(ROUND_R, JoinType.Round, 2.0, 64)
    def bevelled(height):                          # the outline as a solid, bevelled on its bed-side edge
        low = outline.offset(-EDGE_BEVEL, JoinType.Round, 2.0, 64).extrude(0.02)
        mid = outline.extrude(0.02).translate([0, 0, EDGE_BEVEL])
        return Manifold.batch_hull([low, mid]) + outline.extrude(height - EDGE_BEVEL).translate([0, 0, EDGE_BEVEL])
    inner_box = box(0, 0, -1, OUT_L, OUT_W, 100)
    base = (base + (outline.extrude(OUT_H) - inner_box)) ^ bevelled(OUT_H)
    lid = (lid + (outline.extrude(LID_T) - inner_box)) ^ bevelled(LID_T + max(LIP_H + 2, LATCH_H + 1))
    # USB: a pocket through the front cap so the cable's plug body reaches the socket
    base -= box(-ROUND_R - 1, cy - 7.0, usb_c - 4.25, ROUND_R + 1 + PLUG_D, 14.0, 8.5)
    # stand slot carried on through the back cap, and the pry notch moved to the new back edge
    base -= (box(OUT_L - 1, sc - 1.75, -0.06, ROUND_R + 2, 3.5, 0.05)
             + box(OUT_L - 1, sc - 2.75, SLOT_DEPTH - 0.05, ROUND_R + 2, 5.5, 0.05)).hull()
    base -= box(OUT_L + ROUND_R - 1.0, cy - 6, OUT_H - 1.2, 2, 12, 2)

# ---- cable exit for a second, wired reed switch (two-window version) ----
# A U-shaped channel in the top edge of the USB-C end, beside the built-in sensor, running out through
# the rounded end cap, with a matching gap in the lid's lip. Lay the cable in, then press the lid on:
# the lid closes the top of the channel.
CABLE_EXIT = False
CABLE_D = 4.0                                      # cable outer diameter; the channel is this wide
CABLE_Y = sy1 + 1.2 + 0.4 + CABLE_D / 2          # just clear of the sensor curb, leaving a thick outer corner
if CABLE_EXIT:
    nz = OUT_H - CABLE_D - 0.6                     # centre height of the rounded channel bottom
    run = ROUND_R + 1 + WALL + 0.5                 # through the end cap and the front wall
    base -= cyl_x(-ROUND_R - 1, CABLE_Y, nz, CABLE_D, run) + box(-ROUND_R - 1, CABLE_Y - CABLE_D / 2, nz, run, CABLE_D, CABLE_D + 2)
    # the lid flips over, so y is mirrored on the lid
    lid -= box(lx - 0.5, OUT_W - CABLE_Y - CABLE_D / 2 - 0.4, LID_T, LIP_T + 1, CABLE_D + 0.8, LIP_H + 1)

# ---- plug-in socket for the second window's cable (two-window version, unpluggable) ----
# A 2-pin header (two pins broken off a 2.54 mm berg strip) drops into a slot at the USB-C end from above and
# is trapped when the lid goes on. Its pins point outward into a tunnel through the rounded end cap.
# The cable ends in two female jumper housings, stacked, which push into the tunnel onto the pins.
SOCKET = False
SK_Y = sy0 - 1.2 - 3.0                             # centre of the socket across the case (in the free space beside the sensor)
SK_Z0 = 17.0                                       # bottom of the tunnel
SK_W, SK_H = 3.0, 5.5                              # tunnel for two stacked 2.54 mm jumper housings
if SOCKET:
    by0 = WALL
    bw = sy0 - 1.2 - by0
    # block inside the front corner that holds the header; sloped underside so it prints without support
    block = (box(WALL, by0, SK_Z0 - 0.5, 2.8, bw, OUT_H - 0.15 - (SK_Z0 - 0.5)) + box(WALL, by0, SK_Z0 - 3.3, 0.01, bw, 0.01)).hull()
    base += block
    base -= box(-ROUND_R - 1, SK_Y - SK_W / 2, SK_Z0, ROUND_R + 1.2, SK_W, SK_H)          # tunnel for the plug
    base -= box(0.2, SK_Y - 1.4, SK_Z0 + 0.1, 2.6, 2.8, OUT_H)                            # slot for the header's plastic body
    base -= box(2.7, SK_Y - 0.65, SK_Z0 + 0.9, 1.6, 1.3, OUT_H)                           # notch for the two solder tails
    # lid: clear the lip around the block, then add a pad that holds the header down
    lid -= box(lx - 1.2, OUT_W - (by0 + bw) - 0.2, LID_T, 4.4 - (lx - 1.2), bw + 0.4 + WALL, LIP_H + 1)
    lid += box(0.5, OUT_W - SK_Y - 1.1, LID_T, 2.0, 2.2, OUT_H - (SK_Z0 + 0.1 + 5.08) - 0.3)

# ---- small opening for the bought 2-pin connector's wire tail (two thin silicone wires, side by side) ----
# A shallow slot in the top edge of the USB-C end, in the free space beside the sensor. The lid closes the top.
WIRE_SLOT = False
WIRE_Y = sy0 - 1.2 - 5.0                           # centre of the slot across the case
WIRE_W, WIRE_DEPTH = 3.4, 2.0                      # room for two wires of about 1.5 mm each
if WIRE_SLOT:
    base -= box(-ROUND_R - 1, WIRE_Y - WIRE_W / 2, OUT_H - WIRE_DEPTH, ROUND_R + 1 + WALL + 0.5, WIRE_W, WIRE_DEPTH + 1)
    lid -= box(lx - 1.2, OUT_W - WIRE_Y - WIRE_W / 2 - 0.4, LID_T, LIP_T + 1.9, WIRE_W + 0.8, WIRE_DEPTH + 0.6)

# ---- pocket for the bought 2-pin connector's socket half, built into the USB-C end ----
# The connector (measured 7.5 wide x 5.6 thick x 7 long) drops in from above and is trapped by the lid.
# Its mating face is at the outside of the end cap, so the cable plugs straight into the case.
CONN = True
CONN_W, CONN_T, CONN_L = 7.5, 5.6, 7.0            # measured connector body
CN_FIT = 0.2                                       # total play on width and thickness
CN_Y0 = sy0 - 1.2 - 0.9 - (CONN_W + CN_FIT)        # pocket starts here across the case (thin wall left beside the sensor)
CN_Z0 = 17.6                                       # pocket floor
CN_X0 = -ROUND_R + 0.6                             # connector's front face, set back behind a small sill
CN_SILL = 0.5                                      # sill height at the front: stops the connector being pulled out
if CONN:
    pw = CONN_W + CN_FIT
    x_back = CN_X0 + CONN_L + 0.1
    # block inside the front wall: side walls and a back stop for the connector; sloped underside prints without support
    bx1 = x_back + 1.5
    by0, by1 = WALL, sy0 - 1.2
    block = (box(WALL, by0, CN_Z0 - 0.5, bx1 - WALL, by1 - by0, OUT_H - 0.15 - (CN_Z0 - 0.5))
             + box(WALL, by0, CN_Z0 - 0.5 - (bx1 - WALL), 0.01, by1 - by0, 0.01)).hull()
    base += block
    base -= box(CN_X0, CN_Y0, CN_Z0, x_back - CN_X0, pw, OUT_H)                       # the pocket, open at the top
    base -= box(-ROUND_R - 1, CN_Y0, CN_Z0 + CN_SILL, ROUND_R + 1 + CN_X0 + 0.01, pw, OUT_H)   # mouth, above the sill
    base -= box(x_back - 0.1, CN_Y0 + pw / 2 - 2.2, CN_Z0 + 1.0, bx1 - x_back + 0.6, 4.4, OUT_H)   # notch for the two wires
    # lid: clear the lip over the block, then add a pad that clamps the connector down
    lid -= box(lx - 1.2, OUT_W - by1 - 0.2, LID_T, bx1 + 0.3 - (lx - 1.2), by1 - by0 + 0.4 + WALL, LIP_H + 1)
    pad_h = OUT_H - (CN_Z0 + CONN_T)
    lid += box(CN_X0 + 0.3, OUT_W - (CN_Y0 + pw) + 0.3, LID_T, CONN_L - 0.6, pw - 0.6, pad_h)

# logo and name engraved into the outside face of the lid, over the battery section
LABEL, LABEL_H, LABEL_DEPTH = "LAMPLAB", 8.0, 0.6      # text, letter height, engraving depth ("" for no label)
LOGO, LOGO_H = True, 10.0                              # desk-lamp logo to the left of the name, and its height
if LABEL:
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    from manifold3d import CrossSection, FillRule
    tp = TextPath((0, 0), LABEL, size=LABEL_H / 0.73, prop=FontProperties(family="DejaVu Sans", weight="bold"))
    polys = [np.asarray(p)[:-1] for p in tp.to_polygons() if len(p) > 3]
    allp = np.vstack(polys); (u0, v0), (u1, v1) = allp.min(0), allp.max(0)
    text_cs = CrossSection(polys, FillRule.EvenOdd).translate([-u0, -(v0 + v1) / 2])   # starts at u = 0, centred on v = 0
    text_len = u1 - u0
    art, art_len = text_cs, text_len
    if LOGO:
        def rect(w, h, cu, cv):
            return CrossSection.square([w, h]).translate([cu - w / 2, cv - h / 2])
        # desk lamp shining down; its stand and base form an L
        d = rect(6.4, 1.1, -1.2, 0.55) + rect(1.3, 7.6, -2.6, 4.6)                # base and upright
        d += rect(5.0, 1.3, 2.3, 0).rotate(20).translate([-2.8, 7.9])             # arm
        d += (rect(1.8, 0.5, 2.6, 9.6) + rect(5.2, 0.5, 2.6, 7.0)).hull()         # shade
        for du, ang in ((-1.7, 14), (0, 0), (1.7, -14)):                          # light
            d += rect(0.9, 1.6, 0, 0).rotate(ang).translate([2.6 + du, 5.2])
        bx0, by0, bx1, by1 = d.bounds()
        k = LOGO_H / (by1 - by0)
        logo_cs = d.translate([-bx0, -(by0 + by1) / 2]).scale([k, k])
        logo_w = (bx1 - bx0) * k
        art = logo_cs + text_cs.translate([logo_w + 2.5, 0])
        art_len = logo_w + 2.5 + text_len
    lab_cx, lab_cy = hold_x0 + HOLDER_L / 2, OUT_W / 2
    # the outside face is seen from below, so the artwork is flipped across the lid to read correctly
    art = art.mirror([0, 1]).translate([lab_cx - art_len / 2, lab_cy])
    lid -= art.extrude(LABEL_DEPTH + 1).translate([0, 0, -1])
    # the same artwork as a separate solid, exactly filling the engraving, for printing it in a second colour
    inlay = art.extrude(LABEL_DEPTH)
    im = inlay.to_mesh()
    it = trimesh.Trimesh(np.asarray(im.vert_properties)[:, :3], np.asarray(im.tri_verts))
    it.export("door_sensor_rack_lid_name_inlay.stl")
    print("artwork size:", round(art_len, 1), "mm long")

# alignment arrow on the lid: marks where the sensor sits inside, pointing at the side the magnet goes on
ARROW_W, ARROW_H = 5.0, 3.0
ax_ = sx0 + (SENS_L + 0.4) / 2                     # middle of the sensor along the case
ay_ = 1.6                                          # the sensor's side of the case, as seen on the flipped lid
tri = CrossSection([np.array([[ax_ - ARROW_W / 2, ay_ + ARROW_H], [ax_, ay_], [ax_ + ARROW_W / 2, ay_ + ARROW_H]])])
lid -= tri.extrude(LABEL_DEPTH + 1).translate([0, 0, -1])


# ---- taller lid: extra room above the battery for wires, without reprinting the base ----
# The lid plate is lifted by TALL. A wall the same shape as the base wall fills the gap, and everything
# that reaches down into the case (lip, latches, pads, ribs) is extended by the same amount, so the lid
# still clicks in and still holds the battery, sensor and connector down.
TALL = 5.0
_plate = lid ^ box(-50, -50, -5, 400, 200, 5 + LID_T)
_upper = (lid ^ box(-50, -50, LID_T, 400, 200, 100)).translate([0, 0, TALL])
_fill = lid.slice(LID_T + 0.05).offset(-0.01, JoinType.Miter).simplify(0.002).extrude(TALL + 1.05).translate([0, 0, LID_T - 0.5])
_ring = (outline.extrude(TALL + 0.5).translate([0, 0, LID_T - 0.5]) - box(WALL + 0.4, WALL + 0.4, LID_T - 1, IN_L - 0.8, IN_W - 0.8, TALL + 2))
lid_flat = lid
lid = _plate + _upper + _fill + _ring
def _placed(m, lift):
    return m.rotate([180, 0, 0]).translate([0, OUT_W, OUT_H + LID_T + lift])
print("OUT_L - IN_L - 2*WALL =", round(OUT_L - IN_L - 2 * WALL, 3))
print("bodies:", len(lid.decompose()), "| overlap with base, flat lid:", round((_placed(lid_flat, 0) ^ base).volume(), 2),
      "| tall lid:", round((_placed(lid, TALL) ^ base).volume(), 2))

for name, m in (("base", base), ("lid", lid), ("gate", gate)):
    mesh = m.to_mesh()
    t = trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts))
    t.export(f"door_sensor_rack_{name}.stl")
    print(name, "watertight:", t.is_watertight, "size:", np.round(t.extents, 1))
print("closed size:", round(OUT_L, 1), "x", round(OUT_W, 1), "x", round(OUT_H + LID_T, 1))

# ---- small test pieces: print these first to check the fit before the full case ----
def piece(m, x0, x1):
    return m ^ box(x0, -50, -1, x1 - x0, 150, 60)
sm = snap_x + SNAP_L / 2                            # middle of the lid snap
# quick rack test: full-size slots, bench and USB opening, but with a thin floor, the top of the walls
# cut off just above the bench curbs, and no extra length, so it prints fast
rack_top = FLOOR + SHELF_Z + SHELF_T + 3.2
quick = piece(base, -1, rack_rear + 1) ^ box(-60, -60, FLOOR - 0.6, 200, 200, rack_top - (FLOOR - 0.6))
# gate test: the quick rack piece, extended past the gate slot, with a dummy block standing in for
# the front of the battery holder so the gate has something to lean on
gate_test = (piece(base, -1, hold_x0 + 3) + box(hold_x0, WALL + LIP_CLEAR, FLOOR, 3, IN_W - 2 * LIP_CLEAR, 12)) \
            ^ box(-60, -60, FLOOR - 0.6, 200, 200, rack_top - (FLOOR - 0.6))
tests = (("test_rack", quick), ("test_gate", gate_test),
         ("test_snap_base", piece(base, sm - 10, sm + 10)),      # 20 mm slice of the base ...
         ("test_snap_lid", piece(lid, sm - 10, sm + 10)))        # ... and of the lid, to check the snap fit
for name, m in tests:
    mesh = m.to_mesh()
    t = trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts))
    t.export(f"door_sensor_rack_{name}.stl")
    print(name, "watertight:", t.is_watertight, "size:", np.round(t.extents, 1))

if LATCH:
    xc = LATCH_X[0]
    for name, m in (("test_latch_base", piece(base, xc - 10, xc + 10)), ("test_latch_lid", piece(lid, xc - 10, xc + 10))):
        mesh = m.to_mesh()
        t = trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts))
        t.export(f"door_sensor_rack_{name}.stl")
        print(name, "watertight:", t.is_watertight, "size:", np.round(t.extents, 1))
