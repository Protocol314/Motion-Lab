import defaultBulk from './generated/bulk.json' with { type: 'json' };
import defaultVocabulary from './generated/vocabulary.json' with { type: 'json' };

// Generated manifests are trusted deployment inputs. Catalog code is inert data.
const MAX_BYTES = 8 * 1024 * 1024;
const HASH = /^[a-f0-9]{64}$/;
const ID = /^[A-Za-z0-9][A-Za-z0-9._-]{0,159}$/;
const FILTERS = ['domain', 'asset_type', 'effect', 'component', 'use_case', 'basis'];
const CORS_ORIGINS = new Set(['https://chatgpt.com', 'https://chat.openai.com',
  'https://claude.ai', 'https://gemini.google.com', 'https://aistudio.google.com']);
const CORS_HEADERS = new Set(['accept', 'content-type']);
const encoder = new TextEncoder();
const CSP = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; frame-src 'self' about:; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; upgrade-insecure-requests";
const SECURITY = {
  'Content-Security-Policy': CSP,
  'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY',
  'Referrer-Policy': 'strict-origin-when-cross-origin',
  'Strict-Transport-Security': 'max-age=31536000',
  'Permissions-Policy': 'camera=(), microphone=(), geolocation=(), payment=(), usb=()',
};

class PublicError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}
const invalid = () => new PublicError(400, 'Invalid request arguments');
const unavailable = () => new PublicError(503, 'Catalog unavailable');

function secureHeaders(extra = {}) { return new Headers({ ...SECURITY, ...extra }); }
function apiPath(path) { return path === '/api' || path.startsWith('/api/'); }
function preflightRoute(path) {
  return ['/api/search', '/api/search-index', '/api/stats'].includes(path) ||
    (path.startsWith('/api/items/') && ID.test(path.slice('/api/items/'.length)));
}
function validPreflight(request) {
  if (request.method !== 'OPTIONS' || !CORS_ORIGINS.has(request.headers.get('Origin')) ||
      !['GET', 'HEAD'].includes(request.headers.get('Access-Control-Request-Method'))) return false;
  const path = new URL(request.url).pathname;
  if (!preflightRoute(path)) return false;
  const headers = request.headers.get('Access-Control-Request-Headers');
  if (headers === null || !headers.trim()) return true;
  const values = headers.split(',').map(value => value.trim().toLowerCase());
  return values.length <= CORS_HEADERS.size && new Set(values).size === values.length &&
    values.every(value => CORS_HEADERS.has(value));
}
function corsHeaders(request) {
  if (!apiPath(new URL(request.url).pathname)) return {};
  const origin = request.headers.get('Origin');
  const preflight = validPreflight(request);
  const headers = { Vary: preflight ? 'Origin, Access-Control-Request-Method, Access-Control-Request-Headers' : 'Origin' };
  if (CORS_ORIGINS.has(origin) && (['GET', 'HEAD'].includes(request.method) || preflight)) {
    headers['Access-Control-Allow-Origin'] = origin;
  }
  return headers;
}
function jsonResponse(value, request, status = 200, extra = {}) {
  const body = encoder.encode(JSON.stringify(value));
  if (body.byteLength > MAX_BYTES) throw new PublicError(413, 'Response exceeds 8 MiB; use a smaller limit');
  return new Response(request.method === 'HEAD' ? null : body, {
    status, headers: secureHeaders({ 'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store', 'Content-Length': String(body.byteLength), ...corsHeaders(request), ...extra }),
  });
}

