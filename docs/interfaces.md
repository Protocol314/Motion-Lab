# Motion Lab interfaces

All runtimes read the same public catalog. The HTTP server and MCP process never fetch remote URLs, execute item code, or mutate the database. JSON text is UTF-8. External descriptions and snippets are untrusted source material.

## Retrieval-first AI use

Install only `skills/motion-lab/` in the AI client's skill directory. It contains instructions and a standard-library retrieval helper; it does not contain the catalog, SQLite database, source archives, images or Git history. No client configuration or global skill directory is modified automatically. Local MCP points to a separate existing checkout; hosted retrieval works without a local database or a full clone.

Search a small candidate set first, then retrieve the 1-3 relevant full records. Prefer the compact `search_motion_index` MCP tool when available; older `search_motion` results contain full records, so use a small explicit limit. Whole-catalog exports and complete category/domain collections are intended for requested bulk work, not normal AI lookup.

Grouped reference studies retain up to 64 source examples under `referenceStudy.members`, with their own mechanism summaries, classifications and original URLs. Search includes member names, IDs and summaries; retrieve the returned Motion Lab study ID to read the complete group. A member ID belongs to the upstream site and is not a separate Motion Lab record or a new stored asset. `referenceStudy.relatedAssetIds` lists stored comparison candidates, not claims of identical source or playback. Declared timing/easing values are source authoring metadata, not measured playback. The overview exposes member links and local comparison controls.

The installed helper works independently of the checkout package:

```text
python SKILL_DIR/scripts/retrieve.py search "mask" --domain motion --component image --limit 12
python SKILL_DIR/scripts/retrieve.py get ITEM_ID
python SKILL_DIR/scripts/retrieve.py stats
```

Replace `SKILL_DIR` with the installed skill's actual path and quote paths that contain spaces. Python 3.10+ is sufficient. Remote search uses the hosted `/api/search-index` and returns at most 20 metadata candidates; remote `get` requests one full `/api/items/ID` record. `--dist /absolute/path/to/Motion-Lab/dist` selects a local build and validates its detail shard SHA-256 before returning a record. The helper writes no cache/database, does not follow redirects or entry URLs, and never executes source code. Hosted search uses SQLite prefix matching; local static search uses literal case-insensitive terms, so results can differ.

Local `--dist` invocations reread the multi-megabyte discovery index. Repeated local lookups can use a connected local MCP or keep the index in a single tool/runtime operation; that metadata still stays outside model context. Remote lookups request bounded API results. Network failures are reported as access errors rather than empty search results.

Installing a skill does not itself provide internet access. Shell execution, native web readers and connected fetch tools can have independent network policies. If a web reader cannot open the hosted URL, use another authorized reader, a network-enabled helper or the local MCP; report a failure if none is available. A search or fetch tool may return excerpts rather than the complete item: verify the selected ID and retrieve the entire code and license before treating the excerpt as a full source. Anthropic's API code-execution sandbox, for example, does not allow outbound network access; use a separately authorized client or tool when available. See [Claude code execution](https://platform.claude.com/docs/en/agents-and-tools/tool-use/code-execution-tool).

