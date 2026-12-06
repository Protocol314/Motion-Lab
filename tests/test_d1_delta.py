"""Guarded reversible in-place D1 updates; isolated local data only."""
from copy import deepcopy
from contextlib import closing
import json
import os
from pathlib import Path
import random
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from scripts.build import build_database
from scripts.build_d1_delta import (MAX_DATABASE_BYTES, MAX_STATEMENT_BYTES, _apply_fixture_atomic,
    _clean_temporary, _fixture, _projection_digest, _source, _verify, build_delta)


def item(identifier='fixture', **changes):
    value={'id':identifier,'title':"A'); DROP TABLE items; -- 한글\0",'description':"before parent's\nsecond line",
        'category':'animation','license':'MIT','kind':'code','language':'css','access':'public',
        'sourceName':'Author','sourceUrl':'https://example.org/fixture','licenseUrl':'https://example.org/license',
        'licenseText':'The full preserved copyright notice','tags':['pulse'],'code':'.sample{opacity:1}',
        'analysis':{'domain':'motion','assetType':'animation','effects':['fade'],'components':['shape'],
            'useCases':['intro'],'techniques':['keyframes'],'properties':[],
            'evidence':{'basis':'code','confidence':'high','summaryKO':'테스트','summaryEN':'sample','signals':['fixture']}}}
    value.update(changes);return value


def write(path, items, *, aliases=None, updated='2026-10-27'):
    build_database(path,{'items':items,'aliases':aliases or {},'stats':{'total':len(items)},'updatedAt':updated,'version':1})