function normalizedText(value, maximum) {
  if (typeof value !== 'string' || /[\u0000-\u001f\u007f-\u009f]/u.test(value)) throw invalid();
  const text = value.normalize('NFC').trim();
  if ([...text].length > maximum) throw invalid();
  return text;
}
function integer(value, fallback, lower, upper) {
  if (value === undefined) return fallback;
  if (!/^[0-9]{1,6}$/.test(value)) throw invalid();
  const number = Number(value);
  if (!Number.isSafeInteger(number) || number < lower || number > upper) throw invalid();
  return number;
}
function queryArguments(url, vocabulary, index) {
  const allowed = new Set(['q', 'category', 'license', 'kind', 'limit', 'offset', ...FILTERS]);
  const values = Object.create(null);
  for (const [key, value] of url.searchParams) {
    if (!allowed.has(key) || Object.hasOwn(values, key)) throw invalid();
    values[key] = value;
  }
  const args = { query: normalizedText(values.q ?? '', 240),
    category: normalizedText(values.category ?? '', 32), license: normalizedText(values.license ?? '', 120),
    kind: normalizedText(values.kind ?? '', 20),
    limit: integer(values.limit, index ? 12 : 24, 1, 100), offset: integer(values.offset, 0, 0, 100000) };
  if (args.category && !vocabulary.categories.includes(args.category)) throw invalid();
  if (args.kind && !vocabulary.kinds.includes(args.kind)) throw invalid();
  for (const field of FILTERS) {
    args[field] = normalizedText(values[field] ?? '', 32);
    if (args[field] && !vocabulary.filters[field].includes(args[field])) throw invalid();
  }
  return args;
}

function objectJSON(text) {
  let result;
  try {
    result = JSON.parse(text, (_key, value) => {
      if (typeof value === 'number' && !Number.isFinite(value)) throw unavailable();
      return value;
    });
  } catch { throw unavailable(); }
  if (!result || typeof result !== 'object' || Array.isArray(result)) throw unavailable();
  return result;
}
async function payloadObject(value) {
  if (typeof value === 'string') {
    if (encoder.encode(value).byteLength > MAX_BYTES) throw unavailable();
    return objectJSON(value);
  }
  let bytes;
  if (value instanceof ArrayBuffer) bytes = new Uint8Array(value);
  else if (ArrayBuffer.isView(value)) bytes = new Uint8Array(value.buffer, value.byteOffset, value.byteLength);
  else if (Array.isArray(value) && value.length <= MAX_BYTES && value.every(x => Number.isInteger(x) && x >= 0 && x <= 255)) bytes = Uint8Array.from(value);
  else throw unavailable();
  if (bytes.byteLength > MAX_BYTES || bytes.byteLength <= 5 ||
      bytes[0] !== 77 || bytes[1] !== 76 || bytes[2] !== 90 || bytes[3] !== 49 || bytes[4] !== 0) throw unavailable();
  let reader;
  try {
    reader = new Blob([bytes.subarray(5)]).stream().pipeThrough(new DecompressionStream('deflate')).getReader();
    const decoder = new TextDecoder('utf-8', { fatal: true });
    let length = 0, text = '';
    while (true) {
      const next = await reader.read();
      if (next.done) break;
      length += next.value.byteLength;
      if (length > MAX_BYTES) throw unavailable();
      text += decoder.decode(next.value, { stream: true });
    }
    text += decoder.decode();
    return objectJSON(text);
  } catch { throw unavailable(); }
  finally { if (reader) await reader.cancel().catch(() => {}); }
}

function projectIndex(original) {
  const result = {};
  for (const key of ['id', 'title', 'sourceName', 'sourceUrl', 'license', 'licenseUrl', 'category', 'kind', 'language']) {
    if (Object.hasOwn(original, key)) result[key] = original[key];
  }
  const analysis = original.analysis ?? {};
  result.analysis = {};
  for (const key of ['domain', 'assetType', 'effects', 'components', 'useCases']) {
    if (Object.hasOwn(analysis, key)) result.analysis[key] = analysis[key];
  }
  result.analysis.evidence = {};
  for (const key of ['basis', 'confidence']) {
    if (Object.hasOwn(analysis.evidence ?? {}, key)) result.analysis.evidence[key] = analysis.evidence[key];
  }
  for (const key of ['aliases', 'variantCount', 'variantTitles', 'variantSourceNames']) {
    if (Object.hasOwn(original, key)) result[key] = original[key];
  }
  if (original.referenceReview) {
    const review = original.referenceReview;
    result.referenceReview = {};
    for (const key of ['targetDomain', 'resourceType', 'assetType', 'effects', 'components', 'useCases']) {
      if (Object.hasOwn(review, key)) result.referenceReview[key] = review[key];
    }
    result.referenceReview.evidence = {};
    for (const key of ['basis', 'confidence']) {
      if (Object.hasOwn(review.evidence ?? {}, key)) result.referenceReview.evidence[key] = review.evidence[key];
    }
    result.referenceReview.preview = {};
    for (const key of ['mode', 'assetId']) {
      if (Object.hasOwn(review.preview ?? {}, key)) result.referenceReview.preview[key] = review.preview[key];
    }
  }
  return result;
}

