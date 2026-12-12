import json
import sys
import unittest
from datetime import date
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from travel_money import OUTPUT, snapshot


class MoneyTest(unittest.TestCase):
    def test_reject_duplicates_older_or_incomplete_series(self):
        saved=json.loads(OUTPUT.read_text())
        today=date.fromisoformat(max(saved['days']))
        rows=[dict(base='EUR',date=day,quote=code,rate=value)
              for day,rates in saved['days'].items() for code,value in rates.items()]
        self.assertEqual(snapshot(rows,today),saved)
        for source in [rows+[rows[-1]],rows[:20],[r for r in rows if r['quote']!='CAD'],
                       [dict(rows[0],rate=-1)]+rows[1:]]:
            with self.assertRaises(ValueError):
                snapshot(source,today)
        with self.assertRaises(ValueError):
            snapshot(rows,today,{'days':{'2099-01-01':{}}})
