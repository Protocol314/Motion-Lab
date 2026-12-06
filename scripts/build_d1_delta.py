"""Export guarded, reversible D1 updates without changing IDs or row IDs.

The generated SQL has no BEGIN/COMMIT. Execute EACH WHOLE file only through
Wrangler's remote --file atomic ingest, never as independent statements or
ordinary API batches. D1 temporarily blocks queries during that import. The
local transactional fixture proves our forward/rollback data and FTS behavior;
it is not independent evidence of Cloudflare's service-level import atomicity.
"""
from contextlib import ExitStack, contextmanager
import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from motionlab.analysis_schema import ANALYSIS_FILTERS  # noqa: E402
from motionlab.payload_codec import decode_payload  # noqa: E402
from motionlab.validation import validate_id  # noqa: E402
from scripts.analyze import analysis_terms  # noqa: E402
from scripts.build_cloudflare import SCHEMA, discovery_entry  # noqa: E402
from scripts.package import checked_path  # noqa: E402

MAX_DATABASE_BYTES = 256 * 1024 * 1024
MAX_BODY_BYTES = 8 * 1024 * 1024
MAX_SQL_BYTES = 8 * 1024 * 1024
MAX_STATEMENT_BYTES = 100_000
MAX_CHANGED = 500
MAX_ITEMS = 20_000
MAX_ALIASES = 20_000
MAX_POSTINGS = 5_000_000
BLOB_CHUNK = 30_000
TEXT_CHUNK = 15_000
IDENTITY_CHUNK = 200
GUARD = '_motionlab_delta_guard'

