"""Keep dated, single-provider EUR reference rates independent of the advisory capture."""
from datetime import date, datetime, timedelta, timezone
import json
import math
from pathlib import Path
import re, sys
from urllib.request import Request, urlopen

SOURCE = 'https://api.frankfurter.dev/v2/rates?providers=ECB&base=EUR&from='
OUTPUT = Path(__file__).resolve().parents[1]/'web/data/money.json'
WINDOW = 90


def snapshot(records, today, previous=None):
    days = {}
    for record in records:
        stamp, code, value = record['date'], record['quote'], record['rate']
        when = date.fromisoformat(stamp)
        if (when > today or record['base'] != 'EUR' or not re.fullmatch('[A-Z]{3}',code)
                or type(value) not in (int,float) or not math.isfinite(value) or value <= 0):
            raise ValueError('Unexpected reference rate')
        if when < today-timedelta(days=WINDOW):
            continue
        row = days.setdefault(stamp,{})
        if code in row:
            raise ValueError('Duplicate rate')
        row[code] = value
    if len(days)<45 or any(len(row)<25 or row.get('EUR')!=1 or not {'CAD','GBP','USD'} <= row.keys()
                           for row in days.values()):
        raise ValueError('Incomplete reference rate coverage')
    last = max(days)
    if (today-date.fromisoformat(last)).days>7 or (previous and last<max(previous['days'])):
        raise ValueError('Older exchange rate data')
    return {'base':'EUR','provider':'ECB','days':days}


def main():
    now = datetime.now(timezone.utc)
    today = now.date()
    previous = json.loads(OUTPUT.read_text()) if OUTPUT.exists() else None
    # The advisory workflow runs hourly. Once the weekday series arrives, skip repeated calls.
    if previous and '--refresh' not in sys.argv and ((now.weekday()>=5 and (today-date.fromisoformat(max(previous['days']))).days <= 2)
                     or max(previous['days'])>=today.isoformat() or now.hour not in (16,19,22)):
        return
    url = SOURCE+(today-timedelta(days=WINDOW)).isoformat()
    with urlopen(Request(url,headers={'User-Agent':'CoolCode Trip Brief (https://coolcode.ca/tripbrief/)'}),timeout=25) as response:
        data = snapshot(json.loads(response.read(1_000_000)),today,previous)
    draft = OUTPUT.with_suffix('.tmp')
    draft.write_text(json.dumps(data,sort_keys=True,separators=(',',':'))+'\n',encoding='utf-8')
    draft.replace(OUTPUT)
    print('Saved ECB rates through',max(data['days']))


if __name__=='__main__':
    main()
