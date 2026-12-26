'use strict';
// Exercise trusted UI code without running collected CSS, SVG or JavaScript.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const {createHash,webcrypto}=require('node:crypto');
const {TextEncoder,TextDecoder}=require('node:util');
class Element {
  constructor(tag,document){this.tagName=tag.toUpperCase();this.ownerDocument=document;this.children=[];this.attributes={};this.events=new Map();this.dataset={};this.className='';this.classList={add(){},remove(){},contains(){return false;}};this._text='';this.open=false;this.isContentEditable=false;}
  set id(value){this._id=value;this.ownerDocument.ids.set(value,this);}get id(){return this._id||'';}
  set textContent(value){this._text=String(value);this.children=[];}get textContent(){return this._text+this.children.map(child=>child.textContent).join('');}
  set innerHTML(_){throw new Error('Collected source must remain literal text');}
  get isConnected(){return true;}
  append(...values){for(const value of values){if(value.tagName==='#FRAGMENT'){this.append(...value.children);continue;}value.parentElement=this;this.children.push(value);}}
  replaceChildren(...values){this.children=[];this._text='';this.append(...values);}
  setAttribute(name,value){this.attributes[name]=String(value);}getAttribute(name){return this.attributes[name]??null;}
  addEventListener(name,listener){if(!this.events.has(name))this.events.set(name,[]);this.events.get(name).push(listener);}
  dispatch(name,event={}){for(const listener of this.events.get(name)||[])listener({...event,target:this});}
  focus(){this.ownerDocument.activeElement=this;}
  showModal(){this.open=true;}
  matches(selector){return selector==='pre.code-block'&&this.tagName==='PRE'&&this.className==='code-block';}
  querySelectorAll(selector){const result=[];for(const child of this.children){if(selector==='button'&&child.tagName==='BUTTON'||selector==='a'&&child.tagName==='A'||selector==='pre'&&child.tagName==='PRE'||selector.startsWith('.')&&child.className.split(' ').includes(selector.slice(1)))result.push(child);result.push(...child.querySelectorAll(selector));}return result;}
  querySelector(selector){return this.querySelectorAll(selector)[0]||null;}
}
class Select extends Element{}class Input extends Element{}class TextArea extends Element{}
const document={ids:new Map(),activeElement:null,createElement(tag){const Type=tag==='select'?Select:tag==='input'?Input:tag==='textarea'?TextArea:Element;return new Type(tag,this);},createDocumentFragment(){return new Element('#fragment',this);},getElementById(id){return this.ids.get(id)||null;}};
for(const id of ['detail-dialog','detail-content','detail-close','toast']){const element=document.createElement('div');element.id=id;}
document.getElementById('detail-dialog').open=true;
const previews=[],copies=[];
const context={document,HTMLElement:Element,HTMLSelectElement:Select,HTMLInputElement:Input,HTMLTextAreaElement:TextArea,URL,URLSearchParams,location:{search:''},WeakMap,Map,Set,Promise,JSON,Object,Array,String,Number,Boolean,Math,crypto:webcrypto,TextEncoder,CustomEvent:class CustomEvent{constructor(type,options){this.type=type;this.detail=options?.detail;}},matchMedia:()=>({matches:false}),requestAnimationFrame:callback=>callback(),navigator:{clipboard:{writeText:async value=>copies.push(value)}},setTimeout:()=>1,clearTimeout:()=>{},window:{MotionPreview:{create(item,options){previews.push({item,options});const element=document.createElement('div');element.dataset.state='ready';element.destroy=()=>{};element.setPaused=()=>{};if(options.reference){const caption=document.createElement('span');caption.className='motion-preview-reference-label';caption.textContent='Renderer default';element.append(caption);}return element;}}}};
let source=fs.readFileSync(path.resolve(__dirname,'../dist/app.js'),'utf8');
const marker="  $('language-button').addEventListener";assert.ok(source.includes(marker));
source=source.slice(0,source.indexOf(marker))+"  globalThis.referenceTest={state,meta,matches,balanced,mountCardPreview,createPreview,codeText,renderDetail,openDetail,ensureIndex,originalShaderHashes,verifyOriginalShader,originalPreviewSubject,setPaused,setupPlayback:(gallery,detail)=>{galleryPreviews=gallery;detailPreview=detail;translate=()=>{};document.dispatchEvent=()=>{};state.detail=null;}};\n})();";
vm.runInNewContext(source,context,{filename:'app.js',timeout:1000});
const api=context.referenceTest;
const asset={id:'actual-motion',title:'Actual source asset',kind:'code',category:'animation',language:'css',code:'.motion-sample{animation:real 2s infinite}@keyframes real{to{opacity:0}}',license:'MIT',licenseText:'COMPLETE UPSTREAM NOTICE',sourceUrl:'https://example.com/asset',licenseUrl:'https://example.com/license',analysis:{domain:'motion',assetType:'animation',effects:['fade'],components:['shape'],useCases:['attention'],preview:{renderer:'css'}}};
const base={id:'reference-original',title:'<script>Original title</script>',kind:'reference',category:'reference',language:'url',code:null,license:'Original terms not stated',licenseText:null,sourceUrl:'https://example.com/reference',analysis:{domain:null,assetType:'reference',preview:{renderer:'none'}}};
const review={targetDomain:'tooling',resourceType:'tool',assetType:'interaction',effects:['spring'],components:['shape'],useCases:['design-kit'],evidence:{basis:'reviewed-source',confidence:'medium',summaryKO:'도구의 원문을 검토했습니다.',summaryEN:'Reviewed source text.',signals:['reviewed tool']}};
const related={...base,referenceReview:{...review,preview:{mode:'related-asset',assetId:asset.id,limitations:['Local example does not reproduce the referenced product.']}}};
const illustration={...base,id:'reference-illustration',description:'원본은 격자 패턴입니다. 미리보기는 독립 개념도입니다. Original uses a grid pattern. The preview is a conceptual illustration.',analysis:{...base.analysis,preview:{renderer:'none',limitations:['Old concept-only preview limitation.']}},referenceReview:{...review,targetDomain:'design',resourceType:'example',assetType:'pattern',effects:['pixel'],evidence:{...review.evidence,summaryKO:'원본은 격자를 사용합니다. 미리보기 도식이 표시됩니다.',summaryEN:'Original uses a grid. The preview is an illustration.'},preview:{mode:'illustration',language:'svg',code:'<svg viewBox="0 0 80 80"><rect width="80" height="80" fill="#71e3ed"/></svg>',license:'CC0-1.0',notice:'Motion Lab concept illustration dedicated under CC0 1.0.',attribution:'Motion Lab',limitations:['Conceptual illustration only.']}}};
api.state.items=[asset,related,illustration];
api.state.view='references';
const snapshot=JSON.stringify(related);
assert.equal(api.meta(related).referenceDomain,'tooling');assert.equal(api.meta(related).assetType,'interaction');
assert.equal(api.meta(related).effects[0],'spring');assert.equal(related.category,'reference');
api.state.filters.referenceDomain.add('design');assert.equal(api.matches(illustration),true);assert.equal(api.matches(related),false);api.state.filters.referenceDomain.clear();
assert.equal(api.meta(related).resourceType,'tool');api.state.filters.resourceType.add('example');assert.equal(api.matches(illustration),true);assert.equal(api.matches(related),false);api.state.filters.resourceType.clear();api.state.query='개별 예시';assert.equal(api.matches(illustration),true);assert.equal(api.matches(related),false);api.state.query='';
api.state.query='제작 도구';assert.equal(api.matches(related),true);assert.equal(api.matches(illustration),false);api.state.query='';
api.state.query='도구의 원문';assert.equal(api.matches(related),true);api.state.query='reviewed source text';assert.equal(api.matches(related),true);api.state.query='';
const relatedPreview=api.createPreview(related,true);
assert.equal(previews.length,0,'A related example is not rendered as the original reference');
assert.ok(relatedPreview.textContent.includes('원본 미리보기 제공 안 함'));
assert.ok(relatedPreview.textContent.includes('원본 코드나 미디어가 저장되어 있지 않습니다'));
Object.assign(api.state,{detail:related,detailVariant:related.id,detailTab:'overview'});api.renderDetail(false);
assert.ok(document.getElementById('detail-content').textContent.includes('원본 미리보기 제공 안 함'));
assert.ok(document.getElementById('detail-content').querySelectorAll('a').some(link=>link.href===related.sourceUrl&&link.textContent==='원본 열기 ↗'));
assert.equal(api.state.paused,true);assert.ok(!document.getElementById('detail-content').querySelectorAll('button').some(button=>button.textContent==='모션 재생'));
assert.ok(!document.getElementById('detail-content').querySelectorAll('button').some(button=>button.textContent==='코드 복사'));
assert.equal(document.getElementById('detail-title').textContent,related.title);
assert.equal(JSON.stringify(related),snapshot,'Rendering does not mutate source reference fields');
api.state.detailTab='license';api.renderDetail(false);
assert.ok(document.getElementById('detail-content').textContent.includes('원본 참고 자료 이용 조건'));
assert.ok(!document.getElementById('detail-content').textContent.includes(asset.licenseText),'Related asset rights are not represented as original reference rights');
const illustrationPreview=api.createPreview(illustration,false);
assert.equal(previews.length,0,'Conceptual illustrations are never supplied to the preview renderer');
assert.ok(illustrationPreview.textContent.includes('원본 미리보기 제공 안 함'));
Object.assign(api.state,{detail:illustration,detailVariant:illustration.id,detailTab:'overview'});api.renderDetail(false);
assert.ok(!document.getElementById('detail-content').querySelectorAll('button').some(button=>button.id==='detail-tab-previewCode'));
assert.ok(document.getElementById('detail-content').querySelectorAll('a').some(link=>link.href===illustration.sourceUrl&&link.textContent==='원본 열기 ↗'));
assert.ok(document.getElementById('detail-content').textContent.includes('원본은 격자 패턴입니다.'),'Original description remains visible');
assert.ok(document.getElementById('detail-content').textContent.includes('원본은 격자를 사용합니다.'),'Original classification evidence remains visible');
assert.ok(!document.getElementById('detail-content').textContent.includes('독립 개념도입니다'),'Retired illustration claims are not shown');
assert.ok(!document.getElementById('detail-content').textContent.includes('Old concept-only preview limitation'),'Retired preview limitations are not shown');
assert.ok(illustration.description.includes('독립 개념도입니다'),'Original record text is still preserved for provenance');
assert.equal(illustration.code,null);assert.equal(illustration.license,base.license);
api.state.detailTab='overview';api.renderDetail(false);assert.ok(!document.getElementById('detail-content').querySelectorAll('button').some(button=>button.textContent==='모션 재생'));
api.state.lang='en';api.renderDetail(false);assert.ok(document.getElementById('detail-content').textContent.includes('Original preview unavailable'));assert.ok(!document.getElementById('detail-content').querySelectorAll('.motion-preview-reference-label').length);
assert.ok(document.getElementById('detail-content').textContent.includes('Original uses a grid pattern.'));
assert.ok(!document.getElementById('detail-content').textContent.includes('The preview is a conceptual illustration.'));
const unavailable={...illustration,id:'unavailable-reference',referenceReview:{...illustration.referenceReview,evidence:{basis:'metadata',confidence:'low',status:'source-unavailable',summaryEN:'The source video cannot be verified.'}}};
Object.assign(api.state,{detail:unavailable,detailVariant:unavailable.id,detailTab:'overview'});api.renderDetail(false);assert.ok(document.getElementById('detail-content').textContent.includes('Original preview unavailable'));assert.ok(document.getElementById('detail-content').textContent.includes('Source content unavailable'));
const publicLink={...base,id:'public-design-link',language:'link',license:'reference-only',sourceUrl:'https://example.com/design-study',
  referenceReview:{...review,targetDomain:'design',resourceType:'case-study',assetType:'design-system',effects:[],components:[],
    preview:{mode:'link-only',limitations:['Public design reference link.']}}};