# SQL templates and identifiers are constants; every value is bound to SQLite
# quote()/printf(). Collected data never becomes SQL grammar or a format string.
RENDER = {
 'counts': ("SELECT printf(?,?,?,?,?)", "INSERT INTO _motionlab_delta_guard SELECT CASE WHEN (SELECT COUNT(*) FROM items)=%s AND (SELECT COUNT(*) FROM item_search)=%s AND (SELECT COUNT(*) FROM aliases)=%s AND (SELECT COUNT(*) FROM metadata)=%s THEN 1 ELSE 0 END"),
 'ids': ("SELECT printf(?,?)", "INSERT INTO _motionlab_delta_guard SELECT CASE WHEN NOT EXISTS (SELECT 1 FROM json_each(%s) AS e LEFT JOIN items AS i ON i.rowid=json_extract(e.value,'$[0]') LEFT JOIN item_search AS s ON s.rowid=i.rowid WHERE i.id IS NOT json_extract(e.value,'$[1]') OR s.rowid IS NULL) THEN 1 ELSE 0 END"),
 'aliases': ("SELECT printf(?,?)", "INSERT INTO _motionlab_delta_guard SELECT CASE WHEN NOT EXISTS (SELECT 1 FROM json_each(%s) AS e LEFT JOIN aliases AS a ON a.alias=json_extract(e.value,'$[0]') WHERE a.item_id IS NOT json_extract(e.value,'$[1]') OR a.variant_id IS NOT json_extract(e.value,'$[2]')) THEN 1 ELSE 0 END"),
 'metadata_guard': ("SELECT printf(?,?,?)", "INSERT INTO _motionlab_delta_guard SELECT CASE WHEN EXISTS (SELECT 1 FROM metadata WHERE key=%s AND value IS %s) THEN 1 ELSE 0 END"),
 'scalar_guard': ("SELECT printf(?,?,?,?,?,?,?,?,?,?,?)", "INSERT INTO _motionlab_delta_guard SELECT CASE WHEN EXISTS (SELECT 1 FROM items WHERE rowid=%s AND id IS %s AND title IS %s AND category IS %s AND license IS %s AND kind IS %s AND access IS %s AND typeof(payload)='blob' AND length(payload)=%s AND length(facets)=%s AND length(discovery)=%s) THEN 1 ELSE 0 END"),
 'blob_guard': ("SELECT printf(?,?,?,?,?)", "INSERT INTO _motionlab_delta_guard SELECT CASE WHEN EXISTS (SELECT 1 FROM items WHERE rowid=%s AND substr(payload,%s,%s) IS %s) THEN 1 ELSE 0 END"),
 'facets_guard': ("SELECT printf(?,?,?,?,?)", "INSERT INTO _motionlab_delta_guard SELECT CASE WHEN EXISTS (SELECT 1 FROM items WHERE rowid=%s AND substr(facets,%s,%s) IS %s) THEN 1 ELSE 0 END"),
 'discovery_guard': ("SELECT printf(?,?,?,?,?)", "INSERT INTO _motionlab_delta_guard SELECT CASE WHEN EXISTS (SELECT 1 FROM items WHERE rowid=%s AND substr(discovery,%s,%s) IS %s) THEN 1 ELSE 0 END"),
 'update': ("SELECT printf(?,?,?,?,?,?,?,?,?,?,?)", "UPDATE items SET title=%s,category=%s,license=%s,kind=%s,access=%s,payload=%s,facets=%s,discovery=%s WHERE rowid=%s AND id=%s"),
 'append': ("SELECT printf(?,?,?,?)", "UPDATE items SET payload=CAST(payload||%s AS BLOB) WHERE rowid=%s AND id=%s"),
 'search_delete': ("SELECT printf(?,?,?,?,?,?,?,?)", "INSERT INTO item_search(item_search,rowid,title,description,category,tags,sourceName,analysis) VALUES ('delete',%s,%s,%s,%s,%s,%s,%s)"),
 'search_insert': ("SELECT printf(?,?,?,?,?,?,?,?)", "INSERT INTO item_search(rowid,title,description,category,tags,sourceName,analysis) VALUES (%s,%s,%s,%s,%s,%s,%s)"),
 'metadata_update': ("SELECT printf(?,?,?)", "UPDATE metadata SET value=%s WHERE key=%s"),
}
CHANGE_GUARD = "INSERT INTO _motionlab_delta_guard SELECT CASE WHEN changes()=1 THEN 1 ELSE 0 END"


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def _ordinary(path, root):
    info = checked_path(path, root)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError('D1 delta input must be an ordinary, unlinked file')
    if not 0 < info.st_size <= MAX_DATABASE_BYTES:
        raise ValueError('D1 delta source database exceeds its size limit')
    return info


