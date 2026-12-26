import hmac
import json
import os
import socket
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

_lock = threading.Lock()
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_cached = None
_last_ok = 0.0
_last_attempt = -100.0

def probe(host, timeout=0.65):
    try:
        ip = socket.gethostbyname(host)
        if not ip.startswith("192.168.137."):
            return None
        with _opener.open("http://" + ip + "/status", timeout=timeout) as r:
            d = json.loads(r.read(8192))
        if not isinstance(d, dict):
            return None
        # YH-011: shape alone is not identity. The status payload must name
        # this ESP32: a unique YAHURO_ESP_DEVICE_ID when configured
        # (firmware returns it as device_id/device/name), otherwise the
        # known Yahuro device names. Anything else is never adopted.
        identities = [d[k] for k in ("device_id", "device", "name")
                      if isinstance(d.get(k), str)]
        expected = os.environ.get("YAHURO_ESP_DEVICE_ID", "").strip()
        if expected:
            identified = any(hmac.compare_digest(i, expected) for i in identities)
        else:
            identified = any(i in ("yahuro-esp32", "yahuro-esp") for i in identities)
        if (identified
                and all(k in d for k in ("light", "fan", "hold", "uptime_s"))
                and all(type(d[k]) is int and d[k] in (0, 1)
                        for k in ("light", "fan", "hold"))
                and type(d["uptime_s"]) is int and d["uptime_s"] >= 0):
            return ip
    except Exception:
        pass
    return None

def discover(current):
    global _cached, _last_ok, _last_attempt
    with _lock:
        now = time.monotonic()
        if _cached and now - _last_ok < 8:
            return _cached
        if now - _last_attempt < 8:
            return _cached or current
        _last_attempt = now
        # Try current address and advertised hostname first.
        for host in dict.fromkeys((current, "yahuro-esp.local", "192.168.137.15", "192.168.137.228")):
            if host:
                result = probe(host)
                if result:
                    _cached, _last_ok = result, time.monotonic()
                    return result
        # Only scan the laptop's known hotspot subnet, using read-only /status.
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.bind(("192.168.137.1", 0))
        except OSError:
            return current
        with ThreadPoolExecutor(max_workers=24) as pool:
            results = list(pool.map(probe, ("192.168.137." + str(i) for i in range(2,255))))
        matches = sorted(set(x for x in results if x))
        if len(matches) == 1:
            _cached, _last_ok = matches[0], time.monotonic()
            return _cached
        if len(matches) > 1:
            print("[ESP discovery] Multiple matching devices; keeping existing address.", flush=True)
        return current

def start(room):
    def worker():
        while True:
            try:
                old = room.ESP_IP
                new = discover(old)
                # Do not overwrite an address learned by the existing UDP listener mid-scan.
                if new and room.ESP_IP == old and new != old:
                    room.ESP_IP = new
                    print("[ESP discovery] Found ESP32 at " + new, flush=True)
            except Exception as e:
                print("[ESP discovery] " + str(e), flush=True)
            time.sleep(8)
    threading.Thread(target=worker, daemon=True, name="esp-discovery").start()
