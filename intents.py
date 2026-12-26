import re


def normalize(command):
    text = command.lower().strip()
    # Preserve a negative sign as a word so "volume to -10" is rejected
    # downstream instead of silently becoming "volume to 10".
    text = re.sub(r"-\s*(\d)", r"minus \1", text)
    text = re.sub(r"[^\w\s]", "", text)
    text = re.sub(r"\s+", " ", text)

    for prefix in (
        "hey yahuro ",
        "yahuro ",
        "could you ",
        "can you ",
        "would you ",
        "please ",
    ):
        if text.startswith(prefix):
            text = text[len(prefix):]

    text = re.sub(r"\bplease\b", "", text)
    text = " ".join(text.split())

    match = re.fullmatch(
        r"(?:turn |switch )?(on|off) (?:the )?(fan|light|lights)",
        text
    )

    if match:
        state, device = match.groups()
        return f"{device.rstrip('s')} {state}"

    match = re.fullmatch(
        r"(?:turn |switch )?(?:the )?(fan|light|lights) (on|off)",
        text
    )

    if match:
        device, state = match.groups()
        return f"{device.rstrip('s')} {state}"

    if text in (
        "tell me the current time",
        "tell me the time",
        "what is the current time",
        "what time is",
        "accurate time",
        "current time",
        "time",
    ):
        return "what time is it"

    text = text.replace('the volume', 'volume')
    aliases = {'volume up': 'increase volume', 'volume down': 'decrease volume', 'raise volume': 'increase volume', 'lower volume': 'decrease volume', 'turn up volume': 'increase volume', 'turn down volume': 'decrease volume'}
    return aliases.get(text, text)
