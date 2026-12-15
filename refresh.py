"""Refresh the 30-day chart from public GitHub commit data."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import time
import urllib.parse
import urllib.request

TZ = timezone(timedelta(hours=8))
ROOT = Path(__file__).parent

def read(url):
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={'User-Agent':'madifeng-profile'})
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

def commit_label(value):
    return f"{value} public commit" + ("" if value == 1 else "s")

def chart(values):
    """Render one bar per day. Days with no commits have only a baseline."""
    if len(values) != 30 or any(type(n) is not int or n < 0 for n in values):
        raise ValueError("Expected 30 non-negative daily counts")
    total = commit_label(sum(values))
    height_scale = 60 / max(1, max(values))
    parts = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="138" viewBox="0 0 960 138" role="img">
  <title>{total} in the last 30 days</title>
  <desc>Daily commits to my public repositories, from oldest to newest. The rightmost bar represents today.</desc>
  <defs>
    <linearGradient id="bar" x1="0" y1="0" x2="0" y2="1">
      <stop stop-color="#83e6ed"/><stop offset="1" stop-color="#5b90ff"/>
    </linearGradient>
  </defs>
  <rect width="960" height="138" rx="14" fill="#101b30"/>
  <g font-family="system-ui,-apple-system,Segoe UI,sans-serif">
    <text x="34" y="52" font-size="21" font-weight="500" fill="#acbed9">Last 30 days</text>
    <text x="33" y="93" font-size="29" font-weight="650" fill="#f1f7ff">{total}</text>
  </g>
  <path d="M357 31H926 M357 63H926" fill="none" stroke="#23334c" stroke-dasharray="3 6"/>
"""]
    for index, n in enumerate(values):
        x = 358 + index * 19
        height = max(8, round(height_scale * n)) if n else 4
        color = "url(#bar)" if n else "#475d7b"
        parts.append(f'  <rect x="{x}" y="{99-height}" width="12" height="{height}" rx="2" fill="{color}"><title>{commit_label(n)}</title></rect>')
    parts.append('</svg>')
    return '\n'.join(parts)+'\n'

def main():
    counts = activity(datetime.now(TZ).date())
    (ROOT / 'assets/public-commits.svg').write_text(chart(counts), encoding='utf-8')
    print(commit_label(sum(counts)), 'in the last 30 days')

if __name__ == '__main__':
    main()
