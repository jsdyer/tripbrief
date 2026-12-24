from scripts.passports import BASE, build, parse
import gzip,json,unittest

class PassportTests(unittest.TestCase):
    def test_annual_lists(self):
        editions=build()
        self.assertEqual(editions,json.loads((BASE/'web/data/passports.json').read_text()))
        latest,prior,old=[next(e for e in editions if e['year'].startswith(year)) for year in ['2025','2024','2023']]
        self.assertEqual(latest['rows'][:3],[['United States',1808],['Italy',958],['Spain',844]])
        self.assertEqual((latest['lost'],latest['stolen']),(7106,4193))
        self.assertNotEqual(old['measure'],prior['measure'])
        raw=gzip.decompress((BASE/latest['capture']).read_bytes())
        for bad in [raw[:5000],raw.replace(b'Number of passports issued',b'Passport services')]:
            with self.assertRaises(ValueError):parse(bad,latest)