// Every prepared SQL statement is a complete static literal.
const QUERIES = {
  count: [
    `SELECT COUNT(*) AS total FROM items WHERE items.access = ?1 AND (?2 = '' OR items.category = ?2) AND (?3 = '' OR items.license = ?3) AND (?4 = '' OR items.kind = ?4) AND (?6 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?5) AS facet WHERE facet.value = ?6)) AND (?8 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?7) AS facet WHERE facet.value = ?8)) AND (?10 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?9) AS facet WHERE facet.value = ?10)) AND (?12 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?11) AS facet WHERE facet.value = ?12)) AND (?14 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?13) AS facet WHERE facet.value = ?14)) AND (?16 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?15) AS facet WHERE facet.value = ?16))`,
    `SELECT COUNT(*) AS total FROM items JOIN item_search ON items.rowid = item_search.rowid WHERE items.access = ?1 AND (?2 = '' OR items.category = ?2) AND (?3 = '' OR items.license = ?3) AND (?4 = '' OR items.kind = ?4) AND (?6 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?5) AS facet WHERE facet.value = ?6)) AND (?8 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?7) AS facet WHERE facet.value = ?8)) AND (?10 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?9) AS facet WHERE facet.value = ?10)) AND (?12 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?11) AS facet WHERE facet.value = ?12)) AND (?14 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?13) AS facet WHERE facet.value = ?14)) AND (?16 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?15) AS facet WHERE facet.value = ?16)) AND item_search MATCH ?17`
  ],
  full: [
    `SELECT items.payload AS result FROM items WHERE items.access = ?1 AND (?2 = '' OR items.category = ?2) AND (?3 = '' OR items.license = ?3) AND (?4 = '' OR items.kind = ?4) AND (?6 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?5) AS facet WHERE facet.value = ?6)) AND (?8 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?7) AS facet WHERE facet.value = ?8)) AND (?10 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?9) AS facet WHERE facet.value = ?10)) AND (?12 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?11) AS facet WHERE facet.value = ?12)) AND (?14 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?13) AS facet WHERE facet.value = ?14)) AND (?16 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?15) AS facet WHERE facet.value = ?16)) ORDER BY items.title COLLATE NOCASE, items.id LIMIT ?17 OFFSET ?18`,
    `SELECT items.payload AS result FROM items JOIN item_search ON items.rowid = item_search.rowid WHERE items.access = ?1 AND (?2 = '' OR items.category = ?2) AND (?3 = '' OR items.license = ?3) AND (?4 = '' OR items.kind = ?4) AND (?6 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?5) AS facet WHERE facet.value = ?6)) AND (?8 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?7) AS facet WHERE facet.value = ?8)) AND (?10 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?9) AS facet WHERE facet.value = ?10)) AND (?12 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?11) AS facet WHERE facet.value = ?12)) AND (?14 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?13) AS facet WHERE facet.value = ?14)) AND (?16 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?15) AS facet WHERE facet.value = ?16)) AND item_search MATCH ?17 ORDER BY bm25(item_search), items.title COLLATE NOCASE, items.id LIMIT ?18 OFFSET ?19`
  ],
  index: [
    `SELECT items.discovery AS result FROM items WHERE items.access = ?1 AND (?2 = '' OR items.category = ?2) AND (?3 = '' OR items.license = ?3) AND (?4 = '' OR items.kind = ?4) AND (?6 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?5) AS facet WHERE facet.value = ?6)) AND (?8 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?7) AS facet WHERE facet.value = ?8)) AND (?10 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?9) AS facet WHERE facet.value = ?10)) AND (?12 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?11) AS facet WHERE facet.value = ?12)) AND (?14 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?13) AS facet WHERE facet.value = ?14)) AND (?16 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?15) AS facet WHERE facet.value = ?16)) ORDER BY items.title COLLATE NOCASE, items.id LIMIT ?17 OFFSET ?18`,
    `SELECT items.discovery AS result FROM items JOIN item_search ON items.rowid = item_search.rowid WHERE items.access = ?1 AND (?2 = '' OR items.category = ?2) AND (?3 = '' OR items.license = ?3) AND (?4 = '' OR items.kind = ?4) AND (?6 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?5) AS facet WHERE facet.value = ?6)) AND (?8 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?7) AS facet WHERE facet.value = ?8)) AND (?10 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?9) AS facet WHERE facet.value = ?10)) AND (?12 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?11) AS facet WHERE facet.value = ?12)) AND (?14 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?13) AS facet WHERE facet.value = ?14)) AND (?16 = '' OR EXISTS (SELECT 1 FROM json_each(items.facets, ?15) AS facet WHERE facet.value = ?16)) AND item_search MATCH ?17 ORDER BY bm25(item_search), items.title COLLATE NOCASE, items.id LIMIT ?18 OFFSET ?19`
  ]
};

