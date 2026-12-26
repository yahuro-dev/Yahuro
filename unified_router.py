"""Local command router; no arbitrary shell execution."""
import re
import time
import datetime
import json
import urllib.request
import room
import memory
import computer
import system_control
import audio_control

_context = None
_until = 0.0
_pending = False
_pending_appliance = None  # (device, state, expiry) awaiting confirmation

ONES = dict(zip('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(), range(20)))
TENS = dict(zip('twenty thirty forty fifty sixty seventy eighty ninety'.split(), range(20, 100, 10)))


def clean(text):
    s = text.lower().strip().replace('%', ' percent ')
    s = re.sub(r"[?!.,]+", " ", s)
    s = ' '.join(s.split())
    while True:
        n = re.sub(r'^(?:hey yahuro|yahuro|please|can you|could you|would you|will you|i want you to)\s+', '', s)
        if n == s:
            break
        s = n
    return re.sub(r'\s+please$', '', s)


def number(text):
    s = re.sub(r'\s*(?:percent|per cent)$', '', text.strip()).replace('-', ' ')
    if re.fullmatch(r'\d{1,3}', s):
        return int(s)
    if s in ONES:
        return ONES[s]
    if s in TENS:
        return TENS[s]
    if s in ('hundred', 'one hundred'):
        return 100
    w = s.split()
    if len(w) == 2 and w[0] in TENS and w[1] in ONES and 1 <= ONES[w[1]] <= 9:
        return TENS[w[0]] + ONES[w[1]]
    return None


def set_context(name, pending=False):
    global _context, _until, _pending
    _context, _until, _pending = name, time.monotonic() + 45, pending


def volume_action(command):
    set_context('volume')
    return audio_control.handle(command) or 'I could not interpret that volume command, sir.'


def _execute_appliance(device, state):
    if device == 'all':
        if state == 'off':
            if room.control('all', 'off'):
                return 'Both off commands accepted, sir.'
            return 'I could not reach the ESP32, sir.'
        light_ok = room.control('light', 'on')
        fan_ok = room.control('fan', 'on')
        if light_ok and fan_ok:
            return 'Both on commands accepted, sir.'
        if light_ok:
            return 'Light command accepted, but fan command failed, sir.'
        if fan_ok:
            return 'Fan command accepted, but light command failed, sir.'
        return 'Neither appliance responded, sir.'
    if room.control(device, state):
        return f'{device.capitalize()} command accepted: {state}, sir.'
    return f'I could not control the {device}, sir.'


def handle(command):
    command = re.sub(r'^(?:(?:now|okay|ok|alright|please|then|actually)\\s*[, ]\\s*)+', '', command.strip(), flags=re.I)
    global _context, _pending, _pending_appliance
    import productivity
    result = productivity.handle(command)
    if result is not None:
        _context, _pending = None, False
        return result
    s = clean(command)
    if not s:
        return None
    if time.monotonic() >= _until:
        _context, _pending = None, False
    if s in ('cancel', 'never mind', 'forget it'):
        _context, _pending = None, False
        _pending_appliance = None
        return 'Cancelled, sir.'
    # YH-015: execute an appliance action only after explicit confirmation.
    confirm = re.fullmatch(r'confirm (light|fan|all|both) (on|off)', s)
    if confirm:
        device = 'all' if confirm.group(1) in ('all', 'both') else confirm.group(1)
        state = confirm.group(2)
        pending = _pending_appliance
        _pending_appliance = None
        if pending and pending[0] == device and pending[1] == state \
                and time.monotonic() < pending[2]:
            return _execute_appliance(device, state)
        return 'No matching pending appliance confirmation, sir.'
    # Resolve abbreviated follow-ups only in an active volume context.
    if _pending and _context == 'volume' and re.fullmatch(r'(?:minus|negative)\s+.+|-\d+', s):
        _context, _pending = None, False
        return 'Please specify a volume between zero and one hundred, sir.'
    n = number(s) if _pending and _context == 'volume' else None
    if n is not None:
        return volume_action(f'set volume to {n}')
    v = s.replace('the volume', 'volume').replace('sound level', 'volume')
    explicit = bool(re.search(r'\bvolume\b', v))
    short = re.fullmatch(r'(?:increase|decrease|set|lower|raise|reduce|change)(?: it)?(?: to)?\s+(.+)', v)
    if not explicit and short and _context == 'volume':
        n = number(short.group(1))
        if n is not None:
            return volume_action(f'set volume to {n}')
    if not explicit and short and number(short.group(1)) is not None and re.search(r'\bpercent$', v):
        return 'Which setting do you mean, sir? Please specify volume.'
    volume_alias = {
        'make it louder':'increase volume', 'make it quieter':'decrease volume',
        'volume up':'increase volume', 'volume down':'decrease volume',
        'turn up volume':'increase volume', 'turn down volume':'decrease volume',
        'raise volume':'increase volume', 'lower volume':'decrease volume',
        'reduce volume':'decrease volume', 'increase volume':'increase volume',
        'decrease volume':'decrease volume', 'mute':'mute', 'mute audio':'mute',
        'mute volume':'mute', 'unmute':'unmute', 'unmute audio':'unmute',
        'unmute volume':'unmute', 'maximum volume':'maximum volume',
        'full volume':'maximum volume', 'minimum volume':'minimum volume',
        'what is volume':'current volume', 'current volume':'current volume',
        'check volume':'current volume', 'tell me volume':'current volume',
        'how loud is it':'current volume', 'what is my volume':'current volume',
    }
    if v in volume_alias:
        return volume_action(volume_alias[v])
    m = re.fullmatch(r'(?:(?:set|increase|decrease|reduce|raise|lower|change) volume|volume(?: (?:set|increase|decrease|reduce|raise|lower|change))?)(?: to| at)?(?: (.*))?', v)
    if m:
        arg = m.group(1) or ''
        if re.fullmatch(r'(?:minus|negative)\s+.+|-\d+(?: percent)?', arg):
            _context, _pending = None, False
            return 'Please specify a volume between zero and one hundred, sir.'
        n = number(arg)
        if n is not None:
            return volume_action(f'set volume to {n}')
        set_context('volume', True)
        return 'What volume percentage would you like, sir?'
    if explicit and re.match(r'^(?:set|increase|decrease|lower|raise|reduce|change|turn|switch|volume|mute|unmute)', v):
        set_context('volume', True)
        return 'Please specify a volume between zero and one hundred, sir.'

    # Reset unrelated conversational context.
    _context, _pending = None, False

    # Flexible appliance commands.
    appliance = re.fullmatch(
        r'(?:(?:turn|switch) )?'
        r'(?:(on|off) (.+)|(.+) (on|off))',
        s
    )

    if appliance:
        before, target1, target2, after = appliance.groups()
        state = before or after
        target = target1 or target2

        target = re.sub(r'\bthe\b', '', target)
        target = ' '.join(target.split())

        all_aliases = {
            'all', 'everything', 'both',
            'both appliances', 'all appliances',
            'all devices', 'both devices',
            'fan and light', 'light and fan',
            'fan and lights', 'lights and fan'
        }

        if target in all_aliases:
            _pending_appliance = ('all', state, time.monotonic() + 30)
            return (f'Confirm, sir: turn both appliances {state}? '
                    f'Say confirm all {state} within thirty seconds.')

        devices = {
            'fan': 'fan',
            'light': 'light',
            'lights': 'light',
            'room light': 'light',
            'room lights': 'light',
            'room fan': 'fan'
        }

        if target in devices:
            device = devices[target]
            _pending_appliance = (device, state, time.monotonic() + 30)
            return (f'Confirm, sir: turn the {device} {state}? '
                    f'Say confirm {device} {state} within thirty seconds.')

    if s in ('room status', 'appliance status', 'light status', 'fan status', 'is the light on', 'is the fan on'):
        try:
            with urllib.request.urlopen(f'http://{room.ESP_IP}/status', timeout=3) as response:
                data = json.load(response)
            return f"ESP32 reports light {'on' if data['light'] else 'off'} and fan {'on' if data['fan'] else 'off'}, sir."
        except Exception:
            return 'Room status unavailable, sir.'
    if s in ('time', 'what time is', 'what time is it', 'accurate time', 'current time', 'what is the time', 'tell me time', 'tell me the time', 'tell me the current time', 'what is the current time', 'check time'):
        return datetime.datetime.now().strftime('It is %I:%M %p, sir.')
    if s in ('date', 'what is the date', 'today date', "today's date", "what's today's date", 'what is todays date', 'what day is it', 'tell me the date'):
        return datetime.datetime.now().strftime('Today is %A, %d %B %Y, sir.')
    if s.startswith('remember that ') or s.startswith('remember '):
        prefix = 'remember that ' if s.startswith('remember that ') else 'remember '
        memory.remember(s[len(prefix):])
        return 'I will remember that, sir.'
    if s in ('what do you remember about me', 'read my memories', 'what do you know about me', 'show my memories'):
        rows = memory.recall()
        return '. '.join(rows) if rows else 'I have no saved memories yet, sir.'
    for prefix in ('make a note to ', 'make a note ', 'take a note ', 'save a note ', 'note that '):
        if s.startswith(prefix):
            memory.add_note(s[len(prefix):])
            return 'Note saved, sir.'
    if s in ('read my notes', 'show my notes', 'what are my notes'):
        rows = memory.get_notes()
        return '. '.join(t for _, t in rows) if rows else 'No saved notes, sir.'
    for prefix in ('add task to ', 'add a task to ', 'add task ', 'add a task ', 'add to my task list '):
        if s.startswith(prefix):
            memory.add_task(s[len(prefix):])
            return 'Task added, sir.'
    if s in ('show my tasks', 'read my tasks', 'what are my tasks', 'pending tasks', 'what are my pending tasks', 'what is left on my task list', "what's left on my task list", 'to do list'):
        rows = memory.get_tasks()
        return '. '.join(f'Task {i}: {t}' for i,t in rows) if rows else 'No pending tasks, sir.'
    if s.startswith('complete task '):
        n = number(s[14:])
        return ('Task completed, sir.' if memory.complete_task(n) else 'Task not found, sir.') if n is not None else 'Please specify the task number, sir.'
    aliases = {'how much battery is left':'check battery', 'how much battery do i have':'check battery', 'battery level':'check battery', 'what is my battery percentage':'check battery', 'how much ram is being used':'check ram', 'how much cpu is being used':'check cpu', 'how is my computer doing':'system status', 'open browser':'open google', 'open the calculator':'open calculator', 'open the settings':'open settings', 'open the task manager':'open task manager', 'launch youtube':'open youtube'}
    s = aliases.get(s, s)
    if s.startswith('launch '):
        s = 'open ' + s[7:]
    result = computer.handle(s)
    if result is not None:
        return result
    result = system_control.handle(s)
    if result is not None:
        return result
    if s in ('hello', 'hi', 'hey', 'good morning', 'good afternoon', 'good evening'):
        return f'{s.capitalize()}, sir. How can I help?'
    if s in ('how are you', 'how are you doing'):
        return 'I am online and ready to help, sir.'
    if s in ('thank you', 'thanks', 'thanks yahuro'):
        return 'You are welcome, sir.'
    if s in ('who are you', 'what is your name', "what's your name"):
        return 'I am Yahuro, your personal AI assistant, sir.'
    if s in ('who created you', 'who made you', 'who is your creator'):
        return 'You are developing me, sir, with help from AI coding assistants.'
    if s in ('what can you do', 'help', 'show commands'):
        return 'I can control your room, adjust volume, open supported apps, check system information, save memories, notes and tasks, and answer questions, sir.'
    if re.match(r'^(?:open|launch|close|delete|send|install|download|restart|shutdown|shut down|turn on|turn off|switch on|switch off|set brightness|increase brightness|decrease brightness|remind me)\b', s):
        return 'That action is not supported yet, sir. I have not performed it.'
    return None
