import re
from pycaw.pycaw import AudioUtilities

def handle(command):
    cmd = command.lower().strip()
    cmd = cmd.replace("the volume", "volume")
    cmd = re.sub(r"\b(?:minus|negative)\s+(\d{1,3})\b", r"-\1", cmd)
    cmd = cmd.replace("zero", "0")

    cmd = re.sub(r'^(increase|decrease|set|reduce|lower|raise) to (-?\d{1,3})( percent)?$', r'\1 volume to \2', cmd)
    volume_first = re.fullmatch(r'volume (increase|decrease|set|reduce|raise|lower|change) to (.+)', cmd)
    if volume_first:
        cmd = volume_first.group(1) + ' volume to ' + volume_first.group(2)

    match = re.fullmatch(
        r"(?:set|increase|decrease|reduce|lower|raise|change) volume to (-?\d{1,3})(?: percent)?",
        cmd
    )

    supported = (
        "increase volume",
        "decrease volume",
        "maximum volume",
        "minimum volume",
        "mute",
        "mute volume",
        "unmute",
        "what is volume",
        "current volume"
    )

    if match and not 0 <= int(match.group(1)) <= 100:
        return "Please specify a volume between zero and 100, sir."
    if not match and cmd not in supported:
        return 'Please specify the desired volume percentage, sir.' if 'volume' in cmd else None

    try:
        volume = AudioUtilities.GetSpeakers().EndpointVolume
        current = round(volume.GetMasterVolumeLevelScalar() * 100)

        if match:
            target = int(match.group(1))
        elif cmd == "increase volume":
            target = min(100, current + 10)
        elif cmd == "decrease volume":
            target = max(0, current - 10)
        elif cmd == "maximum volume":
            target = 100
        elif cmd == "minimum volume":
            target = 0
        elif cmd in ("mute", "mute volume"):
            volume.SetMute(1, None)
            return "Audio muted, sir."
        elif cmd == "unmute":
            volume.SetMute(0, None)
            return "Audio unmuted, sir."
        else:
            return f"Volume is {current} percent, sir."

        if not 0 <= target <= 100:
            return "Please specify a volume between zero and 100, sir."

        volume.SetMasterVolumeLevelScalar(target / 100, None)

        actual = round(volume.GetMasterVolumeLevelScalar() * 100)
        return f"Volume is now {actual} percent, sir."

    except Exception as error:
        print("[Audio error]", error)
        return "I could not adjust the volume, sir."

