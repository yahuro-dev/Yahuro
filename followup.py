import re
import time

pending_until = 0


def handle(command):
    global pending_until

    text = command.lower().strip()

    if not text:
        return text

    if time.monotonic() < pending_until:
        match = re.fullmatch(r"(?:minus |negative )?(-?\d{1,3})(?: percent)?", text)

        if match:
            value = int(match.group(1))
            if text.startswith(("minus ", "negative ")):
                value = -abs(value)
            pending_until = 0
            # Out-of-range values are returned so the volume handler can
            # reject them explicitly instead of ignoring the answer.
            return f"set volume to {value}"

        if text == "zero":
            pending_until = 0
            return "set volume to 0"

        pending_until = 0

    if re.fullmatch(
        r"(?:increase|decrease|set|reduce|lower|raise|change) (?:the )?volume to",
        text
    ):
        pending_until = time.monotonic() + 30

    return text