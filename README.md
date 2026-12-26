![Motion Lab - motion and design for people and AI](dist/assets/og-site.png)

# Motion Lab

**English** · [한국어](README-KO.md)

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square)
![SQLite FTS5](https://img.shields.io/badge/SQLite-FTS5-003B57?style=flat-square)
![MCP stdio](https://img.shields.io/badge/MCP-stdio-222222?style=flat-square)
![KO / EN](https://img.shields.io/badge/UI-KO%20%2F%20EN-555555?style=flat-square)

A library of motion code, design assets and reviewed references for people and AI tools. Explore local previews and retrieve code, colors or images with their sources and licenses.

<!-- motionlab:catalog-summary:start -->
**15,652 entries** · 13,341 stored assets + 2,311 reviewed references · 265 registered sources
Counts reflect the catalog on 2026-12-07. Run `python -m motionlab stats` for the current totals.

| Collection | Entries | Contents |
| --- | ---: | --- |
| Motion | 4,675 | Animation, transitions, typography, loaders and interaction effects |
| Design | 8,666 | Patterns, shapes, illustrations, color, material images and design system documents |
| References | 2,311 | Reviewed examples, libraries, tools, case studies and learning resources |
<!-- motionlab:catalog-summary:end -->

[Explore Motion Lab](https://motion-lab.jtech-co.workers.dev/) · [Browse the data repository](https://motion-lab.jtech-co.workers.dev/repository) · [GitHub source (Protocol314)](https://github.com/Protocol314/Motion-Lab)

## Quick start

Use the hosted website or lightweight SKILL without a clone or API key. Local setup requires Python 3.10+ and SQLite with FTS5.

```sh
git clone https://github.com/Protocol314/Motion-Lab.git
cd Motion-Lab
python scripts/build.py
python -m motionlab serve --port 8787
```

Open [the introduction](http://127.0.0.1:8787/), [the library](http://127.0.0.1:8787/library.html), or [the repository](http://127.0.0.1:8787/repository). The introduction and library support Korean and English. The English repository provides syntax-highlighted source, license notices, and individual JSON records. Library cards stay still. Supported originals play individually in the details, and unavailable originals link to their sources. The local server accepts loopback connections only.

## Collection composition

![Motion, Design and References proportions](docs/assets/catalog-composition.svg)

The chart and both README count summaries update automatically when `python scripts/build.py` builds the catalog. Preserved original variants are not counted as additional entries.

## Connect an AI tool

Download the [lightweight SKILL ZIP](https://motion-lab.jtech-co.workers.dev/dist/motion-lab-skill.zip) or install only the [Motion Lab SKILL folder](skills/motion-lab/): its instructions and small helper search the published library, then retrieve selected records. The database, images and Git history stay outside the skill and model context. A local MCP can instead point to an existing checkout; search candidates first, then fetch the entries you need.

See the [CLI, local MCP, HTTP and JSON guide](docs/interfaces.md) or the site's **AI connection** dialog for setup. The Cloudflare site provides read-only HTTP search, selected records and bounded static JSON. Automated clients should use an identifying `User-Agent`; some defaults are blocked by Cloudflare before reaching the service. Local MCP remains stdio; no remote MCP endpoint is published.

## Reuse and provenance

Licenses apply **per asset and per original variant**; preserve required attribution and notices. Reference previews have their own terms and do not grant rights to the referenced work. Source review does not certify imported code as safe to execute.

[Collection, rebuilding and packaging](docs/collection.md) · [Classification, previews and rights](docs/asset-analysis.md)
