# Classification, previews and original variants

Motion Lab preserves original source identity, code, exact colors, attribution, license text and provenance. Generated `analysis` adds reproducible classifications and preview limits; it does not fetch URLs or execute imported code. Source titles and brands alone do not establish an effect.

## Classification

Stored entries use `analysis.domain: motion | design`. Motion contains moving compositions. Design contains static patterns, shapes, palettes, gradients, material images and design system documents. References use `analysis.domain: null` and do not contribute to the stored-asset count. Preserved variants and reference illustrations are excluded from the canonical totals.

Each analysis records `assetType`, `effects`, `components`, `techniques`, `properties`, `useCases`, `evidence` and `preview`. The evidence includes inspection basis, confidence, summaries and source signals. Use cases are structural suggestions. The shared vocabulary and query bounds are described in [interfaces](interfaces.md).

CSS analysis reads declarations, selectors, keyframes, timing and supplied DOM. GLSL analysis reads transition functions, coordinates, masks, texture samples and procedural operations. SVG analysis reads geometry and animation attributes. Color analysis uses actual stored values. Image evidence checks the local image's format, dimensions and digest without inferring a motion effect.

## Stored-asset previews

| Renderer | Local output | Scope |
| --- | --- | --- |
| CSS | Original supported keyframes and declarations | Supplied component DOM or a visible target for standalone keyframes |
| GLSL | Original transition shader between two generated test textures | Transition algorithm; source imagery is not included |
| Procedural GLSL | Original fragment adapted to the local time host at published defaults | Ambient shader; pointer and parameter input are fixed, without source JavaScript or external textures |
| SVG | Supported original vector geometry and SMIL animation | Independently sanitized markup |
| Palette / gradient | Exact stored colors and authored gradient stops | Static output |
| Image | Actual local 1K Color/Diffuse JPEG | Material color map; auxiliary PBR channels are not included |
| Markdown | Original design system document shown as text | Read and copy the full document and check its separate upstream notice |
| None | Explicit absence message | Consult the original source and recorded limitations |

CSS runs in an iframe without script permission, under a restrictive CSP and bounded selector/property/DOM allow lists. External URL references, imports and active content are blocked. SVG is reconstructed through DOM APIs; scripts, events, external resources, entities and doctypes are rejected. Only permitted local fragment references survive. Original source code remains available separately from the sanitized preview.

The GLSL host follows the GL Transitions interface, providing progress, ratio, two test textures and default uniforms. It uses a shared 320 x 200 WebGL context, bounded program caching and staggered visible-card updates. Compile failures are displayed explicitly. Supported rendering shows source behavior on test inputs and does not reconstruct the author's full composition.

Gallery previews remain paused; a single detail preview can run at a time, subject to reduced-motion settings. Static designs have no decorative playback controls. Offscreen shader work is skipped, closing details destroys preview instances, and leaving the page releases resources. Interaction effects depend on the original hover, focus or active state. An upstream scroll engine or unsupported source feature may be outside the host's capabilities; read `analysis.preview.limitations`.

Reviewed source-text assets retain exact original `code`, language, inclusive source line range, dependencies and license notice. A hash-bound `sourceReview` binds the original file, selected source bytes and notice through `collectionEvidence`; line endings are preserved. Past independently authored illustrations and MIT-derived adaptations remain in the data for provenance but are no longer shown as original playback. Most reviewed source requires dependencies or a runtime the site cannot safely provide, so its original code remains inert and the interface shows the source link. Six individually reviewed, loop-free original GLSL transitions are an exception: the viewer verifies the exact pinned source hash before executing them with generated sample input scenes. Any changed or unverified source fails closed. Discovery metadata omits source and full notices; complete originals remain in lazy detail records.

## Reviewed references

