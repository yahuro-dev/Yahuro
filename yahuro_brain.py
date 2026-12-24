"""Small, deterministic semantic layer; never executes model-generated code."""
import re
import json
import time

STOP = {'the','a','an','is','are','i','me','my','you','to','of','and','in','it','what','about','do','for','that','can','tell','please','how','was','with'}

def words(text):
    return set(re.findall(r'[a-z0-9]+', text.lower())) - STOP

def relevant_memories(question, records):
    query = words(question)
    ranked = []
    for i, record in enumerate(records):
        if not isinstance(record, str):
            continue
        overlap = len(query & words(record))
        if overlap:
            ranked.append((overlap, i, record[:240]))
    ranked.sort(reverse=True)
    return [x[2] for x in ranked[:3]]

# Explicit clauses only; no inferred requests such as "it's hot".
DEVICE = r'(?:the\s+)?(?:room\s+)?(fan|lights?)'

def appliance(text):
    s = text.strip().lower().rstrip('.!?')
    s = re.sub(r'^(?:(?:please|could you|can you|would you|then)\s+)+', '', s)
    m = re.fullmatch(r'(?:turn|switch|put)\s+(on|off)\s+' + DEVICE, s)
    if m:
        state, device = m.groups()
        return f'{device.rstrip("s")} {state}'
    m = re.fullmatch(r'(?:(?:turn|switch|put)\s+)?' + DEVICE + r'\s+(on|off)', s)
    if m:
        device, state = m.groups()
        return f'{device.rstrip("s")} {state}'
    return None

def normalize(text):
    s = text.strip()
    low = s.lower().rstrip('.!?')
    aliases = {'make it louder':'increase volume', 'make it quieter':'decrease volume',
               'what is the battery level':'check battery', 'how much charge is left':'check battery',
               'what is the current date':'tell me the date', 'what time is it now':'what time is it',
               'how much memory is being used':'check ram', 'show me my notes':'show my notes',
               'show me my tasks':'show my tasks', 'show me my reminders':'show my reminders'}
    if low in aliases:
        return aliases[low]
    if re.match(r'^(?:please\s+)?(?:set|increase|decrease|lower|raise|reduce|change)\b.*\bvolume\b', low):
        s = re.sub(r'\s+of\s+(?:the\s+)?volume\s*[.!?]*$', '', s, flags=re.I)
    return appliance(s) or s

def handle(command, router):
    # Split only fully validated appliance clauses. Never split notes, search or questions.
    pieces = re.split(r'\s+(?:and then|then|and)\s+|\s*;\s*', command.strip(), flags=re.I)
    if 2 <= len(pieces) <= 4:
        planned = [appliance(p) for p in pieces]
        if all(planned):
            results = []
            for action in planned:
                result = router(action)
                results.append(result or 'Command not supported, sir. No confirmation available.')
            return ' '.join(results)
    s = normalize(command)
    result = router(s)
    if result is not None:
        return result
    # Keep likely unsupported actions out of the conversational model.
    if re.match(r'^(?:(?:please|can you|could you|would you)\s+)*(?:start|create|cancel|stop|set|change|increase|decrease|raise|lower|switch|turn|enable|disable|activate|schedule|remind|open|launch|close|delete|send|install|download|restart|shutdown|shut down|save|play|pause|resume|search|lock|mute|unmute)\b', s, re.I):
        return 'I could not identify a supported action, sir. No action was taken.'
    return None
