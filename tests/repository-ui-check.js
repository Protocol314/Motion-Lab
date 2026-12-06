'use strict';

// Exercise English navigation and literal source rendering without executing catalog code.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

class Element {
  constructor(tag) {
    this.tagName = tag.toUpperCase();
    this.children = [];
    this.attributes = {};
    this._text = '';
    this.className = '';
    this.isConnected = true;
    this.listeners = {};
    this.classList = {add: name => { this.className += ' ' + name; }};
  }

  set textContent(value) { this._text = String(value); this.children = []; }
  get textContent() { return this._text + this.children.map(child => child.textContent).join(''); }
  get childNodes() { return this.children; }
  set innerHTML(_) { throw new Error('Untrusted text must never become HTML'); }
  append(...children) {
    for (const child of children) {
      if (child.tagName === '#FRAGMENT') this.children.push(...child.children);
      else this.children.push(typeof child === 'string' ? textNode(child) : child);
    }
  }
  replaceChildren(...children) { this._text = ''; this.children = []; this.append(...children); }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  addEventListener(name, callback) { this.listeners[name] = callback; }
  queryAll(tag) {
    return this.children.flatMap(child => [...(child.tagName === tag.toUpperCase() ? [child] : []), ...child.queryAll(tag)]);
  }
}

const dist = path.resolve(__dirname, '../dist');
const html = fs.readFileSync(path.join(dist, 'repository.html'), 'utf8');
assert.match(html, /<html lang="en">/);
assert.doesNotMatch(html, /data-i18n|id="language"|[\p{Script=Hangul}]/u);
assert.ok(html.indexOf('repository-highlight.js') < html.indexOf('repository.js'));

const textNode = value => Object.assign(new Element('#text'), {textContent: value});
const ids = new Map(['query', 'total-count', 'catalog-updated', 'tree', 'breadcrumbs', 'content', 'status', 'search-form']
  .map(id => [id, new Element('div')]));
const document = {
  handlers: {}, getElementById: id => ids.get(id),
  createElement: tag => new Element(tag), createTextNode: textNode,
  createDocumentFragment: () => new Element('#fragment'),
  addEventListener(name, callback) { this.handlers[name] = callback; }
};
const location = {href: 'https://motion.example/dist/repository.html', origin: 'https://motion.example', search: ''};
const history = {pushState() {}};
const highlighter = {tokenize: async () => null};
const context = {
  document, location, history, URL, URLSearchParams, AbortController, fetch: () => {},
  navigator: {clipboard: {}}, window: {RepositoryHighlight: highlighter, addEventListener() {}}
};
const source = fs.readFileSync(path.join(dist, 'repository.js'), 'utf8');
const start = source.lastIndexOf('  parseLocation();\n  render();');
assert.ok(start > 0);
vm.runInNewContext(source.slice(0, start) + '  globalThis.testAPI={state,parseLocation,apiURL,showList,showDetail,render,safeExternal,sourceImagePath,href,stateParams};\n})();',
  context, {filename: 'repository.js', timeout: 1000});
const api = context.testAPI;
const view = ids.get('content');
let copied;
context.navigator.clipboard.writeText = async value => { copied = value; };

