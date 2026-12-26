
import re
import requests
import urllib.parse
import webbrowser
import xml.etree.ElementTree as ET

TIMEOUT = 8
DEFAULT_CITY = 'Lucknow'
HEADERS = {'User-Agent': 'YahuroPersonalAssistant/1.0 (personal desktop client)'}

def fetch(url, **params):
    r = requests.get(url, params=params, timeout=TIMEOUT, headers=HEADERS)
    r.raise_for_status()
    return r.json()

def weather(city):
    places = fetch('https://geocoding-api.open-meteo.com/v1/search', name=city, count=5, language='en').get('results', [])
    if not places:
        return 'I could not locate that city, sir.'
    p = next((x for x in places if x.get('country_code') == 'IN'), places[0]) if city.lower() == DEFAULT_CITY.lower() else places[0]
    result = fetch('https://api.open-meteo.com/v1/forecast', latitude=p['latitude'], longitude=p['longitude'], current='temperature_2m,relative_humidity_2m,wind_speed_10m', timezone='auto')['current']
    return f"Open-Meteo reports {result['temperature_2m']} degrees Celsius in {p['name']}, {p.get('country', '')}, with {result['relative_humidity_2m']} percent humidity and wind at {result['wind_speed_10m']} kilometres per hour, sir. Observation time: {result['time'].replace('T', ' ')}."

def news():
    r = requests.get('https://news.google.com/rss', params={'hl':'en-IN','gl':'IN','ceid':'IN:en'}, timeout=TIMEOUT, headers=HEADERS)
    r.raise_for_status()
    items = ET.fromstring(r.content).findall('./channel/item')[:3]
    return 'Latest listed Google News headlines: ' + '; '.join((x.findtext('title') or '') + ' (' + (x.findtext('pubDate') or 'date unavailable') + ')' for x in items) if items else 'No headlines available, sir.'

def crypto(coin):
    data = fetch('https://api.coingecko.com/api/v3/simple/price', ids=coin, vs_currencies='inr,usd', include_last_updated_at='true')[coin]
    from datetime import datetime, timezone
    updated = datetime.fromtimestamp(data['last_updated_at'], timezone.utc).astimezone().strftime('%d %b %H:%M %Z')
    return f"CoinGecko reports {coin} at {data['inr']:,.2f} Indian rupees, or {data['usd']:,.2f} US dollars. Last updated {updated}, sir."

def lookup(topic):
    data = fetch('https://en.wikipedia.org/w/api.php', action='query', generator='search', gsrsearch=topic, gsrlimit=1, prop='extracts|info', exintro=1, explaintext=1, exsentences=3, inprop='url', format='json')
    pages = data.get('query', {}).get('pages', {})
    if not pages:
        return 'I could not find a matching Wikipedia article, sir.'
    p = next(iter(pages.values()))
    print('[Source]', p.get('fullurl', 'Wikipedia'), flush=True)
    return f"According to Wikipedia, {p['title']}: {p.get('extract') or 'No summary available.'}"

def handle(command):
    s = ' '.join(command.lower().strip().rstrip('?!.,').split())
    s = re.sub(r'^(?:(?:please|can you|could you|now|hey yahuro)\s+)+', '', s)
    try:
        m = re.fullmatch(r'(?:(?:what is|what\'s|tell me|show me|check) (?:the )?)?(?:current |live )?weather(?: today)?(?: in (.+?))?(?: today)?', s)
        if m: return weather(m[1] or DEFAULT_CITY)
        if s in ('news','latest news','today\'s news','news today','what is happening today','what\'s happening today','read the news','tell me the news','news headlines'): return news()
        m = re.fullmatch(r'(?:(?:what is|what\'s|tell me|check) (?:the )?)?(?:current |live )?(bitcoin|ethereum)(?:\'s)? (?:current |live )?price(?: today)?', s)
        if m: return crypto(m[1])
        m = re.fullmatch(r'(?:look up|search wikipedia for|check wikipedia for|wikipedia) (.+)', s)
        if m: return lookup(m[1])
        m = re.fullmatch(r'(?:search the internet for|search online for|search the web for|google|search google for|open youtube and search for|search youtube for) (.+)', s)
        if m:
            base = 'https://www.youtube.com/results?search_query=' if 'youtube' in s.split(m[1],1)[0] else 'https://www.google.com/search?q='
            ok = webbrowser.open(base + urllib.parse.quote_plus(m[1]))
            return 'Search sent to your browser, sir.' if ok else 'I could not open your browser, sir.'
        if re.fullmatch(r"(?:(?:what is|what's|tell me|show me|check) (?:the )?)?(?:current |live |today's )?(?:gold|silver|stock)(?:'s)? (?:current |live )?price(?: today)?", s):
            ok = webbrowser.open('https://www.google.com/search?q='+urllib.parse.quote_plus(s))
            return 'I do not have a verified live price feed for that. I opened a browser search, sir.' if ok else 'I do not have a verified live price feed, sir.'
        if re.match(r'^(?:search the internet|search online|look up|check weather|latest news|live price)\b',s):
            return 'Please specify what you want me to look up, sir.'
    except (requests.RequestException, ValueError, KeyError, TypeError, OSError, ET.ParseError) as e:
        print('[Internet error]', type(e).__name__, str(e), flush=True)
        return 'I could not retrieve reliable online information right now, sir.'
    return None
