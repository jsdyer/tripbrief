"""Refresh check times only after the three reviewed Global Affairs entry sections still match."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[1]
PATH=ROOT/"web/data/entry-requirements.json"


class EntrySection(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth=0
        self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag=="section" and (self.depth or dict(attrs).get("id")=="entryexit"):
            self.depth+=1
    def handle_endtag(self,tag):
        if tag=="section" and self.depth:self.depth-=1
    def handle_data(self,data):
        if self.depth:self.parts.append(data)


def inspect(html):
    p=EntrySection();p.feed(html)
    text=" ".join(" ".join(p.parts).split())
    updated=re.search(r"Last updated:\s*</b>\s*([^<]+)",html,re.I)
    if len(text)<500 or p.depth or not updated:
        raise ValueError("Review destination section layout")
    return hashlib.sha256(text.encode()).hexdigest(), updated[1].strip()


def check(profile):
    with urlopen(Request(profile["source"],headers={"User-Agent":"CoolCode Trip Brief source check"}),timeout=45) as r:
        digest,updated=inspect(r.read().decode("utf-8-sig"))
    if digest!=profile["section_sha256"]:
        raise ValueError("Entry section changed for "+profile["name"]+". Review the passport and visa summary before advancing its check.")
    return dict(profile,advisory_updated=updated)


def main():
    data=json.loads(PATH.read_text())
    with ThreadPoolExecutor(max_workers=3) as pool:profiles=list(pool.map(check,data["profiles"]))
    data.update(checked_at=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z"),profiles=profiles,count=len(profiles))
    with NamedTemporaryFile(dir=PATH.parent,delete=False,mode="w",encoding="utf8") as fp:
        json.dump(data,fp,ensure_ascii=False,indent=2);fp.write("\n")
    Path(fp.name).replace(PATH)
    print(f"Verified {len(profiles)} federal destination entry sections")


if __name__=="__main__":main()
