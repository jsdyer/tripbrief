from pathlib import Path
import json
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from entry_checks import inspect

class EntryTests(unittest.TestCase):
    def test_hash_tracks_only_visible_content_including_nested_sections(self):
        prefix='<p><b>Last updated: </b>1 December 2026 10:00 ET</p>'
        body='<section id="entryexit">Passport '+('eligibility '*60)+'<section>Required</section> More</section>'
        digest,updated=inspect(prefix+body+"footer")
        self.assertEqual(inspect(prefix+body+"new footer")[0],digest)
        self.assertNotEqual(inspect(prefix+body.replace("Required","Optional"))[0],digest)
        self.assertIn("December",updated)
        with self.assertRaises(ValueError):inspect(prefix)
