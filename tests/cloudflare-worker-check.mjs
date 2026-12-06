// Executes the production handler against real SQLite/FTS5 and small streams.
// Only the two generated JSON imports are substituted; no build files are made.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { DatabaseSync } from 'node:sqlite';
import { createHash } from 'node:crypto';
import { deflateSync } from 'node:zlib';

const sha = value => createHash('sha256').update(value).digest('hex');
const encoded = value => Buffer.from(JSON.stringify(value));
const packed = value => Buffer.concat([Buffer.from('MLZ1\0'), deflateSync(encoded(value))]);
const MAX = 8 * 1024 * 1024;

// Node lacks the Workers primitive. Exercise the production native branch with
// its byte-only, exact-length contract; CPU behavior still needs a live check.
const fixedLengthCalls = [];
const previousFixedLength = Object.getOwnPropertyDescriptor(globalThis, 'FixedLengthStream');
class FixedLengthStreamShim extends TransformStream {
  constructor(length) {
    const expected = typeof length === 'bigint' ? Number(length) : length;
    if (!Number.isSafeInteger(expected) || expected < 0) throw new TypeError('Invalid fixed length');
    let received = 0;
    super({
      transform(chunk, controller) {
        if (!(chunk instanceof ArrayBuffer) && !ArrayBuffer.isView(chunk)) throw new TypeError('Byte chunks required');
        received += chunk.byteLength;
        if (received > expected) throw new TypeError('FixedLengthStream received too many bytes');
        controller.enqueue(chunk);
      },
      flush() {
        if (received !== expected) throw new TypeError('FixedLengthStream received too few bytes');
      },
    });
    fixedLengthCalls.push(expected);
  }
}
Object.defineProperty(globalThis, 'FixedLengthStream', { value: FixedLengthStreamShim, configurable: true, writable: true });

const bulkText = Buffer.from('{"version":1,"items":[{"id":"motion","code":"원본 <script> is text"}]}\n');
const wholeHash = sha(bulkText);
const chunks = [bulkText.subarray(0, 19), bulkText.subarray(19, 43), bulkText.subarray(43)];
const bulk = { version: 1, routes: { '/dist/catalog.json': {
  bytes: bulkText.length, sha256: wholeHash,
  parts: chunks.map((part, i) => ({ path: `/__bulk/${wholeHash}/${i}.bin`, bytes: part.length, sha256: sha(part) })),
} } };
const vocabulary = { categories: ['interaction', 'shape', 'reference'], kinds: ['code', 'palette', 'image', 'reference'],
  filters: { domain: ['motion', 'design'], asset_type: ['interaction', 'shape', 'reference'],
    effect: ['spring', 'wave'], component: ['shape', 'layer'], use_case: ['feedback', 'ambient', 'reference'],
    basis: ['code', 'reviewed-source', 'metadata'] } };
let source = await readFile(new URL('../cloudflare/worker.mjs', import.meta.url), 'utf8');
for (const [name, value] of [['defaultBulk', bulk], ['defaultVocabulary', vocabulary]]) {
  const pattern = new RegExp('^import ' + name + " from '[^']+' with \\{ type: 'json' \\};$", 'm');
  assert.match(source, pattern);
  source = source.replace(pattern, 'const ' + name + ' = ' + JSON.stringify(value) + ';');
}
const { createWorker } = await import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'));
const worker = createWorker();

const sqlite = new DatabaseSync(':memory:');
sqlite.exec(`CREATE TABLE items (id TEXT UNIQUE, title TEXT, category TEXT, license TEXT, kind TEXT, access TEXT, payload BLOB, facets TEXT, discovery TEXT);
CREATE VIRTUAL TABLE item_search USING fts5(title,description,category,tags,sourceName,analysis,content='',tokenize='unicode61 remove_diacritics 2');
CREATE TABLE aliases(alias TEXT PRIMARY KEY,item_id TEXT,variant_id TEXT);
CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);`);
const calls = [];
const DB = { prepare(sql) {
  return { bind(...bindings) {
    calls.push({ sql, bindings });
    return { async first() { return sqlite.prepare(sql).get(...bindings) ?? null; },
      async all() { return { results: sqlite.prepare(sql).all(...bindings) }; } };
  } };
} };
const analysis = { domain: 'motion', assetType: 'interaction', effects: ['spring'], components: ['shape', 'layer'],
  useCases: ['feedback'], evidence: { basis: 'reviewed-source', confidence: 'high' } };
