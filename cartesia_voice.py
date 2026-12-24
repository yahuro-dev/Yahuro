import json, urllib.request, winreg, wave, io, re
VOICE_ID = 'YOUR_VOICE_ID'
def synth(text):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as key:
        token = winreg.QueryValueEx(key, 'CARTESIA_API_KEY')[0]
    payload = dict(model_id='sonic-3', transcript=text, voice=dict(mode='id', id=VOICE_ID), language='hi' if re.search(r'[\u0900-\u097f]', text) else 'en', output_format=dict(container='wav', encoding='pcm_s16le', sample_rate=24000))
    req = urllib.request.Request('https://api.cartesia.ai/tts/bytes', json.dumps(payload).encode(), {'Authorization':'Bearer '+token,'Cartesia-Version':'2026-08-14','Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=8) as response:
        data = response.read(16000000)
    with wave.open(io.BytesIO(data)) as wav:
        if not wav.getnframes(): raise ValueError('Empty audio')
    return data

