import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError, URLError
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from refresh import SOURCE, download, normalize, refresh

def source():
    return {'metadata': {'api-version': '2', 'http-status-code': '200', 'error-message': None, 'date-created': '2026-01-01T18:55:00.1234567-05:00'}, 'data': {'PT-20': {'country-iso': 'PT-20', 'has-content': 1, 'advisory-state': 0, 'has-regional-advisory': 1, 'date-published': {'asp': '2026-01-01T02:00:00+01:00', 'timestamp': 1767229200}, 'recent-updates-type': 'Update', 'eng': {'name': 'Azores', 'url-slug': 'azores', 'advisory-text': 'Exercise normal security precautions (with regional advisories)', 'recent-updates': 'Entry information updated'}, 'fra': {'name': 'Açores'}}}}

class RefreshTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        (self.root/'config').mkdir()
        (self.root/'config/source.json').write_text(json.dumps({'url':SOURCE,'minimum_records':1,'history_limit':2}))
    def tearDown(self): self.tmp.cleanup()
    def run_capture(self, doc=None, now='2026-01-02T00:00:00Z'):
        refresh(self.root, fetch=lambda _: doc or source(), now=now)
        return json.loads((self.root/'web/data/index.json').read_text())
    def test_region_and_timezone(self):
        generated, rows=normalize(source())
        self.assertEqual(generated, '2026-01-01T23:55:00Z')
        self.assertEqual(rows[0]['code'],'PT-20');self.assertTrue(rows[0]['regional'])
        self.assertEqual(rows[0]['updated_at'],'2026-01-01T01:00:00Z')
    def test_unchanged_check_does_not_invent_advisory_update(self):
        first=self.run_capture();second=self.run_capture(now='2026-01-02T01:00:00Z')
        self.assertNotEqual(first['checked_at'],second['checked_at'])
        self.assertEqual(first['countries'],second['countries']);self.assertEqual(second['changes'],[])
        status=json.loads((self.root/'web/data/status.json').read_text())
        self.assertEqual(status['sha256'],hashlib.sha256((self.root/'web/data/index.json').read_bytes()).hexdigest())
    def test_failed_source_retains_both_files(self):
        self.run_capture();before={p.name:p.read_bytes() for p in (self.root/'web/data').iterdir()}
        bad=source();bad['data']['PT-20']['advisory-state']=9
        with self.assertRaises(ValueError): self.run_capture(bad)
        with self.assertRaises(OSError): refresh(self.root, fetch=lambda _: (_ for _ in ()).throw(OSError('HTTP 403')))
        self.assertEqual(before,{p.name:p.read_bytes() for p in (self.root/'web/data').iterdir()})
    def test_future_and_missing_record_rejected(self):
        with self.assertRaises(ValueError): self.run_capture(now='2025-12-31T00:00:00Z')
        with self.assertRaises(ValueError): normalize({'metadata':source()['metadata'],'data':{}})
    def test_changes_include_text_even_if_risk_unchanged(self):
        first=self.run_capture();doc=source();doc['data']['PT-20']['eng']['recent-updates']='Transport strike'
        second=self.run_capture(doc,now='2026-01-02T01:00:00Z')
        self.assertEqual(len(second['changes']),1);self.assertEqual(second['changes'][0]['kind'],'updated')
        self.assertEqual(second['baseline_at'],first['baseline_at'])

    def test_v2_rejects_the_legacy_feed_error_status_and_old_responses(self):
        self.run_capture()
        before={p.name:p.read_bytes() for p in (self.root/'web/data').iterdir()}
        for meta in [{'generated': {'timestamp': 1767225600}}, {'api-version': '1'},
                     {'http-status-code': '503'}, {'error-message': 'Unavailable'},
                     {'date-created': '2026-01-01T17:59:59Z'}, {'date-created': '2026-01-01T23:54:59Z'}]:
            doc=source()
            if 'generated' in meta:doc['metadata']=meta
            else:doc['metadata'].update(meta)
            with self.subTest(meta=meta), self.assertRaises(ValueError): self.run_capture(doc)
        self.assertEqual(before,{p.name:p.read_bytes() for p in (self.root/'web/data').iterdir()})

    def test_advisory_fields_and_publication_dates_cannot_silently_regress(self):
        self.run_capture()
        for changes in [{'advisory-state': 3}, {'has-regional-advisory': 0},
                        {'date-published':{'timestamp':1767225600,'asp':'2026-01-01T00:00:00Z'}},
                        {'date-published':{'timestamp':1767229200,'asp':'2026-01-01T00:00:00Z'}}]:
            doc=source()
            doc['data']['PT-20'].update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError): self.run_capture(doc)

    def test_new_level_precedes_other_edits_and_keeps_the_baseline(self):
        doc=source()
        row=doc['data']['PT-20']
        doc['data']['AA']=dict(row, **{'country-iso': 'AA'})
        first=self.run_capture(doc)
        row.update({'advisory-state': 3,'has-regional-advisory': 0})
        row['eng']=dict(row['eng'], **{'advisory-text':'Avoid all travel'})
        doc['data']['AA']['eng']['recent-updates']='Editorial change'
        second=self.run_capture(doc,now='2026-01-02T01:00:00Z')
        self.assertEqual([change['code'] for change in second['changes']],['PT-20','AA'])
        self.assertEqual(first['baseline_at'],second['baseline_at'])

class DownloadTests(unittest.TestCase):
    @patch('refresh.sleep')
    @patch('refresh.urlopen')
    def test_timeout_then_gateway_then_success(self, open_url, sleep):
        open_url.side_effect = [URLError(TimeoutError()), HTTPError('url',502,'gateway',{},None),
                                BytesIO(json.dumps(source()).encode())]
        self.assertEqual(download(),source())
        self.assertEqual([call.args[0] for call in sleep.call_args_list],[5,15])

    @patch('refresh.sleep')
    @patch('refresh.urlopen')
    def test_bounded_retry_and_no_immediate_retry_on_refusal(self, open_url, sleep):
        open_url.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError): download()
        self.assertEqual(open_url.call_count,3)
        for status, headers in [(403,{}),(429,{}),(503,{'Retry-After':'300'})]:
            open_url.reset_mock()
            open_url.side_effect = HTTPError('url',status,'stop',headers,None)
            with self.assertRaises(HTTPError): download()
            self.assertEqual(open_url.call_count,1)
