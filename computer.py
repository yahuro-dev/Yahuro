import os
import subprocess
import webbrowser
from datetime import datetime


APPS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "file explorer": "explorer.exe",
    "command prompt": "cmd.exe",
    "task manager": "taskmgr.exe",
}

WEBSITES = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "gmail": "https://mail.google.com",
    "chatgpt": "https://chatgpt.com",
    "claude": "https://claude.ai",
    "github": "https://github.com",
}


def handle(command):
    cmd = command.lower().strip()

    try:
        if cmd.startswith("open "):
            target = cmd[5:].strip()

            if target in APPS:
                subprocess.Popen(APPS[target])
                return f"Opening {target}, sir."

            if target in WEBSITES:
                webbrowser.open(WEBSITES[target])
                return f"Opening {target}, sir."

            if target == "settings":
                os.startfile("ms-settings:")
                return "Opening settings, sir."

        if cmd in ("what time is it", "what time is", "tell me the time", "accurate time", "current time", "time", "what is the time", "tell me time", "check time"):
            return datetime.now().strftime(
                "It is %I:%M %p, sir."
            )

        if cmd in ("what is the date", "today's date"):
            return datetime.now().strftime(
                "Today is %A, %d %B %Y, sir."
            )

        if cmd == "lock computer":
            subprocess.run(
                ["rundll32.exe", "user32.dll,LockWorkStation"]
            )
            return "Computer locked, sir."

    except Exception as error:
        print("[Computer error]", error)
        return "I could not complete that action, sir."

    return None
