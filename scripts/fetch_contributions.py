#!/usr/bin/env python3
"""Pull the public GitHub contribution calendar into data/contributions.json.

Runs inside GitHub Actions. On any parse problem it exits non-zero and the
previous data file is left untouched, so the cards never render garbage.
"""
import datetime as dt
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
USER = json.loads((ROOT / 'data/profile.json').read_text())['username']
URL = f'https://github.com/users/{USER}/contributions'


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells, self.counts, self.tip, self.buf = {}, {}, None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'td' and 'data-date' in a and 'id' in a:
            self.cells[a['id']] = {'date': a['data-date'], 'level': int(a.get('data-level', 0))}
        elif tag == 'tool-tip' and a.get('for'):
            self.tip, self.buf = a['for'], []

    def handle_data(self, data):
        if self.tip:
            self.buf.append(data)

    def handle_endtag(self, tag):
        if tag == 'tool-tip' and self.tip:
            m = re.match(r'\s*([\d,]+) contribution', ''.join(self.buf))
            self.counts[self.tip] = int(m.group(1).replace(',', '')) if m else 0
            self.tip = None


def main():
    req = Request(URL, headers={'User-Agent': f'{USER}-profile-cards'})
    with urlopen(req, timeout=45) as r:
        html = r.read().decode('utf-8')
    cal = Calendar()
    cal.feed(html)
    if len(cal.cells) < 350:
        sys.exit(f'Only {len(cal.cells)} calendar cells found; GitHub markup may have changed.')
    days = sorted(({**c, 'count': cal.counts.get(k, 0)} for k, c in cal.cells.items()), key=lambda d: d['date'])
    end = dt.date.fromisoformat(days[-1]['date'])
    start = end - dt.timedelta(days=364)
    days = [d for d in days if dt.date.fromisoformat(d['date']) >= start]
    payload = {'username': USER, 'fetched_at': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),
               'start': days[0]['date'], 'end': days[-1]['date'], 'days': days}
    out = ROOT / 'data/contributions.json'
    out.write_text(json.dumps(payload, indent=1) + '\n')
    print(f'{len(days)} days, {sum(d["count"] for d in days)} contributions')


if __name__ == '__main__':
    main()