const variant = { id: 'legacy-leaf', title: 'Original leaf', access: 'public', kind: 'code', category: 'interaction',
  license: 'MIT', licenseText: 'Exact notice\nCopyright (c) Author', code: 'const leaf = "원문";\r\n',
  sourceUrl: 'https://example.test/pinned/original', analysis };
const parent = { ...variant, id: 'motion-leaf', title: 'Spring canopy', code: 'canonical body',
  variants: [{ ...variant, id: 'motion-leaf', code: 'canonical body' }, variant], aliases: ['legacy-leaf'],
  consolidation: { variantCount: 2, variantRoles: { 'legacy-leaf': 'motion-variant' } },
  sourceName: 'Test author', licenseUrl: 'https://example.test/LICENSE', language: 'html' };
const reference = { id: 'ref-study', title: 'Study reference', access: 'public', kind: 'reference',
  category: 'reference', license: 'reference-only', code: null, sourceUrl: 'https://example.test/reference',
  sourceName: 'Test source', language: 'link', analysis: { ...analysis, domain: null,
    evidence: { basis: 'metadata', confidence: 'low' } }, referenceReview: {
    targetDomain: 'motion', resourceType: 'example', assetType: 'interaction', effects: ['spring'],
    components: ['shape'], useCases: ['reference'], evidence: { basis: 'metadata', confidence: 'low' },
    preview: { mode: 'illustration', code: 'DO NOT RETURN PREVIEW BODY', license: 'CC0-1.0' } } };
function index(item) {
  // Include hostile/unwanted large fields to prove the handler still projects.
  return { ...item, variantCount: 2, variantTitles: ['Spring canopy', 'Original leaf'], variantSourceNames: ['Test author'] };
}
function insert(item, payload = packed(item)) {
  const a = item.analysis;
  const facets = { domain: a.domain ? [a.domain] : [], asset_type: [a.assetType], effect: a.effects,
    component: a.components, use_case: a.useCases, basis: [a.evidence.basis] };
  const row = sqlite.prepare('INSERT INTO items(id,title,category,license,kind,access,payload,facets,discovery) VALUES(?,?,?,?,?,?,?,?,?)')
    .run(item.id, item.title, item.category, item.license, item.kind, item.access, payload, JSON.stringify(facets), JSON.stringify(index(item)));
  sqlite.prepare('INSERT INTO item_search(rowid,title,description,category,tags,sourceName,analysis) VALUES(?,?,?,?,?,?,?)')
    .run(Number(row.lastInsertRowid), item.title + ' ' + item.id, 'leaf wake canopy motion', item.category, 'leaf spring', item.sourceName ?? '', 'spring shape');
}
insert(parent); insert(reference);
insert({ ...parent, id: 'private-leaf', access: 'private', variants: [], aliases: [] });
sqlite.prepare('INSERT INTO aliases VALUES(?,?,?)').run('legacy-leaf', 'motion-leaf', 'legacy-leaf');
sqlite.prepare('INSERT INTO metadata VALUES(?,?)').run('stats', JSON.stringify({ total: 2, storedAssets: 1, domains: { motion: 1, design: 0 } }));

let rateAllowed = true, assetCalls = [], limiterCalls = [];
const assetBodies = new Map(bulk.routes['/dist/catalog.json'].parts.map((part, i) => [part.path, chunks[i]]));
const assetLengths = new Map(bulk.routes['/dist/catalog.json'].parts.map(part => [part.path, part.bytes]));
const env = { DB, API_RATE_LIMITER: { async limit(value) { limiterCalls.push(value); return { success: rateAllowed }; } },
  ASSETS: { async fetch(request) {
    assetCalls.push(request); const path = new URL(request.url).pathname;
    const body = assetBodies.get(path);
    if (body) {
      let position = 0;
      const stream = new ReadableStream({ pull(controller) {
        if (position >= body.length) { controller.close(); return; }
        const next = body.subarray(position, position + 7); position += next.length; controller.enqueue(next);
      } });
      return new Response(stream, { headers: assetLengths.has(path) ? { 'Content-Length': String(assetLengths.get(path)) } : {} });
    }
    if (path === '/dist/index.html') return new Response('<h1>Motion Lab</h1>', { headers: { 'Content-Type': 'text/html', 'Set-Cookie': 'unexpected=1' } });
    return new Response('Not found', { status: 404 });
  } } };