const publicLinkCard=document.createElement('div'), previewCount=previews.length;
api.mountCardPreview(publicLinkCard,{...publicLink,detailShard:'catalog-details/'+'0'.repeat(64)+'.json'});
assert.equal(publicLinkCard.textContent,'Public link reference');
assert.equal(publicLinkCard.getAttribute('aria-busy'),null,'Link-only cards do not fetch previews');
for(const [lang,caption,action] of [['ko','공개 링크 레퍼런스','원본 열기 ↗'],['en','Public link reference','Open original ↗']]){
  Object.assign(api.state,{lang,detail:publicLink,detailVariant:publicLink.id,detailTab:'overview'});
  api.renderDetail(false);
  const detail=document.getElementById('detail-content');
  assert.ok(detail.textContent.includes(caption));
  assert.ok(detail.querySelectorAll('a').some(link=>link.href===publicLink.sourceUrl&&link.textContent===action));
  assert.ok(!detail.querySelectorAll('button').some(button=>['detail-motion-toggle','detail-tab-code','detail-tab-previewCode'].includes(button.id)));
}
assert.equal(previews.length,previewCount,'No renderer runs for link-only references');
for(const preview of [
  {mode:'related-asset',assetId:related.id},{mode:'related-asset',assetId:'missing'},
  {...illustration.referenceReview.preview,mode:'source'},
  {...illustration.referenceReview.preview,language:'html'},
  {...illustration.referenceReview.preview,code:'x'.repeat(200001)},
  {...illustration.referenceReview.preview,notice:''},
  {...illustration.referenceReview.preview,attribution:'Someone else'},
  {...illustration.referenceReview.preview,license:'MIT'}
]){
  const stage=api.createPreview({...related,referenceReview:{...review,preview}},false);
  assert.ok(stage.textContent.includes('Original preview unavailable'));
}
assert.equal(previews.length,previewCount,'Stored preview payloads never play as originals');