async function search(db, args, index) {
  const words = (args.query.match(/[\p{L}\p{N}_]+/gu) ?? []).slice(0, 32);
  if (args.query && !words.length) return { items: [], total: 0, limit: args.limit, offset: args.offset };
  const match = words.map(word => '"' + word.replaceAll('"', '""') + '"*').join(' AND ');
  const bindings = ['public', args.category, args.license, args.kind];
  for (const field of FILTERS) bindings.push('$.' + field, args[field]);
  const queryIndex = Number(Boolean(match));
  if (match) bindings.push(match);
  const count = await db.prepare(QUERIES.count[queryIndex]).bind(...bindings).first();
  if (!count || !Number.isSafeInteger(count.total) || count.total < 0) throw unavailable();
  const rows = await db.prepare(QUERIES[index ? 'index' : 'full'][queryIndex])
    .bind(...bindings, args.limit, args.offset).all();
  if (!Array.isArray(rows.results) || rows.results.length > args.limit) throw unavailable();
  const items = [];
  let responseBytes = encoder.encode(JSON.stringify({ items: [], total: count.total, limit: args.limit, offset: args.offset })).byteLength;
  for (const row of rows.results) {
    let item;
    if (index) {
      if (typeof row.result !== 'string' || encoder.encode(row.result).byteLength > MAX_BYTES) throw unavailable();
      item = projectIndex(objectJSON(row.result));
    } else item = await payloadObject(row.result);
    // Stop while decoding, rather than retaining up to 100 large originals
    // before the final response-size check under the Worker's memory budget.
    responseBytes += encoder.encode(JSON.stringify(item)).byteLength + Number(items.length > 0);
    if (responseBytes > MAX_BYTES) throw new PublicError(413, 'Response exceeds 8 MiB; use a smaller limit');
    items.push(item);
  }
  return { items, total: count.total, limit: args.limit, offset: args.offset };
}

async function getItem(db, id) {
  const row = await db.prepare('SELECT payload FROM items WHERE id = ? AND access = ?').bind(id, 'public').first();
  if (row) return payloadObject(row.payload);
  const alias = await db.prepare('SELECT aliases.item_id, aliases.variant_id, items.payload FROM aliases JOIN items ON items.id = aliases.item_id WHERE aliases.alias = ? AND items.access = ?')
    .bind(id, 'public').first();
  if (!alias) throw new PublicError(404, 'Item not found');
  const parent = await payloadObject(alias.payload);
  if (alias.variant_id !== id || alias.item_id === id || parent.id !== alias.item_id || !Array.isArray(parent.variants)) throw unavailable();
  const variants = parent.variants.filter(value => value && typeof value === 'object' && value.id === id);
  if (variants.length !== 1 || variants[0].access !== 'public') throw unavailable();
  const result = { ...variants[0], canonicalId: alias.item_id };
  const role = parent.consolidation?.variantRoles?.[id];
  if (['component-part', 'exact-source', 'motion-variant', 'design-variant', 'palette-variant'].includes(role)) result.variantRole = role;
  return result;
}