Product capabilities are not interchangeable. Codex can use the skill files and helper when its network policy permits; Claude web uses its own custom-skill upload and code-execution settings; [Gemini CLI discovers skills](https://geminicli.com/docs/cli/skills/) through its supported skill directories. ChatGPT web support depends on the available tools or plugin setup; attaching a ZIP to a chat does not by itself demonstrate that a skill has been installed. Check the applicable product and organization settings, and do not claim a successful connection until both search and the selected item have actually been retrieved in that environment.

## CLI

Run from the project root. An optional global `--root PATH` precedes the subcommand.

```text
python -m motionlab search QUERY [--category CATEGORY] [--license LABEL] [--kind KIND] [--limit 24] [--offset 0] [--json]
  [--domain motion|design] [--asset-type TYPE] [--effect EFFECT] [--component COMPONENT] [--use-case USE_CASE] [--basis BASIS]
python -m motionlab get ID [--json]
python -m motionlab stats
python -m motionlab export [--format json|csv] [--output FILE]
python -m motionlab serve [--port 8787] [--host 127.0.0.1|localhost]
python -m motionlab mcp
```

Search JSON is `{ "items": [...], "total": 123, "limit": 24, "offset": 0 }`. Search, export and stats count canonical top-level entries after consolidation. Export JSON is an item array; `dist/catalog.json` is the complete versioned catalog object. CSV exports protect formula-prefixed cells and include `aliases`, `consolidation` and complete `variants` as JSON cells. CLI exits with 1 for a missing item and 2 for validation/runtime errors.

Plain CLI output and CSV stdout display source control characters as visible escapes. JSON stdout escapes control characters without changing decoded values or ordinary Unicode. `export --output FILE` retains the original export behavior; stored source records are unchanged.

## Static URL consumers

`dist/llms.txt` provides actual counts, retrieval links and license notes. Prefer `dist/catalog-browse.json` for static retrieval: its metadata records add searchable text and a `detailShard` path. Filter the discovery index in tool/runtime memory, fetch only the selected `catalog-details/<sha256>.json`, verify its digest/byte count against the index's `detailShards` manifest, then select the exact full `items[].id`. Each shard is bounded to 512 KiB and 64 records; routing preserves all original fields and complete notices. The discovery file itself is bounded to 32 MiB and should not be pasted into an AI conversation. `dist/catalog-stats.json` is the small count summary. Do not iterate every shard for an ordinary lookup.

`dist/catalog-index.json` is an alternative compact discovery projection with `indexVersion: 2`; `version` still identifies the catalog schema. Each item contains `id`, `title`, source `category`, `sourceUrl`, `sourceName`, `license`, `kind`, and a compact `analysis`. Its analysis retains only `domain`, `assetType`, `effects`, `components`, `useCases`, and `evidence.basis`/`evidence.confidence`. Consolidated items add `aliases`, `variantCount`, `variantTitles` and `variantSourceNames` for discovery. Full original variant bodies, descriptions, raw tags, code, full license notices, analysis properties/techniques, evidence summaries/signals, and preview DOM remain in full records. The index does not carry detail-shard routing; use the browse index to retrieve chosen full records. `dist/collections/CATEGORY.json` and `dist/catalog.json` remain full bulk exports. Local consumers can retrieve one full item through `/api/items/ID`, CLI `get`, or MCP `get_motion`. Read current canonical counts from `stats`; `stats.aliases` counts former top-level IDs and `stats.variantRecords` counts stored original variants, including canonical originals. The Cloudflare deployment adds read-only HTTP retrieval backed by D1. The local MCP remains a stdio process; neither the data root nor the HTTP API is a remote MCP endpoint.

The index is serialized as compact UTF-8 JSON. It is a machine-readable catalog resource, not a short human-facing response. Read complete evidence, code, tags, notices and preview limitations from selected full entries before reuse. Index projection does not alter the authoritative catalog or source artifacts.

Both full catalog and compact index provide an additive `aliases` object mapping former IDs to canonical IDs; `dist/catalog-aliases.json` provides the same lookup without downloading full item bodies. For static consumers, resolve a former ID through this map, retrieve the parent full record and select the matching `variants[].id`. Use that original variant's code, colors, license, notices and provenance. A parent is a browse grouping; its license does not replace the licenses of other variants.

## HTTP

The published Cloudflare site exposes `/api/search-index`, `/api/search`, `/api/items/ID` and `/api/stats` on its origin. Start with metadata-only `/api/search-index?q=Whitespace&limit=12`, then retrieve selected IDs. The `/repository` interface presents the same paginated search and individual records with direct JSON links; its folders are virtual classifications. All canonical records and original alias variants retain their source and notices. The visual library browses the bounded static discovery index and detail shards under `/dist/`; image paths in API records resolve against that data root. No API key is required for this public read-only catalog.

Automated HTTP clients should send an identifying `User-Agent`, for example `Motion-Lab-Skill/1` as the bundled helper does. On the current `workers.dev` address, Cloudflare's Browser Integrity Check can reject Python `urllib`'s default signature with 403 / error 1010 before the Worker runs. Cloudflare does not allow this check to be disabled on `workers.dev`; using an identifying User-Agent avoids the observed block. Policy can change, so handle non-200 responses explicitly. Avoid retrying or disguising the client as a browser. A custom domain on a zone you control would be needed to configure an edge exception.

```sh
curl -H 'User-Agent: Motion-Lab-Client/1.0' 'https://motion-lab.jtech-co.workers.dev/api/search-index?q=bounce&limit=3'
curl -H 'User-Agent: Motion-Lab-Client/1.0' 'https://motion-lab.jtech-co.workers.dev/api/items/ztd-charts-candlestick'
```

```python
import json
from urllib.request import Request, urlopen

url = 'https://motion-lab.jtech-co.workers.dev/api/search-index?q=bounce&limit=3'
with urlopen(Request(url, headers={'User-Agent': 'Motion-Lab-Client/1.0'}), timeout=30) as response:
    candidates = json.load(response)
```

`https://motion-lab.jtech-co.workers.dev/llms.txt` redirects to the machine-readable usage guide. The published [lightweight SKILL](https://motion-lab.jtech-co.workers.dev/dist/motion-lab-skill.zip) uses an identifying User-Agent and retrieves bounded search results and selected records rather than loading the full catalog into model context.

Cloudflare allows GET and HEAD only, uses bound SQL and closed filter values, and limits API requests to 120 per minute per client address at each edge location. Responses and unpacked payloads are bounded to 8 MiB; request a smaller limit if a full search returns 413. API CORS is limited to the exact HTTPS origins `chatgpt.com`, `chat.openai.com`, `claude.ai`, `gemini.google.com` and `aistudio.google.com`, with no credentials; other browser origins need an explicit policy change. CORS applies to browser scripts and does not restrict server-to-server clients. An AI provider's own CSP or networking policy may impose additional limits. The service emits no cookies or application request logs. Static assets have CSP, HSTS and other security headers.

The local server accepts GET and HEAD. It serves static files from `dist/` only, with no directory listing. It checks loopback Host and same-origin Origin headers, sets CSP and other security headers, and limits API calls to 120 per minute per client address. No CORS permission is emitted. It sets no cookies and stores no request logs.

| Route | Parameters | Result |
| --- | --- | --- |
| `/api/search` | `q`, `category`, `license`, `kind`, `asset_type`, `effect`, `component`, `use_case`, `basis`, `domain`, `limit`, `offset` | Search envelope |
| `/api/search-index` | Same search parameters; default limit 12 | Candidate metadata without code or full notices |
| `/api/items/ID` | None | Canonical full item, or original alias variant with `canonicalId`; 404 if missing |
| `/api/stats` | None | Counts and update date |

`q`: string up to 240 characters. `category`: source category. `license`: exact label up to 120 characters. `kind`: `code`, `palette`, `image`, or `reference`. `limit`: integer 1-100. `offset`: integer 0-100000. Analysis filters each accept one closed ID up to 32 characters; different filters combine with AND. Unknown or repeated query keys return 400. Searches quote literal words for FTS5 prefix matching and join them with AND; client FTS operators are not interpreted. FTS includes factual analysis terms as well as source titles/descriptions/tags. Category/license/kind comparisons and analysis facet names/values all use SQL bindings.

```text
GET /api/search?effect=mask&component=image&basis=code&limit=12
GET /api/search?asset_type=loader&use_case=status
```

## MCP stdio

The process reads one JSON-RPC 2.0 message per newline from stdin and writes only protocol messages to stdout. It implements `initialize`, `ping`, `tools/list`, and `tools/call`; notifications receive no response. It negotiates protocol versions `2024-11-05`, `2025-03-26`, and `2025-06-18`, falling back to `2025-06-18`. This implementation follows the [MCP stdio transport](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports) and [tools specification](https://modelcontextprotocol.io/specification/2025-06-18/server/tools).

| Tool | Arguments |
| --- | --- |
| `search_motion_index` | The same bounded filters as `search_motion`; default limit 12; candidate metadata without code, complete notices or raw preview bodies |
| `search_motion` | `query`, `category`, `license`, `kind`, `asset_type`, `effect`, `component`, `use_case`, `basis`, `domain`, `limit`, `offset` with the HTTP bounds |
| `get_motion` | Required `id`, maximum 160 characters, letters/digits/dot/underscore/hyphen |
| `motion_stats` | Empty object |

Tool result includes text JSON and `structuredContent`. A missing item is a tool result with `isError: true`; malformed parameters use JSON-RPC error `-32602`. Unknown argument keys are rejected. Input lines are limited to 256 KiB, malformed JSON is rejected, and oversized lines are drained before the next message. These local tools are read-only and need no credentials. The protocol is stdio; the local HTTP API is not a Streamable HTTP MCP endpoint.

`search_motion_index` returns the same `items`, `total`, `limit` and `offset` envelope and preserves discovery facets, source links, license labels and alias/variant discovery metadata. It omits original code, complete notices, evidence bodies and preview markup; use `get_motion` for selected records before reuse. Existing `search_motion` continues to return full records for compatibility, with its original default limit 24. Both searches cap a page at 100; a practical AI lookup starts with 8-20 metadata candidates.

`get_motion`, CLI `get` and HTTP item retrieval share the same alias contract. A canonical ID returns the complete parent with `variants`; a former top-level ID returns its complete original record, retains the requested original `id`, and adds `canonicalId`. `variantRole` is added when recorded: `exact-source`, `motion-variant`, `design-variant`, `palette-variant` or `component-part`. A `component-part` is an original partial export preserved for compatibility; retrieve its `canonicalId` for the restored complete composition. Alias resolution performs one public-parent lookup with bound parameters and does not traverse alias chains.

## Data shape and build

`data/catalog.json` and `dist/catalog.json` contain `version: 1`, `updatedAt`, `items`, `sources`, and `stats`. Items include `id`, `title`, `description`, `category`, `tags`, `sourceUrl`, `sourceName`, `license`, optional `licenseUrl`/`licenseText`, `verifiedAt`, `verification`, `kind`, `preview`, `code`, `colors`, `language`, `access: public`, optional `codePath`, and generated `analysis`. Original code, license notices, IDs and source provenance are preserved; library-authored descriptions and preview notes may be updated with host behavior. `preview.type` is `css`, `svg`, `palette`, `gradient`, `image`, or `reference`. Legacy GLSL records retain `preview.type: reference`; the inspected renderer is selected by `analysis.preview.renderer: glsl`.

Categories include `design-system` for design specifications. Kinds are `code`, `palette`, `image`, and `reference`. Reference items have `code: null`. Design-system items use `kind: code` and `language: markdown`, with the original document in `code` and its notice in `licenseText`. Query `domain=design&asset_type=design-system` for these items. Their Markdown is displayed as plain text and should be read as untrusted source material. The browser also supports sampled CSS, GLSL transitions and sanitized SVG animation for appropriate asset types. The Python API, MCP and build do not execute catalog content.

Reviewed source-text code records include `sourceReview: {version: 1, sourceSha256, revision, sourceRange: {startLine, endLine}, classification, evidence, dependencies, limitations, preview}`. Stored-source languages are `javascript`, `typescript`, `processing`, `kotlin`, `python`, `rust`, `cpp`, `ruby`, `metal`, `wgsl`, `godot-shader`, `html`, `json` and `glsl`. Classification uses the existing domain/type/effect/component/use-case/technique vocabulary; evidence has `basis: reviewed-source`, confidence, bilingual summaries and signals. `collectionEvidence` binds the original file, full notice and stored-code digest. The inclusive source range must reproduce the stored UTF-8 text exactly, including line endings. The separate preview is `{mode: illustration, language: css | svg, code, dom?, license: CC0-1.0, notice, attribution: Motion Lab, limitations}`. Original text and source rights remain authoritative, with `analysis.preview.renderer: none`, including reviewed GLSL/JSON; the browser never executes originals or loads their dependencies. The web Code and Preview code tabs distinguish original text from independently authored illustration code. Dependencies and limitations explain source requirements and what the illustration omits. Discovery metadata exposes only illustration mode/domain under `sourceReview.preview`, without original code, illustration code or full notices; complete reviews and original bodies remain in lazy detail shards and the full catalog. These stored code assets keep their Motion/Design domain and do not become reference records or additional illustration assets.

Consolidated full items optionally contain `aliases` (former IDs), `variants` (complete source records, including the canonical record), and `consolidation` with `mode`, `memberIds`, `variantCount`, per-ID `variantRoles` and reviewed `relations`. `variantCount` counts complete renderable variants; `variants` also retains historical component parts. Similar palettes remain separate exact color arrays within one browse entry; consolidation never averages, interpolates or reorders their colors. Their `groupingBasis: reviewed-connected-family` and `allMembersPairwiseEquivalent: false` distinguish a connected browse family from pairwise identity. Source repair records additionally preserve the previous partial primary record in `repair.originalRecord` alongside extraction evidence. Canonical code/preview and the canonical member in `variants` may use the verified repaired full composition while historical component variants remain unchanged.

Stored sources can also carry an MIT-derived SVG preview with `sourceReview.preview.mode: source-adaptation`. This path accepts only declarative SVG, the original item's MIT license, its complete notice and its source attribution. It is not an independent CC0 illustration. Original JavaScript stays inert and complete in `code`; pose or timing approximations are stated in the preview limitations. Compact discovery projections expose only the preview mode and domain, while selected full records include the original and adapted preview bodies.

Getdesign.md documents use `sourceReview.preview.mode: document` with a limitations list and no preview markup. The build checks the complete Markdown and MIT notice against the pinned source files. The library and repository expose the exact document as text, including fenced examples and URLs, without executing or fetching their contents.

`analysis` contains `version: 1`, `domain`, `assetType`, `effects`, `components`, `properties`, `techniques`, `useCases`, `evidence`, and `preview`. `evidence` includes `basis`, `confidence`, `summaryKO`, `summaryEN`, and factual `signals`. Evidence prioritizes parsed code and actual colors. Reviewed reference classifications use separately saved source evidence; unverified references retain low-confidence metadata. This structural classification is not a security validator or a guarantee that a preview matches the complete original composition. CSS comment text, function names inside content strings, empty pseudo elements and decorative emoji do not establish typography.

| Public search key | Analysis field | Closed values |
| --- | --- | --- |
| `asset_type` | `assetType` | `animation`, `transition`, `typography`, `interaction`, `background`, `loader`, `palette`, `gradient`, `shader`, `reference`, `pattern`, `shape`, `material`, `design-system`; source `category` is a separate field |
| `effect` | `effects` | `fade`, `slide`, `scale`, `rotate`, `flip`, `spring`, `shake`, `pulse`, `mask`, `glitch`, `pixel`, `wave`, `text`, `stagger`, `blur`, `other` |
| `component` | `components` | `text`, `shape`, `image`, `particles`, `grid`, `stroke`, `mask`, `layer`, `color` |
| `use_case` | `useCases` | `intro`, `outro`, `scene-change`, `status`, `attention`, `feedback`, `ambient`, `color-system`, `reference`, `design-kit` |
| `basis` | `evidence.basis` | `code`, `color-values`, `reviewed-source`, `metadata`, `image` |
| `domain` | `domain` | `motion`, `design` |

`techniques` uses `keyframes`, `transition`, `transform`, `pseudo-element`, `clip-path`, `filter`, `gradient`, `glsl`, `texture-sampling`, `procedural-noise`, `color-values`, `reference-link`, `svg-animation`, `svg-geometry`, `image-texture`, `static-design`. Properties come from an internal allowlist. `analysis.preview.renderer` is `css`, `glsl`, `svg`, `palette`, `gradient`, `image`, or `none`; it may include actual CSS selectors/keyframes and bounded `dom`, GLSL uniforms, SVG element/animation summaries, or actual color values. DOM allows only `div`/`span`, bounded class/text fields and children. Renderers must independently validate source code and structure.

`index.html` is the main homepage; `library.html` opens the asset explorer directly. The explorer allows multiple values within its asset type, effect, component, use case and license facets: OR within a facet, AND across facets. The References tab adds reference field and resource-type facets. CLI/HTTP/MCP use one value per supported analysis filter; `referenceReview.targetDomain` and `referenceReview.resourceType` are returned record fields, not additional public search arguments. Web results offer 20, 50, or 100 cards per page, with 20 as the default; API page size is independently bounded to 100. Arrow keys navigate cards and controls; Enter selects or opens details. Reader arrows scroll and Enter returns to its tab. Escape closes details; mouse and Tab also work. `/` focuses optional search. Original source text retains its language when UI labels switch KO/EN.

`python scripts/build.py` merges the registered original inputs, applies hash-bound consolidation and reference policies, analyzes source assets with `scripts/analyze.py`, and builds FTS5 plus an indexed analysis-facet table. Generated output is not reingested. Source registry and dates derive from entries and crawl audit reports; GitHub pinned files count under their repository. Runtime SQLite is `mode=ro`/`query_only` and values are bound. Only the local build writes data. Stats include source counts, source categories, kinds, licenses, update date and `analysis` counts by evidence basis, asset type, effect, component, technique, and use case. See [collection](collection.md) for input files and rebuild commands, and [asset analysis](asset-analysis.md) for classification and preview scope.

The project SKILL remains in `skills/motion-lab/`; its installed folder does not need `docs/`, `data/`, `dist/` or `.git/`. The source repository's full local schemas live in this document, while the skill itself includes enough routing and reuse guidance for standalone hosted lookup.

## Motion and design domains

Reference-only entries use `analysis.domain: null`. They remain retrievable by ID or `kind=reference`, and are excluded from `domain=motion` / `domain=design` search and domain collections.

Reviewed references include a separate `referenceReview` with `targetDomain: motion | design | mixed | tooling`, `resourceType`, source/evidence SHA-256 values, classified asset type/effects/components/use cases, and `preview`. Resource types are `example`, `library`, `tool`, `design-system`, `case-study`, `collection`, `learning`, and `portfolio`. Preview descriptors are `{mode: link-only, limitations}` for public links, `{mode: related-asset, assetId, limitations}` for related studies, or `{mode: illustration, language: css | svg, code, dom?, license: CC0-1.0, notice, attribution: Motion Lab, limitations}` for independently authored studies. The compact index includes target domain, resource type, mode and optional asset ID. Use `kind=reference` with `asset_type`, `effect`, or `component` filters to retrieve reviewed references, then inspect `referenceReview.resourceType` or filter it locally. `stats.referenceReview` includes classified/local-preview counts, `targetDomains`, `resourceTypes`, `assetTypes`, and `previewModes`. See [asset analysis](asset-analysis.md) for preview rights and limitations.

`data/reference-removals.json` binds excluded original-record digests to immutable access-evidence digests. Removed IDs are omitted from the catalog, index, collections and database, and cannot be retrieved through public interfaces. Read the current collection counts from `stats` and access limitations from each record's evidence.

Use `domain=motion` for moving compositions and `domain=design` for static patterns, shapes, palettes and material images. The explorer has Motion, Design and References tabs. Domain collections are `dist/collections/domain-motion.json` and `dist/collections/domain-design.json`. Domain collections contain stored assets and exclude reference links; category collections still partition all browse entries. `stats.storedAssets` excludes reference links; `stats.domains` counts stored assets in each domain.

Image entries use `kind: image`, `language: image`, `category: material`, `code: null`, `preview.type: image`, and `image: {path,mime,width,height,sha256,sourceSha256}`. The path is a bounded local `assets/materials/ID.jpg` path. Build and verification check the descriptor, actual file magic, size and digest. Source 1K color-map images are preserved upstream and reencoded without EXIF for local browsing and reuse. Normal/roughness channels, sizes and formats are not extra assets. Runtime interfaces never proxy remote media.

Additional motion, design, material and shape records are stored as registered JSON inputs with preserved source artifacts and evidence. See [collection](collection.md) for rebuilding, validation and similarity rechecks.