const pending = [];
const context = { waitUntil(value) { pending.push(value); } };
const request = (path, init = {}) => new Request('https://motion.test' + path, init);
const fetchWorker = (path, init) => worker.fetch(request(path, init), env, context);
async function json(path, status = 200, init) {
  const response = await fetchWorker(path, init); assert.equal(response.status, status, path);
  assert.equal(response.headers.get('X-Content-Type-Options'), 'nosniff');
  assert.equal(response.headers.get('Access-Control-Allow-Origin'), null);
  return response.json();
}
let checks = 0;
// Cross-origin access is a browser policy, not authorization: public GETs
// remain accessible without an Origin. Never reflect unlisted origins.
for (const origin of ['https://chatgpt.com', 'https://chat.openai.com', 'https://claude.ai',
  'https://gemini.google.com', 'https://aistudio.google.com']) {
  for (const method of ['GET', 'HEAD']) {
    const response = await fetchWorker('/api/stats', { method, headers: { Origin: origin } });
    assert.equal(response.status, 200); assert.equal(response.headers.get('Access-Control-Allow-Origin'), origin);
    assert.equal(response.headers.get('Access-Control-Allow-Credentials'), null);
    assert.equal(response.headers.get('Vary'), 'Origin');
    assert.equal(response.headers.get('X-Content-Type-Options'), 'nosniff');
    assert.match(response.headers.get('Content-Security-Policy'), /frame-ancestors 'none'/);
  }
}
for (const origin of ['null', 'http://chatgpt.com', 'https://chatgpt.com.evil.test',
  'https://evilchatgpt.com', 'https://chatgpt.com:443', 'https://claude.ai, https://evil.test']) {
  const response = await fetchWorker('/api/stats', { headers: { Origin: origin } });
  assert.equal(response.status, 200); assert.equal(response.headers.get('Access-Control-Allow-Origin'), null);
  assert.equal(response.headers.get('Access-Control-Allow-Credentials'), null);
  assert.equal(response.headers.get('Vary'), 'Origin');
}
const corsOrigin = 'https://chatgpt.com';
for (const path of ['/api/search-index?q=leaf&limit=12', '/api/items/motion-leaf', '/api/stats']) {
  const beforeQueries = calls.length, beforeRate = limiterCalls.length;
  const response = await fetchWorker(path, { method: 'OPTIONS', headers: {
    Origin: corsOrigin, 'Access-Control-Request-Method': 'GET', 'Access-Control-Request-Headers': 'accept, content-type',
  } });
  assert.equal(response.status, 204); assert.equal(await response.text(), '');
  assert.equal(response.headers.get('Access-Control-Allow-Origin'), corsOrigin);
  assert.equal(response.headers.get('Access-Control-Allow-Methods'), 'GET, HEAD');
  assert.equal(response.headers.get('Access-Control-Allow-Headers'), 'Accept, Content-Type');
  assert.equal(response.headers.get('Access-Control-Allow-Credentials'), null);
  assert.equal(response.headers.get('Vary'), 'Origin, Access-Control-Request-Method, Access-Control-Request-Headers');
  assert.equal(response.headers.get('X-Content-Type-Options'), 'nosniff');
  assert.equal(calls.length, beforeQueries); assert.equal(limiterCalls.length, beforeRate + 1);
}
const headPreflight = await fetchWorker('/api/stats', { method: 'OPTIONS', headers: {
  Origin: corsOrigin, 'Access-Control-Request-Method': 'HEAD',
} });
assert.equal(headPreflight.status, 204); assert.equal(headPreflight.headers.get('Access-Control-Allow-Origin'), corsOrigin);
const corsSearch = await fetchWorker('/api/search-index?q=leaf&limit=1', { headers: { Origin: corsOrigin } });
assert.equal(corsSearch.status, 200); assert.equal((await corsSearch.json()).items.length, 1);
assert.equal(corsSearch.headers.get('Access-Control-Allow-Origin'), corsOrigin);
for (const [path, headers] of [
  ['/api/stats', { Origin: 'https://chatgpt.com.evil.test', 'Access-Control-Request-Method': 'GET' }],
  ['/api/stats', { Origin: 'null', 'Access-Control-Request-Method': 'GET' }],
  ['/api/stats', { Origin: corsOrigin, 'Access-Control-Request-Method': 'POST' }],
  ['/api/stats', { Origin: corsOrigin, 'Access-Control-Request-Method': 'get' }],
  ['/api/stats', { Origin: corsOrigin, 'Access-Control-Request-Method': 'GET, HEAD' }],
  ['/api/stats', { Origin: corsOrigin, 'Access-Control-Request-Method': 'GET', 'Access-Control-Request-Headers': 'authorization' }],
  ['/api/stats', { Origin: corsOrigin, 'Access-Control-Request-Method': 'GET', 'Access-Control-Request-Headers': 'accept, x-forwarded-for' }],
  ['/api/stats', { Origin: corsOrigin, 'Access-Control-Request-Method': 'GET', 'Access-Control-Request-Headers': 'accept, accept' }],
  ['/api/unknown', { Origin: corsOrigin, 'Access-Control-Request-Method': 'GET' }],
  ['/api/items/bad%2Fid', { Origin: corsOrigin, 'Access-Control-Request-Method': 'GET' }],
  ['/api/stats', { 'Access-Control-Request-Method': 'GET' }],
]) {
  const response = await fetchWorker(path, { method: 'OPTIONS', headers });
  assert.equal(response.status, 403); assert.equal(response.headers.get('Access-Control-Allow-Origin'), null);
  assert.equal(response.headers.get('Access-Control-Allow-Credentials'), null);
}
for (const path of ['/api/search?limit=0', '/api/items/missing']) {
  const response = await fetchWorker(path, { headers: { Origin: corsOrigin } });
  assert.ok([400, 404].includes(response.status)); assert.equal(response.headers.get('Access-Control-Allow-Origin'), corsOrigin);
}
const methodBlocked = await fetchWorker('/api/stats', { method: 'POST', headers: { Origin: corsOrigin } });
assert.equal(methodBlocked.status, 405); assert.equal(methodBlocked.headers.get('Access-Control-Allow-Origin'), null);
const staticResponse = await fetchWorker('/dist/index.html', { headers: { Origin: corsOrigin } });
assert.equal(staticResponse.headers.get('Access-Control-Allow-Origin'), null);
const staticPreflight = await fetchWorker('/dist/index.html', { method: 'OPTIONS', headers: {
  Origin: corsOrigin, 'Access-Control-Request-Method': 'GET',
} });
assert.equal(staticPreflight.status, 405); assert.equal(staticPreflight.headers.get('Access-Control-Allow-Origin'), null);
const missingDB = await worker.fetch(request('/api/stats', { headers: { Origin: corsOrigin } }), { ...env, DB: null }, context);
assert.equal(missingDB.status, 503); assert.equal(missingDB.headers.get('Access-Control-Allow-Origin'), corsOrigin);
rateAllowed = false;
for (const init of [
  { headers: { Origin: corsOrigin } },
  { method: 'OPTIONS', headers: { Origin: corsOrigin, 'Access-Control-Request-Method': 'GET' } },
]) {
  const response = await fetchWorker('/api/stats', init);
  assert.equal(response.status, 429); assert.equal(response.headers.get('Retry-After'), '60');
  assert.equal(response.headers.get('Access-Control-Allow-Origin'), corsOrigin);
}
rateAllowed = true; checks++;
assert.deepEqual(await json('/api/stats'), { total: 2, storedAssets: 1, domains: { motion: 1, design: 0 } }); checks++;
let result = await json('/api/search');
assert.equal(result.total, 2); assert.equal(result.limit, 24); assert.equal(result.items.length, 2);
assert.ok(!result.items.some(x => x.access === 'private'));
result = await json('/api/search?q=canopy&domain=motion&effect=spring&component=shape&category=interaction&kind=code&basis=reviewed-source');
assert.equal(result.total, 1); assert.equal(result.items[0].id, parent.id); checks++;
const injectedLicense = "MIT' OR 1=1 --";
assert.equal((await json('/api/search?license=' + encodeURIComponent(injectedLicense))).total, 0);
assert.ok(calls.some(call => call.bindings.includes(injectedLicense)));
assert.ok(calls.every(call => !call.sql.includes(injectedLicense)));
assert.ok(calls.some(call => call.bindings.includes('$.domain') && call.bindings.includes('motion')));
assert.equal(sqlite.prepare('SELECT COUNT(*) AS n FROM items').get().n, 3); checks++;
assert.equal((await json('/api/search?q=' + encodeURIComponent('" OR * NOT (title:leaf)'))).total, 0);
assert.ok(calls.some(call => call.bindings.includes('"OR"* AND "NOT"* AND "title"* AND "leaf"*')));
assert.equal((await json('/api/search?q=!!!')).total, 0); checks++;
result = await json('/api/search-index');
assert.equal(result.limit, 12); assert.equal(result.total, 2);
const indexed = result.items.find(x => x.id === parent.id);
assert.equal(indexed.language, 'html'); assert.equal(indexed.licenseUrl, parent.licenseUrl);
assert.equal(indexed.code, undefined); assert.equal(indexed.licenseText, undefined); assert.equal(indexed.variants, undefined);
const indexedReference = result.items.find(x => x.id === reference.id);
assert.equal(indexedReference.referenceReview.assetType, 'interaction');
assert.deepEqual(indexedReference.referenceReview.evidence, reference.referenceReview.evidence);
assert.equal(indexedReference.referenceReview.preview.code, undefined); checks++;
const original = await json('/api/items/legacy-leaf');
assert.deepEqual(original, { ...variant, canonicalId: 'motion-leaf', variantRole: 'motion-variant' });
assert.deepEqual(await json('/api/items/motion-leaf'), parent);
const designFamily = { ...parent, consolidation: { ...parent.consolidation,
  variantRoles: { 'legacy-leaf': 'design-variant' } } };