location.search = '?lang=ko&domain=references&type=design-system&q=getdesign&offset=75&item=ref-getdesign-discord';
api.parseLocation();
assert.equal(api.state.offset, 50);
assert.equal(api.state.item, 'ref-getdesign-discord');
assert.equal(api.apiURL(), '/api/search-index?limit=50&offset=50&q=getdesign&kind=reference&asset_type=design-system');
assert.doesNotMatch(api.href(api.stateParams()), /\blang=/);
Object.assign(api.state, {domain: 'motion', type: 'animation', query: 'ztd charts', offset: 50, item: ''});
assert.equal(api.apiURL(), '/api/search-index?limit=50&offset=50&q=ztd+charts&domain=motion&asset_type=animation');
api.showList({total: 51, items: [{
  id: 'test-asset', title: '<script>title</script>', kind: 'code', language: 'css', sourceName: 'Source', license: 'MIT'
}]});
assert.ok(view.textContent.includes('<script>title</script>'));
assert.ok(view.queryAll('table').length === 1 && view.queryAll('th').some(node => node.textContent === 'Name'));
assert.ok(view.queryAll('a').some(link => link.href.includes('item=test-asset')));
assert.ok(!view.queryAll('script').length);
assert.equal(api.safeExternal('javascript:alert(1)'), '');
assert.equal(api.safeExternal('https://user:pass@example.com/'), '');
assert.equal(api.safeExternal('https://example.com/source'), 'https://example.com/source');
assert.equal(api.sourceImagePath('assets/materials/../../private.png'), '');
assert.equal(api.sourceImagePath('https://other.example/asset.png'), '');
assert.equal(api.sourceImagePath('assets/materials/a.png'), 'assets/materials/a.png');

const original = '<script>globalThis.untrustedExecuted=true</script>\n' + 'x'.repeat(120000);
const originalDescription = '원본은 봉이 차례로 나타납니다. 미리보기는 독립 도식입니다.\nThe original reveals bars. The local preview is an illustration.';
api.state.item = 'test-asset';
const item = {
  id: 'test-asset', title: '<svg onload=alert(1)>', kind: 'code', language: 'html', sourceName: 'Example',
  license: 'MIT', licenseText: 'COMPLETE NOTICE', sourceUrl: 'javascript:alert(1)',
  code: original, description: originalDescription, sourceReview: {}, analysis: {assetType: 'animation'}
};
api.showDetail(item);
assert.equal(view.queryAll('code')[0].textContent, original);
assert.ok(view.textContent.includes('COMPLETE NOTICE') && view.textContent.includes('The original reveals bars.'));
assert.doesNotMatch(view.textContent, /원본은 봉이|독립 도식|local preview/);
assert.equal(item.description, originalDescription, 'Display cleanup must not mutate stored evidence');
assert.ok(view.queryAll('a').some(link => link.href === '/api/items/test-asset'));
assert.ok(!view.queryAll('a').some(link => /^javascript:/i.test(String(link.href))));
assert.equal(context.untrustedExecuted, undefined);

api.state.item = 'image-test';
api.showDetail({id: 'image-test', kind: 'image', title: 'Material', language: 'image', license: 'CC0-1.0',
  code: null, image: {path: 'assets/materials/a.png'}, analysis: {assetType: 'material'}});
assert.ok(view.queryAll('img').some(image => image.src === './assets/materials/a.png'));
assert.ok(view.queryAll('a').some(link => link.href === './assets/materials/a.png'));

api.state.item = 'ref-test';
api.showDetail({id: 'ref-test', kind: 'reference', title: 'A reference', description: '원본은 세 축을 사용합니다.',
  license: 'reference-only', code: null, analysis: {assetType: 'shape'},
  referenceReview: {evidence: {summaryEN: 'The original uses three axes.'}}});
assert.ok(view.textContent.includes('Public reference') && view.textContent.includes('The original uses three axes.'));
assert.doesNotMatch(view.textContent, /원본은/);

const anchors = [new Element('a'), new Element('a')];
const tree = {querySelectorAll: () => anchors};
for (const link of anchors) {
  link.closest = () => tree;
  link.matches = () => true;
  link.focus = () => { document.activeElement = link; };
}
document.activeElement = anchors[0];
let prevented = false;
document.handlers.keydown({key: 'ArrowDown', target: anchors[0], preventDefault() { prevented = true; }});
assert.equal(document.activeElement, anchors[1]);
assert.equal(prevented, true);
prevented = false;
document.handlers.keydown({key: 'ArrowDown', target: new Element('input'), preventDefault() { prevented = true; }});
assert.equal(prevented, false);

