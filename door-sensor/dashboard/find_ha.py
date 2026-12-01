"""Find Home Assistant / MQTT brokers on the local /24 network."""
import asyncio, sys
prefix = sys.argv[1] if len(sys.argv) > 1 else "192.168.0."

async def probe(ip, port):
    try:
        _, w = await asyncio.wait_for(asyncio.open_connection(ip, port), 1.0)
        w.close()
        return True
    except Exception:
        return False

async def main():
    ips = [f"{prefix}{i}" for i in range(1, 255)]
    for port, label in ((1883, "MQTT"), (8123, "Home Assistant")):
        res = await asyncio.gather(*(probe(ip, port) for ip in ips))
        hits = [ip for ip, ok in zip(ips, res) if ok]
        print(f"{label} (port {port}): {hits or 'none found'}")

asyncio.run(main())