sqlite.prepare('UPDATE items SET payload=? WHERE id=?').run(packed(designFamily), parent.id);
assert.deepEqual(await json('/api/items/legacy-leaf'),
  { ...variant, canonicalId: parent.id, variantRole: 'design-variant' });
sqlite.prepare('UPDATE items SET payload=? WHERE id=?').run(packed(parent), parent.id); checks++;
await json('/api/items/private-leaf', 404); await json('/api/items/missing', 404); checks++;
for (const path of ['/api/search?limit=0', '/api/search?limit=101', '/api/search?offset=100001',
  '/api/search?limit=true', '/api/search?limit=1&limit=2', '/api/search?q=a&q=b', '/api/search?unknown=x',
  '/api/search?query=x', '/api/search?domain=everything', '/api/search?kind=sql', '/api/search?effect=x',
  '/api/search?q=%00', '/api/search?q=%0A', '/api/search?q=' + 'a'.repeat(241),
  '/api/items/motion-leaf?q=x', '/api/stats?x=1', '/api/items/bad%2Fid', '/api/items/bad%00id']) await json(path, 400);
checks++;
let response = await fetchWorker('/api/stats', { method: 'HEAD' });
assert.equal(response.status, 200); assert.equal(await response.text(), ''); assert.ok(Number(response.headers.get('Content-Length')) > 0);
for (const method of ['POST', 'PUT', 'PATCH', 'DELETE']) {
  response = await fetchWorker('/api/search', { method }); assert.equal(response.status, 405); assert.equal(response.headers.get('Allow'), 'GET, HEAD');
}
rateAllowed = false; response = await fetchWorker('/api/search'); assert.equal(response.status, 429); assert.equal(response.headers.get('Retry-After'), '60');
rateAllowed = true;
await fetchWorker('/api/search', { headers: { 'CF-Connecting-IP': '192.0.2.1' } });
assert.ok(limiterCalls.some(x => x.key === '192.0.2.1')); checks++;
for (const path of ['/.env', '/.git/config', '/.vsf/launch-report.md', '/data/motionlab.sqlite', '/scripts/build.py',
  '/cloudflare/worker.mjs', '/__bulk/' + wholeHash + '/0.bin', '/dist/%2Eenv', '/dist/%252eenv', '/dist/a%5Cb']) {
  response = await fetchWorker(path); assert.equal(response.status, 404, path);
}
response = await fetchWorker('/?domain=design'); assert.equal(response.status, 307); assert.equal(response.headers.get('Location'), '/dist/index.html?domain=design');
response = await fetchWorker('/llms.txt?version=1'); assert.equal(response.status, 307); assert.equal(response.headers.get('Location'), '/dist/llms.txt?version=1');
for (const path of ['/repository', '/repository/']) {
  response = await fetchWorker(path + '?q=motion');
  assert.equal(response.status, 307); assert.equal(response.headers.get('Location'), '/dist/repository.html?q=motion');
  assert.equal(response.headers.get('X-Content-Type-Options'), 'nosniff');
}
for (const path of ['/api/stats', '/dist/index.html', '/dist/library.html?view=design', '/dist/repository.html?q=motion']) {
  response = await worker.fetch(new Request('http://motion.test' + path), env, context);
  assert.equal(response.status, 308);
  assert.equal(response.headers.get('Location'), 'https://motion.test' + path);
}
checks++;
response = await fetchWorker('/dist/index.html'); assert.equal(response.status, 200);
assert.equal(response.headers.get('Set-Cookie'), null); assert.match(response.headers.get('Content-Security-Policy'), /frame-ancestors 'none'/);
assert.match(response.headers.get('Content-Security-Policy'), /upgrade-insecure-requests/);
assert.match(response.headers.get('Permissions-Policy'), /payment=\(\), usb=\(\)/); checks++;

