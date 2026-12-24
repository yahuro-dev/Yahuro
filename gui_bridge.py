import sys
import os
import queue
import threading

commands = queue.Queue()
paused = False
from_gui = False
cancel = threading.Event()

def reader():
    global paused
    for line in sys.stdin:
        text = line.strip()
        if text == '__YAHURO_PAUSE__':
            paused = True
            print('[UI] Microphone paused after current capture', flush=True)
        elif text == '__YAHURO_RESUME__':
            paused = False
            print('[UI] Microphone enabled', flush=True)
        elif text.lower() in ('stop speaking', 'be quiet', 'cancel speech'):
            cancel.set()
            print('[UI] Speech cancellation requested', flush=True)
        elif text:
            commands.put(text)

if os.environ.get('YAHURO_GUI') == '1':
    threading.Thread(target=reader, daemon=True).start()

def next_command(listen):
    global from_gui
    from_gui = False
    try:
        text = commands.get_nowait()
    except queue.Empty:
        if not paused:
            return listen()
        try:
            text = commands.get(timeout=0.25)
        except queue.Empty:
            return ''
    from_gui = True
    print('You: ' + text, flush=True)
    return text
