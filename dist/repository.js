(() => {
  'use strict';

  const PAGE = 50;
  const ROOT = {domain: '', type: '', q: '', offset: 0, item: ''};
  const ID = /^[A-Za-z0-9][A-Za-z0-9._-]{0,159}$/;
  const COLLECTIONS = {
    motion: {name: 'Motion', description: 'Animation, transitions, typography, and interaction'},
    design: {name: 'Design', description: 'Patterns, shapes, materials, and design systems'},
    references: {name: 'References', description: 'Reviewed examples, tools, and source links'}
  };
  const TYPES = {
    animation: 'Animation', transition: 'Transition', typography: 'Typography',
    interaction: 'Interaction', background: 'Background', loader: 'Loader',
    palette: 'Palette', gradient: 'Gradient', shader: 'Shader', reference: 'Reference',
    pattern: 'Pattern', shape: 'Shape', material: 'Material', 'design-system': 'Design system'
  };
  const LANGUAGES = {
    cpp: 'C++', css: 'CSS', glsl: 'GLSL', 'godot-shader': 'Godot Shader', html: 'HTML',
    javascript: 'JavaScript', json: 'JSON', kotlin: 'Kotlin', markdown: 'Markdown',
    metal: 'Metal', processing: 'Processing', python: 'Python', ruby: 'Ruby',
    rust: 'Rust', svg: 'SVG', typescript: 'TypeScript', wgsl: 'WGSL'
  };
  const TOKEN_TYPES = new Set([
    'plain', 'comment', 'keyword', 'string', 'number', 'function', 'type', 'property',
    'tag', 'operator', 'punctuation', 'heading', 'markup'
  ]);
  const number = new Intl.NumberFormat('en-US').format;
  const $ = id => document.getElementById(id);
  const state = {domain: '', type: '', query: '', offset: 0, item: '', stats: null};
  let activeRequest;

  function el(tag, className, value) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (typeof value === 'string') node.textContent = value;
    return node;
  }

  function text(value, max = 1000) {
    return typeof value === 'string' ? value.slice(0, max) : '';
  }

  function cleanQuery(value) {
    return text(value, 1000).replace(/[\u0000-\u001f\u007f-\u009f]/g, '').trim().slice(0, 200);
  }

  function languageLabel(value) {
    return Object.hasOwn(LANGUAGES, value) ? LANGUAGES[value] : text(value, 30).toUpperCase();
  }

  function displayDescription(item) {
    const nonEnglish = /[\p{Script=Hangul}\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}]/u;
    const original = text(item.description, 12000).trim();
    const reviewed = item.kind === 'reference' || item.sourceReview;
    const english = original.split(/\r?\n/).filter(line => !nonEnglish.test(line)).join('\n').trim();
    const candidate = text(item.referenceReview?.evidence?.summaryEN || item.analysis?.evidence?.summaryEN, 3000);
    const summary = nonEnglish.test(candidate) ? '' : candidate.trim();
    const description = english || summary;
    if (!reviewed || item.language === 'markdown') return description;
    const previewCommentary = /\b(?:previews?|illustrations?)\b/iu;
    return description.split(/(?<=[.!?])(?=\s|$)|(?<=\n)/u)
      .filter(sentence => !previewCommentary.test(sentence)).join('').trim();
  }

  function safeExternal(value) {
    try {
      const url = new URL(value);
      return ['https:', 'http:'].includes(url.protocol) && !url.username && !url.password ? url.href : '';
    } catch (_) {
      return '';
    }
  }

  function href(params) {
    const url = new URL(location.href);
    url.search = '';
    url.hash = '';
    for (const [key, value] of Object.entries(params)) {
      if (value !== '' && value !== 0) url.searchParams.set(key, String(value));
    }
    return url.pathname + url.search;
  }

  function stateParams(overrides = {}) {
    return {domain: state.domain, type: state.type, q: state.query, offset: state.offset, item: state.item, ...overrides};
  }

  function parseLocation() {
    const params = new URLSearchParams(location.search);
    const domain = params.get('domain');
    const type = params.get('type');
    const item = params.get('item') || '';
    const offset = Number(params.get('offset'));
    state.domain = Object.hasOwn(COLLECTIONS, domain) ? domain : '';
    state.type = Object.hasOwn(TYPES, type) ? type : '';
    state.query = cleanQuery(params.get('q'));
    state.offset = Number.isSafeInteger(offset) && offset >= 0 && offset <= 100000
      ? Math.floor(offset / PAGE) * PAGE : 0;
    state.item = ID.test(item) ? item : '';
  }

  function changeRoute(url, focusFiles) {
    history.pushState(null, '', url);
    parseLocation();
    render();
    if (focusFiles) $('repo-main').focus();
  }

  function navigate(changes) {
    changeRoute(href(stateParams(changes)), true);
  }

  function routeLink(label, params, className) {
    const link = el('a', className, label);
    link.href = href(params);
    link.addEventListener('click', event => {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      changeRoute(link.href, true);
    });
    return link;
  }

  function icon(kind) {
    const node = el('span', 'file-icon file-icon--' + kind, kind === 'link' ? '↗' : '');
    node.setAttribute('aria-hidden', 'true');
    return node;
  }

  function itemSymbol(kind) {
    if (kind === 'reference') return 'link';
    return kind === 'image' ? 'image' : 'file';
  }

  function domainCount(domain) {
    return domain === 'references' ? state.stats?.kinds?.reference : state.stats?.domains?.[domain];
  }

  function buildTree() {
    const tree = $('tree');
    const root = routeLink('', ROOT, 'tree-link' + (!state.domain ? ' active' : ''));
    root.append(icon('file'), el('span', '', 'All files'));
    if (!state.domain) root.setAttribute('aria-current', isRoot() ? 'page' : 'location');
    tree.replaceChildren(root);
    for (const [domain, collection] of Object.entries(COLLECTIONS)) {
      const selected = state.domain === domain;
      const link = routeLink('', {...ROOT, domain}, 'tree-link' + (selected ? ' active' : ''));
      link.append(icon('folder'), el('span', '', collection.name));
      const count = domainCount(domain);
      if (Number.isSafeInteger(count)) {
        link.append(el('span', 'tree-count', number(count)));
        link.setAttribute('aria-label', collection.name + ', ' + number(count) + ' records');
      }
      if (selected) link.setAttribute('aria-current', state.type || state.item || state.query ? 'location' : 'page');
      tree.append(link);
    }
  }

  function buildBreadcrumb() {
    const nav = $('breadcrumbs');
    const parts = [['Catalog', ROOT]];
    if (state.domain) parts.push([COLLECTIONS[state.domain].name, {...ROOT, domain: state.domain}]);
    if (state.type) parts.push([TYPES[state.type], {...ROOT, domain: state.domain, type: state.type}]);
    if (state.query) parts.push(['Search results', stateParams({item: '', offset: 0})]);
    if (state.item) parts.push([state.item]);
    const list = el('ol', 'path-parts');
    for (const [index, [label, params]] of parts.entries()) {
      const part = el('li', 'path-part');
      if (index) {
        const slash = el('span', 'path-separator', '/');
        slash.setAttribute('aria-hidden', 'true');
        part.append(slash);
      }
      if (index === parts.length - 1) {
        const current = el('span', 'path-current', label);
        current.setAttribute('aria-current', 'page');
        part.append(current);
      } else {
        part.append(routeLink(label, params));
      }
      list.append(part);
    }
    nav.replaceChildren(list);
  }

  async function readJSON(path, signal) {
    const response = await fetch(path, {headers: {Accept: 'application/json'}, signal});
    if (!response.ok) throw new Error('HTTP ' + response.status);
    return response.json();
  }

  function apiURL() {
    const params = new URLSearchParams({limit: String(PAGE), offset: String(state.offset)});
    if (state.query) params.set('q', state.query);
    if (state.domain === 'references') params.set('kind', 'reference');
    else if (state.domain) params.set('domain', state.domain);
    if (state.type) params.set('asset_type', state.type);
    return '/api/search-index?' + params;
  }

  function fileRow({name, subtitle, detail, kind, params, url, symbol}) {
    const row = el('tr', 'file-row');
    const cell = el('td');
    const main = el('div', 'file-main');
    const body = el('div', 'file-label');
    const link = url ? el('a', 'file-name', name) : routeLink(name, params, 'file-name');
    if (url) link.href = url;
    body.append(link);
    if (subtitle) body.append(el('span', 'file-id', subtitle));
    if (detail) body.append(el('span', 'file-mobile-details', detail));
    main.append(icon(symbol), body);
    cell.append(main);
    row.append(cell, el('td', 'file-source', detail), el('td', 'file-kind', kind));
    return row;
  }

  function fileList(title, summary, sourceColumn, lastColumn) {
    const panel = el('div', 'listing');
    const toolbar = el('div', 'listing-toolbar');
    const heading = el('div', 'listing-heading');
    heading.append(el('h2', 'listing-title', title), el('span', 'listing-count', summary));
    toolbar.append(heading);
    const table = el('table', 'file-table');
    const headings = el('tr');
    for (const [label, className] of [['Name', 'name-heading'], [sourceColumn, 'file-source'], [lastColumn, 'file-kind']]) {
      const heading = el('th', className, label);
      heading.scope = 'col';
      headings.append(heading);
    }
    const head = el('thead');
    head.append(headings);
    const rows = el('tbody');
    table.append(el('caption', 'sr-only', title), head, rows);
    panel.append(toolbar, table);
    return {panel, toolbar, table, rows};
  }

  function isRoot() {
    return !state.domain && !state.type && !state.query && !state.item;
  }

  function renderRoot() {
    const folders = Object.entries(COLLECTIONS);
    const documents = [
      {name: 'llms.txt', detail: 'API, MCP, and skill guide', kind: 'Text', url: './llms.txt'},
      {name: 'catalog-index.json', detail: 'Compact lookup index', kind: 'JSON', url: './catalog-index.json'}
    ];
    const list = fileList('Catalog contents', number(folders.length + documents.length) + ' entries', 'Description', 'Records or format');
    for (const [domain, collection] of folders) {
      const count = domainCount(domain);
      list.rows.append(fileRow({
        name: collection.name, detail: collection.description,
        kind: Number.isSafeInteger(count) ? number(count) + ' records' : 'Folder',
        params: {...ROOT, domain}, symbol: 'folder'
      }));
    }
    for (const document of documents) list.rows.append(fileRow({...document, symbol: 'file'}));
    $('content').replaceChildren(list.panel);
  }

  function typeFilter() {
    const label = el('label', 'repo-type');
    const select = el('select');
    const options = {'': 'All types', ...TYPES};
    for (const [value, name] of Object.entries(options)) {
      const option = el('option', '', name);
      option.value = value;
      option.selected = state.type === value;
      select.append(option);
    }
    select.addEventListener('change', () => navigate({type: select.value, offset: 0, item: ''}));
    label.append(el('span', '', 'Asset type'), select);
    return label;
  }

  function pageButton(label, offset, disabled) {
    const button = el('button', 'page-button', label);
    button.type = 'button';
    button.disabled = disabled;
    button.addEventListener('click', () => navigate({offset, item: ''}));
    return button;
  }

  function showList(data) {
    if (!data || !Array.isArray(data.items) || !Number.isSafeInteger(data.total)
        || data.total < 0 || data.items.length > PAGE) throw new Error('Invalid search results');
    const title = state.query ? 'Search results' : COLLECTIONS[state.domain]?.name || 'Files';
    const summary = number(data.total) + (data.total === 1 ? ' record' : ' records');
    const list = fileList(title, summary, 'Source', 'License');
    list.toolbar.append(typeFilter());
    const rows = data.items.filter(item => ID.test(item?.id || ''));
    if (!rows.length) {
      const empty = el('p', 'empty', 'No matching files. ');
      empty.append(routeLink('Clear filters', ROOT));
      list.table.hidden = true;
      list.panel.append(empty);
    }
    for (const item of rows) {
      const name = text(item.title, 300) || item.id;
      const language = languageLabel(item.language);
      const source = text(item.sourceName, 200);
      list.rows.append(fileRow({
        name, subtitle: name === item.id ? '' : item.id,
        detail: [source, language].filter(Boolean).join(' · '),
        kind: text(item.license, 120), params: stateParams({item: item.id}),
        symbol: itemSymbol(item.kind)
      }));
    }
    const content = $('content');
    content.replaceChildren(list.panel);
    if (data.total > PAGE || state.offset > 0) {
      const nav = el('nav', 'pagination');
      nav.setAttribute('aria-label', 'File pages');
      const from = rows.length ? state.offset + 1 : 0;
      const to = rows.length ? Math.min(data.total, state.offset + PAGE) : 0;
      nav.append(
        el('span', 'page-range', number(from) + '–' + number(to) + ' of ' + number(data.total)),
        pageButton('Previous', Math.max(0, state.offset - PAGE), state.offset === 0),
        pageButton('Next', state.offset + PAGE, state.offset + PAGE >= data.total)
      );
      content.append(nav);
    }
    setStatus(number(data.total) + ' matching files', 'quiet');
  }

  function externalLink(label, value) {
    const url = safeExternal(value);
    if (!url) return null;
    const link = el('a', 'text-link', label);
    link.href = url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    return link;
  }

  function section(title, body, className = '') {
    const panel = el('section', 'detail-section ' + className);
    panel.append(el('h3', 'section-heading', title), body);
    return panel;
  }

  function sourceImagePath(value) {
    return typeof value === 'string' && /^assets\/materials\/[A-Za-z0-9._/-]+\.(?:png|jpe?g|webp)$/i.test(value)
      && !value.split('/').includes('..') ? value : '';
  }

  async function highlight(code, source, language, signal) {
    try {
      const tokens = await window.RepositoryHighlight?.tokenize(source, language, signal);
      if (!tokens || signal?.aborted || !code.isConnected) return;
      if (tokens.map(token => token.text).join('') !== source) return;
      const fragment = document.createDocumentFragment();
      for (const token of tokens) {
        if (token.type === 'plain' || !TOKEN_TYPES.has(token.type)) {
          fragment.append(document.createTextNode(token.text));
        } else {
          fragment.append(el('span', 'syntax-' + token.type, token.text));
        }
      }
      code.replaceChildren(fragment);
    } catch (_) {
      // Keep the exact plain text available when highlighting cannot finish.
    }
  }

  function codePanel(item, signal) {
    const source = item.code;
    const documentItem = item.language === 'markdown';
    const label = documentItem ? 'Original document' : 'Source code';
    const lines = (source.match(/\r\n|\r|\n/g)?.length || 0) + (/(?:\r|\n)$/.test(source) ? 0 : 1);
    const title = el('div', 'code-heading');
    const info = el('div', 'code-info');
    info.append(el('h3', '', label), el('span', '', [languageLabel(item.language), number(lines) + (lines === 1 ? ' line' : ' lines')].filter(Boolean).join(' · ')));
    const copy = el('button', 'page-button copy-button', documentItem ? 'Copy document' : 'Copy code');
    const feedback = el('span', 'copy-feedback');
    feedback.setAttribute('role', 'status');
    copy.type = 'button';
    copy.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(source);
        feedback.textContent = 'Copied.';
      } catch (_) {
        feedback.textContent = 'Could not copy. Select the text manually.';
      }
    });
    const tools = el('div', 'code-tools');
    tools.append(feedback, copy);
    title.append(info, tools);

    const viewport = el('div', 'code-wrap');
    viewport.tabIndex = 0;
    viewport.setAttribute('role', 'region');
    viewport.setAttribute('aria-label', label);
    const pre = el('pre', 'code-source');
    const code = el('code', '', source);
    pre.append(code);
    if (lines > 0 && lines <= 5000) {
      const gutter = el('pre', 'code-gutter', Array.from({length: lines}, (_, index) => String(index + 1)).join('\n'));
      gutter.setAttribute('aria-hidden', 'true');
      viewport.classList.add('numbered');
      viewport.append(gutter);
    }
    viewport.append(pre);
    const panel = el('section', 'detail-section code-panel');
    panel.append(title, viewport);
    // Defer token construction so the reader can paint and copy the plain source first.
    void highlight(code, source, item.language, signal);
    return panel;
  }

  function showDetail(item, signal) {
    if (!item || item.id !== state.item) throw new Error('Unexpected item');
    const documentItem = item.language === 'markdown';
    const assetType = item.analysis?.assetType || item.category;
    const article = el('article', 'detail');
    const header = el('header', 'detail-heading');
    const title = text(item.title, 300) || item.id;
    const heading = el('div', 'detail-file-heading');
    heading.append(icon(itemSymbol(item.kind)), el('h2', '', title));
    header.append(heading);
    const description = displayDescription(item);
    if (description) header.append(el('p', 'detail-description', description));
    const metadata = el('dl', 'metadata');
    for (const [label, value] of [
      ['ID', item.id], ['Type', Object.hasOwn(TYPES, assetType) ? TYPES[assetType] : assetType],
      ['Source', item.sourceName], ['License', item.license]
    ]) {
      const pair = el('div');
      pair.append(el('dt', '', label), el('dd', '', text(value, 300) || '—'));
      metadata.append(pair);
    }
    header.append(metadata);

    const links = el('div', 'detail-links');
    for (const link of [externalLink('Original source ↗', item.sourceUrl), externalLink('License ↗', item.licenseUrl)]) {
      if (link) links.append(link);
    }
    const image = sourceImagePath(item.image?.path);
    if (image) {
      const original = el('a', 'text-link', 'Open image ↗');
      original.href = './' + image;
      links.append(original);
    }
    const json = el('a', 'text-link', 'JSON API ↗');
    json.href = '/api/items/' + encodeURIComponent(item.id);
    links.append(json);
    header.append(links);
    article.append(header);

    if (typeof item.code === 'string' && item.code.length) {
      article.append(codePanel(item, signal));
    } else if (image) {
      const preview = el('img', 'original-image');
      preview.src = './' + image;
      preview.alt = title;
      article.append(section('Image', preview, 'image-panel'));
    } else {
      article.append(section('Public reference', el('p', 'detail-text', 'Open the original source to review this reference and its terms.')));
    }

    const license = el('div', 'notice');
    if (documentItem && item.license === 'MIT') {
      license.append(el('p', 'license-scope', 'The MIT license covers the design analysis text. The analyzed brands, logos, fonts, images and websites retain their own terms.'));
    }
    const notice = text(item.licenseText, 120000);
    license.append(notice ? el('pre', 'license-text', notice)
      : el('p', 'detail-text', 'See the original source for the full license and attribution terms.'));
    article.append(section('License and notice', license));

    if (Array.isArray(item.variants)) {
      const variants = el('ul', 'variant-list');
      for (const variant of item.variants.slice(0, 64)) {
        if (!ID.test(variant?.id || '')) continue;
        const row = el('li');
        row.append(routeLink(text(variant.title, 300) || variant.id, stateParams({item: variant.id}), 'variant-link'));
        variants.append(row);
      }
      if (variants.childNodes.length) article.append(section('Original variants', variants));
    }
    const back = routeLink('Back to files', stateParams({item: ''}), 'page-button detail-back');
    $('content').replaceChildren(article, back);
  }

  function setStatus(message, tone = '') {
    const status = $('status');
    status.className = 'status' + (tone ? ' status--' + tone : '');
    status.textContent = message;
  }

  async function render() {
    activeRequest?.abort();
    activeRequest = new AbortController();
    const {signal} = activeRequest;
    const content = $('content');
    $('query').value = state.query;
    buildTree();
    buildBreadcrumb();
    content.replaceChildren();
    if (isRoot()) {
      setStatus('');
      content.setAttribute('aria-busy', 'false');
      renderRoot();
      return;
    }

    setStatus('Loading files…');
    content.setAttribute('aria-busy', 'true');
    try {
      if (state.item) {
        const item = await readJSON('/api/items/' + encodeURIComponent(state.item), signal);
        if (!signal.aborted) {
          showDetail(item, signal);
          setStatus('File loaded', 'quiet');
        }
      } else {
        const data = await readJSON(apiURL(), signal);
        if (!signal.aborted) showList(data);
      }
    } catch (_) {
      if (!signal.aborted) {
        setStatus('Could not load the repository data.', 'error');
        const retry = el('button', 'page-button', 'Retry');
        retry.type = 'button';
        retry.addEventListener('click', render);
        content.append(retry);
      }
    } finally {
      if (!signal.aborted) content.setAttribute('aria-busy', 'false');
    }
  }

  $('search-form').addEventListener('submit', event => {
    event.preventDefault();
    navigate({q: cleanQuery($('query').value), offset: 0, item: ''});
  });
  document.addEventListener('keydown', event => {
    if (!['ArrowDown', 'ArrowUp'].includes(event.key) || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const group = event.target?.closest?.('#tree, .file-table');
    if (!group || !event.target?.matches?.('.tree-link, .file-name')) return;
    const links = [...group.querySelectorAll('.tree-link, .file-name')];
    const index = links.indexOf(document.activeElement);
    const next = links[index + (event.key === 'ArrowDown' ? 1 : -1)];
    if (next) {
      event.preventDefault();
      next.focus();
    }
  });
  window.addEventListener('popstate', () => {
    parseLocation();
    render();
  });

  parseLocation();
  render();
  readJSON('/api/stats').then(stats => {
    state.stats = stats;
    if (Number.isSafeInteger(stats?.total)) $('total-count').textContent = number(stats.total);
    if (/^\d{4}-\d{2}-\d{2}$/.test(stats?.updatedAt || '')) {
      const updated = $('catalog-updated');
      updated.textContent = 'Updated ' + stats.updatedAt;
      updated.hidden = false;
    }
    buildTree();
    if (isRoot()) renderRoot();
  }).catch(() => {});
})();