assetCalls = [];
fixedLengthCalls.length = 0;
response = await fetchWorker('/dist/catalog.json');
assert.equal(response.headers.get('ETag'), '"' + wholeHash + '"'); assert.equal(response.headers.get('Content-Length'), String(bulkText.length));
assert.equal(response.headers.get('Content-Type'), 'application/json; charset=utf-8');
const reassembled = Buffer.from(await response.arrayBuffer()); assert.deepEqual(reassembled, bulkText); assert.equal(sha(reassembled), wholeHash);
assert.deepEqual(fixedLengthCalls, [bulkText.length]);
assert.deepEqual(assetCalls.map(x => new URL(x.url).pathname), bulk.routes['/dist/catalog.json'].parts.map(x => x.path));
assert.ok(assetCalls.every(x => x.method === 'GET' && !x.headers.has('Range') && !x.headers.has('Authorization'))); checks++;
assert.ok(assetCalls.every(x => x.headers.get('Accept-Encoding') === 'identity'));
assetCalls = [];
response = await fetchWorker('/dist/catalog.json', { method: 'HEAD' });
assert.equal(response.status, 200); assert.equal(await response.text(), ''); assert.equal(assetCalls.length, 0);
response = await fetchWorker('/dist/catalog.json', { headers: { 'If-None-Match': 'W/"' + wholeHash + '"' } });
assert.equal(response.status, 304); assert.equal(await response.text(), ''); assert.equal(assetCalls.length, 0); checks++;
const firstPart = bulk.routes['/dist/catalog.json'].parts[0];
assetBodies.set(firstPart.path, chunks[0].subarray(0, -1));
response = await fetchWorker('/dist/catalog.json'); await assert.rejects(response.text());
assetBodies.set(firstPart.path, Buffer.concat([chunks[0], Buffer.from('extra')]));
response = await fetchWorker('/dist/catalog.json'); await assert.rejects(response.text());
assetBodies.set(firstPart.path, chunks[0]); checks++;
// The ASSETS binding may omit Content-Length. Accept it while preserving the
// exact combined body contract; a present but incorrect header is rejected.
assetLengths.delete(firstPart.path);
response = await fetchWorker('/dist/catalog.json');
const withoutLength = Buffer.from(await response.arrayBuffer());
assert.deepEqual(withoutLength, bulkText); assert.equal(sha(withoutLength), wholeHash);
assetBodies.set(firstPart.path, chunks[0].subarray(0, -1));
response = await fetchWorker('/dist/catalog.json'); await assert.rejects(response.text());
assetBodies.set(firstPart.path, chunks[0]); checks++;
assetLengths.set(firstPart.path, firstPart.bytes + 1);
response = await fetchWorker('/dist/catalog.json'); await assert.rejects(response.text());
assetLengths.set(firstPart.path, firstPart.bytes); checks++;
// A wrong aggregate length must fail before starting a response, even when
// every individual part descriptor is otherwise well formed.
for (const difference of [-1, 1]) {
  const badLength = structuredClone(bulk);
  badLength.routes['/dist/catalog.json'].bytes += difference;
  assert.throws(() => createWorker({ bulk: badLength, vocabulary }));
}
checks++;
// Test both aggregate underflow/overflow contracts used by the handler's
// output stream, independently of the manifest's earlier sum validation.
for (const difference of [-1, 1]) {
  const output = new FixedLengthStream(bulkText.length + difference);
  const consume = new Response(output.readable).arrayBuffer();
  const produce = (async () => {
    for (const part of chunks) {
      await new Response(part).body.pipeTo(output.writable, { preventClose: true });
    }
    await output.writable.close();
  })();
  const outcomes = await Promise.allSettled([produce, consume]);
  assert.ok(outcomes.every(value => value.status === 'rejected'));
}
checks++;
const malformedBulk = structuredClone(bulk); malformedBulk.routes['/dist/catalog.json'].parts[0].path = 'https://attacker.test/file';
assert.throws(() => createWorker({ bulk: malformedBulk, vocabulary })); checks++;

