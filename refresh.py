"""Refresh public project links and the 30-day pixel runner. No third-party services."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import re
import time
import urllib.parse
import urllib.request
import random
from html import escape

TZ = timezone(timedelta(hours=8))
BASE = 'https://madifeng.github.io/mods/'
ROOT = Path(__file__).parent

def read(url):
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={'User-Agent':'madifeng-studio-profile'})
            with urllib.request.urlopen(request, timeout=15) as response:
                return response.read().decode('utf-8')
        except OSError:
            if attempt == 2:
                raise
            time.sleep(3)

def activity(today):
    first = today - timedelta(days=29)
    start = datetime.combine(first, datetime.min.time(), TZ)
    query = 'author:madifeng user:madifeng is:public author-date:>=' + start.isoformat()
    counts = [0]*30
    seen = set()
    for page in range(1,11):
        url = 'https://api.github.com/search/commits?' + urllib.parse.urlencode(
            {'q':query, 'per_page':100, 'page':page})
        data = json.loads(read(url))
        if data['incomplete_results'] or data['total_count'] > 1000:
            raise ValueError('Incomplete commit history')
        for record in data['items']:
            repo = record['repository']
            if repo['private'] or repo['owner']['login'] != 'madifeng':
                continue
            if (record.get('author') or {}).get('login') != 'madifeng':
                continue
            key = (repo['id'], record['sha'])
            if key in seen:
                continue
            seen.add(key)
            authored = record['commit']['author']['date']
            day = datetime.fromisoformat(authored.replace('Z','+00:00')).astimezone(TZ).date()
            if first <= day <= today:
                counts[(day-first).days] += 1
        if page*100 >= data['total_count']:
            break
    return counts

def workshop():
    src = read(BASE+'catalog.js').strip()
    prefix = 'window.MDF_MODS = '
    if not src.startswith(prefix) or not src.endswith(';'):
        raise ValueError('Invalid public catalog')
    mods = json.loads(src[len(prefix):-1])
    if not isinstance(mods,list):
        raise ValueError('Expected a MOD list')
    link = '**[🧰 MOD Workshop]('+BASE+')**<br>\n'
    if not mods:
        return link+'My first Steam mod will appear here with screenshots, installation steps, and release notes.'
    item = max(mods,key=lambda m:m['versions'][0]['date'])
    if not re.fullmatch('[a-z0-9][a-z0-9-]{0,69}',item['id']):
        raise ValueError('Invalid MOD id')
    title = escape(' '.join(item['title'].split())[:50])
    for char in ('\\','[',']','*','_','`','~','|','@'):
        title = title.replace(char,'&#'+str(ord(char))+';')
    latest = f"[{title}]({BASE}?mod={item['id']})"
    if len(mods) == 1:
        return link + f"Explore {latest} for screenshots, installation steps, and release notes."
    return link + f"Browse {len(mods)} Steam mods. The latest update is for {latest}."

def commit_label(values):
    count = sum(values)
    return f"{count} public commit" + ("" if count == 1 else "s")

def runner(values):
    label = commit_label(values)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="146" viewBox="0 0 960 146" role="img">',
             f'<title>{label} in the last 30 days</title>',
             '<desc>Each tile represents a day, oldest to newest. Mint means one to three commits. Gold means four or more.</desc>',
             """<style>
             .cat{animation:dash 13s linear infinite}
             .bob{animation:hop .52s ease-in-out infinite alternate}
             .flash{animation:shimmer 2s ease-in-out infinite alternate}
             @keyframes dash{0%{transform:translateX(-935px)}95%,100%{transform:translateX(0)}}
             @keyframes hop{to{transform:translateY(-6px)}}
             @keyframes shimmer{to{opacity:.25}}
             @media(prefers-reduced-motion:reduce){.cat,.bob,.flash{animation:none}}
             </style>""",
             '<rect width="960" height="146" rx="12" fill="#10192e"/>']
    def rect(x,y,w,h,color):
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')
    rng = random.Random(369)
    for x in range(0,953,17):
        h = rng.randrange(9,40)
        rect(x,102-h,min(16,960-x),h,'#1d2c49')
        if x%2:
            rect(x+6,95-h,2,9,'#1d2c49')
        for y in range(105-h,99,7):
            for i in (3,9):
                if rng.random()>.56:
                    rect(x+i,y,3,3,rng.choice(['#40577a','#344866','#8e635a']))
    parts.append('<g class="flash">')
    for x,y in [(59,69),(516,49),(624,36),(765,65),(843,27),(310,72),(589,83)]:
        rect(x-3,y,8,2,'#79cecb')
        rect(x,y-3,2,8,'#79cecb')
    parts.append('</g>')
    parts.append('<g font-family="system-ui,sans-serif" font-size="23" font-weight="600">')
    parts.append('<text x="30" y="39" fill="#e9f2ff">Last 30 days</text>')
    parts.append(f'<text x="216" y="39" fill="#7df4da">{label}</text></g>')
    for i,n in enumerate(values):
        x=32+i*30
        color = '#ffca5e' if n>=4 else '#54dabf' if n else '#334968'
        rect(x,107,25,17,color)
        rect(x,107,25,3,'#fff0a4' if n>=4 else '#b6ffe3' if n else '#526989')
        rect(x,124,25,3,'#9f6347' if n>=4 else '#226674' if n else '#263950')
        if n:
            rect(x+10,113,5,5,'#724b34' if n>=4 else '#1a5b60')
    parts.append('<g class="cat"><g class="bob">')
    # Pixel cat. Resting position is also a complete still for motion-reduced views.
    pixels = [
        '          #    # ',
        '         ##   ## ',
        '         #p###p# ',
        '  ##     ####### ',
        ' #      ##d###d# ',
        ' #    ###########',
        '  #######wwwwwww ',
        '    #####wwwddw  ',
        '    ######wwww   ',
        '    ##  ##  ##   ',
        '   ww   ww  ww   ']
    for row,line in enumerate(pixels):
        for col,pixel in enumerate(line):
            if pixel != ' ':
                rect(880+col*3,70+row*3,3,3,{'#':'#ffb857','w':'#fff0cf','p':'#e3775b','d':'#0a1022'}[pixel])
    parts.append('</g></g></svg>')
    return '\n'.join(parts)+'\n'

def main():
    values=activity(datetime.now(TZ).date())
    line = workshop()
    readme = ROOT/'README.md'
    md = readme.read_text(encoding='utf-8')
    opening,closing = '<!-- workshop -->','<!-- /workshop -->'
    if md.count(opening)!=1 or md.count(closing)!=1:
        raise ValueError('Missing README markers')
    md = md[:md.index(opening)]+opening+'\n'+line+'\n'+md[md.index(closing):]
    readme.write_text(md,encoding='utf-8')
    (ROOT/'assets/activity.svg').write_text(runner(values),encoding='utf-8')
    print(commit_label(values), 'in the last 30 days')

if __name__=='__main__':
    main()