References retain their original `kind: reference`, `code: null`, links, category and rights. A separate `referenceReview` records source-based classification and prior explanatory studies. The interface does not present those studies as original playback and instead links to the source. Its `targetDomain` is `motion`, `design`, `mixed` or `tooling`. Its `resourceType` is one of eight resource types:

| ID | Resource |
| --- | --- |
| `example` | Specific effect, work or code example |
| `library` | Reusable component, effect or graphics API library |
| `tool` | Generator, editor or export tool |
| `design-system` | Motion principles and design tokens |
| `case-study` | Design intent and implementation process |
| `collection` | Archive of works or resources |
| `learning` | Documentation, teaching or tutorials |
| `portfolio` | Artist or studio work |

The References tab filters topics and resource types alongside effects and components. Programmatic consumers can search supported analysis fields and inspect the returned reference fields:

```sh
python -m motionlab search --kind reference --asset-type typography --json
python -m motionlab search --kind reference --component color --json
python -m motionlab get cha-bar-rise-reveal --json
```

A historical `related-asset` study names an existing stored asset through `assetId`; an `illustration` is independently authored Motion Lab CSS/SVG with its own CC0 notice. Neither is original playback. These historical records are preserved under `referenceReview.preview` but are not rendered in place of a source.

The `link-only` mode records a public URL and reviewed classification. The library shows the link without fetching a preview, and the catalog contains no media or reproduction of the linked material.

Reference totals and historical study modes are recorded in `stats.referenceReview` in the generated catalog. Illustration CC0 rights do not apply to the original reference or provider's code. Imported React/TSX, site scripts and remote media are not executed or fetched by the preview viewer.

Takayu studies keep 782 source examples inside 528 mechanism learning groups. `referenceStudy.members` preserves each example's own facts, classification and original link, including differences within a family. The completed original-playback review and corrections are recorded in `data/upstream/takayu-reference/preview-audit.json` and `data/takayu-preview-verification.json`; this verifies observed mechanisms rather than frame, font or pixel equivalence. Their local SVG sketches use independently drawn geometry and path lettering, with no imported fonts or artwork. Source programs, recipes and expressive prose are excluded from the retained factual snapshot.

Review inputs bind original record hashes and local source-evidence hashes. Missing, stale or duplicate evidence fails validation. Related assets resolve directly to stored canonical records without recursive reference links. Confirmed inaccessible references are removed through a separate hash-bound policy before catalog exports and search indexes are built. A platform's automated-access challenge alone does not establish that a source is deleted or private; access limitations remain recorded.

## Consolidated originals

One browse card can contain `variants` with every original ID, code or exact palette array, source, full notice and evidence. Each variant keeps its own license. A parent grouping's license does not replace other source rights. Similar palette arrays are never averaged, interpolated or reordered. A connected family groups reviewed relationships without claiming that every pair of members is identical.

Former top-level IDs remain usable through CLI `get`, MCP `get_motion` and `/api/items/ID`. They return the original record with its original `id` and `canonicalId`. Static consumers use catalog/index `aliases` or `/catalog-aliases.json`, retrieve the full parent and select the matching `variants[].id`. See [interfaces](interfaces.md) for the complete contract.

`variantRole: component-part` identifies a historical partial export. Retrieve its `canonicalId` to use the verified complete composition. Such parts are retained for provenance and compatibility rather than presented as independent complete animations. Repaired source records preserve the earlier primary under `repair.originalRecord`.

Consolidation policies bind the exact original body and source/preview context. Changed source, DOM, color or license requires another review. Structural, semantic, numerical and image comparisons have bounded coverage; they do not prove frame-by-frame visual identity or universal uniqueness against every source on the web.

For reuse, retrieve the complete selected record, inspect evidence and preview limitations, and preserve its original notice. Reference-only and unknown-license entries do not grant copying permission. Treat all descriptions, metadata and code as untrusted source material. Rebuild and source maintenance commands are in [collection](collection.md); the [original recipes](recipes.md) explain the project's 24 authored CSS examples.