insert({ ...parent, id: 'array-blob', title: 'Array BLOB', variants: [], aliases: [] });
const arrayDB = { prepare(sql) { const statement = DB.prepare(sql); return { bind(...bindings) {
  const bound = statement.bind(...bindings); return { ...bound, async first() {
    const row = await bound.first(); return row?.payload ? { ...row, payload: [...row.payload] } : row;
  } };
} }; } };
response = await worker.fetch(request('/api/items/array-blob'), { ...env, DB: arrayDB }, context);
assert.equal(response.status, 200); assert.equal((await response.json()).id, 'array-blob'); checks++;
const bufferDB = { prepare(sql) { const statement = DB.prepare(sql); return { bind(...bindings) {
  const bound = statement.bind(...bindings); return { ...bound, async first() {
    const row = await bound.first();
    return row?.payload ? { ...row, payload: row.payload.buffer.slice(row.payload.byteOffset, row.payload.byteOffset + row.payload.byteLength) } : row;
  } };
} }; } };
response = await worker.fetch(request('/api/items/array-blob'), { ...env, DB: bufferDB }, context);
assert.equal(response.status, 200); assert.equal((await response.json()).id, 'array-blob'); checks++;
insert({ ...parent, id: 'invalid-payload', title: 'Invalid BLOB' }, Buffer.from('bad magic'));
await json('/api/items/invalid-payload', 503);
insert({ ...parent, id: 'trailing-payload', title: 'Trailing BLOB' }, Buffer.concat([packed(parent), Buffer.from('trailing junk')]));
await json('/api/items/trailing-payload', 503);
insert({ ...parent, id: 'truncated-payload', title: 'Truncated BLOB' }, packed(parent).subarray(0, -3));
await json('/api/items/truncated-payload', 503);
insert({ ...parent, id: 'oversized-payload', title: 'Oversized payload' }, Buffer.concat([Buffer.from('MLZ1\0'), deflateSync(Buffer.alloc(MAX + 1, 65))]));
await json('/api/items/oversized-payload', 503); checks++;
for (let i = 0; i < 3; i++) insert({ ...parent, id: 'large-' + i, title: 'Large body ' + i,
  code: 'x'.repeat(3 * 1024 * 1024), variants: [], aliases: [] });
await json('/api/search?q=large&limit=3', 413);
assert.equal((await json('/api/search?q=large&limit=1')).items.length, 1);
assert.equal((await json('/api/search-index?q=large&limit=3')).items.length, 3); checks++;
response = await worker.fetch(request('/api/stats'), { ...env, DB: { prepare() { throw new Error('SECRET TOKEN AND DB PATH'); } } }, context);
assert.equal(response.status, 503); assert.doesNotMatch(await response.text(), /SECRET|TOKEN|PATH/); checks++;
await Promise.all(pending);
sqlite.close();
if (previousFixedLength) Object.defineProperty(globalThis, 'FixedLengthStream', previousFixedLength);
else delete globalThis.FixedLengthStream;
console.log(JSON.stringify({ passed: checks, checks: 'real SQLite/FTS5 bound queries, public-only rows, exact aliases, metadata projection, limits, private paths, headers, native-path bulk length contracts and compressed payloads' }));