// Stored host-specific programs stay text. Adding a C-style notice would break
// several host syntaxes, while a JSON attribution wrapper changes the program.
const storedSamples={
  javascript:'// Original source - retained\r\nglobalThis.untrustedSourceExecuted=true; throw new Error("never execute");\r\n// Original footer – 😀\r\n',
  typescript:'\uFEFF// Original source\r\nconst point: [number, number] = [1, 2];\r\n// Original footer – 😀\r\n',
  processing:'// Original source\r\nvoid draw() { ellipse(5, 5, 2, 2); }\r\n// Original footer – 😀\r\n',
  kotlin:'// Original source\r\nfun point(t: Float): Float { return t }\r\n// Original footer – 😀\r\n',
  python:'# Original source\r\nraise RuntimeError("never execute")\r\n# Original footer – 😀\r\n',
  rust:'// Original source\r\nfn main() { panic!("never execute"); }\r\n// Original footer – 😀\r\n',
  cpp:'// Original source\r\nint main() { return 0; }\r\n// Original footer – 😀\r\n',
  ruby:'# Original source\r\nraise "never execute"\r\n# Original footer – 😀\r\n',
  metal:'// Original source\r\nfloat point(float t) { return t; }\r\n// Original footer – 😀\r\n',
  wgsl:'// Original source\r\nfn point(t: f32) -> f32 { return t; }\r\n// Original footer – 😀\r\n',
  'godot-shader':'// Original source\r\nshader_type canvas_item;\r\nvoid fragment() { COLOR = vec4(1.0); }\r\n',
  html:'<!doctype html>\r\n<script>window.untrustedSourceExecuted=true; throw new Error("never execute");</script>\r\n<!-- Original footer – 😀 -->\r\n',
  json:'{\r\n  "material": "clay – 😀",\r\n  "nodes": [{"id": 1, "type": "noise"}],\r\n  "connections": []\r\n}\r\n',
  glsl:'// Original source\r\nvec4 transition(vec2 uv) { return vec4(uv, 0.0, 1.0); }\r\n// Original footer – 😀\r\n'
};
assert.equal(Object.keys(storedSamples).length,14);
for(const [language,code] of Object.entries(storedSamples)){
  const notice='COMPLETE ORIGINAL '+language.toUpperCase()+' NOTICE\r\nCopyright source author – 😀\r\nPermission and conditions retained in full.';
  const stored={...asset,id:'stored-'+language,title:'Reviewed '+language,language,code,licenseText:notice,
    analysis:{...asset.analysis,preview:{renderer:'none'}},
    sourceReview:{version:1,sourceRange:{startLine:1,endLine:3},
      classification:{domain:'motion',assetType:'animation',components:['shape']},
      evidence:{basis:'reviewed-source',confidence:'high',summaryKO:'원문을 검토했습니다.',summaryEN:'Reviewed source as text.'},
      dependencies:[],limitations:['Original source is not executed.'],
      preview:{...illustration.referenceReview.preview,language:'svg'}}};
  const before=JSON.stringify(stored);
  assert.equal(api.codeText(stored),code,'Raw '+language+' code has no added header or JSON wrapper');
  Object.assign(api.state,{detail:stored,detailVariant:stored.id,detailTab:'code',lang:'en'});api.renderDetail(false);
  assert.equal(document.getElementById('detail-reader').textContent,code,'Displayed '+language+' preserves BOM, CRLF and Unicode');
  const copyCode=document.getElementById('detail-content').querySelectorAll('button').find(button=>button.textContent==='Copy code');
  assert.ok(copyCode);copyCode.dispatch('click');
  assert.equal(copies.at(-1),code,'Copied '+language+' is the exact stored source');
  api.state.detailTab='license';api.renderDetail(false);
  assert.equal(document.getElementById('detail-reader').textContent,notice,'Full original '+language+' notice remains in its own pane');
  const copyLicense=document.getElementById('detail-content').querySelectorAll('button').find(button=>button.textContent==='Copy license');
  assert.ok(copyLicense);copyLicense.dispatch('click');assert.equal(copies.at(-1),notice);
  assert.ok(!document.getElementById('detail-content').textContent.includes(stored.sourceReview.preview.notice),'The unshown concept notice is not confused with original rights');
  assert.equal(JSON.stringify(stored),before,'Text and license display do not modify '+language+' source metadata');
}
assert.equal(context.untrustedSourceExecuted,undefined);assert.equal(context.window.untrustedSourceExecuted,undefined);
const designMarkdown='# Design\r\n![external image](https://example.com/image.svg)\r\n<script>throw new Error("Never run source markup")</script>\r\n';
const designDocument={...asset,id:'design-system-markdown',title:'Example design system',category:'design-system',language:'markdown',code:designMarkdown,
  sourceReview:{preview:{mode:'document',limitations:['Design analysis with nominative brand names.']}},
  analysis:{domain:'design',assetType:'design-system',preview:{renderer:'none'}}};
