#!/usr/bin/env python3
"""Validate the full official advisory index before replacing a public capture."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import tempfile
from http.client import IncompleteRead, RemoteDisconnected
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://www.international.gc.ca/opendata/data/v2/countries"
LEVELS = ("Exercise normal security precautions", "Exercise a high degree of caution",
          "Avoid non-essential travel", "Avoid all travel")
CODE = re.compile(r"[A-Z]{2}(?:-[A-Z0-9]{1,4})?")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def stamp(value):
    if not isinstance(value, str):
        raise ValueError("Expected timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Timestamp needs an explicit timezone")
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def text(value, maximum=4000):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError("Missing or oversized source text")
    return value.strip()


def normalize(document, minimum=1):
    rows = document.get("data")
    if not isinstance(rows, dict) or len(rows) < minimum:
        raise ValueError("Incomplete advisory index")
    meta = document.get("metadata")
    if (not isinstance(meta, dict) or meta.get("api-version") != "2" or
            meta.get("http-status-code") != "200" or meta.get("error-message") is not None):
        raise ValueError("Expected a successful version 2 advisory response")
    source_generated = stamp(meta.get("date-created"))
    countries = []
    for code, row in rows.items():
        if not CODE.fullmatch(code) or row.get("country-iso") != code:
            raise ValueError("Invalid or mismatched destination code")
        if row.get("has-content") != 1:
            raise ValueError("Unexpected destination without official content")
        level = row.get("advisory-state")
        if type(level) is not int or level not in range(4):
            raise ValueError("Unknown advisory level")
        regional = row.get("has-regional-advisory")
        if type(regional) is not int or regional not in (0, 1):
            raise ValueError("Invalid regional advisory flag")
        en, fr = row["eng"], row["fra"]
        expected = LEVELS[level] + (" (with regional advisories)" if regional else "")
        if en["advisory-text"] != expected:
            raise ValueError("Review the advisory wording, level and regional flag")
        published = row["date-published"]
        updated = stamp(published["asp"])
        if (type(published.get("timestamp")) is not int or
                int(datetime.fromisoformat(updated).timestamp()) != published["timestamp"]
                or updated > source_generated):
            raise ValueError("Advisory publication times disagree with the index")
        slug = en["url-slug"]
        if not SLUG.fullmatch(slug):
            raise ValueError("Unexpected official URL slug")
        countries.append({
            "code": code, "name": text(en["name"], 150), "name_fr": text(fr["name"], 150),
            "level": level, "regional": bool(regional), "advisory": text(en["advisory-text"], 300),
            "updated_at": updated,
            "change_type": text(row["recent-updates-type"], 150),
            "update": text(en["recent-updates"] or "No change summary provided in the official index."),
            "url": "https://travel.gc.ca/destinations/" + slug,
        })
    return source_generated, sorted(countries, key=lambda c: c["name"].casefold())


def signature(country):
    return {k: country[k] for k in ("level", "regional", "advisory", "updated_at", "update", "change_type")}


def changes_between(before, after, checked_at):
    old = {c["code"]: c for c in before}
    new = {c["code"]: c for c in after}
    changes = []
    for code in sorted(old.keys() | new.keys()):
        a, b = old.get(code), new.get(code)
        if a is None or b is None or signature(a) != signature(b):
            changes.append({"code": code, "name": (b or a)["name"], "detected_at": checked_at,
                            "kind": "added" if a is None else "removed" if b is None else "updated",
                            "before": signature(a) if a else None, "after": signature(b) if b else None})
    return changes


def validate_public(data):
    if data.get("schema") != 1:
        raise ValueError("Unsupported public capture")
    stamp(data["checked_at"])
    stamp(data["source_generated_at"])
    countries = data.get("countries")
    if not isinstance(countries, list) or not countries or len({c["code"] for c in countries}) != len(countries):
        raise ValueError("Empty or duplicate public destinations")
    for c in countries:
        if not CODE.fullmatch(c["code"]) or type(c["level"]) is not int or c["level"] not in range(4):
            raise ValueError("Invalid destination")
        if type(c["regional"]) is not bool or not c["url"].startswith("https://travel.gc.ca/destinations/"):
            raise ValueError("Invalid public destination details")
        stamp(c["updated_at"])
        for field in ("name", "advisory", "update"):
            text(c[field])
    return data


def download():
    request = Request(SOURCE, headers={"User-Agent": "TripBrief/1.0 (+https://coolcode.ca/tripbrief/)", "Accept": "application/json"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=45) as response:
                raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("Advisory index exceeds 2 MB")
            return json.loads(raw)
        except HTTPError as error:
            if (attempt == 2 or error.code not in (408, 500, 502, 503, 504)
                    or any(key.lower() == "retry-after" for key in (error.headers or {}))):
                raise
            reason = f"HTTP {error.code}"
        except (TimeoutError, ConnectionError, IncompleteRead, RemoteDisconnected, URLError) as error:
            cause = error.reason if isinstance(error, URLError) else error
            if attempt == 2 or not isinstance(cause, (TimeoutError, ConnectionError, IncompleteRead)):
                raise
            reason = type(cause).__name__
        delay = (5, 15)[attempt]
        print(f"Advisory download failed ({reason}). Retrying in {delay}s.", flush=True)
        sleep(delay)


def refresh(root=ROOT, fetch=None, now=None):
    config = json.loads((root / "config/source.json").read_text())
    if config.get("url") != SOURCE:
        raise ValueError("Use the reviewed official source URL")
    document = download() if fetch is None else fetch(SOURCE)
    now = stamp(now or datetime.now(timezone.utc).isoformat())
    generated, countries = normalize(document, config["minimum_records"])
    # The API generates each response. Individual advisories can legitimately be much older.
    age = datetime.fromisoformat(now) - datetime.fromisoformat(generated)
    if not timedelta() <= age <= timedelta(hours=6):
        raise ValueError("Advisory response is in the future or more than six hours old")
    path = root / "web/data/index.json"
    previous = json.loads(path.read_text()) if path.exists() else None
    if previous and len(countries) < len(previous["countries"]) * .95:
        raise ValueError("Unexpected destination loss; retain prior capture and review")
    recent = previous.get("changes", []) if previous else []
    if previous:
        old = {c["code"]: c for c in validate_public(previous)["countries"]}
        if (now < previous["checked_at"] or generated < previous["source_generated_at"]
                or any(c["code"] in old and c["updated_at"] < old[c["code"]]["updated_at"] for c in countries)):
            raise ValueError("Advisory dates went backwards. Retain the last complete capture for review.")
        changes = changes_between(previous["countries"], countries, now)
        # Keep changed risk levels visible even in a large batch of editorial changes.
        changes.sort(key=lambda c: bool(c["before"] and c["after"] and
                     c["before"]["level"] == c["after"]["level"] and
                     c["before"]["regional"] == c["after"]["regional"]))
        recent = changes + recent
    capture = {"schema": 1, "checked_at": now, "source_generated_at": generated,
               "source_url": SOURCE, "baseline_at": previous["baseline_at"] if previous else now,
               "countries": countries, "changes": recent[:config["history_limit"]]}
    validate_public(capture)
    payload = (json.dumps(capture, ensure_ascii=False, indent=2) + "\n").encode()
    status = {"checked_at": now, "source_generated_at": generated, "count": len(countries),
              "change_count": len(recent[:config["history_limit"]]), "sha256": hashlib.sha256(payload).hexdigest()}
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        staged = Path(folder)
        (staged / "index.json").write_bytes(payload)
        (staged / "status.json").write_text(json.dumps(status, indent=2) + "\n")
        (staged / "index.json").replace(path)
        (staged / "status.json").replace(path.parent / "status.json")
    print(f"Checked {len(countries)} official destinations at {now}")


if __name__ == "__main__":
    refresh()
