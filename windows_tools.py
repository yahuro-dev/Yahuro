
import os, re, time, subprocess, ctypes, socket, datetime
from pathlib import Path
import psutil
_pending = None
HOME = Path.home()

def ps(script):
    return subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script], capture_output=True,text=True,timeout=15,creationflags=0x08000000,check=True).stdout.strip()

def handle(command):
    global _pending
    s = ' '.join(command.lower().strip().rstrip('.!?').split())
    s = re.sub(r'^(?:(?:now|okay|please|could you|can you|would you)\s*,?\s+)+','',s)
    if _pending:
        action, expires = _pending
        _pending = None
        if time.monotonic() < expires:
            if s in ('confirm '+action, 'confirm '+action+' computer'):
                # YH-027: verify Windows accepted it; never claim a shutdown
                # is scheduled when shutdown.exe exited with an error.
                result = subprocess.run(['shutdown.exe','/r' if action=='restart' else '/s','/t','30'],capture_output=True,text=True,timeout=10,creationflags=0x08000000)
                if result.returncode != 0:
                    return f'Windows refused the {action}, sir. shutdown.exe exited with code {result.returncode}; nothing is scheduled.'
                return f'{action.capitalize()} requested in thirty seconds, sir. Say abort shutdown to cancel.'
            if s in ('cancel','never mind','no'): return 'Cancelled, sir.'
    try:
        if s in ('restart computer','restart my computer','restart laptop','restart my laptop','shutdown computer','shut down computer','shut down my computer','shut down my laptop','shutdown my laptop'):
            action = 'restart' if s.startswith('restart') else 'shutdown'
            _pending = (action,time.monotonic()+30)
            return f'Save your work first, sir. Say confirm {action} within thirty seconds to proceed.'
        if s in ('abort shutdown','abort restart','cancel shutdown'):
            subprocess.run(['shutdown.exe','/a'],check=True,creationflags=0x08000000)
            return 'Pending Windows shutdown or restart cancelled, sir.'
        if s in ('confirm shutdown','confirm restart','confirm shutdown computer','confirm restart computer'): return 'No matching pending confirmation, sir.'
        m = re.fullmatch(r'(?:set|change|increase|decrease|lower|raise) (?:the )?brightness(?: to)? (\d{1,3})(?:\s*(?:%|percent))?',s)
        if m:
            n=int(m[1])
            if not 0<=n<=100: return 'Brightness must be between zero and one hundred, sir.'
            ps(f'Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightnessMethods -ErrorAction Stop | Invoke-CimMethod -MethodName WmiSetBrightness -Arguments @{{Timeout=[uint32]1;Brightness=[byte]{n}}} -ErrorAction Stop | Out-Null')
            actual=ps('(Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightness -ErrorAction Stop).CurrentBrightness')
            return f'Windows reports brightness {actual} percent, sir.' if actual else 'Brightness change requested; readback unavailable, sir.'
        if s in ('current brightness','check brightness','what is my brightness'):
            actual=ps('(Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightness -ErrorAction Stop).CurrentBrightness')
            return f'Brightness is {actual} percent, sir.' if actual else 'Brightness unavailable, sir.'
        if s in ('take a screenshot','take screenshot','capture screen'):
            from PIL import ImageGrab
            folder=HOME/'Yahuro'/'Screenshots'; folder.mkdir(exist_ok=True,parents=True)
            path=folder/(datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.png')
            ImageGrab.grab().save(path)
            return f'Screenshot saved in your Yahuro Screenshots folder, sir. File {path.name}.'
        if s in ('open screenshots','open screenshots folder'):
            folder=HOME/'Yahuro'/'Screenshots'; folder.mkdir(exist_ok=True,parents=True); os.startfile(str(folder)); return 'Opening screenshots, sir.'
        folders={'downloads':'Downloads','documents':'Documents','desktop':'Desktop','pictures':'Pictures','music':'Music','videos':'Videos'}
        m=re.fullmatch(r'open (?:my )?(downloads|documents|desktop|pictures|music|videos)(?: folder)?',s)
        if m:
            path=HOME/folders[m[1]]
            if not path.is_dir(): return 'That folder is unavailable at its default location, sir.'
            os.startfile(str(path)); return f'Opening {m[1]}, sir.'
        m=re.fullmatch(r'find (?:my )?(pdf|docx|xlsx|txt|png|jpg|mp4) files',s)
        if m:
            matches=[]; deadline=time.monotonic()+3
            for folder in ('Downloads','Documents','Desktop'):
                for base,dirs,files in os.walk(HOME/folder):
                    if time.monotonic()>deadline or len(matches)>=10: break
                    matches.extend(str(Path(base)/f) for f in files if f.lower().endswith('.'+m[1]))
                    if len(matches)>=10: break
            return 'Found these files (limited search), sir: '+ '; '.join(matches[:10]) if matches else 'No matching files found in the limited search, sir.'
        if s in ('storage status','check storage','how much storage is left','disk space'):
            d=psutil.disk_usage(os.environ.get('SystemDrive','C:')+'\\'); return f'{d.free/1024**3:.1f} gigabytes free on the system drive, sir.'
        if s in ('system uptime','computer uptime'):
            h=int((time.time()-psutil.boot_time())/60); return f'Windows uptime is {h//60} hours and {h%60} minutes, sir.'
        if s in ('what applications are running','running applications','list running processes'):
            names=sorted({p.info['name'] for p in psutil.process_iter(['name']) if p.info['name']}); return 'Some running processes are: '+', '.join(names[:15])+', sir.'
        keys={'pause music':0xB3,'play music':0xB3,'resume music':0xB3,'play pause':0xB3,'next song':0xB0,'previous song':0xB1,'stop music':0xB2}
        if s in keys:
            key=keys[s]; ctypes.windll.user32.keybd_event(key,0,0,0); ctypes.windll.user32.keybd_event(key,0,2,0); return 'Media key sent, sir. Playback depends on the active player.'
        if s in ('check internet connection','check internet','internet status'):
            with socket.create_connection(('www.microsoft.com',443),timeout=4): pass
            return 'Internet connection to Microsoft succeeded, sir.'
        settings={'open wifi settings':'ms-settings:network-wifi','open wi-fi settings':'ms-settings:network-wifi','open bluetooth settings':'ms-settings:bluetooth','turn on bluetooth':'ms-settings:bluetooth','turn off bluetooth':'ms-settings:bluetooth','turn on wifi':'ms-settings:network-wifi','turn off wifi':'ms-settings:network-wifi'}
        if s in settings:
            os.startfile(settings[s]); return 'Opening the relevant settings, sir. Change the switch there.'
        if s in ('empty clipboard','clear clipboard'):
            ps('Set-Clipboard -Value "" -ErrorAction Stop'); return 'Clipboard cleared, sir.'
        if s in ('lock my computer','lock laptop','lock my laptop'):
            return 'Windows lock requested, sir.' if ctypes.windll.user32.LockWorkStation() else 'Could not lock Windows, sir.'
    except Exception as e:
        print('[Windows automation]',e,flush=True); return 'I could not complete or verify that Windows operation, sir.'
    return None