const designPreviewCount=previews.length;
assert.equal(api.meta(designDocument).assetType,'design-system');
assert.equal(api.balanced([asset,designDocument])[1],designDocument,'Balanced ordering must retain design documents');
assert.equal(api.originalPreviewSubject({...designDocument,sourceReview:undefined}),null,'Markdown never qualifies for the preview engine');
assert.ok(api.createPreview(designDocument,true).textContent.includes('Design system document'));
Object.assign(api.state,{detail:designDocument,detailVariant:designDocument.id,detailTab:'overview',lang:'en'});api.renderDetail(false);
assert.equal(previews.length,designPreviewCount);
assert.ok(document.getElementById('detail-content').textContent.includes('Design analysis with nominative brand names.'));
assert.ok(!document.getElementById('detail-content').textContent.includes('Original preview unavailable'));
document.getElementById('detail-tab-code').dispatch('click');
assert.equal(document.getElementById('detail-reader').textContent,designMarkdown);
assert.equal(document.getElementById('detail-reader').getAttribute('aria-label'),'Original document');
api.state.lang='ko';api.renderDetail(false);
assert.equal(document.getElementById('detail-tab-code').textContent,'원문 문서');
assert.equal(document.getElementById('detail-reader').textContent,designMarkdown);
// A licensed source adaptation remains stored for provenance, but is not
// shown as the original module or passed to the preview engine.
const adapted={...asset,id:'adapted-icon',sourceName:'Lucian Icons',language:'javascript',
  code:'throw new Error("Original module must stay text");',
  sourceReview:{version:1,classification:{domain:'motion',assetType:'interaction',components:['shape','stroke']},
    evidence:{basis:'reviewed-source',confidence:'high'},dependencies:[],limitations:['Declarative preview only.'],
    preview:{mode:'source-adaptation',language:'svg',code:illustration.referenceReview.preview.code,
      license:'MIT',notice:asset.licenseText,attribution:'Lucian Icons',limitations:['Spring interpolation is not reproduced.']}}};