class D1DeltaTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.baseline=self.root/'before.sqlite';self.current=self.root/'data/motionlab.sqlite'
        self.current.parent.mkdir();self.output=self.root/'delta'
        self.before=item();self.after=item(description='after-specific-token',code='.sample{opacity:.5}')

    def prepare(self,before=None,after=None,old_aliases=None,new_aliases=None):
        write(self.baseline,before or [self.before],aliases=old_aliases)
        write(self.current,after or [self.after],aliases=new_aliases)

    def build(self):return build_delta(self.root,baseline=self.baseline,output=self.output)

    def test_full_roundtrip_sources_not_executed_and_source_bytes_preserved(self):
        self.prepare()
        baseline=self.baseline.read_bytes();current=self.current.read_bytes();receipt=self.build()
        self.assertEqual((receipt['items'],receipt['changedItems'],receipt['changedFtsRows']),(1,1,1))
        self.assertTrue(receipt['verification']['forwardProjectionEqualsNew'])
        self.assertTrue(receipt['verification']['rollbackProjectionEqualsOld'])
        self.assertTrue(receipt['verification']['lateFailureRestoredOriginalProjection'])
        self.assertTrue(receipt['verification']['beforeimageReplayRejected'])
        self.assertEqual(self.baseline.read_bytes(),baseline);self.assertEqual(self.current.read_bytes(),current)
        sql=(self.output/'forward.sql').read_text(encoding='utf-8')
        self.assertNotIn('BEGIN;',sql);self.assertNotIn('COMMIT;',sql)
        self.assertIn('CAST(',sql);self.assertIn("'delete'",sql)
        self.assertLess(receipt['forward']['largestStatementBytes'],MAX_STATEMENT_BYTES)
        self.assertEqual({p.name for p in self.output.iterdir()},{'forward.sql','rollback.sql','receipt.json'})

    def test_non_ascii_nul_quotes_and_semicolons_are_data_not_grammar(self):
        self.prepare(after=[item(description="literal '; DELETE FROM aliases; --\0끝")])
        receipt=self.build();self.assertEqual(receipt['changedItems'],1)
        self.assertTrue(receipt['verification']['sqliteQuickCheck']=='ok')

    def test_large_random_payload_uses_bounded_blob_chunks(self):
        rng=random.Random(490);code=''.join(rng.choices('0123456789abcdef',k=170_000))
        self.prepare(after=[item(code=code)])
        receipt=self.build()
        self.assertIn('payload=CAST(payload||',(self.output/'forward.sql').read_text())
        self.assertLess(receipt['forward']['largestStatementBytes'],100_000)
        self.assertEqual(receipt['changedFtsRows'],0)

    def test_normalized_facets_and_discovery_follow_changed_payload(self):
        changed=deepcopy(self.after);changed['analysis']['effects']=['slide'];changed['analysis']['components']=['stroke','shape']
        self.prepare(after=[changed]);receipt=self.build()
        self.assertTrue(receipt['verification']['allPayloadFacetsDiscoveryMetadataAliasesAndFtsPostingsCompared'])

    def test_identity_removal_and_rowid_reordering_rejected(self):
        self.prepare(before=[item('one'),item('two')],after=[item('two'),item('one')])
        with self.assertRaisesRegex(ValueError,'ID and rowid'):self.build()
        self.assertFalse(self.output.exists())
        write(self.current,[item('one')])
        with self.assertRaisesRegex(ValueError,'add or remove'):self.build()

    def test_alias_remapping_and_existing_outputs_rejected(self):
        self.prepare(before=[item('one'),item('two')],after=[item('one'),item('two')],old_aliases={'old':'one'},new_aliases={'old':'two'})
        with self.assertRaisesRegex(ValueError,'remap aliases'):self.build()
        self.output.mkdir()
        with self.assertRaisesRegex(ValueError,'new directory'):self.build()

    def test_changed_row_and_file_budgets_fail_closed(self):
        self.prepare()
        with patch('scripts.build_d1_delta.MAX_CHANGED',0),self.assertRaisesRegex(ValueError,'budget'):self.build()
        with patch('scripts.build_d1_delta.MAX_SQL_BYTES',300),self.assertRaisesRegex(ValueError,'limit|budget'):self.build()
        self.assertFalse(self.output.exists())

    def test_missing_source_fts_or_inconsistent_facets_rejected(self):
        self.prepare()
        with closing(sqlite3.connect(self.current)) as c, c:c.execute('DELETE FROM facets WHERE field=?',('effect',))
        with self.assertRaisesRegex(ValueError,'facets disagree'):self.build()
        write(self.current,[self.after])
        with closing(sqlite3.connect(self.current)) as c, c:c.execute('DELETE FROM item_search')
        with self.assertRaisesRegex(ValueError,'FTS row count'):self.build()

    def test_beforeimage_guard_mismatch_rolls_back_with_no_guard_table_left(self):
        self.prepare();self.build()
        with _source(self.baseline,self.root) as (source,_):remote=_fixture(source,self.root/'fixture.sqlite')
        self.addCleanup(remote.close)
        remote.execute('UPDATE items SET title=?',('different remote value',));remote.commit()
        original=_projection_digest(remote)
        with self.assertRaises(sqlite3.IntegrityError):_apply_fixture_atomic(remote,(self.output/'forward.sql').read_text())
        self.assertEqual(_projection_digest(remote),original)
        self.assertIsNone(remote.execute("SELECT name FROM sqlite_master WHERE name='_motionlab_delta_guard'").fetchone())

    def test_unchanged_database_has_no_item_updates(self):
        self.prepare(after=[self.before]);receipt=self.build()
        self.assertEqual(receipt['changedItems'],0)
        self.assertNotIn('UPDATE items SET',(self.output/'forward.sql').read_text())

    def test_escape_and_hardlink_sources_rejected(self):
        self.prepare()
        with self.assertRaises(ValueError):build_delta(self.root,baseline=self.baseline,output=self.root/'..'/'escape')
        linked=self.root/'linked.sqlite'
        try:os.link(self.baseline,linked)
        except OSError:self.skipTest('Hard links unavailable')
        with self.assertRaisesRegex(ValueError,'unlinked'):build_delta(self.root,baseline=linked,output=self.output)

    def test_existing_guard_table_causes_whole_file_failure(self):
        self.prepare();self.build()
        with _source(self.baseline,self.root) as (source,_):remote=_fixture(source,self.root/'fixture.sqlite')
        self.addCleanup(remote.close)
        remote.execute('CREATE TABLE _motionlab_delta_guard(n)');remote.commit()
        original=_projection_digest(remote)
        with self.assertRaises(sqlite3.OperationalError):_apply_fixture_atomic(remote,(self.output/'forward.sql').read_text())
        self.assertEqual(_projection_digest(remote),original)

    def test_second_fixture_creation_failure_closes_the_first_connection(self):
        first_path=self.root/'first-opened.sqlite'
        first=sqlite3.connect(first_path)
        self.addCleanup(first.close)
        with patch('scripts.build_d1_delta._fixture',side_effect=[first,sqlite3.OperationalError('second fixture unavailable')]):
            with self.assertRaisesRegex(sqlite3.OperationalError,'second fixture unavailable'):
                _verify(None,None,self.root)
        with self.assertRaises(sqlite3.ProgrammingError):first.execute('SELECT 1')
        # Windows refuses deletion while SQLite still owns the file handle.
        first_path.unlink()
        self.assertFalse(first_path.exists())

    def test_first_write_failure_cleans_empty_owned_file_without_masking_error(self):
        self.prepare()
        before_bytes=self.baseline.read_bytes();current_bytes=self.current.read_bytes()
        with patch('scripts.build_d1_delta._Writer.write',side_effect=OSError('original disk-write failure')):
            with self.assertRaisesRegex(OSError,'original disk-write failure'):self.build()
        self.assertFalse(self.output.exists())
        self.assertEqual(list(self.root.glob('.motionlab-d1-delta-*')),[])
        self.assertEqual(self.baseline.read_bytes(),before_bytes)
        self.assertEqual(self.current.read_bytes(),current_bytes)

    def test_empty_cleanup_file_keeps_hardlink_and_maximum_size_defenses(self):
        directory=self.root/'.motionlab-d1-delta-failed-write';directory.mkdir()
        outside=self.root/'outside-empty.sql';outside.write_bytes(b'')
        linked=directory/'forward.sql'
        try:os.link(outside,linked)
        except OSError:self.skipTest('Hard links unavailable')
        with self.assertRaisesRegex(ValueError,'unlinked'):_clean_temporary(directory,self.root)
        self.assertTrue(outside.exists());linked.unlink()
        with linked.open('wb') as stream:stream.truncate(MAX_DATABASE_BYTES+1)
        with self.assertRaisesRegex(ValueError,'bounded'):_clean_temporary(directory,self.root)
        linked.unlink();directory.rmdir()


if __name__=='__main__':unittest.main()
