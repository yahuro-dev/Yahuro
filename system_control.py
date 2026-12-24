import psutil
import ctypes


def handle(command):
    cmd = command.lower().strip()

    if cmd in ("cpu usage", "check cpu", "processor usage"):
        cpu = psutil.cpu_percent(interval=0.5)
        return f"CPU usage is {cpu} percent, sir."

    if cmd in ("ram usage", "check ram", "memory usage"):
        ram = psutil.virtual_memory()
        used = ram.used / (1024 ** 3)
        return f"RAM usage is {ram.percent} percent, sir. {used:.1f} gigabytes are currently in use."

    if cmd in ("battery", "battery percentage", "check battery"):
        battery = psutil.sensors_battery()

        if battery is None:
            return "Battery information is unavailable, sir."

        status = "connected to power" if battery.power_plugged else "running on battery"

        return f"Battery is at {battery.percent:.0f} percent and {status}, sir."

    if cmd in ("system status", "system health"):
        cpu = psutil.cpu_percent(interval=0.5)
        ram = psutil.virtual_memory().percent
        return f"CPU usage is {cpu} percent and RAM usage is {ram} percent, sir."

    keys = {
        "increase volume": 0xAF,
        "decrease volume": 0xAE,
        "mute volume": 0xAD,
        "toggle mute": 0xAD,
    }

    if cmd in keys:
        key = keys[cmd]
        count = 1 if key == 0xAD else 5

        for _ in range(count):
            ctypes.windll.user32.keybd_event(key, 0, 0, 0)
            ctypes.windll.user32.keybd_event(key, 0, 2, 0)

        return "Done, sir."

    return None