api.state.lang='en';const adaptedBefore=previews.length;const adaptedPreview=api.createPreview(adapted,false);
assert.equal(previews.length,adaptedBefore,'Source-adapted SVG is not passed off as original playback');
assert.ok(adaptedPreview.textContent.includes('Original preview unavailable'));
Object.assign(api.state,{detail:adapted,detailVariant:adapted.id,detailTab:'overview'});api.renderDetail(false);
assert.ok(document.getElementById('detail-content').textContent.includes('Original preview unavailable'));
assert.ok(!document.getElementById('detail-content').querySelectorAll('button').some(button=>button.id==='detail-tab-previewCode'));
assert.ok(!document.getElementById('detail-content').querySelectorAll('button').some(button=>button.id==='detail-motion-toggle'),'Unavailable original has no playback button');
assert.ok(!document.getElementById('detail-content').textContent.includes('Independently authored Motion Lab'));
assert.ok(document.getElementById('detail-content').querySelectorAll('a').some(link=>link.href===adapted.sourceUrl&&link.textContent==='Open original ↗'));
api.state.detailTab='license';api.renderDetail(false);assert.equal(document.getElementById('detail-reader').textContent,asset.licenseText);
assert.equal(api.codeText(adapted),adapted.code);
for(const change of [{license:'CC0-1.0'},{notice:'Copyright removed'},{attribution:'Motion Lab'},{language:'html'}]){
  const invalid={...adapted,sourceReview:{...adapted.sourceReview,preview:{...adapted.sourceReview.preview,...change}}};
  const previous=previews.length;api.createPreview(invalid,false);assert.equal(previews.length,previous);
}
const nativePalette={...asset,id:'legacy-palette',kind:'palette',category:'palette',language:'json',colors:['#112233','#FFFFFF00'],code:'["#112233","#FFFFFF00"]'};
const wrappedPalette=JSON.parse(api.codeText(nativePalette));
assert.deepEqual(wrappedPalette.data,nativePalette.colors,'Legacy JSON palettes keep their data wrapper and color order');
assert.equal(wrappedPalette.attribution.licenseText,nativePalette.licenseText,'Legacy palette attribution still contains its full notice');
assert.equal(wrappedPalette.attribution.source,nativePalette.sourceUrl);
const groupedReference={...illustration,id:'grouped-reference',referenceStudy:{version:1,members:[{id:'study-a',title:'Literal <script> title',titleJA:'例',url:'https://source.example/#motion=study-a',summaryKO:'한글 개념',summaryEN:'English mechanism.',declaredDurationMs:600,declaredEasing:'ease-out'},{id:'unsafe',title:'Unsafe link',url:'javascript:alert(1)',summaryEN:'Never link this'}],relatedAssetIds:[asset.id]}};
api.state.items=[asset,groupedReference];
Object.assign(api.state,{lang:'ko',detail:groupedReference,detailVariant:groupedReference.id,detailTab:'overview'});api.renderDetail(false);
assert.ok(document.getElementById('detail-content').textContent.includes('묶음에 포함된 원본 예제'));
assert.ok(document.getElementById('detail-content').textContent.includes('한글 개념'));
assert.ok(document.getElementById('detail-content').textContent.includes('600 ms / ease-out'));
assert.ok(document.getElementById('detail-content').querySelectorAll('a').some(a=>a.href==='https://source.example/#motion=study-a'&&a.textContent==='Literal <script> title'));
assert.ok(!document.getElementById('detail-content').querySelectorAll('a').some(a=>String(a.href).startsWith('javascript:')));
assert.ok(document.getElementById('detail-content').querySelectorAll('button').some(button=>button.textContent===asset.title));
api.state.lang='en';api.renderDetail(false);assert.ok(document.getElementById('detail-content').textContent.includes('English mechanism.'));
// Grouped sources retain their individual source links and descriptions. A
// selected member's stored sketch must not be presented as original playback.
const memberSketch='<svg viewBox="0 0 80 80"><circle cx="40" cy="40" r="20"/></svg>';
const selectable={...illustration,id:'selectable-study',referenceStudy:{version:1,primaryId:'study-a',relatedAssetIds:[],members:[
  {id:'study-a',title:'Forward',url:'https://source.example/#motion=study-a',summaryKO:'정방향',summaryEN:'Forward.',sourceDemoCycleMs:2200},
  {id:'study-b',title:'Reverse',url:'https://source.example/#motion=study-b',summaryKO:'역방향',summaryEN:'Reverse.',sourceDemoCycleMs:3200}
]},referenceReview:{...illustration.referenceReview,preview:{...illustration.referenceReview.preview,posterTimeMs:2200,memberVariants:[{sourceId:'study-b',mode:'reverse',code:memberSketch,posterTimeMs:1100}]}}};
const selectableBefore=JSON.stringify(selectable);
api.state.items=[asset,selectable];Object.assign(api.state,{detail:selectable,detailVariant:selectable.id,detailSource:null,detailTab:'overview',lang:'en'});api.renderDetail(false);
assert.equal(document.getElementById('detail-source-select').value,'study-a');
assert.equal(document.getElementById('detail-source-select').getAttribute('aria-label'),'Select source example');
assert.ok(document.getElementById('detail-content').textContent.includes('Source demo cycle: 2200 ms'));
const memberSelect=document.getElementById('detail-source-select');memberSelect.value='study-b';memberSelect.dispatch('change');
assert.equal(document.getElementById('detail-source-select').value,'study-b');
assert.equal(previews.length,0,'Selecting grouped members does not render a concept sketch');
assert.ok(document.getElementById('detail-content').querySelectorAll('a').some(a=>a.href==='https://source.example/#motion=study-b'&&a.textContent==='Open original ↗'));
assert.ok(api.createPreview(selectable,true).textContent.includes('Original preview unavailable'));
assert.equal(previews.length,0);
const currentMemberSelect=document.getElementById('detail-source-select');
currentMemberSelect.value='outside-study';currentMemberSelect.dispatch('change');
assert.equal(api.state.detailSource,'study-b');
assert.equal(JSON.stringify(selectable),selectableBefore);
api.state.detailSource=null;
const catalog=JSON.parse(fs.readFileSync(path.resolve(__dirname,'../dist/catalog.json'),'utf8'));
const references=catalog.items.filter(item=>item.kind==='reference');
let actual=0;
if(references.some(item=>item.referenceReview)){
  api.state.items=catalog.items;
  for(const item of references){
    const before=JSON.stringify(item),beforePreviews=previews.length;
    assert.ok(['motion','design','mixed','tooling'].includes(api.meta(item).referenceDomain));
    assert.ok(['example','library','tool','design-system','case-study','collection','learning','portfolio'].includes(api.meta(item).resourceType));
    Object.assign(api.state,{detail:item,detailVariant:item.id,detailTab:'overview'});api.renderDetail(false);
    assert.equal(previews.length,beforePreviews,'References never send illustrations to the original renderer: '+item.id);
    const linkOnly=item.referenceReview.preview.mode==='link-only';
    const previewLabel=linkOnly?'Public link reference':'Original preview unavailable';
    assert.ok(document.getElementById('detail-content').textContent.includes(previewLabel),'Reference preview status is explicit: '+item.id);
    if(linkOnly){
      assert.equal(item.code,null);
      assert.deepEqual(Object.keys(item.referenceReview.preview).sort(),['limitations','mode']);
      assert.equal(document.getElementById('detail-motion-toggle'),null,'Link-only references have no playback control: '+item.id);
    }
    assert.ok(document.getElementById('detail-content').querySelectorAll('a').some(link=>link.href===item.sourceUrl),'Reference source remains accessible: '+item.id);
    assert.equal(JSON.stringify(item),before);actual++;
  }
}
async function checkOriginalShaders(){
  const allowlist=Object.entries(api.originalShaderHashes);
  assert.equal(allowlist.length,6,'The reviewed original shader allowlist is deliberately bounded');
  const records=new Map(catalog.items.map(item=>[item.id,item]));
  const verified=[];
  for(const [id,expected] of allowlist){
    const item=records.get(id);assert.ok(item,'Allowlisted shader exists in the actual catalog: '+id);
    assert.equal(item.language,'glsl');assert.equal(item.license,'MIT');assert.ok(item.sourceReview);
    assert.equal(createHash('sha256').update(item.code,'utf8').digest('hex'),expected,'Allowlist hash matches exact catalog source: '+id);
    assert.equal(item.sourceReview.sourceSha256,expected,'Review receipt binds the same original bytes: '+id);
    const stripped=item.code.replace(/\/\*[\s\S]*?\*\/|\/\/[^\r\n]*/g,'');
    assert.doesNotMatch(stripped,/#\s*(?:include|extension)|\b(?:for|while)\s*\(|\bdo\s*\{|\bvoid\s+main\s*\(/,'Only reviewed loop-free host-compatible source is allowlisted: '+id);
    const original=structuredClone(item);
    assert.equal(api.originalPreviewSubject(original),null,'Unverified originals cannot be rendered: '+id);
    await api.verifyOriginalShader(original);
    const subject=api.originalPreviewSubject(original);
    assert.ok(subject,'Unchanged matching original is admitted: '+id);
    assert.equal(subject.code,item.code);assert.equal(subject.id,item.id);
    assert.equal(subject.sourceReview,undefined,'Renderer receives a controlled native-renderer subject');
    assert.equal(subject.analysis.preview.renderer,'glsl');
    assert.equal(original.sourceReview.sourceSha256,expected,'Verification does not mutate source metadata');
    verified.push(original);
  }
  const original=verified[0],oldCode=original.code,oldId=original.id,oldReview=original.sourceReview;
  original.code+='\n// tampered';assert.equal(api.originalPreviewSubject(original),null,'Changed code is denied after verification');
  original.code=oldCode;original.id='unknown-shader';assert.equal(api.originalPreviewSubject(original),null,'Changed ID is denied after verification');
  original.id=oldId;original.language='javascript';assert.equal(api.originalPreviewSubject(original),null,'Changed language is denied after verification');
  original.language='glsl';original.sourceReview={...oldReview};assert.equal(api.originalPreviewSubject(original),null,'Replaced review metadata is denied');
  delete original.sourceReview;assert.equal(api.originalPreviewSubject(original),null,'Removing review metadata cannot route a verified object through native preview');
  original.sourceReview=oldReview;assert.ok(api.originalPreviewSubject(original));
  const forged={...original,code:oldCode+'\n// changed',analysis:{...original.analysis,preview:{renderer:'glsl'}}};
  await api.verifyOriginalShader(forged);assert.equal(api.originalPreviewSubject(forged),null,'An allowlisted ID with changed source fails closed');
  const unapproved={...original,id:'unapproved-source-shader'};
  await api.verifyOriginalShader(unapproved);assert.equal(api.originalPreviewSubject(unapproved),null,'A reviewed shader outside the allowlist is not executed');
  const withoutReview={...original};delete withoutReview.sourceReview;
  assert.equal(api.originalPreviewSubject(withoutReview),null,'An allowlisted ID cannot bypass verification by omitting review metadata');
  const unsupported={...original};const savedCrypto=context.crypto;context.crypto={};
  await api.verifyOriginalShader(unsupported);assert.equal(api.originalPreviewSubject(unsupported),null,'No WebCrypto means no shader admission');context.crypto=savedCrypto;
  let releaseDigest;
  const racing={...original};context.crypto={subtle:{digest:()=>new Promise(resolve=>{releaseDigest=resolve;})}};
  const pending=api.verifyOriginalShader(racing);racing.code+='\n// changed during digest';releaseDigest(Buffer.from(api.originalShaderHashes[oldId],'hex'));
  await pending;assert.equal(api.originalPreviewSubject(racing),null,'Changes during asynchronous hash verification are denied');context.crypto=savedCrypto;
  api.state.paused=true;
  await api.openDetail(original,{dataset:{itemId:original.id}});
  assert.equal(api.state.paused,true,'Opening a detail does not override the user’s pause state');
  assert.equal(previews.at(-1).options.paused,true,'Opening a detail starts with its original renderer paused');
  api.state.paused=false;const before=previews.length;
  api.createPreview(original,true);assert.equal(previews.length,before+1);assert.equal(previews.at(-1).options.paused,true,'Cards stay paused even while the detail plays');assert.equal(previews.at(-1).item.code,oldCode);
  api.createPreview(original,false);assert.equal(previews.at(-1).options.paused,false,'The single detail can follow the playback control');
  Object.assign(api.state,{detail:original,detailVariant:original.id,detailTab:'overview',lang:'en'});api.renderDetail(false);
  assert.ok(document.getElementById('detail-content').textContent.includes('Runs the original shader code with Motion Lab sample input scenes.'),'The source shader and substitute scenes are accurately disclosed');
  assert.ok(document.getElementById('detail-content').querySelectorAll('button').some(button=>button.id==='detail-motion-toggle'),'The verified original detail exposes playback');
  const seen=[];api.setupPlayback([{setPaused:value=>seen.push(['card-a',value])},{setPaused:value=>seen.push(['card-b',value])}],{setPaused:value=>seen.push(['detail',value])});
  api.setPaused(false);assert.deepEqual(seen,[['card-a',true],['card-b',true],['detail',false]],'Starting playback only unpauses the current detail');
  seen.length=0;api.setPaused(true);assert.deepEqual(seen,[['card-a',true],['card-b',true],['detail',true]],'Pausing stops the detail and keeps cards paused');
}
async function checkDesignDocuments(){
  const dist=path.resolve(__dirname,'../dist');
  const upstream=path.resolve(__dirname,'../data/upstream/expansion12-getdesign');
  const snapshot=JSON.parse(fs.readFileSync(path.join(upstream,'snapshot.json'),'utf8'));
  const notice=fs.readFileSync(path.join(upstream,'LICENSE'),'utf8');
  const browse=JSON.parse(fs.readFileSync(path.join(dist,'catalog-browse.json'),'utf8'));
  const docs=browse.items.filter(item=>item.id.startsWith('getdesign-')&&item.language==='markdown');
  const byId=new Map(docs.map(item=>[item.id,item]));
  const refresh=JSON.parse(fs.readFileSync(path.join(upstream,'../expansion12-refresh-december/accepted-manifest.json'),'utf8'));
  const audit=JSON.parse(fs.readFileSync(path.join(upstream,'../refresh-20261207/github.json'),'utf8'));
  const revision=audit.sources.find(row=>row.url===snapshot.repository.toLowerCase()).currentHead;
  const documents=snapshot.documents.map(doc=>({...doc,revision:snapshot.revision}));
  for(const {record} of refresh){
    if(record?.language!=='markdown')continue;
    const {path:original,sha256}=record.collectionEvidence.original;
    const slug=original.split('/').at(-2);
    assert.equal(original,'data/upstream/expansion12-getdesign/design-md/'+slug+'/DESIGN.md');
    documents.push({slug,sha256,revision});
  }
  assert.equal(new Set(documents.map(doc=>doc.slug)).size,documents.length);
  assert.equal(byId.size,documents.length);
  const panel=document.getElementById('detail-content');
  const rendererCalls=previews.length;

  context.AbortController=AbortController;
  context.TextDecoder=TextDecoder;
  context.fetch=async relative=>{
    assert.match(relative,/^\.\/catalog-details\/[a-f0-9]{64}\.json$/);
    return {ok:true,text:async()=>fs.readFileSync(path.join(dist,relative),'utf8')};
  };
  Object.assign(api.state,{items:browse.items,data:browse,view:'design',detail:null});
  api.ensureIndex();
  const card=document.createElement('button');
  for(const {slug,revision,sha256} of documents){
    const sourceRoot=snapshot.repository+'/blob/'+revision+'/';
    assert.match(slug,/^[a-z0-9][a-z0-9.-]*$/);
    const item=byId.get('getdesign-'+slug.replaceAll('.','-')+'-design-md');
    assert.ok(item&&item.detailShard,slug);
    const expected=fs.readFileSync(path.join(upstream,'design-md',slug,'DESIGN.md'),'utf8');
    assert.equal(createHash('sha256').update(expected).digest('hex'),sha256,slug);
    card.dataset.itemId=item.id;
    api.state.lang='ko';
    await api.openDetail(item,card);
    assert.equal(api.state.detailTab,'code',item.id);
    for(const [lang,readLabel,copyLabel,licenseLabel,scope] of [
      ['ko','원문 문서','문서 복사','라이선스 복사','MIT 라이선스는 디자인 분석 문서에만 적용됩니다.'],
      ['en','Original document','Copy document','Copy license','The MIT license covers the design analysis text.'],
    ]){
      api.state.lang=lang;
      document.getElementById('detail-tab-code').dispatch('click');
      assert.equal(document.getElementById('detail-reader').getAttribute('aria-label'),readLabel,item.id);
      assert.equal(document.getElementById('detail-reader').textContent,expected,item.id);
      panel.querySelectorAll('button').find(button=>button.textContent===copyLabel).dispatch('click');
      assert.equal(copies.at(-1),expected,item.id);

      document.getElementById('detail-tab-license').dispatch('click');
      assert.equal(document.getElementById('detail-reader').textContent,notice,item.id);
      assert.ok(panel.textContent.includes(scope),item.id);
      assert.ok(panel.querySelectorAll('a').some(link=>link.href===sourceRoot+'design-md/'+slug+'/DESIGN.md'),item.id);
      assert.ok(panel.querySelectorAll('a').some(link=>link.href===sourceRoot+'LICENSE'),item.id);
      panel.querySelectorAll('button').find(button=>button.textContent===licenseLabel).dispatch('click');
      assert.equal(copies.at(-1),notice,item.id);
    }
  }
  assert.equal(previews.length,rendererCalls,'Design documents never mount a preview');
  return docs.length;
}

checkOriginalShaders().then(checkDesignDocuments).then(documents=>console.log('Reference UI checks passed: classification/filtering, no concept-as-original previews, direct source links, 14 stored source languages copied losslessly with separate notices, legacy palette attribution, '+actual+' actual reviewed references, '+documents+' original design documents and MIT notices displayed and copied byte-for-byte in both languages, six hash-pinned original shader allowlist checks and card/detail pause policy (DOM model; no collected code or GPU execution).')).catch(error=>{console.error(error);process.exitCode=1;});
