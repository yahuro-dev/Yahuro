
import socket
import threading
import time
import json
import urllib.request

# ---------- Configuration ----------

ESP_IP = "192.168.137.15"
UDP_PORT = 4210
GREETING_COOLDOWN = 600
HTTP_TIMEOUT = 3
VERIFY_RETRIES = 3

last_greeting = float("-inf")
last_door_motion = float("-inf")
last_seen = 0.0

server_thread = None
control_lock = threading.Lock()


# ---------- UDP Room Listener ----------

def start_server(on_greet):
    global server_thread

    if server_thread and server_thread.is_alive():
        return server_thread

    def listener():
        global ESP_IP, last_greeting, last_seen, last_door_motion

        try:
            with socket.socket(
                socket.AF_INET, socket.SOCK_DGRAM
            ) as sock:

                sock.bind(("0.0.0.0", UDP_PORT))

                print(
                    "[Yahuro] Room system online",
                    flush=True
                )

                while True:
                    data, addr = sock.recvfrom(1024)
                    message = data.decode(
                        errors="ignore"
                    ).strip()

                    valid = (
                        message in (
                            "YAHURO:PIR2",
                            "YAHURO:BOOT"
                        )
                        or message.startswith("YAHURO:HB ")
                    )

                    if not valid:
                        continue

                    # YH-014: a UDP packet is unauthenticated, so it must
                    # never move ESP_IP (any LAN sender could redirect
                    # appliance control to itself). Only the already-known
                    # ESP32 may greet/heartbeat; address changes are adopted
                    # solely through esp_discovery's identity-checked probe.
                    if addr[0] != ESP_IP:
                        continue

                    last_seen = time.monotonic()

                    if message == "YAHURO:PIR2":
                        now = time.monotonic()

                        if (
                            now - last_door_motion
                            >= GREETING_COOLDOWN
                        ):
                            last_greeting = now

                            threading.Thread(
                                target=on_greet,
                                daemon=True
                            ).start()

                        last_door_motion = now

        except OSError as error:
            print(
                "[ESP32 Listener Error]",
                error,
                flush=True
            )

    server_thread = threading.Thread(
        target=listener,
        daemon=True,
        name="ESP32-Listener"
    )

    server_thread.start()
    return server_thread


# ---------- Read ESP32 Status ----------

def get_status(ip=None):
    try:
        address = ip or ESP_IP

        with urllib.request.urlopen(
            f"http://{address}/status",
            timeout=HTTP_TIMEOUT
        ) as response:

            data = json.load(response)

        if not isinstance(data, dict):
            return None

        if data.get("light") not in (0, 1):
            return None

        if data.get("fan") not in (0, 1):
            return None

        return data

    except Exception as error:
        print("[ESP32 Status Error]", error)
        return None


# ---------- Connection Check ----------

def is_online():
    return get_status() is not None


# ---------- Verify Requested State ----------

def verify_state(device, state, ip=None):
    expected = 1 if state == "on" else 0

    for attempt in range(VERIFY_RETRIES):

        time.sleep(0.15)

        status = get_status(ip)

        if status is None:
            continue

        if device == "all":
            if (
                status.get("light") == expected
                and status.get("fan") == expected
            ):
                return True

        elif status.get(device) == expected:
            return True

    return False


# ---------- Appliance Control ----------

def control(device, state):

    device = str(device).lower().strip()
    state = str(state).lower().strip()

    if device not in ("light", "fan", "all"):
        print("[ESP32] Invalid device")
        return False

    if state not in ("on", "off"):
        print("[ESP32] Invalid state")
        return False

    with control_lock:
        address = ESP_IP

        try:
            # Firmware supports combined OFF,
            # but ON requires separate requests.

            if device == "all" and state == "on":

                for target in ("light", "fan"):

                    url = (
                        f"http://{address}/{target}"
                        f"?state=on"
                    )

                    with urllib.request.urlopen(
                        url, timeout=HTTP_TIMEOUT
                    ) as response:

                        if response.status != 200:
                            return False

            else:

                url = (
                    f"http://{address}/{device}"
                    f"?state={state}"
                )

                with urllib.request.urlopen(
                    url, timeout=HTTP_TIMEOUT
                ) as response:

                    if response.status != 200:
                        return False

            # Verify firmware-reported state.

            if verify_state(device, state, address):

                print(
                    f"[ESP32] Verified: "
                    f"{device.upper()} {state.upper()}",
                    flush=True
                )

                return True

            print(
                f"[ESP32] Verification failed: "
                f"{device} {state}",
                flush=True
            )

            return False

        except Exception as error:
            print("[ESP32 Control Error]", error)
            return False



# YAHURO_AUTO_DISCOVERY_V1
import sys as _discovery_sys
import esp_discovery as _esp_discovery
_esp_discovery.start(_discovery_sys.modules[__name__])