function validateManifests(bulk, vocabulary) {
  if (bulk?.version !== 1 || !bulk.routes || typeof bulk.routes !== 'object' || Array.isArray(bulk.routes) || Object.keys(bulk.routes).length > 20) throw unavailable();
  for (const [path, route] of Object.entries(bulk.routes)) {
    if (!/^\/dist\/(?:catalog\.json|collections\/[a-z-]+\.json)$/.test(path) ||
        !Number.isSafeInteger(route.bytes) || route.bytes < 1 || route.bytes > 160 * 1024 * 1024 || !HASH.test(route.sha256) ||
        !Array.isArray(route.parts) || !route.parts.length || route.parts.length > 20) throw unavailable();
    let bytes = 0;
    route.parts.forEach((part, index) => {
      if (part.path !== '/__bulk/' + route.sha256 + '/' + index + '.bin' || !HASH.test(part.sha256) ||
          !Number.isSafeInteger(part.bytes) || part.bytes < 1 || part.bytes > MAX_BYTES) throw unavailable();
      bytes += part.bytes;
    });
    if (bytes !== route.bytes) throw unavailable();
  }
  const validList = value => Array.isArray(value) && value.length > 0 && value.length <= 64 &&
    value.every(entry => typeof entry === 'string' && /^[a-z][a-z_-]{0,39}$/.test(entry)) && new Set(value).size === value.length;
  if (!validList(vocabulary?.categories) || !validList(vocabulary?.kinds) ||
      !vocabulary.filters || Object.keys(vocabulary.filters).length !== FILTERS.length ||
      FILTERS.some(key => !validList(vocabulary.filters[key]))) throw unavailable();
}

