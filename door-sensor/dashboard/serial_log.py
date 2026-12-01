"""Reconnecting serial logger (USB CDC drops during deep sleep).
Usage: python serial_log.py COM7 [seconds] [--reset]"""
import sys, time, serial
port = sys.argv[1] if len(sys.argv) > 1 else "COM7"
dur = float(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].startswith("-") else 60
do_reset = "--reset" in sys.argv
end = time.time() + dur
while time.time() < end:
    try:
        s = serial.Serial()
        s.port, s.baudrate, s.timeout = port, 115200, 0.5
        s.dtr, s.rts = False, False          # never hold the chip in reset/boot
        s.open()
        print(f"[{time.strftime('%H:%M:%S')}] -- port open --", flush=True)
        if do_reset:
            s.rts = True; time.sleep(0.1); s.rts = False
            do_reset = False
        while time.time() < end:
            line = s.readline().decode(errors="ignore").rstrip()
            if line:
                print(f"[{time.strftime('%H:%M:%S')}] {line}", flush=True)
        s.close()
    except Exception:
        time.sleep(0.3)
print("-- logger done --")
