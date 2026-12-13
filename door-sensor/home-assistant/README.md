# Home Assistant setup for the door sensors

What was set up in Home Assistant (http://192.168.0.111:8123) for the door sensors, and how to repeat it for a new sensor.

## 1. Door entities

| Door | Entity | Source |
|---|---|---|
| Main Door | `binary_sensor.main_door` | Bought sensor |
| Kitchen Door | `binary_sensor.kitchen_door` | Bought sensor |
| Terrace Door | `binary_sensor.front_door_2` | Our one-door sensor `door_9968a8` |
| Guest Balcony Door 1 | `binary_sensor.guest_bedroom_balcony_door_door_1` | Our two-door sensor `door_8e0d60`, switch in the main case |
| Guest Balcony Door 2 | `binary_sensor.guest_bedroom_balcony_door_door_2` | Same sensor, switch on the cable |

Our own sensors add themselves through MQTT discovery. See [../ADD_NEW_DEVICE.md](../ADD_NEW_DEVICE.md).

## 2. "Lamplab Home" dashboard

Dashboard URL path: `lamplab-home`. The Doors section has one tile per door, a summary banner, and the Insights view has a history graph and an event list.

**When you add a door**, add its entity ID in four places in the dashboard's YAML (Edit dashboard, three dots, Raw configuration editor):

1. The greeting card at the top: the list in `{% set open = [...] %}`.
2. The door summary card: the list in `{% set doors = [...] %}`.
3. The history graph on the Insights view: `entities:`.
4. The logbook card on the Insights view: `entities:`.

Then add a tile for it, copied from an existing door tile.

### One tile for a two-door sensor

The two balcony doors share one tile that reads `1 Closed · 2 Closed`. It uses a **template sensor helper**:

- Settings, Devices & services, Helpers, Create helper, Template, Sensor
- Name: `Guest Balcony Door` (entity `sensor.guest_balcony_door`)
- State template:
  ```jinja
  {% set m = {'on':'Open','off':'Closed'} %}1 {{ m.get(states('binary_sensor.guest_bedroom_balcony_door_door_1'),'Offline') }} · 2 {{ m.get(states('binary_sensor.guest_bedroom_balcony_door_door_2'),'Offline') }}
  ```

Tile card:

```yaml
type: tile
entity: sensor.guest_balcony_door
name: Guest Balcony Door
icon: mdi:door
vertical: false
state_content:
  - state
color: red
```

This tile doesn't change colour when a door opens, because its state is text. The summary banner still names any open door.

## 3. Night door alarm

Automation **"Night door alarm (12 am - 5 am)"**. Full YAML: [night_door_alarm.yaml](night_door_alarm.yaml).

- **When:** any of the five doors goes from closed to open between 00:00 and 05:00.
- **What:** on the phone (`notify.mobile_app_my_phone`, Android) it plays the notification sound at full alarm volume and then says "Alert. <door> opened."
- **Repeats** about every 7 seconds until **Stop alarm** is tapped on the notification, or 20 times (about 2.5 minutes).
- If another door opens meanwhile, it restarts and names the new door.

**To install it on a fresh Home Assistant:** Settings, Automations, Create automation, three dots, Edit in YAML, paste the file.

**To add a door:** add its entity ID under `triggers` and its spoken name in the `door` variable.

**To change the sound:** Android Settings, Apps, Home Assistant, Notifications, category `alarm_stream_max`, Sound.

**To test at any time of day:** open the automation, three dots, Run actions. It says "Test door opened".

**To pause it:** switch the automation off.

Requirements: the Home Assistant Companion app on the phone, with notifications allowed and battery use set to unrestricted.