def _hash_file(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def _render(formatter, operation, values):
    query, template = RENDER[operation]
    quoted = []
    for value in values:
        if type(value) not in (str, bytes, int):
            raise ValueError('Unsupported D1 delta SQL value')
        if isinstance(value, str) and '\0' in value:
            quoted.append(formatter.execute("SELECT printf('CAST(%s AS TEXT)',quote(?))", (value.encode(),)).fetchone()[0])
        else:
            quoted.append(formatter.execute('SELECT quote(?)', (value,)).fetchone()[0])
    return formatter.execute(query, (template, *quoted)).fetchone()[0]


@contextmanager
def _source(path, root):
    _ordinary(path, root)
    before = _hash_file(path)
    connection = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
    try:
        connection.enable_load_extension(False)
        connection.execute('PRAGMA query_only=ON')
        connection.execute('PRAGMA trusted_schema=OFF')
        connection.execute('BEGIN')
        schemas = dict(connection.execute("SELECT name,sql FROM sqlite_master WHERE type='table' AND name IN ('items','facets','metadata','aliases','item_search')"))
        if set(schemas) != {'items', 'facets', 'metadata', 'aliases', 'item_search'}:
            raise ValueError('D1 delta requires the maintained source schema')
        if any(not schemas[k].lstrip().upper().startswith('CREATE TABLE') for k in ('items', 'facets', 'metadata', 'aliases')):
            raise ValueError('D1 delta source tables must be ordinary tables')
        if 'using fts5' not in schemas['item_search'].lower() or 'content=' in schemas['item_search'].lower().replace(' ', ''):
            raise ValueError('D1 delta needs readable full-content source FTS')
        yield connection, before
        _ordinary(path, root)
        if _hash_file(path) != before:
            raise ValueError('A source database changed while exporting the D1 delta')
    finally:
        connection.close()


def _expected_search(rowid, item):
    variants = item.get('variants', [item])
    if not isinstance(variants, list) or not 1 <= len(variants) <= 64:
        raise ValueError('D1 delta source variant count is outside its bound')
    result = (rowid,
        ' '.join(value for v in variants for value in (v['id'], v['title']))[:24_000],
        ' '.join(v['description'] for v in variants)[:24_000], item['category'],
        ' '.join(tag for v in variants for tag in v['tags'])[:24_000],
        ' '.join(dict.fromkeys(v['sourceName'] for v in variants))[:24_000],
        analysis_terms(item['analysis']))
    if any(not isinstance(v, str) for v in result[1:]) or sum(len(v.encode()) for v in result[1:]) > MAX_BODY_BYTES:
        raise ValueError('D1 delta FTS source exceeds its text limit')
    return result


def _rows(connection):
    count = connection.execute('SELECT COUNT(*) FROM items').fetchone()[0]
    if not 1 <= count <= MAX_ITEMS:
        raise ValueError('D1 delta item count is outside its bound')
    if connection.execute('SELECT COUNT(*) FROM item_search').fetchone()[0] != count:
        raise ValueError('Source FTS row count differs from items')
    for row in connection.execute('SELECT rowid,id,title,category,license,kind,access,payload FROM items ORDER BY rowid'):
        rowid, identifier, title, category, license_name, kind, access, payload = row
        if type(rowid) is not int or not 1 <= rowid <= 2**53 - 1 or not isinstance(payload, bytes) or len(payload) > MAX_BODY_BYTES:
            raise ValueError('Invalid D1 delta row identity or packed body')
        validate_id(identifier)
        if any(not isinstance(v, str) or len(v.encode()) > 32_000 for v in row[1:7]):
            raise ValueError('Invalid D1 delta scalar field')
        item = decode_payload(payload)
        if tuple(item.get(k) for k in ('id', 'title', 'category', 'license', 'kind', 'access')) != row[1:7]:
            raise ValueError('Source scalar fields disagree with payload')
        facets = {key: [] for key in ANALYSIS_FILTERS}
        for key, value in connection.execute('SELECT field,value FROM facets WHERE item_id=? ORDER BY field,value', (identifier,)):
            if key not in facets or value not in ANALYSIS_FILTERS[key] or value in facets[key]:
                raise ValueError('Invalid or repeated source facet')
            facets[key].append(value)
        analysis = item['analysis']
        expected_facets = {'asset_type': [analysis['assetType']], 'domain': [analysis['domain']] if kind != 'reference' else [],
            'effect': analysis['effects'], 'component': analysis['components'], 'use_case': analysis['useCases'],
            'basis': [analysis['evidence']['basis']]}
        if facets != {k: sorted(v) for k, v in expected_facets.items()}:
            raise ValueError('Source normalized facets disagree with payload')
        fts = connection.execute('SELECT rowid,title,description,category,tags,sourceName,analysis FROM item_search WHERE rowid=?', (rowid,)).fetchone()
        if fts != _expected_search(rowid, item):
            raise ValueError('Source FTS fields disagree with the maintained indexing recipe')
        facets_json, discovery_json = _json(facets), _json(discovery_entry(item))
        if max(len(facets_json.encode()), len(discovery_json.encode())) > MAX_BODY_BYTES:
            raise ValueError('D1 delta JSON body exceeds8 MiB')
        yield (*row, facets_json, discovery_json), fts


def _aux(connection):
    if connection.execute('SELECT COUNT(*) FROM aliases').fetchone()[0] > MAX_ALIASES:
        raise ValueError('D1 delta alias count exceeds its bound')
    if connection.execute('SELECT COUNT(*) FROM metadata').fetchone()[0] != 3:
        raise ValueError('D1 delta requires exactly three metadata keys')
    aliases = connection.execute('SELECT alias,item_id,variant_id FROM aliases ORDER BY alias').fetchall()
    if len(aliases) > MAX_ALIASES:
        raise ValueError('D1 delta alias count exceeds its bound')
    for alias in aliases:
        for identifier in alias:
            validate_id(identifier)
        if alias[0] != alias[2] or alias[0] == alias[1]:
            raise ValueError('Invalid D1 delta alias mapping')
    metadata = dict(connection.execute('SELECT key,value FROM metadata ORDER BY key'))
    if set(metadata) != {'stats', 'updatedAt', 'version'} or any(not isinstance(v, str) or len(v.encode()) > MAX_BODY_BYTES for v in metadata.values()):
        raise ValueError('Invalid or oversized source metadata')
    return aliases, metadata


class _Writer:
    def __init__(self, path):
        self.stream = path.open('xb')
        self.bytes = self.count = self.largest = 0

    def write(self, statement):
        body = (statement + ';\n').encode()
        if len(body) >= MAX_STATEMENT_BYTES or self.bytes + len(body) > MAX_SQL_BYTES:
            raise ValueError('D1 delta statement/file exceeds its hard limit')
        self.stream.write(body)
        self.bytes += len(body); self.count += 1; self.largest = max(self.largest, len(body))

    def close(self):
        self.stream.close()


def _guard_row(writer, formatter, row):
    rowid, identifier, title, category, license_name, kind, access, payload, facets, discovery = row
    writer.write(_render(formatter, 'scalar_guard', (rowid, identifier, title, category, license_name, kind, access, len(payload), len(facets), len(discovery))))
    for offset in range(0, len(payload), BLOB_CHUNK):
        part = payload[offset:offset+BLOB_CHUNK]
        writer.write(_render(formatter, 'blob_guard', (rowid, offset+1, len(part), part)))
    for operation, value in (('facets_guard', facets), ('discovery_guard', discovery)):
        for offset in range(0, len(value), TEXT_CHUNK):
            part = value[offset:offset+TEXT_CHUNK]
            writer.write(_render(formatter, operation, (rowid, offset+1, len(part), part)))


def _write_direction(path, identities, aliases, before_meta, after_meta, changes):
    formatter = sqlite3.connect(':memory:'); writer = _Writer(path)
    try:
        writer.write('CREATE TABLE _motionlab_delta_guard (n INTEGER NOT NULL CHECK(n=1))')
        writer.write(_render(formatter, 'counts', (len(identities), len(identities), len(aliases), len(before_meta))))
        for start in range(0, len(identities), IDENTITY_CHUNK):
            writer.write(_render(formatter, 'ids', (_json(identities[start:start+IDENTITY_CHUNK]),)))
        for start in range(0, len(aliases), IDENTITY_CHUNK):
            writer.write(_render(formatter, 'aliases', (_json(aliases[start:start+IDENTITY_CHUNK]),)))
        for key, value in before_meta.items():
            writer.write(_render(formatter, 'metadata_guard', (key, value)))
        for old, new, old_fts, new_fts in changes:
            _guard_row(writer, formatter, old)
        for old, new, old_fts, new_fts in changes:
            rowid, identifier, title, category, license_name, kind, access, payload, facets, discovery = new
            writer.write(_render(formatter, 'update', (title, category, license_name, kind, access, payload[:BLOB_CHUNK], facets, discovery, rowid, identifier)))
            writer.write(CHANGE_GUARD)
            for offset in range(BLOB_CHUNK, len(payload), BLOB_CHUNK):
                writer.write(_render(formatter, 'append', (payload[offset:offset+BLOB_CHUNK], rowid, identifier)))
                writer.write(CHANGE_GUARD)
            if old_fts != new_fts:
                writer.write(_render(formatter, 'search_delete', old_fts))
                writer.write(_render(formatter, 'search_insert', new_fts))
        for key, value in after_meta.items():
            if before_meta[key] != value:
                writer.write(_render(formatter, 'metadata_update', (value, key))); writer.write(CHANGE_GUARD)
        for old, new, old_fts, new_fts in changes:
            _guard_row(writer, formatter, new)
        for key, value in after_meta.items():
            writer.write(_render(formatter, 'metadata_guard', (key, value)))
        writer.write('DROP TABLE _motionlab_delta_guard')
        return {'bytes': writer.bytes, 'statements': writer.count, 'largestStatementBytes': writer.largest}
    finally:
        writer.close(); formatter.close()


def _fixture(source, destination):
    connection = sqlite3.connect(destination)
    try:
        for statement in SCHEMA: connection.execute(statement)
        for row, fts in _rows(source):
            connection.execute('INSERT INTO items(rowid,id,title,category,license,kind,access,payload,facets,discovery) VALUES (?,?,?,?,?,?,?,?,?,?)', row)
            connection.execute('INSERT INTO item_search(rowid,title,description,category,tags,sourceName,analysis) VALUES (?,?,?,?,?,?,?)', fts)
        aliases, metadata = _aux(source)
        connection.executemany('INSERT INTO aliases(alias,item_id,variant_id) VALUES (?,?,?)', aliases)
        connection.executemany('INSERT INTO metadata(key,value) VALUES (?,?)', metadata.items())
        connection.commit()
        return connection
    except Exception:
        connection.close(); raise


def _projection_digest(connection):
    digests = {}
    queries = {
        'items': 'SELECT rowid,id,title,category,license,kind,access,payload,facets,discovery FROM items ORDER BY rowid',
        'metadata': 'SELECT key,value FROM metadata ORDER BY key',
        'aliases': 'SELECT alias,item_id,variant_id FROM aliases ORDER BY alias',
    }
    connection.execute("CREATE VIRTUAL TABLE temp._motionlab_delta_vocab USING fts5vocab(main,item_search,instance)")
    queries['ftsPostings'] = 'SELECT term,doc,col,offset FROM temp._motionlab_delta_vocab ORDER BY term,doc,col,offset'
    try:
        for key, query in queries.items():
            digest = hashlib.sha256(); count = 0
            for row in connection.execute(query):
                count += 1
                if key == 'ftsPostings' and count > MAX_POSTINGS:
                    raise ValueError('D1 delta FTS verification exceeds its posting bound')
                for value in row:
                    tag = b'b' if isinstance(value, bytes) else b's' if isinstance(value, str) else b'i'
                    body = value if isinstance(value, bytes) else str(value).encode()
                    digest.update(tag + str(len(body)).encode() + b':'); digest.update(body)
                digest.update(b'\n')
            digests[key] = {'rows': count, 'sha256': digest.hexdigest()}
    finally:
        connection.execute('DROP TABLE temp._motionlab_delta_vocab')
    return digests


def _apply_fixture_atomic(connection, sql):
    """Local fixture wrapper ONLY; output files never contain these statements."""
    if len(sql.encode()) > MAX_SQL_BYTES:
        raise ValueError('D1 delta fixture SQL exceeds its bound')
    try:
        connection.executescript('BEGIN IMMEDIATE;\n' + sql + '\nCOMMIT;\n')
    except Exception:
        connection.rollback(); raise


def _verify(old, new, directory):
    with ExitStack() as resources:
        remote = _fixture(old, directory/'fixture.sqlite')
        resources.callback(remote.close)
        expected = _fixture(new, directory/'expected.sqlite')
        resources.callback(expected.close)
        original = _projection_digest(remote); target = _projection_digest(expected)
        forward = (directory/'forward.sql').read_text(encoding='utf-8')
        rollback = (directory/'rollback.sql').read_text(encoding='utf-8')
        # Force a late failure after all writes: local rollback must restore data,
        # FTS postings, metadata and the absence of the regular guard table.
        try:
            _apply_fixture_atomic(remote, forward + '\nINSERT INTO _motionlab_missing_table VALUES(1);')
        except sqlite3.Error:
            pass
        else:
            raise ValueError('Forced late fixture failure unexpectedly succeeded')
        if _projection_digest(remote) != original:
            raise ValueError('Late fixture failure did not roll back exactly')
        _apply_fixture_atomic(remote, forward)
        if _projection_digest(remote) != target:
            raise ValueError('D1 delta forward differs from the new full export projection')
        # Beforeimage guards reject a replay against an already-updated catalog.
        if original != target:
            try: _apply_fixture_atomic(remote, forward)
            except sqlite3.Error: pass
            else: raise ValueError('D1 delta beforeimage replay guard failed')
            if _projection_digest(remote) != target:
                raise ValueError('Failed replay changed the fixture')
        _apply_fixture_atomic(remote, rollback)
        if _projection_digest(remote) != original:
            raise ValueError('D1 delta rollback does not restore the baseline')
        if remote.execute('PRAGMA quick_check').fetchone() != ('ok',):
            raise ValueError('D1 delta fixture quick_check failed')
        return {'forwardProjectionEqualsNew': True, 'rollbackProjectionEqualsOld': True,
            'lateFailureRestoredOriginalProjection': True, 'beforeimageReplayRejected': original != target,
            'allPayloadFacetsDiscoveryMetadataAliasesAndFtsPostingsCompared': True,
            'baselineProjection': original, 'newProjection': target, 'sqliteQuickCheck': 'ok',
            'localAtomicWrapperOnly': True, 'cloudflareAtomicityRequiresWholeWranglerRemoteFileImport': True}


def _clean_temporary(directory, root):
    directory = directory.absolute()
    checked_path(directory, root)
    if not directory.name.startswith('.motionlab-d1-delta-') or not directory.resolve().is_relative_to(root.resolve()):
        raise ValueError('Refusing D1 delta cleanup outside its owned temporary directory')
    allowed = {'forward.sql', 'rollback.sql', 'receipt.json', 'fixture.sqlite', 'expected.sqlite',
               'fixture.sqlite-journal', 'expected.sqlite-journal'}
    for path in directory.iterdir():
        if path.name not in allowed:
            raise ValueError('Unknown file in owned D1 delta temporary directory')
        # Failed exclusive writes can legitimately leave an empty owned file.
        # Cleanup keeps the same path/reparse/hardlink/maximum-size defenses,
        # but the positive-size requirement applies only to readable inputs.
        info = checked_path(path, root)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or not 0 <= info.st_size <= MAX_DATABASE_BYTES):
            raise ValueError('D1 delta cleanup requires bounded ordinary, unlinked files')
    for path in directory.iterdir(): path.unlink()
    directory.rmdir()