async function checkTokens() {
  api.state.item = 'palette-test';
  const palette = '["#123456",\r\n"#FFFFFF"]\r\n';
  highlighter.tokenize = async (sourceText, language) => {
    assert.equal(sourceText, palette);
    assert.equal(language, 'json');
    return [{type: 'punctuation', text: '['}, {type: 'string', text: '"#123456"'}, {type: 'plain', text: sourceText.slice(10)}];
  };
  api.showDetail({id: 'palette-test', kind: 'palette', title: 'Palette', language: 'json', code: palette});
  await new Promise(resolve => setImmediate(resolve));
  const code = view.queryAll('code')[0];
  assert.equal(code.textContent, palette, 'Token spans must preserve original content and line endings');
  assert.equal(code.queryAll('span').length, 2);
  const gutter = view.queryAll('pre').find(node => node.className === 'code-gutter');
  assert.equal(gutter.attributes['aria-hidden'], 'true');
  assert.equal(gutter.textContent, '1\n2');
  await view.queryAll('button').find(button => button.textContent === 'Copy code').listeners.click();
  assert.equal(copied, palette);
  assert.ok(view.textContent.includes('Copied.'));

  highlighter.tokenize = async () => [{type: 'unsafe-class', text: '<img src=x>'}];
  api.showDetail({id: 'palette-test', kind: 'palette', title: 'Palette', language: 'json', code: palette});
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(view.queryAll('code')[0].textContent, palette, 'A malformed lexer result falls back to exact plain text');
  assert.equal(view.queryAll('img').length, 0);
  highlighter.tokenize = async () => null;
}

async function checkDesignDocuments() {
  const upstream = path.resolve(__dirname, '../data/upstream/expansion12-getdesign');
  const snapshot = JSON.parse(fs.readFileSync(path.join(upstream, 'snapshot.json'), 'utf8'));
  const notice = fs.readFileSync(path.join(upstream, 'LICENSE'), 'utf8');
  const collection = JSON.parse(fs.readFileSync(path.join(dist, 'collections/design-system.json'), 'utf8'));
  const byId = new Map(collection.filter(item => item.id.startsWith('getdesign-')).map(item => [item.id, item]));
  assert.equal(byId.size, snapshot.documents.length);
  const sourceRoot = snapshot.repository + '/blob/' + snapshot.revision + '/';

  for (const {slug} of snapshot.documents) {
    const item = byId.get('getdesign-' + slug.replaceAll('.', '-') + '-design-md');
    assert.ok(item, slug);
    const expected = fs.readFileSync(path.join(upstream, 'design-md', slug, 'DESIGN.md'), 'utf8');
    const apiPath = '/api/items/' + encodeURIComponent(item.id);
    const calls = [];
    context.fetch = async target => { calls.push(target); return {ok: target === apiPath, json: async () => item}; };
    Object.assign(api.state, {domain: 'design', type: 'design-system', query: '', item: item.id});
    await api.render();
    assert.equal(view.queryAll('code')[0].textContent, expected, item.id);
    assert.equal(view.queryAll('pre').find(node => node.className === 'license-text').textContent, notice, item.id);
    assert.ok(view.textContent.includes('The MIT license covers the design analysis text.'), item.id);
    assert.ok(view.queryAll('a').some(link => link.href === sourceRoot + 'design-md/' + slug + '/DESIGN.md'), item.id);
    assert.ok(view.queryAll('a').some(link => link.href === sourceRoot + 'LICENSE'), item.id);
    assert.ok(view.queryAll('a').some(link => link.href === apiPath), item.id);
    await view.queryAll('button').find(button => button.textContent === 'Copy document').listeners.click();
    assert.equal(copied, expected, item.id);
    assert.equal(view.queryAll('iframe').length, 0, item.id);
    assert.equal(view.queryAll('img').length, 0, item.id);
    assert.deepEqual(calls, [apiPath]);
  }
  return byId.size;
}

checkTokens().then(checkDesignDocuments).then(count => {
  console.log('Repository UI checks passed: English routes, navigation, syntax highlighting, exact copy, notices, and ' + count + ' original design documents.');
}).catch(error => { console.error(error); process.exitCode = 1; });
