"""Import reviewed text equivalents from annual consular report graphics."""
import gzip, hashlib, json, re
from html.parser import HTMLParser
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]

class Report(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables=[]
        self.paragraphs=[]
        self.inline=None
        self.buffer=[]
        self.table=None
        self.caption=''

    def handle_starttag(self, tag, attrs):
        if tag=='table': self.table=[]
        if tag=='tr' and self.table is not None: self.table.append([])
        if (tag in ('th','td','caption') and self.table is not None) or (tag=='p' and self.table is None):
            self.inline=tag
            self.buffer=[]

    def handle_data(self, data):
        if self.inline:self.buffer.append(data)

    def handle_endtag(self, tag):
        if tag=='table':
            self.tables.append((self.caption,self.table))
            self.caption=''
            self.table=None
        if tag==self.inline:
            s=' '.join(' '.join(self.buffer).split())
            if tag=='p':
                self.paragraphs.append(s)
                self.caption=s
            elif tag=='caption': self.caption=s
            elif self.table is not None: self.table[-1].append(s)
            self.inline=None

def number(s):
    if not re.fullmatch(r'\d{1,3}(?:,\d{3})*|\d+',s): raise ValueError('Unknown count')
    return int(s.replace(',',''))

def parse(raw,spec):
    page=Report()
    html=raw.decode('utf-8-sig')
    page.feed(html)
    if 'id="'+spec['anchor']+'"' not in html: raise ValueError('Section moved')
    (caption,rows),=[(c,t) for c,t in page.tables if t and t[0]==['Destination',spec['measure']]]
    if not ('lost' in caption.lower() and 'stolen' in caption.lower() and 'passport' in caption.lower()):
        raise ValueError('Review changed table description')
    if not all(y in caption for y in spec['year'].split('-')):
        raise ValueError('Wrong edition')
    counts=[[name,number(value)] for name,value in rows[1:]]
    if len(counts)!=spec['length'] or len(set(r[0] for r in counts))!=len(counts):
        raise ValueError('Unexpected top destination list')
    if any(not r[0] for r in counts) or counts!=sorted(counts,key=lambda r:-r[1]):
        raise ValueError('Review destination order')
    paragraph,=[p for p in page.paragraphs if 'reported lost' in p and 'reported stolen' in p]
    lost,stolen=[number(re.search(r'([0-9,]+) (?:passports )?(?:were )?reported '+state,paragraph)[1])
                 for state in ('lost','stolen')]
    return {**spec,'caption':caption,'rows':counts,'lost':lost,'stolen':stolen}

def build():
    editions=[]
    for item in json.loads((BASE/'config/passports.json').read_text()):
        raw=gzip.decompress((BASE/item['capture']).read_bytes())
        if hashlib.sha256(raw).hexdigest()!=item['sha256']: raise ValueError('Unreviewed edition')
        editions.append(parse(raw,item))
    if len(set(e['year'] for e in editions))!=len(editions): raise ValueError('Repeated year')
    return sorted(editions,key=lambda e:e['year'],reverse=True)

if __name__=='__main__':
    print(json.dumps(build(),ensure_ascii=False,indent=2))