function etagMatches(header, hash) {
  return (header ?? '').split(',').some(value => value.trim() === '*' || value.trim().replace(/^W\//, '') === '"' + hash + '"');
}
function bulkResponse(request, env, ctx, route) {
  const headers = secureHeaders({ 'Content-Type': 'application/json; charset=utf-8',
    'ETag': '"' + route.sha256 + '"', 'Content-Length': String(route.bytes), 'Cache-Control': 'public, max-age=0, must-revalidate' });
  if (etagMatches(request.headers.get('If-None-Match'), route.sha256)) {
    headers.delete('Content-Length'); return new Response(null, { status: 304, headers });
  }
  if (request.method === 'HEAD') return new Response(null, { status: 200, headers });
  // Workers only honors streamed Content-Length with FixedLengthStream.
  // The builder verifies all part hashes before atomic asset deployment. The
  // runtime forwards only these immutable manifest paths, without rehashing
  // large exports on the request's CPU budget. Clients can verify the ETag.
  const output = new FixedLengthStream(route.bytes);
  const pump = async () => {
    try {
      for (const part of route.parts) {
        const target = new URL(part.path, request.url);
        const response = await env.ASSETS.fetch(new Request(target, {
          method: 'GET', headers: { 'Accept-Encoding': 'identity' },
        }));
        if (response.status !== 200 || !response.body) throw unavailable();
        const contentLength = response.headers.get('Content-Length');
        if (contentLength !== null && contentLength !== String(part.bytes)) throw unavailable();
        // Asset bodies pipe directly to the native output. Workers cannot pipe
        // one FixedLengthStream into another. Atomic assets have their exact
        // part lengths/hashes checked by the builder; the output primitive
        // enforces the combined byte length without per-chunk JavaScript CPU.
        await response.body.pipeTo(output.writable, { preventClose: true });
      }
      await output.writable.close();
    } catch (error) {
      console.error('Bulk transfer failed:', error?.message || 'unknown stream error');
      await output.writable.abort(new Error('Catalog stream unavailable')).catch(() => {});
    }
  };
  const completion = pump();
  if (ctx?.waitUntil) ctx.waitUntil(completion);
  return new Response(output.readable, { status: 200, headers });
}

export function createWorker({ bulk = defaultBulk, vocabulary = defaultVocabulary } = {}) {
  validateManifests(bulk, vocabulary);
  return {
    async fetch(request, env, ctx) {
      try {
        if (request.url.length > 8192) throw new PublicError(414, 'Request URI is too long');
        const url = new URL(request.url);
        if (url.protocol === 'http:' && !['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)) {
          url.protocol = 'https:'; return new Response(null, { status: 308, headers: secureHeaders({ Location: url.href }) });
        }
        if (url.pathname.length > 2048 || url.search.length > 4096) throw invalid();
        let path;
        try { path = decodeURIComponent(url.pathname); } catch { throw invalid(); }
        if (/[\u0000-\u001f\u007f-\u009f]/u.test(path)) throw invalid();
        if (/[\\%]/u.test(path) || path.split('/').some(value => value.startsWith('.')) ||
            path === '/__bulk' || path.startsWith('/__bulk/') ||
            /^\/(?:data|scripts|tests|skills|motionlab|cloudflare|docs|node_modules|backup)(?:\/|$)/i.test(path)) {
          throw new PublicError(404, 'Not found');
        }
        if (request.method === 'OPTIONS' && apiPath(path)) {
          if (!validPreflight(request)) throw new PublicError(403, 'Preflight not allowed');
          if (!env.API_RATE_LIMITER?.limit) throw unavailable();
          const rate = await env.API_RATE_LIMITER.limit({ key: request.headers.get('CF-Connecting-IP') || 'unknown' });
          if (!rate?.success) throw new PublicError(429, 'Rate limit exceeded');
          return new Response(null, { status: 204, headers: secureHeaders({
            ...corsHeaders(request), 'Access-Control-Allow-Methods': 'GET, HEAD',
            'Access-Control-Allow-Headers': 'Accept, Content-Type', 'Access-Control-Max-Age': '600',
            'Cache-Control': 'no-store',
          }) });
        }
        if (!['GET', 'HEAD'].includes(request.method)) throw new PublicError(405, 'Read-only service');
        if (path === '/') return new Response(null, { status: 307, headers: secureHeaders({ Location: '/dist/index.html' + url.search }) });
        if (path === '/llms.txt') return new Response(null, { status: 307, headers: secureHeaders({ Location: '/dist/llms.txt' + url.search }) });
        if (path === '/repository' || path === '/repository/') return new Response(null, { status: 307, headers: secureHeaders({ Location: '/dist/repository.html' + url.search }) });
        if (path === '/api' || path.startsWith('/api/')) {
          if (!env.DB || !env.API_RATE_LIMITER?.limit) throw unavailable();
          // Cloudflare overwrites this header. The application never logs/stores it.
          const rate = await env.API_RATE_LIMITER.limit({ key: request.headers.get('CF-Connecting-IP') || 'unknown' });
          if (!rate?.success) throw new PublicError(429, 'Rate limit exceeded');
          if (path === '/api/search' || path === '/api/search-index') {
            const index = path.endsWith('-index');
            return jsonResponse(await search(env.DB, queryArguments(url, vocabulary, index), index), request);
          }
          if (url.search) throw invalid();
          if (path === '/api/stats') {
            const row = await env.DB.prepare('SELECT value FROM metadata WHERE key = ?').bind('stats').first();
            if (!row || typeof row.value !== 'string' || encoder.encode(row.value).byteLength > 65536) throw unavailable();
            return jsonResponse(objectJSON(row.value), request);
          }
          if (path.startsWith('/api/items/')) {
            const id = normalizedText(path.slice('/api/items/'.length), 160);
            if (!ID.test(id)) throw invalid();
            return jsonResponse(await getItem(env.DB, id), request);
          }
          throw new PublicError(404, 'Endpoint not found');
        }
        if (Object.hasOwn(bulk.routes, path)) return bulkResponse(request, env, ctx, bulk.routes[path]);
        if (!path.startsWith('/dist/')) throw new PublicError(404, 'Not found');
        const response = await env.ASSETS.fetch(request);
        const headers = new Headers(response.headers);
        for (const [key, value] of Object.entries(SECURITY)) headers.set(key, value);
        headers.delete('Set-Cookie');
        return new Response(request.method === 'HEAD' ? null : response.body, { status: response.status, headers });
      } catch (error) {
        const status = error instanceof PublicError ? error.status : 503;
        const message = error instanceof PublicError ? error.message : 'Service unavailable';
        const extra = status === 405 ? { Allow: 'GET, HEAD' } : status === 429 ? { 'Retry-After': '60' } : {};
        return jsonResponse({ error: message }, request, status, extra);
      }
    },
  };
}

export default createWorker();