def build_delta(root=ROOT, *, baseline, output):
    root = Path(root).absolute(); checked_path(root, root)
    baseline = (root/Path(baseline)).absolute()
    current = root/'data/motionlab.sqlite'
    output = (root/Path(output)).absolute()
    if baseline == current:
        raise ValueError('D1 delta baseline and current database must differ')
    if checked_path(output, root, missing=True) is not None:
        raise ValueError('D1 delta output must be a new directory')
    checked_path(output.parent, root)
    temporary = Path(tempfile.mkdtemp(prefix='.motionlab-d1-delta-', dir=output.parent))
    checked_path(temporary, root)
    try:
        with _source(baseline, root) as (old, old_hash), _source(current, root) as (new, new_hash):
            old_aliases, old_meta = _aux(old); new_aliases, new_meta = _aux(new)
            if old_aliases != new_aliases or set(old_meta) != set(new_meta):
                raise ValueError('D1 delta cannot add, remove or remap aliases/metadata keys')
            identities, changes = [], []
            old_rows, new_rows = iter(_rows(old)), iter(_rows(new))
            changed_bytes = 0
            while True:
                before, after = next(old_rows, None), next(new_rows, None)
                if before is None or after is None:
                    if before is not None or after is not None:
                        raise ValueError('D1 delta cannot add or remove items')
                    break
                old_row, old_fts = before; new_row, new_fts = after
                if old_row[:2] != new_row[:2]:
                    raise ValueError('D1 delta requires every original ID and rowid to remain identical')
                identities.append(old_row[:2])
                if old_row != new_row or old_fts != new_fts:
                    changes.append((old_row, new_row, old_fts, new_fts))
                    changed_bytes += len(old_row[7])+len(new_row[7])
                    if len(changes) > MAX_CHANGED or changed_bytes > MAX_SQL_BYTES//2:
                        raise ValueError('D1 delta changed-row/body budget exceeded')
            counts = _write_direction(temporary/'forward.sql', identities, old_aliases, old_meta, new_meta, changes)
            reverse = [(b,a,bf,af) for a,b,af,bf in changes]
            back_counts = _write_direction(temporary/'rollback.sql', identities, old_aliases, new_meta, old_meta, reverse)
            verification = _verify(old, new, temporary)
            for name in ('fixture.sqlite','expected.sqlite'):
                path=temporary/name;_ordinary(path,root);path.unlink()
            receipt = {'version':1,'items':len(identities),'changedItems':len(changes),'changedIds':[x[0][1] for x in changes],
                'changedFtsRows':sum(a!=b for _,_,a,b in changes),'aliases':len(old_aliases),'aliasesUnchanged':True,
                'allOriginalIdsAndRowidsUnchanged':True,'metadataChanged':[k for k in old_meta if old_meta[k]!=new_meta[k]],
                'baseline':{'path':baseline.relative_to(root).as_posix(),'sha256':old_hash},
                'current':{'path':current.relative_to(root).as_posix(),'sha256':new_hash},
                'forward':{**counts,'sha256':_hash_file(temporary/'forward.sql')},
                'rollback':{**back_counts,'sha256':_hash_file(temporary/'rollback.sql')},
                'limits':{'changedRows':MAX_CHANGED,'payloadBytes':MAX_BODY_BYTES,'sqlFileBytes':MAX_SQL_BYTES,'statementBytesExclusive':MAX_STATEMENT_BYTES},
                'verification':verification,'remoteActionsPerformed':False,
                'executionRequirement':'Each whole SQL file must be sent once through Wrangler remote --file atomic import. No BEGIN/COMMIT, no individually executed statements or ordinary non-atomic batches. D1 query availability is temporarily interrupted during ingest.',
                'contentlessFtsRequirement':'Remote FTS must equal the verified baseline index. Its stored columns are unreadable; exact baseline full-content columns are supplied to the special delete command. Local full posting equality verifies the generated changes.'}
            (temporary/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
        # Recheck links/existence before publishing our new, wholly owned directory.
        if checked_path(output,root,missing=True) is not None:raise ValueError('D1 delta output appeared during export')
        os.replace(temporary,output)
        return receipt
    finally:
        if temporary.exists():_clean_temporary(temporary,root)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--baseline',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    try:
        result=build_delta(args.root,baseline=args.baseline,output=args.output)
        print(json.dumps({key:result[key] for key in ('items','changedItems','changedFtsRows','aliases','forward','rollback')}))
    except (OSError,ValueError,sqlite3.Error) as error:
        print('D1 delta export failed: '+str(error),file=sys.stderr);sys.exit(1)
