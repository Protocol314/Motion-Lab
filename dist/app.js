'use strict';
(() => {
  const $ = (id) => document.getElementById(id);
  const TYPES = ['animation','transition','typography','interaction','background','loader','palette','gradient','shader','reference','pattern','shape','material','design-system'];
  const EFFECTS = ['fade','slide','scale','rotate','flip','spring','shake','pulse','mask','glitch','pixel','wave','text','stagger','blur','other'];
  const COMPONENTS = ['text','shape','image','particles','grid','stroke','mask','layer','color'];
  const USES = ['intro','outro','scene-change','status','attention','feedback','ambient','color-system','reference','design-kit'];
  const REFERENCE_DOMAINS = ['motion','design','mixed','tooling'];
  const REFERENCE_RESOURCES = ['example','library','tool','design-system','case-study','collection','learning','portfolio'];
  const PAGE_SIZES = new Set([20,50,100]);
  const VIEWS = ['motion','design','references'];
  const FACET_VALUES = {referenceDomain:REFERENCE_DOMAINS,resourceType:REFERENCE_RESOURCES,assetType:TYPES,effects:EFFECTS,components:COMPONENTS,useCases:USES,license:['stated','review']};
  const QUICK_FACETS = {
    motion:[['assetType','transition'],['effects','mask'],['assetType','loader'],['assetType','typography']],
    design:[['assetType','gradient'],['assetType','palette'],['assetType','pattern'],['assetType','material']],
    references:[['referenceDomain','motion'],['referenceDomain','design'],['resourceType','example'],['resourceType','case-study']],
  };
  const startup = new URLSearchParams(location.search);
  const linkedView = [startup.get('view'),startup.get('domain')].find(view=>VIEWS.includes(view));
  const linkedItem = startup.get('item');
  const initialItem = /^[A-Za-z0-9][A-Za-z0-9._-]{0,159}$/.test(linkedItem||'') ? linkedItem : null;
  const initialFilters = Object.fromEntries(Object.entries(FACET_VALUES).map(([field,values])=>{
    const requested = linkedView==='references'||!['referenceDomain','resourceType'].includes(field) ? startup.getAll(field).slice(0,32) : [];
    return [field,new Set(values.filter(value=>requested.includes(value)))];
  }));
  const ROOT = 'C:/path/to/Motion-Lab';
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const cache = new WeakMap(), positions = new Map();
  const openFacets = new Map([['assetType',true]]), expandedFacets = new Set();
  // Each library visit starts with static previews. Playback is a choice for
  // this visit, preserved while browsing pages, filters and original variants.
  const state = {lang:startup.get('lang')==='en'?'en':'ko',loaded:false,error:false,items:[],sources:[],data:null,view:linkedView||'motion',query:(startup.get('q')||'').slice(0,200).trim(),sort:'balanced',page:0,pageSize:20,results:[],filters:initialFilters,paused:true,detail:null,detailVariant:null,detailSource:null,detailTab:'overview',interaction:false,connectTab:'mcp'};
  let libraryActive=!document.getElementById('home-view'),resolveCatalog;
  const catalogReady=new Promise(resolve=>{resolveCatalog=resolve;});
  let galleryPreviews=[],detailPreview=null,searchTimer,toastTimer,returnId='';
  let indexedItems=null,itemsById=new Map(),collectionCounts=null,resultMemo=null,facetMemo=null,facetDomKey='',translationKey='',loadingPromise=null,galleryGeneration=0,detailGeneration=0;
  let queryMemo='',queryTokens=[],chipsKey='',quickFacetsKey='',openedInitialItem=false;
  const shardCache=new Map(),shardPending=new Map(),previewJobs=new Map();
  // Explicitly reviewed, loop-free original transition shaders. Source text is
  // hash-checked before it reaches the bounded WebGL host; all other imported
  // programs remain inert. Texture inputs are Motion Lab sample scenes.
  const originalShaderHashes=Object.freeze({
    'refresh-20261026-gl-transitions-color-wrap':'12fa1d8ea0241ffd45e403c67e8c92148eb09a16d874e1b6658631ff745fa8fa',
    'refresh-20261103-gl-transitions-accordion':'664a7cc59feddbcdff2067b90a636eee83186ab9d84d8e7e5aec0ccfeaa9a29d',
    'refresh-20261103-gl-transitions-papertear':'b2226446485a71b5c3aff6c40d06da692cbb7bc54881a2febb9e97614fe0fb64',
    'refresh-20261103-gl-transitions-photodevelop':'14b2bf3fc6173ccde34d804d4e5fff0e67f881df1da6c3b14d2ea2af50876af3',
    'refresh-20261103-gl-transitions-pixelstretch':'f864f83e4b356926a9a914fa5506e9cd1377f88b6dc3ee7cf0db28e29a9f4c75',
    'refresh-20261103-gl-transitions-tvturnoff':'fd9e432ab98935a1e6f8648e78eafe162b32ae71d007ef392d943b9064a1a9c4'
  });
  const verifiedOriginalShaders=new WeakMap();
  async function verifyOriginalShader(item){
    const expected=originalShaderHashes[item?.id];
    if(!expected||item?.language!=='glsl'||!item.sourceReview||typeof item.code!=='string'||item.code.length>60000||!globalThis.crypto?.subtle)return;
    try{const code=item.code,id=item.id,review=item.sourceReview;const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(code));const actual=[...new Uint8Array(bytes)].map(x=>x.toString(16).padStart(2,'0')).join('');if(actual===expected&&item.id===id&&item.code===code&&item.sourceReview===review)verifiedOriginalShaders.set(item,{id,code,review});}catch(_){/* Fail closed when verification is unavailable. */}
  }
  let activeRequests=0;const requestQueue=[];
  const enCollator=new Intl.Collator('en',{numeric:true}),koCollator=new Intl.Collator('ko',{numeric:true}),idCollator=new Intl.Collator();
  function ensureIndex(){if(indexedItems===state.items)return;indexedItems=state.items;itemsById=new Map();collectionCounts={motion:0,design:0,references:0};for(const item of state.items){if(!itemsById.has(item.id))itemsById.set(item.id,item);collectionCounts[domainOf(item)]++;}resultMemo=null;facetMemo=null;facetDomKey='';translationKey='';}
  function tokens(){if(queryMemo!==state.query){queryMemo=state.query;queryTokens=state.query.toLocaleLowerCase().split(/\s+/).filter(Boolean).slice(0,20);}return queryTokens;}
  function conditionKey(){ensureIndex();return JSON.stringify([state.view,tokens(),Object.entries(state.filters).map(([field,values])=>[field,[...values].sort()])]);}
  function limitRequests(task,{generation=null,priority=1}={}){let job;const promise=new Promise((resolve,reject)=>{job={task,resolve,reject,generation,priority,required:generation===null};requestQueue.push(job);});promise.requestJob=job;pumpRequests();return promise;}
  function promoteRequest(promise,{generation=null,priority=1}={}){const job=promise.requestJob;if(!job)return;job.required=job.required||generation===null;job.priority=Math.max(job.priority,priority);if(generation!==null)job.generation=generation;pumpRequests();}
  function pumpRequests(){while(activeRequests<4&&requestQueue.length){requestQueue.sort((a,b)=>b.priority-a.priority||(b.generation??-1)-(a.generation??-1));const next=requestQueue.shift();if(!next.required&&next.generation!==galleryGeneration){next.reject(new Error('Outdated preview'));continue;}activeRequests++;Promise.resolve().then(next.task).then(next.resolve,next.reject).finally(()=>{activeRequests--;pumpRequests();});}}
  async function fetchJson(path,maximum){
    const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),30000);
    try{const response=await fetch('./'+path,{signal:controller.signal});if(!response.ok)throw new Error('Unavailable data');const reader=response.body?.getReader();let bytes=0,body='';const decoder=new TextDecoder();
      if(reader){try{while(true){const part=await reader.read();if(part.done)break;bytes+=part.value.byteLength;if(bytes>maximum)throw new Error('Data exceeds size limit');body+=decoder.decode(part.value,{stream:true});}body+=decoder.decode();}catch(error){await reader.cancel().catch(()=>{});throw error;}}
      else{body=await response.text();if(body.length>maximum)throw new Error('Data exceeds size limit');}
      return JSON.parse(body);
    }finally{clearTimeout(timer);}
  }
  async function retrieveItem(item,options={}){
    if(!item?.detailShard)return item;
    const path=item.detailShard;if(!/^catalog-details\/[a-f0-9]{64}\.json$/.test(path))throw new Error('Invalid source path');
    const specification=state.data?.detailShards?.find(shard=>shard.path===path);if(!specification||!Number.isSafeInteger(specification.bytes)||specification.bytes>524288||specification.bytes<1)throw new Error('Invalid source manifest');
    let payload=shardCache.get(path);
    if(payload){shardCache.delete(path);shardCache.set(path,payload);}
    else{
      if(!shardPending.has(path)){const pending=limitRequests(async()=>{const data=await fetchJson(path,524288);if(data?.version!==1||!Array.isArray(data.items)||data.items.length>64||data.items.length!==specification.count||data.items.some(entry=>!entry||typeof entry.id!=='string'||typeof entry.title!=='string'||itemsById.get(entry.id)?.detailShard!==path))throw new Error('Invalid source records');shardCache.set(path,data);while(shardCache.size>32)shardCache.delete(shardCache.keys().next().value);return data;},options);shardPending.set(path,pending);pending.finally(()=>shardPending.delete(path)).catch(()=>{});}
      const pending=shardPending.get(path);promoteRequest(pending,options);payload=await pending;
    }
    const source=payload.items.find(entry=>entry.id===item.id);if(!source)throw new Error('Missing original record');return source;
  }
  async function retrievePreviewItem(item,generation=null){const options={generation,priority:generation===null?3:2},source=await retrieveItem(item,options);await verifyOriginalShader(source);return source;}
  const cardVisibility=typeof IntersectionObserver==='function'?new IntersectionObserver(entries=>{for(const entry of entries){if(!entry.isIntersecting)continue;cardVisibility.unobserve(entry.target);const job=previewJobs.get(entry.target);previewJobs.delete(entry.target);if(job)job();}},{rootMargin:'180px'}):null;
  function mountCardPreview(stage,item){
    if(isDesignDocument(item)||isLinkOnlyReference(item)){
      stage.append(createPreview(item,true));
      return;
    }
    const generation=galleryGeneration;
    const mount=async()=>{if(!stage.isConnected||generation!==galleryGeneration)return;try{const source=await retrievePreviewItem(item,generation);if(!stage.isConnected||generation!==galleryGeneration)return;const visual=createPreview(source,true);galleryPreviews.push(visual);stage.replaceChildren(visual);}catch(_){if(stage.isConnected&&generation===galleryGeneration)stage.replaceChildren(node('span','preview-missing',t('noPreview')));}};
    if(!item.detailShard){const visual=createPreview(item,true);galleryPreviews.push(visual);stage.append(visual);return;}
    stage.setAttribute('aria-busy','true');const finish=()=>mount().finally(()=>{if(stage.isConnected)stage.setAttribute('aria-busy','false');});
    if(cardVisibility){previewJobs.set(stage,finish);cardVisibility.observe(stage);}else requestAnimationFrame(finish);
  }

  const copyWords = {
    ko:{
      skip:'라이브러리로 바로 가기',search:'모션, 구성요소, 용도 검색',searchLabel:'자료 검색',pause:'모션 정지',play:'모션 재생',connect:'AI 연결 ↗',filters:'필터',reset:'초기화',closeFilters:'필터 닫기',title:'모션 라이브러리',description:'실제 에셋을 비교하고, 코드와 출처를 함께 가져오세요.',referenceTitle:'레퍼런스 검토',referenceDescription:'원본 링크와 수집 근거를 확인하세요. 로컬 에셋이 없는 항목은 미리보기를 제공하지 않습니다.',export:'JSON 내보내기 ↓',assets:'에셋',references:'레퍼런스 검토',sort:'정렬',balanced:'분야별 균형',titleSort:'이름순',sourceSort:'출처순',typeSort:'에셋 종류순',loading:'카탈로그를 불러오는 중…',error:'카탈로그를 불러오지 못했습니다.',loadHint:'페이지를 새로고침하거나 잠시 후 다시 시도해 주세요.',retry:'다시 불러오기',empty:'맞는 자료가 없습니다.',emptyDescription:'검색어를 지우거나 필터 조건을 줄여보세요.',clearAll:'검색과 필터 초기화',previous:'← 이전',next:'다음 →',page:'페이지',go:'이동',keyboard:'방향키 에셋 이동 · Enter 상세 · Tab 도구 이동 · / 검색',updated:'카탈로그 갱신',records:'개 자료',assetType:'에셋 종류',effects:'모션 효과',components:'구성요소',useCases:'용도',license:'라이선스',stated:'라이선스 명시',review:'원본 조건 확인 필요',facetEvidence:'분류는 코드와 실제 색상 값을 우선 분석합니다. 상세에서 분석 근거와 미리보기 한계를 확인하세요.',details:'에셋 상세',closeDetails:'상세 닫기',overview:'미리보기와 분석',code:'코드',provenance:'출처 정보',source:'원본 출처',sourceName:'출처',format:'형식',identifier:'자료 ID',verification:'검증 상태',tags:'원본 태그',techniques:'기법',evidence:'분류 근거',confidence:'신뢰도',limits:'미리보기 범위와 한계',copyCode:'코드 복사',copyLicense:'라이선스 복사',sourceOpen:'원본 열기 ↗',sourceLocal:'로컬 원본 열기 ↗',licenseOpen:'라이선스 원문 ↗',copied:'클립보드에 복사했습니다.',copyFailed:'복사하지 못했습니다. 아래 내용을 직접 선택해 복사할 수 있습니다.',downloaded:'현재 결과를 JSON 파일로 내보냈습니다.',readHint:'전체 원문입니다. Tab으로 본문에 이동한 뒤 방향키로 스크롤할 수 있습니다.',noPreview:'로컬 미리보기 없음',reviewOriginal:'원본을 열어 실제 결과를 검토하세요.',engineUnavailable:'미리보기 엔진을 불러오지 못했습니다.',licenseWarning:'레퍼런스는 탐색용 링크입니다. 코드·이미지 복제나 상업적 이용 전 원본 조건을 확인하세요.',missingLicense:'전체 라이선스 문구가 이 항목에 없습니다. 원본 조건을 확인한 뒤 재사용하세요.',metadataBasis:'메타데이터 기준',fallbackEvidence:'코드 분석 정보가 없어 원본 메타데이터를 기준으로 분류했습니다.',sourceLanguage:'원본 제목, 설명, 코드와 라이선스는 수집한 언어로 유지합니다.',high:'높음',medium:'보통',low:'낮음',codeBasis:'실제 코드',colorBasis:'실제 색상 값',reviewedBasis:'원본 검토',metadata:'원본 메타데이터',activate:'인터랙션 활성화',deactivate:'인터랙션 해제',restart:'다시 재생',provenanceHint:'이 항목에 기록된 실제 출처와 분석 정보입니다.',connectionTitle:'같은 카탈로그를 AI 도구로',connectionDescription:'로컬 MCP, CLI 또는 JSON으로 코드와 출처를 함께 읽을 수 있습니다.',mcp:'MCP 설정',cli:'CLI 명령',json:'JSON / API',copyTemplate:'MCP 템플릿 복사',mcpAbout:'Python 3.10 이상이 필요합니다. 프로젝트 경로를 인자로 전달하므로 cwd를 무시하는 클라이언트에서도 실행할 수 있습니다.',mcpNote:'설정 템플릿입니다. 복사한 뒤 MCP 클라이언트에서 C:\\path\\to\\Motion Lab을 실제 로컬 프로젝트 경로로 바꾸세요. 정적 웹사이트 주소만으로 로컬 MCP를 실행할 수는 없습니다.',cliAbout:'Motion Lab 프로젝트 폴더에서 실행하는 실제 명령입니다.',copyCommands:'CLI 명령 복사',jsonAbout:'전체 카탈로그에는 코드, 전체 라이선스 문구와 수집 출처가 포함됩니다. HTTP API는 로컬 서버에서 사용할 수 있습니다.',fullJson:'전체 catalog.json 열기 ↗',indexJson:'경량 catalog-index.json 열기 ↗',exportCurrent:'현재 결과 JSON 내보내기',invalidPage:'표시된 범위 안의 페이지 번호를 입력하세요.',remove:'조건 해제',localOriginal:'Motion Lab 원작 · 로컬 원본',reduced:'시스템 모션 줄이기 설정에 따라 정지되었습니다.',pagination:'결과 페이지',closeConnect:'연결 안내 닫기'
    },
    en:{
      skip:'Skip to library',search:'Search motion, components, or use cases',searchLabel:'Search assets',pause:'Pause motion',play:'Play motion',connect:'AI access ↗',filters:'Filters',reset:'Reset',closeFilters:'Close filters',title:'Motion library',description:'Compare real assets. Take the code, attribution, and license with you.',referenceTitle:'Reference review',referenceDescription:'Inspect original links and collection evidence. Records without local assets have no local preview.',export:'Export JSON ↓',assets:'Assets',references:'Reference review',sort:'Sort',balanced:'Balanced by type',titleSort:'Name',sourceSort:'Source',typeSort:'Asset type',loading:'Loading the catalog…',error:'The catalog could not be loaded.',loadHint:'Refresh the page or try again shortly.',retry:'Try again',empty:'No matching assets.',emptyDescription:'Clear the search or reduce the filter conditions.',clearAll:'Clear search and filters',previous:'← Previous',next:'Next →',page:'Page',go:'Go',keyboard:'Arrows move between assets · Enter details · Tab tools · / search',updated:'Catalog updated',records:'records',assetType:'Asset type',effects:'Motion effect',components:'Components',useCases:'Use case',license:'License',stated:'Stated license',review:'Review original terms',facetEvidence:'Classification prioritizes code and actual color values. Each detail shows its evidence and preview limitations.',details:'Asset details',closeDetails:'Close details',overview:'Preview & analysis',code:'Code',provenance:'Provenance',source:'Original source',sourceName:'Source',format:'Format',identifier:'Record ID',verification:'Verification',tags:'Original tags',techniques:'Techniques',evidence:'Classification evidence',confidence:'Confidence',limits:'Preview scope & limitations',copyCode:'Copy code',copyLicense:'Copy license',sourceOpen:'Open original ↗',sourceLocal:'Open local source ↗',licenseOpen:'Original license ↗',copied:'Copied to the clipboard.',copyFailed:'Clipboard unavailable. Select and copy the content below.',downloaded:'Exported the current results as JSON.',readHint:'Complete source text. Tab into the content, then use arrow keys to scroll.',noPreview:'No local preview',reviewOriginal:'Open the original to review its actual output.',engineUnavailable:'The preview engine could not be loaded.',licenseWarning:'References support discovery. Review the original terms before copying code or images, or using them commercially.',missingLicense:'This record has no complete license notice. Review the original terms before reuse.',metadataBasis:'Based on metadata',fallbackEvidence:'Code analysis is unavailable. Classification uses source metadata.',sourceLanguage:'Original titles, descriptions, code, and license text retain their source language.',high:'High',medium:'Medium',low:'Low',codeBasis:'Actual code',colorBasis:'Actual color values',reviewedBasis:'Reviewed source',metadata:'Source metadata',activate:'Activate interaction',deactivate:'Deactivate interaction',restart:'Restart',provenanceHint:'Actual source provenance and analysis recorded for this asset.',connectionTitle:'One catalog. Your AI tools.',connectionDescription:'Read code and provenance through local MCP, CLI, or JSON.',mcp:'MCP config',cli:'CLI commands',json:'JSON / API',copyTemplate:'Copy MCP template',mcpAbout:'Requires Python 3.10 or later. The launcher specifies the project directory directly, including for clients that ignore cwd.',mcpNote:'This is a configuration template. After copying, replace C:\\path\\to\\Motion Lab with your actual local project path in the MCP client. A static website URL cannot start a local MCP server.',cliAbout:'Actual commands to run from the Motion Lab project folder.',copyCommands:'Copy CLI commands',jsonAbout:'The complete catalog includes code, full license notices, and collection provenance. HTTP endpoints are available on the local server.',fullJson:'Open complete catalog.json ↗',indexJson:'Open catalog-index.json ↗',exportCurrent:'Export current results as JSON',invalidPage:'Enter a page number within the displayed range.',remove:'Remove filter',localOriginal:'Motion Lab original · local source',reduced:'Paused to respect the system reduced-motion setting.',pagination:'Result pages',closeConnect:'Close connection guide'
    }
  };
  const labelData = {
    assetType:[TYPES,['일반 모션','전환','타이포그래피','인터랙션','배경','로더','팔레트','그라디언트','쉐이더','레퍼런스'],['Animation','Transition','Typography','Interaction','Background','Loader','Palette','Gradient','Shader','Reference']],
    effects:[EFFECTS,['페이드 / 디졸브','슬라이드 / 이동','줌 / 스케일','회전 / 궤도','플립 / 3D','바운스 / 스프링','흔들림','펄스 / 빛','마스크 / 와이프','글리치 / 왜곡','픽셀 / 격자','파동 / 입자','키네틱 텍스트','시차 / 단계','블러','기타'],['Fade / Dissolve','Slide / Move','Zoom / Scale','Rotate / Orbit','Flip / 3D','Bounce / Spring','Shake','Pulse / Glow','Mask / Wipe','Glitch / Distort','Pixel / Grid','Wave / Particles','Kinetic text','Stagger / Steps','Blur','Other']],
    components:[COMPONENTS,['텍스트','도형','이미지','입자','격자','선 / 테두리','마스크','레이어','색상'],['Text','Shape','Image','Particles','Grid','Stroke','Mask','Layer','Color']],
    useCases:[USES,['인트로','아웃트로','장면 전환','상태 / 로딩','주목 유도','피드백','분위기 / 배경','컬러 시스템','원본 참고'],['Intro','Outro','Scene change','Status / Loading','Attention','Feedback','Ambient','Color system','Reference']],
    techniques:[['keyframes','transition','transform','pseudo-element','clip-path','filter','gradient','glsl','texture-sampling','procedural-noise','color-values','reference-link','svg-animation'],['키프레임','CSS 전환','변형','가상 요소','클립 패스','필터','그라디언트','GLSL','텍스처 샘플링','절차적 노이즈','색상 값','원본 링크','SVG 애니메이션'],['Keyframes','CSS transition','Transform','Pseudo-element','Clip path','Filter','Gradient','GLSL','Texture sampling','Procedural noise','Color values','Reference link','SVG animation']]
  };
  Object.assign(copyWords.ko,{variant:'원본 변형',variants:'개 변형',variantHint:'같은 자료로 병합한 원본입니다. 변형을 선택하면 해당 코드, 색상, 출처와 라이선스를 확인할 수 있습니다.',variantKeyboard:'↑ ↓ 변형 선택 · Enter 확인 · ← → 다른 도구로 이동',mergedCollection:'병합 자료'});
  Object.assign(copyWords.en,{variant:'Original variant',variants:'variants',variantHint:'Original records merged into this asset. Select a variant to inspect its actual code, colors, source, and license.',variantKeyboard:'↑ ↓ choose a variant · Enter confirms · ← → move to other tools',mergedCollection:'Merged collection'});
  Object.assign(copyWords.ko,{motion:'모션',design:'디자인',designTitle:'디자인 라이브러리',designDescription:'패턴, 형상, 팔레트, 소재와 디자인 시스템 문서를 탐색하세요.',domain:'분야',imageBasis:'저장된 이미지',downloadImage:'소재 이미지 다운로드 ↓',imageSize:'이미지 크기',imageSource:'저장된 정적 디자인 소재'});
  Object.assign(copyWords.en,{motion:'Motion',design:'Design',designTitle:'Design library',designDescription:'Browse patterns, shapes, palettes, materials and design system documents.',domain:'Domain',imageBasis:'Stored image',downloadImage:'Download material image ↓',imageSize:'Image dimensions',imageSource:'Stored static design material'});
  Object.assign(copyWords.ko,{referenceDomain:'참고 분야',mixed:'모션 + 디자인',tooling:'제작 도구',sourceLicense:'원본 참고 자료 이용 조건',referenceFacetEvidence:'원본 페이지와 문서의 구성요소를 검토한 분류입니다. 원본 접근 상태와 로컬 미리보기의 범위는 상세에서 확인하세요.',unavailableBasis:'원본 내용 확인 불가',resourceType:'자료 성격'});
  Object.assign(copyWords.en,{referenceDomain:'Reference domain',mixed:'Motion + design',tooling:'Production tools',sourceLicense:'Original reference terms',referenceFacetEvidence:'Classification follows reviewed source pages and component documentation. Details state source availability and the scope of each local preview.',unavailableBasis:'Source content unavailable',resourceType:'Resource type'});
  labelData.referenceDomain=[REFERENCE_DOMAINS,['모션','디자인','모션 + 디자인','제작 도구'],['Motion','Design','Motion + design','Production tools']];
  labelData.resourceType=[REFERENCE_RESOURCES,['개별 예시','에셋 라이브러리','제작 도구','디자인 시스템','제작 사례','자료 모음','학습 자료','포트폴리오'],['Example','Asset library','Production tool','Design system','Case study','Collection','Learning','Portfolio']];
  Object.assign(copyWords.ko,{originalSourceLicense:'원본 코드 라이선스',sourceDependencies:'원본 의존성',noSourceDependencies:'기록된 외부 의존성 없음',sourceRange:'원본 코드 범위'});
  Object.assign(copyWords.en,{originalSourceLicense:'Original code license',sourceDependencies:'Original dependencies',noSourceDependencies:'No external dependencies recorded',sourceRange:'Original source range'});
  Object.assign(copyWords.ko,{repository:'저장소',noPreview:'원본 미리보기 제공 안 함',reviewOriginal:'원본 코드나 미디어가 저장되어 있지 않습니다. 아래 출처에서 확인하세요.',engineUnavailable:'원본 실행에 필요한 구성요소 또는 안전한 실행 환경이 없어 출처를 확인해 주세요.',referenceDescription:'원본 링크와 출처를 확인하세요. 실제 원본을 사용할 수 없는 자료는 재생 불가로 표시합니다.',originalShaderInputs:'원본 셰이더 코드를 실행합니다. 입력 이미지는 Motion Lab의 예시 장면입니다.'});
  Object.assign(copyWords.en,{repository:'Repository',noPreview:'Original preview unavailable',reviewOriginal:'The original code or media is not stored here. Open the source below.',engineUnavailable:'The original dependencies or a safe runtime are unavailable. Open the source for details.',referenceDescription:'Explore original sources. Items without an available original are marked as unavailable.',originalShaderInputs:'Runs the original shader code with Motion Lab sample input scenes.'});
  copyWords.ko.linkOnlyReference='공개 링크 레퍼런스';
  copyWords.en.linkOnlyReference='Public link reference';
  Object.assign(copyWords.ko,{designDocument:'디자인 시스템 문서',documentCardHint:'카드를 열어 디자인 사양의 원문을 읽으세요.',documentOverview:'문서 정보',documentTab:'원문 문서',copyDocument:'문서 복사',documentHint:'디자인 사양의 전체 Markdown 원문입니다. Tab으로 본문에 이동한 뒤 방향키로 스크롤할 수 있습니다.',documentLimits:'문서 사용 범위',documentRange:'원문 줄 범위'});
  Object.assign(copyWords.en,{designDocument:'Design system document',documentCardHint:'Open the card to read the original design specification.',documentOverview:'Document details',documentTab:'Original document',copyDocument:'Copy document',documentHint:'The complete design specification in Markdown. Tab into the content, then use arrow keys to scroll.',documentLimits:'Document scope',documentRange:'Original line range'});
  copyWords.ko.documentLicenseScope='MIT 라이선스는 디자인 분석 문서에만 적용됩니다. 분석 대상 브랜드의 로고, 글꼴, 이미지 및 웹사이트에는 각 권리자의 조건이 적용됩니다.';
  copyWords.en.documentLicenseScope='The MIT license covers the design analysis text. The analyzed brands, logos, fonts, images and websites retain their own terms.';
  labelData.assetType[1].push('패턴','형상','소재','디자인 시스템');labelData.assetType[2].push('Pattern','Shape','Material','Design system');
  labelData.useCases[1].push('디자인 구성');labelData.useCases[2].push('Design kit');
  labelData.techniques[0].push('svg-geometry','image-texture','static-design');labelData.techniques[1].push('SVG 기하','이미지 텍스처','정적 디자인');labelData.techniques[2].push('SVG geometry','Image texture','Static design');
  const t=(key)=>copyWords[state.lang][key]||key;
  Object.assign(copyWords.ko,{references:'레퍼런스',quickFilters:'빠른 필터',activeFilters:'적용 중인 검색과 필터',removeQuery:'검색어 지우기',moreFilters:'옵션 더 보기',fewerFilters:'옵션 접기'});
  Object.assign(copyWords.en,{references:'References',quickFilters:'Quick filters',activeFilters:'Active search and filters',removeQuery:'Clear search query',moreFilters:'Show more options',fewerFilters:'Show fewer options'});
  copyWords.ko.keyboard='방향키 탐색 · Enter 실행 · 코드 방향키 스크롤 / Enter 복귀 · / 검색 · Tab도 사용 가능';
  copyWords.en.keyboard='Arrows browse · Enter activates · Code arrows scroll / Enter returns · / search · Tab also supported';
  Object.assign(copyWords.ko,{pageSize:'표시 수',pageSizeLabel:'페이지당 표시 수',mcpNote:'MCP는 기존 로컬 프로젝트가 필요합니다. C:/path/to/Motion-Lab을 실제 절대 경로로 바꾸세요. 로컬 소스가 없다면 SKILL 다운로드와 JSON / API를 사용하세요.',cliAbout:'기존 Motion Lab 로컬 프로젝트 폴더에서 실행하세요. 로컬 소스가 없다면 SKILL 다운로드로 공개 데이터베이스를 검색할 수 있습니다.',jsonAbout:'JSON은 AI와 프로그램이 읽는 데이터 파일입니다. 전체 파일은 코드와 라이선스를 포함하고, 경량 목록은 자료 ID와 핵심 분류만 담습니다. 자료가 많으므로 파일도 큽니다. SKILL은 DB를 첨부하지 않습니다. MCP search_motion_index로 후보를 찾고 get_motion으로 선택한 자료만 읽으세요. 정적 연결은 catalog-browse.json에서 검색한 뒤 해당 catalog-details 파일만 읽습니다.',fullJson:'전체 JSON 다운로드 ↓',indexJson:'경량 JSON 다운로드 ↓',jsonSample:'경량 목록 형식 - 실제 자료 3개',jsonPaths:'AI용 정적 파일 주소',apiNote:'읽기 전용 HTTP API입니다. 자동화 클라이언트는 User-Agent: Motion-Lab-Client/1.0 같은 식별 헤더를 보내세요. 원격 MCP 엔드포인트는 아닙니다.',downloadFile:'JSON 다운로드를 요청했습니다.',downloadFailed:'파일을 다운로드하지 못했습니다. 로컬 서버 연결을 확인하세요.'});
  Object.assign(copyWords.en,{pageSize:'Show',pageSizeLabel:'Cards per page',mcpNote:'MCP requires an existing local project. Replace C:/path/to/Motion-Lab with its absolute path. Without local sources, use the SKILL download or JSON / API.',cliAbout:'Run these commands from an existing Motion Lab local project. Without local sources, download the SKILL to search the published database.',jsonAbout:'JSON files are machine-readable data. The complete catalog includes code and licenses; the compact index contains IDs and core classification. Thousands of records still make sizable files. The SKILL does not embed a database. Use MCP search_motion_index, then get_motion for selected IDs. Static access searches catalog-browse.json and retrieves only the matching catalog-details shard.',fullJson:'Download complete JSON ↓',indexJson:'Download compact JSON ↓',jsonSample:'Compact index shape - 3 real records',jsonPaths:'Static data URLs for AI tools',apiNote:'Read-only HTTP API. Automated clients should send an identifying header such as User-Agent: Motion-Lab-Client/1.0. This is not a remote MCP endpoint.',downloadFile:'JSON download requested.',downloadFailed:'Download failed. Check the local server connection.'});
  const limitationKO={
    'CSS analysis does not grant permission to execute arbitrary selectors or URLs.':'CSS 분석은 임의 선택자나 URL 실행을 허가하지 않습니다.',
    'Original DOM structure is not supplied; composition may require manual reconstruction.':'원본 DOM 구조가 없어 구성을 직접 복원해야 할 수 있습니다.',
    'Requires a GLSL transition renderer and two input images; compilation is a separate runtime check.':'GLSL 전환 렌더러와 입력 이미지 2개가 필요하며 컴파일은 실행 시 별도로 검사합니다.',
    'SVG requires independent sanitization before inserting it into a document.':'SVG를 문서에 넣기 전에 별도 안전 검사가 필요합니다.',
    'A discovery link is not a rendered asset and does not grant reuse rights.':'참고 링크는 렌더링된 자료가 아니며 재사용 권한을 부여하지 않습니다.',
    'Source structure could not be analyzed reliably.':'원본 구조를 신뢰할 수 있게 분석하지 못했습니다.'
  };
  const displayText=value=>String(value).replace(/[\u2010-\u2015\u2212]/g,'-');
  const text=(value,max=4000)=>typeof value==='string'?value.slice(0,max):'';
  const strings=(value,max=40)=>Array.isArray(value)?value.filter((entry)=>typeof entry==='string').slice(0,max):[];
  const label=(field,value,lang=state.lang)=>{const data=labelData[field],index=data?data[0].indexOf(value):-1;return index<0?value:data[lang==='ko'?1:2][index];};
  function node(tag,className,content){const el=document.createElement(tag);if(className)el.className=className;if(content!==undefined)el.textContent=tag==='pre'?content:displayText(content);return el;}
  function button(content,className,action){const el=node('button',className,content);el.type='button';el.addEventListener('click',action);return el;}
  function safeUrl(value){if(typeof value!=='string'||value.length>2048)return null;try{const u=new URL(value);return u.protocol==='https:'&&!u.username&&!u.password?u.href:null;}catch(_){return null;}}
  function localOriginal(item){return item.sourceName==='Motion Lab Originals'&&item.verification==='original-authored';}
  function isDesignDocument(item){return item?.language==='markdown';}
  function detailTabLabel(item,tab){
    if(isDesignDocument(item)){
      if(tab==='overview')return t('documentOverview');
      if(tab==='code')return t('documentTab');
    }
    return t(tab);
  }
  function domainOf(item){return item.kind==='reference'?'references':['motion','design'].includes(item.analysis?.domain)?item.analysis.domain:['motion','design'].includes(item.domain)?item.domain:['palette','gradient','pattern','shape','material','design-system'].includes(item.category)||item.kind==='image'?'design':'motion';}
  function imagePath(item){const path=item.image?.path;return item.kind==='image'&&typeof path==='string'&&/^assets\/materials\/[a-z0-9][a-z0-9-]{0,139}\.jpg$/.test(path)?'./'+path:null;}
  function sourceUrl(item){return localOriginal(item)&&TYPES.includes(item.category)?'./collections/'+item.category+'.json#'+encodeURIComponent(text(item.id,250)):safeUrl(item.sourceUrl);}
  function link(content,url,className='outlined-button'){if(!url)return null;const el=node('a',className,content);el.href=url;el.target='_blank';el.rel='noopener noreferrer';return el;}
  function needsReview(item){return item.kind==='reference'||!item.license||/reference|unknown|unverified|확인|all rights|not specified|not verified|not stated|unspecified|not granted|custom|personal|varies/i.test(item.license);}
  function referenceReview(item){const value=item.kind==='reference'&&item.referenceReview;return value&&typeof value==='object'&&!Array.isArray(value)?value:null;}
  function isLinkOnlyReference(item){return referenceReview(item)?.preview?.mode==='link-only';}
  function hasSourceIllustration(item){
    const review=item?.kind==='code'&&['javascript','typescript','processing','kotlin','python','rust','cpp','ruby','metal','wgsl','godot-shader','html','json','glsl'].includes(item.language)&&item.sourceReview,preview=review&&review.preview;
    if(!review||typeof review!=='object'||Array.isArray(review)||review.version!==1||!preview||typeof preview!=='object'||Array.isArray(preview)
      ||!['css','svg'].includes(preview.language)||typeof preview.code!=='string'||!preview.code.trim()
      ||preview.code.length>(preview.language==='css'?180000:200000)
      ||typeof preview.notice!=='string'||!preview.notice.trim()||preview.notice.length>120000)return false;
    const illustration=preview.mode==='illustration'&&preview.license==='CC0-1.0'&&preview.attribution==='Motion Lab';
    const adaptation=preview.mode==='source-adaptation'&&preview.language==='svg'&&!Object.hasOwn(preview,'dom')
      &&item.license==='MIT'&&preview.license==='MIT'&&typeof item.licenseText==='string'&&preview.notice===item.licenseText.trim()
      &&typeof item.sourceName==='string'&&item.sourceName.trim()&&item.sourceName.length<=300&&preview.attribution===item.sourceName;
    if(!illustration&&!adaptation)return false;
    const classification=review.classification;
    return Boolean(classification&&typeof classification==='object'&&!Array.isArray(classification)&&['motion','design'].includes(classification.domain)&&TYPES.includes(classification.assetType));
  }
  function referenceSourceMember(item){const study=item?.referenceStudy;if(item?.kind!=='reference'||state.detail?.id!==item.id||!Array.isArray(study?.members)||study.members.length>64)return null;return study.members.find(member=>member.id===(state.detailSource||study.primaryId))||null;}
  // Preserved illustrations remain in the data for provenance, but never stand
  // in for the user's requested original preview.
  function originalPreviewSubject(item){
    if(!item||item.kind==='reference'||isDesignDocument(item))return null;
    const verified=verifiedOriginalShaders.get(item);
    if(verified||Object.hasOwn(originalShaderHashes,item.id)){
      if(verified&&verified.id===item.id&&verified.code===item.code&&item.language==='glsl'&&verified.review===item.sourceReview)return {...item,sourceReview:undefined,analysis:{...item.analysis,preview:{...item.analysis?.preview,renderer:'glsl'}}};
      return null;
    }
    if(!item.sourceReview)return item;
    return null;
  }
  // Old review descriptions sometimes described a now-retired illustration.
  // Keep the complete record intact in JSON/provenance, but do not present
  // obsolete preview claims as the behavior of the current viewer.
  function currentDescription(item,value){
    const content=text(value,9000);
    if(isDesignDocument(item)||!item?.sourceReview&&item?.kind!=='reference')return content;
    return content.split(/(?<=[.!?。])\s+|\n+/u).filter(part=>!/(?:미리보기|개념도|도식|\bpreview\b|\billustration\b)/i.test(part)).join(' ').trim();
  }
  function originalRecords(item){return Array.isArray(item&&item.variants)?item.variants.slice(0,64).filter((entry)=>entry&&typeof entry==='object'&&typeof entry.id==='string'&&typeof entry.title==='string'):[];}
  function variants(item){const roles=item&&item.consolidation&&item.consolidation.variantRoles;return originalRecords(item).filter((entry)=>!roles||roles[entry.id]!=='component-part');}
  function selectedDetail(){const originals=variants(state.detail);return originals.find((item)=>item.id===state.detailVariant)||originals.find((item)=>item.id===state.detail.id)||originals[0]||state.detail;}
  function meta(item){
    if(cache.has(item))return cache.get(item);
    const review=referenceReview(item),raw=item.analysis&&typeof item.analysis==='object'?item.analysis:null,a=review?{...raw,assetType:review.assetType,effects:review.effects,components:review.components,useCases:review.useCases,evidence:review.evidence}:raw;
    const result={domain:domainOf(item),referenceDomain:review&&REFERENCE_DOMAINS.includes(review.targetDomain)?review.targetDomain:'',resourceType:review&&REFERENCE_RESOURCES.includes(review.resourceType)?review.resourceType:'',assetType:a&&TYPES.includes(a.assetType)?a.assetType:TYPES.includes(item.category)?item.category:'reference',effects:a?strings(a.effects).filter((v)=>EFFECTS.includes(v)):[],components:a?strings(a.components).filter((v)=>COMPONENTS.includes(v)):[],useCases:a?strings(a.useCases).filter((v)=>USES.includes(v)):[],techniques:a?strings(a.techniques):[],license:needsReview(item)?'review':'stated',analysis:a};
    let haystack;Object.defineProperty(result,'haystack',{get(){if(haystack!==undefined)return haystack;
    const translations=['ko','en'].flatMap((lang)=>['assetType','effects','components','useCases','techniques'].flatMap((field)=>(Array.isArray(result[field])?result[field]:[result[field]]).map((v)=>label(field,v,lang))));
    const originals=originalRecords(item).flatMap((entry)=>[text(entry.id),text(entry.title),text(entry.description,6000),text(entry.sourceName),text(entry.license),strings(entry.tags).join(' ')]);
    haystack=[...(typeof item.searchText==='string'?[item.searchText]:[text(item.title),text(item.description,6000),text(item.sourceName),text(item.id),text(item.license),text(item.language),strings(item.tags).join(' '),strings(item.aliases,1000).join(' '),...originals,strings(a&&a.properties,120).join(' '),result.techniques.join(' '),strings(a&&a.evidence&&a.evidence.signals,120).join(' '),text(review?.evidence?.summaryKO,6000),text(review?.evidence?.summaryEN,6000),text(item.sourceReview?.evidence?.summaryKO,6000),text(item.sourceReview?.evidence?.summaryEN,6000),strings(item.sourceReview?.dependencies).join(' '),strings(item.sourceReview?.limitations).join(' '),strings(item.sourceReview?.preview?.limitations).join(' ')]),...translations,result.referenceDomain,label('referenceDomain',result.referenceDomain,'ko'),label('referenceDomain',result.referenceDomain,'en'),result.resourceType,label('resourceType',result.resourceType,'ko'),label('resourceType',result.resourceType,'en')].join(' ').toLocaleLowerCase();
    return haystack;}});
    cache.set(item,result);return result;
  }
  function matches(item,omit){
    const m=meta(item);
    if(state.view==='references'?item.kind!=='reference':item.kind==='reference')return false;
    if(['motion','design'].includes(state.view)&&m.domain!==state.view)return false;
    if(tokens().some((v)=>!m.haystack.includes(v)))return false;
    return Object.keys(state.filters).every((field)=>{const selected=state.filters[field];return field===omit||!selected.size||(Array.isArray(m[field])?m[field]:[m[field]]).some((v)=>selected.has(v));});
  }
  function balanced(items){
    const order=['animation','loader','transition','typography','interaction','background','shader','palette','gradient','pattern','shape','material','design-system','reference'],groupsByType=new Map(order.map(type=>[type,new Map()]));
    for(const item of items){const groups=groupsByType.get(meta(item).assetType),key=text(item.sourceName,300);if(!groups)continue;if(!groups.has(key))groups.set(key,[]);groups.get(key).push(item);}
    const compare=(a,b)=>enCollator.compare(text(a.title),text(b.title))||idCollator.compare(text(a.id),text(b.id));
    const priority=([name,entries])=>name==='Motion Lab Originals'?0:entries.some(item=>item.language==='svg')?1:entries.some(item=>item.language==='glsl')?2:3;
    const buckets=order.map(type=>{const sources=[...groupsByType.get(type).entries()].sort((a,b)=>priority(a)-priority(b)||idCollator.compare(a[0],b[0]));sources.forEach(entry=>entry[1].sort(compare));const bucket=[];for(let p=0;sources.some(entry=>p<entry[1].length);p++)for(const entry of sources)if(entry[1][p])bucket.push(entry[1][p]);return bucket;});
    const result=[];for(let p=0;buckets.some(bucket=>p<bucket.length);p++)for(const bucket of buckets)if(bucket[p])result.push(bucket[p]);return result;
  }
  function sortedResults(){const key=conditionKey()+'|'+state.sort+'|'+(state.sort==='balanced'?'':state.lang);if(resultMemo?.items===state.items&&resultMemo.key===key)return resultMemo.value;const items=state.items.filter(item=>matches(item));let value;if(state.sort==='balanced')value=balanced(items);else{const field=state.sort==='source'?'sourceName':state.sort==='type'?'category':'title',collator=state.lang==='ko'?koCollator:enCollator;value=items.sort((a,b)=>collator.compare(text(a[field]),text(b[field]))||enCollator.compare(text(a.title),text(b.title))||idCollator.compare(text(a.id),text(b.id)));}resultMemo={items:state.items,key,value};return value;}
  function destroyPreview(el){if(!el)return;try{if(typeof el.destroy==='function')el.destroy();else if(window.MotionPreview&&typeof window.MotionPreview.destroy==='function')window.MotionPreview.destroy(el);}catch(_){}}
  function destroyGallery(){galleryGeneration++;cardVisibility?.disconnect();previewJobs.clear();galleryPreviews.forEach(destroyPreview);galleryPreviews=[];}
  function createPreview(item,compact){
    if(isLinkOnlyReference(item)){
      const label=node('div','preview-missing');
      label.append(node('strong','',t('linkOnlyReference')));
      return label;
    }
    if(isDesignDocument(item)){
      const card=node('div','preview-missing');
      card.append(node('strong','',t('designDocument')),node('span','',t('documentCardHint')));
      return card;
    }
    const subject=originalPreviewSubject(item);
    if(subject&&window.MotionPreview&&typeof window.MotionPreview.create==='function')try{const el=window.MotionPreview.create(subject,{compact,lazy:compact,paused:compact?true:state.paused,lang:state.lang,interaction:compact?false:state.interaction});if(el instanceof HTMLElement)return el;}catch(_){}
    const el=node('div','preview-missing');el.append(node('strong','',t('noPreview')),node('span','',t(item.kind==='reference'?'reviewOriginal':'engineUnavailable')));return el;
  }
  function notify(message){clearTimeout(toastTimer);const toast=$('toast'),host=$('detail-dialog').open?$('detail-dialog'):$('connect-dialog').open?$('connect-dialog'):document.body;if(toast.parentElement!==host)host.append(toast);toast.textContent=message;toast.classList.add('visible');toastTimer=setTimeout(()=>toast.classList.remove('visible'),3500);}
  async function copy(content){try{if(navigator.clipboard&&navigator.clipboard.writeText)await navigator.clipboard.writeText(content);else{const focus=document.activeElement,el=node('textarea');el.value=content;el.setAttribute('readonly','');el.style.cssText='position:fixed;left:-9999px;top:0;';document.body.append(el);el.select();const done=document.execCommand('copy');el.remove();if(focus instanceof HTMLElement)focus.focus({preventScroll:true});if(!done)throw new Error('Clipboard');}notify(t('copied'));}catch(_){notify(t('copyFailed'));}}
  function licenseText(item){return text(item.licenseText,120000)||[t('missingLicense'),text(item.license),safeUrl(item.licenseUrl),sourceUrl(item)].filter(Boolean).join('\n\n');}
  function codeText(item){
    if(isDesignDocument(item))return typeof item.code==='string'?item.code:'';
    const code=text(item.code,300000),notice=text(item.licenseText,120000);
    // Keep host-specific source text exact. JSON cannot carry a comment header,
    // and a C-style wrapper would invalidate Python, Ruby and HTML originals.
    // Their complete upstream notices remain in the license tab and full record.
    if(item.sourceReview)return code;
    if(item.kind==='palette'||item.language==='json'){let parsed;try{parsed=JSON.parse(code);}catch(_){parsed={colors:Array.isArray(item.colors)?item.colors:[]};}return JSON.stringify({attribution:{title:text(item.title),source:sourceUrl(item)||text(item.sourceUrl),license:text(item.license),licenseUrl:safeUrl(item.licenseUrl),licenseText:notice||null},data:parsed},null,2);}
    const header=['Motion Lab: '+text(item.title),'Source: '+(sourceUrl(item)||text(item.sourceUrl)),'License: '+text(item.license),safeUrl(item.licenseUrl)?'License URL: '+safeUrl(item.licenseUrl):'',notice&&!code.includes(notice.trim())?'\n'+notice:''].filter(Boolean).join('\n');
    return item.language==='svg'?'<!--\n'+header.replace(/--/g,'- -')+'\n-->\n'+code:'/*\n'+header.replace(/\*\//g,'* /')+'\n*/\n'+code;
  }
  async function exportResults(){
    const selected=state.results.slice(),scope=state.view,query=state.query,filters=Object.fromEntries(Object.entries(state.filters).map(([field,values])=>[field,[...values]]));$('export-button').disabled=true;
    try{const items=[];for(let offset=0;offset<selected.length;offset+=64)items.push(...await Promise.all(selected.slice(offset,offset+64).map(item=>retrieveItem(item))));const data={version:state.data?.version,updatedAt:state.data?.updatedAt,query,scope,filters,items,sources:state.sources};const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json;charset=utf-8'})),a=node('a');a.href=url;a.download='motion-lab-'+scope+'.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);notify(t('downloaded'));}catch(_){notify(t('downloadFailed'));}finally{$('export-button').disabled=!state.results.length;}
  }
  function translate(){
    ensureIndex();const nextTranslation=JSON.stringify([state.lang,state.view,state.loaded,state.error,state.paused,reduced.matches,state.items.length,state.view==='references'?conditionKey():'']);if(translationKey===nextTranslation)return;translationKey=nextTranslation;
    document.documentElement.lang=state.lang;window.MotionPerformance?.syncControls?.(state.lang);document.title='Motion Lab / '+t(state.view==='design'?'designTitle':state.view==='references'?'referenceTitle':'title');$('library-eyebrow').textContent=state.view==='design'?'SHAPE / PATTERN / MATERIAL':state.view==='references'?'LINK / SOURCE / REVIEW':'CODE / COLOR / MOTION';
    const replacements={'skip-link':'skip','filters-label':'filters','reset-filters':'reset','library-title':state.view==='references'?'referenceTitle':state.view==='design'?'designTitle':'title','library-description':state.view==='references'?'referenceDescription':state.view==='design'?'designDescription':'description','export-button':'export','connect-button':'connect','sort-label':'sort','filter-toggle':'filters','empty-title':state.error?'error':'empty','empty-description':state.error?'loadHint':'emptyDescription','empty-reset':state.error?'retry':'clearAll','previous-page':'previous','next-page':'next','page-input-label':'page','go-page':'go','keyboard-hint':'keyboard','facet-evidence':'facetEvidence','detail-header-label':'details'};
    Object.entries(replacements).forEach(([id,key])=>{$(id).textContent=t(key);});
    if($('repository-link'))$('repository-link').textContent=t('repository');
    if(state.view==='references')$('facet-evidence').textContent=t('referenceFacetEvidence');
    window.MotionControls?.syncPause($('motion-toggle'),state.lang,state.paused,reduced.matches);
    $('search-input').placeholder=state.view==='design'?(state.lang==='ko'?'형상, 패턴, 소재 검색':'Search shapes, patterns, materials'):state.view==='references'?(state.lang==='ko'?'검토한 분야, 효과, 도구 검색':'Search reviewed domains, effects, tools'):t('search');$('search-input').setAttribute('aria-label',t('searchLabel'));
    $('language-button').replaceChildren(document.createTextNode(state.lang.toUpperCase()),node('span','',state.lang==='ko'?'/ EN':'/ KO'));$('language-button').setAttribute('aria-label',state.lang==='ko'?'Switch to English':'한국어로 변경');
    $('detail-language').textContent=state.lang==='ko'?'KO / EN':'EN / KO';$('detail-language').setAttribute('aria-label',state.lang==='ko'?'Switch to English':'한국어로 변경');
    [['detail-close','closeDetails'],['connect-close','closeConnect'],['close-filters','closeFilters'],['facet-sidebar','filters'],['pagination','pagination'],['page-input','page']].forEach(([id,key])=>$(id).setAttribute('aria-label',t(key)));
    [...$('sort-select').options].forEach((option,index)=>{option.textContent=t(['balanced','titleSort','sourceSort','typeSort'][index]);});
    $('page-size-label').textContent=t('pageSize');$('page-size-select').setAttribute('aria-label',t('pageSizeLabel'));$('page-size-select').value=String(state.pageSize);
    const motion=collectionCounts.motion,design=collectionCounts.design,refs=collectionCounts.references;
    $('assets-tab').replaceChildren(document.createTextNode(t('motion')),node('span','',motion.toLocaleString()));$('design-tab').replaceChildren(document.createTextNode(t('design')),node('span','',design.toLocaleString()));$('references-tab').replaceChildren(document.createTextNode(t('references')),node('span','',refs.toLocaleString()));
    $('assets-tab').setAttribute('aria-selected',String(state.view==='motion'));$('design-tab').setAttribute('aria-selected',String(state.view==='design'));$('references-tab').setAttribute('aria-selected',String(state.view==='references'));
    $('catalog-updated').textContent=state.data&&state.data.updatedAt?t('updated')+' '+text(state.data.updatedAt,30).slice(0,10):'';
  }
  function facetName(field,value){return field==='license'?t(value):label(field,value);}
  function setFacet(field,value,selected){
    const values=state.filters[field];
    if(selected)values.add(value);else values.delete(value);
    state.page=0;
    renderLibrary();
  }
  function renderQuickFacets(key){
    const wrapper=$('quick-filters'),root=$('quick-facet-options');
    if(!wrapper||!root||quickFacetsKey===key)return;
    quickFacetsKey=key;
    const focused=document.activeElement?.id,fragment=document.createDocumentFragment();
    $('quick-filters-label').textContent=t('quickFilters');
    for(const [field,value] of QUICK_FACETS[state.view]){
      const selected=state.filters[field].has(value),caption=facetName(field,value),count=facetMemo.counts[field].get(value);
      const chip=button(caption,'quick-facet',()=>setFacet(field,value,!selected));
      chip.id='quick-facet-'+field+'-'+value;
      chip.setAttribute('aria-pressed',String(selected));
      chip.setAttribute('aria-label',t(field)+' · '+caption);
      chip.disabled=!count&&!selected;
      fragment.append(chip);
    }
    root.replaceChildren(fragment);
    wrapper.hidden=false;
    if(focused?.startsWith('quick-facet-'))$(focused)?.focus({preventScroll:true});
  }
  function renderFacets(){
    const key=conditionKey();if(facetDomKey===key+'|'+state.lang)return;const focused=document.activeElement&&document.activeElement.id,fragment=document.createDocumentFragment();
    const fields=Object.entries(FACET_VALUES).filter(([field])=>state.view==='references'||!['referenceDomain','resourceType'].includes(field));
    if(!facetMemo||facetMemo.items!==state.items||facetMemo.key!==key){
      const counts=Object.fromEntries(fields.map(([field,values])=>[field,new Map(values.map(value=>[value,0]))]));
      for(const item of state.items){const m=meta(item);if(state.view==='references'?item.kind!=='reference':item.kind==='reference'||m.domain!==state.view)continue;if(tokens().some(token=>!m.haystack.includes(token)))continue;const failed=Object.keys(state.filters).filter(field=>state.filters[field].size&&!(Array.isArray(m[field])?m[field]:[m[field]]).some(value=>state.filters[field].has(value)));if(failed.length>1)continue;for(const [field] of fields){if(failed.length&&failed[0]!==field)continue;for(const value of Array.isArray(m[field])?m[field]:[m[field]])if(counts[field].has(value))counts[field].set(value,counts[field].get(value)+1);}}
      facetMemo={items:state.items,key,counts};
    }
    for(const [field,values] of fields){
      const selected=state.filters[field],counts=facetMemo.counts[field];
      const available=values.filter(value=>counts.get(value)||selected.has(value));
      available.sort((a,b)=>Number(selected.has(b))-Number(selected.has(a))||counts.get(b)-counts.get(a));
      if(!available.length)continue;
      const group=node('details','facet-group');group.open=openFacets.get(field)===true;
      group.addEventListener('toggle',()=>{if(group.isConnected)openFacets.set(field,group.open);});
      const summary=node('summary');summary.id='facet-heading-'+field;
      summary.append(node('span','',t(field)),node('span','facet-selected-count',selected.size?String(selected.size):''));group.append(summary);
      const options=node('div','facet-options');options.id='facet-options-'+field;
      const limit=Math.max(6,selected.size),expanded=expandedFacets.has(field);
      for(const value of expanded?available:available.slice(0,limit)){
        const row=node('label','facet-option'),input=node('input');input.type='checkbox';input.id='facet-'+field+'-'+value;input.checked=selected.has(value);
        input.addEventListener('change',()=>setFacet(field,value,input.checked));
        row.append(input,node('span','facet-option-label',facetName(field,value)),node('span','facet-count',counts.get(value).toLocaleString()));options.append(row);
      }
      group.append(options);
      if(available.length>limit){
        const toggle=button(expanded?t('fewerFilters'):t('moreFilters')+' ('+(available.length-limit)+')','facet-more',()=>{
          if(expanded)expandedFacets.delete(field);else expandedFacets.add(field);
          facetDomKey='';renderFacets();
        });
        toggle.id='facet-more-'+field;
        toggle.setAttribute('aria-expanded',String(expanded));
        toggle.setAttribute('aria-controls',options.id);
        group.append(toggle);
      }
      fragment.append(group);
    }
    facetDomKey=key+'|'+state.lang;$('facets').replaceChildren(fragment);
    renderQuickFacets(facetDomKey);
    if(focused?.startsWith('facet-'))$(focused)?.focus({preventScroll:true});
  }
  function renderChips(){
    const key=JSON.stringify([state.lang,state.query,...Object.values(state.filters).map(values=>[...values])]);
    if(chipsKey===key)return;
    chipsKey=key;
    const root=$('active-filters'),fragment=document.createDocumentFragment();
    const restoreFocus=()=>{(root.querySelector('button')||$('search-input')).focus({preventScroll:true});};
    if(state.query){
      const chip=button('“'+state.query+'” ×','filter-chip',()=>{clearTimeout(searchTimer);state.query='';$('search-input').value='';state.page=0;renderLibrary();restoreFocus();});
      chip.setAttribute('aria-label',t('removeQuery')+' · '+state.query);fragment.append(chip);
    }
    for(const [field,values] of Object.entries(state.filters))for(const value of values){
      const caption=facetName(field,value),chip=button(caption+' ×','filter-chip',()=>{setFacet(field,value,false);restoreFocus();});
      chip.setAttribute('aria-label',t('remove')+' · '+t(field)+' · '+caption);fragment.append(chip);
    }
    root.replaceChildren(fragment);
    root.hidden=!root.childElementCount;
    root.setAttribute('aria-label',t('activeFilters'));
  }
  function card(item,index){
    const m=meta(item),title=text(item.title,300),source=text(item.sourceName,200),article=node('article','asset-card');
    const action=button('','asset-card-button',()=>openDetail(item,action));
    const count=item.variantCount||variants(item).length,variantLabel=count>1?count+' '+t('variants'):'';
    action.dataset.gridIndex=String(index);
    action.dataset.itemId=text(item.id,250);
    action.setAttribute('aria-label',[title,variantLabel,t('details')].filter(Boolean).join(' · '));
    action.setAttribute('aria-haspopup','dialog');

    const stage=node('div','asset-preview');
    mountCardPreview(stage,item);
    const content=node('h2','asset-card-content'),tags=node('span','asset-card-tags');
    const category=m.resourceType?label('resourceType',m.resourceType):label('assetType',m.assetType);
    const detailTag=m.effects[0]?label('effects',m.effects[0]):m.components[0]?label('components',m.components[0]):'';
    tags.append(node('span','asset-card-category',category));
    if(detailTag)tags.append(node('span','',detailTag.split(' / ')[0]));
    if(variantLabel)tags.append(node('span','variant-badge',variantLabel));
    action.append(node('span','asset-card-title',title),tags);
    content.append(action);

    const reviewTerms=m.license==='review',license=reviewTerms?t('review'):text(item.license,120);
    const footer=node('div','asset-card-footer'),shortReview=state.lang==='ko'?'조건 확인':'Check terms';
    footer.append(node('span','source-name',source),node('span','license-label'+(reviewTerms?' needs-review':''),reviewTerms?shortReview:license));

    const info=node('div','asset-card-info'),fullTitle=node('p','asset-card-info-title',title),facts=node('dl','asset-card-facts');
    info.id='asset-card-info-'+index;
    info.setAttribute('role','tooltip');
    fullTitle.setAttribute('aria-hidden','true');
    action.setAttribute('aria-describedby',info.id);
    const format=item.kind==='reference'?'LINK':isDesignDocument(item)?'MD':item.language==='javascript'?'JS':text(item.language,12).toUpperCase()||'ASSET';
    addMeta(facts,t('format'),format);
    addMeta(facts,t('effects'),m.effects.slice(0,3).map(effect=>label('effects',effect)).join(', '));
    addMeta(facts,t('sourceName'),source);
    addMeta(facts,t('license'),license);
    info.append(fullTitle,facts);
    article.append(stage,content,footer,info);
    article.addEventListener('click',(event)=>{
      if(!event.target.closest('button,a,input,select,textarea'))openDetail(item,action);
    });
    article.addEventListener('pointerenter',()=>delete article.dataset.infoDismissed);
    action.addEventListener('focus',()=>delete article.dataset.infoDismissed);
    return article;
  }
  function dismissCardInfo(){
    $('gallery').querySelectorAll('.asset-card:hover,.asset-card:focus-within').forEach(card=>{card.dataset.infoDismissed='true';});
  }
  function renderLibrary(){
    translate();renderChips();
    if(!state.loaded){destroyGallery();$('gallery').replaceChildren();$('gallery').setAttribute('aria-busy',String(!state.error));$('results-count').textContent=t(state.error?'error':'loading');$('empty-state').hidden=!state.error;$('pagination').hidden=true;$('export-button').disabled=true;if(!state.error)for(let i=0;i<6;i++)$('gallery').append(node('div','loading-card'));return;}
    if(!libraryActive){destroyGallery();$('gallery').replaceChildren();$('gallery').setAttribute('aria-busy','false');return;}
    state.results=sortedResults();const total=state.results.length,pages=Math.max(1,Math.ceil(total/state.pageSize));state.page=Math.max(0,Math.min(pages-1,state.page));renderFacets();destroyGallery();
    const fragment=document.createDocumentFragment();state.results.slice(state.page*state.pageSize,(state.page+1)*state.pageSize).forEach((item,index)=>fragment.append(card(item,index)));$('gallery').replaceChildren(fragment);$('gallery').setAttribute('aria-busy','false');$('results-count').textContent=total.toLocaleString()+' '+t('records');$('empty-state').hidden=total!==0;$('pagination').hidden=!total;
    $('page-range').textContent=(total?state.page*state.pageSize+1:0).toLocaleString()+'-'+Math.min(total,(state.page+1)*state.pageSize).toLocaleString()+' / '+total.toLocaleString();$('page-input').value=String(state.page+1);$('page-input').max=String(pages);$('page-total').textContent='/ '+pages.toLocaleString();$('previous-page').disabled=state.page===0;$('next-page').disabled=state.page>=pages-1;$('export-button').disabled=!total;
  }
  function readerKey(){return state.detail?text(state.detail.id,250)+':'+text(selectedDetail().id,250)+':'+state.detailTab:'';}
  function rememberReader(){const reader=$('detail-reader');if(reader&&state.detail){positions.set(readerKey(),{top:reader.scrollTop,left:reader.scrollLeft});if(positions.size>64)positions.delete(positions.keys().next().value);}}
  function reader(content){const pre=node('pre','code-block',content);pre.id='detail-reader';pre.tabIndex=0;pre.setAttribute('aria-label',detailTabLabel(selectedDetail(),state.detailTab));const position=positions.get(readerKey());if(position)requestAnimationFrame(()=>{if(pre.isConnected){pre.scrollTop=position.top;pre.scrollLeft=position.left;}});return pre;}
  function addMeta(dl,name,value){if(value)dl.append(node('dt','',name),node('dd','',value));}
  function originalProvenance(original,role){return {id:original.id,title:original.title,sourceName:original.sourceName,sourceUrl:original.sourceUrl,license:original.license,licenseUrl:original.licenseUrl,licenseText:original.licenseText,variantRole:role};}
  function provenance(item){const excluded=new Set(['code','licenseText','variants','originalRecord']),value=Object.fromEntries(Object.entries(item).filter(([key])=>!excluded.has(key)));if(localOriginal(item))value.localSource=sourceUrl(item);const repair=state.detail?.repair||item.repair;if(repair?.originalRecord){value.repair={...repair,originalRecord:originalProvenance(repair.originalRecord,'former-primary-record')};}if(state.detail&&originalRecords(state.detail).length>1){value.mergedCollection={id:state.detail.id,aliases:strings(state.detail.aliases,64),selectedVariantId:item.id,consolidation:state.detail.consolidation};value.mergedOriginals=originalRecords(state.detail).map((original)=>originalProvenance(original,state.detail.consolidation?.variantRoles?.[original.id]||'asset'));}return JSON.stringify(value,null,2);}
  function actions(item,allowCopy=true){const el=node('div','detail-actions');if(allowCopy&&item.code&&item.kind!=='reference')el.append(button(t(isDesignDocument(item)?'copyDocument':'copyCode'),'primary-button',()=>copy(codeText(item))));const path=imagePath(item);if(path){const download=node('a','primary-button',t('downloadImage'));download.href=path;download.download=text(item.id,160)+'.jpg';el.append(download);}const original=link(t(localOriginal(item)?'sourceLocal':'sourceOpen'),safeUrl(referenceSourceMember(item)?.url)||sourceUrl(item)),license=link(t('licenseOpen'),safeUrl(item.licenseUrl));if(original)el.append(original);if(license)el.append(license);return el;}
  function syncDetailMotion(control){
    if(!control)return;
    control.textContent=t(state.paused?'play':'pause');
    control.title=reduced.matches?t('reduced'):control.textContent;
    control.setAttribute('aria-disabled',String(reduced.matches));
  }
  function overview(item,panel){
    referenceSourcePicker(item,panel);
    const documentItem=isDesignDocument(item),m=meta(item),subject=originalPreviewSubject(item);
    if(!documentItem){
      const stage=node('div','detail-preview-host');detailPreview=createPreview(item,false);stage.append(detailPreview);panel.append(stage);
    }
    if(verifiedOriginalShaders.has(item))panel.append(node('p','evidence-caption',t('originalShaderInputs')));
    const renderer=subject?.analysis?.preview?.renderer;
    if(subject&&domainOf(subject)==='motion'&&['css','svg','glsl'].includes(renderer)&&detailPreview.dataset.state!=='unavailable'){
      const controls=node('div','detail-actions preview-controls'),motion=button('','outlined-button',toggleMotion);motion.id='detail-motion-toggle';syncDetailMotion(motion);controls.append(motion);if(typeof detailPreview.restart==='function'&&!reduced.matches)controls.append(button(t('restart'),'outlined-button',()=>detailPreview.restart()));
      if(renderer==='css'&&/:hover|:active/.test(text(subject.code,300000))&&typeof detailPreview.setInteraction==='function'){const el=button(t(state.interaction?'deactivate':'activate'),'outlined-button',()=>{state.interaction=!state.interaction;renderDetail();});el.id='detail-interaction-toggle';el.setAttribute('aria-pressed',String(state.interaction));controls.append(el);}panel.append(controls);
    }
    referenceStudyInfo(item,panel);
    panel.append(actions(item));const evidence=m.analysis&&m.analysis.evidence,summary=evidence&&currentDescription(item,state.lang==='ko'?evidence.summaryKO:evidence.summaryEN),bases={code:'codeBasis','color-values':'colorBasis','reviewed-source':'reviewedBasis','source-unavailable':'unavailableBasis','image':'imageBasis',metadata:'metadata'};
    panel.append(node('h3','detail-section-label',t('evidence')),node('p','detail-evidence',summary||t('fallbackEvidence')),node('p','evidence-caption',(evidence?.status==='source-unavailable'?t('unavailableBasis'):evidence&&bases[evidence.basis]?t(bases[evidence.basis]):t('metadataBasis'))+' · '+t('confidence')+': '+t(evidence&&['high','medium','low'].includes(evidence.confidence)?evidence.confidence:'low')));
    const dl=node('dl','metadata');addMeta(dl,item.kind==='reference'?t('referenceDomain'):t('domain'),item.kind==='reference'?label('referenceDomain',m.referenceDomain):t(m.domain));if(m.resourceType)addMeta(dl,t('resourceType'),label('resourceType',m.resourceType));addMeta(dl,t('assetType'),label('assetType',m.assetType));if(item.kind==='image')addMeta(dl,t('imageSize'),String(item.image.width)+' × '+String(item.image.height));['effects','components','useCases','techniques'].forEach((field)=>addMeta(dl,t(field),m[field].map((v)=>label(field,v)).join(', ')));addMeta(dl,t('sourceName'),text(item.sourceName));addMeta(dl,t('license'),text(item.license));addMeta(dl,t('identifier'),text(item.id));addMeta(dl,t('verification'),localOriginal(item)?t('localOriginal'):text(item.verification));addMeta(dl,t('format'),text(item.language).toUpperCase());addMeta(dl,t('tags'),strings(item.tags).join(', '));panel.append(dl);
    if(item.sourceReview){const sourceInfo=node('dl','metadata'),range=item.sourceReview.sourceRange;addMeta(sourceInfo,t('sourceDependencies'),strings(item.sourceReview.dependencies,32).map(value=>text(value,2000)).join(', ')||t('noSourceDependencies'));if(Number.isSafeInteger(range?.startLine)&&Number.isSafeInteger(range?.endLine)&&range.startLine>=1&&range.endLine>=range.startLine&&range.endLine<=1000000)addMeta(sourceInfo,t(documentItem?'documentRange':'sourceRange'),String(range.startLine)+'-'+String(range.endLine));panel.append(sourceInfo);}
    const limits=documentItem?strings(item.sourceReview?.preview?.limitations):subject&&!item.sourceReview?strings(m.analysis?.preview?.limitations):[];
    if(limits.length){panel.append(node('h3','detail-section-label',t(documentItem?'documentLimits':'limits')));const ul=node('ul','preview-limitations');[...new Set(limits)].forEach((v)=>ul.append(node('li','',state.lang==='ko'&&limitationKO[v]?limitationKO[v]:text(v,2000))));panel.append(ul);}if(needsReview(item))panel.append(node('p','legal-warning',t('licenseWarning')));
  }
  function referenceSourcePicker(item,panel){
    const study=item.referenceStudy,preview=item.referenceReview?.preview;if(item.kind!=='reference'||!study?.primaryId||!Array.isArray(study.members)||study.members.length<2||study.members.length>64||!Array.isArray(preview?.memberVariants)||preview.memberVariants.length>63)return;
    const selected=referenceSourceMember(item)||study.members.find(member=>member.id===study.primaryId),label=node('label','sort-control'),select=node('select');select.id='detail-source-select';select.setAttribute('aria-label',state.lang==='ko'?'원본 예제 선택':'Select source example');
    for(const member of study.members){if(!member||typeof member.id!=='string'||member.id!==study.primaryId&&!preview.memberVariants.some(variant=>variant?.sourceId===member.id))continue;const option=node('option','',text(member.title,300));option.value=member.id;select.append(option);}
    select.value=selected?.id||study.primaryId;select.addEventListener('change',()=>{if(!study.members.some(member=>member.id===select.value))return;state.detailSource=select.value;renderDetail(false);$('detail-source-select')?.focus({preventScroll:true});});
    label.append(node('span','',state.lang==='ko'?'원본 예제 선택':'Select source example'),select);panel.append(label);
    if(selected){const source=link(text(selected.title,300),safeUrl(selected.url));if(source)panel.append(source);panel.append(node('p','detail-evidence',text(state.lang==='ko'?selected.summaryKO:selected.summaryEN,1200)));}
  }
  function referenceStudyInfo(item,panel){
    const study=item.referenceStudy;if(item.kind!=='reference'||study?.version!==1||!Array.isArray(study.members)||!study.members.length||study.members.length>64)return;
    const box=node('section','reference-preview-context'),title=state.lang==='ko'?'묶음에 포함된 원본 예제':'Source examples in this study';box.append(node('h3','detail-section-label',title+' ('+study.members.length+')'),node('p','evidence-caption',state.lang==='ko'?'같은 기법의 적용 맥락과 변형을 한 자료로 묶었습니다. 시간과 이징은 원본의 선언값이며 실측값이 아닙니다.':'Related contexts and variations share one study. Timing and easing are source declarations, not measured playback.'));
    const list=node('ol','preview-limitations');
    for(const member of study.members){if(!member||typeof member!=='object')continue;const entry=node('li'),original=link(text(member.title,300),safeUrl(member.url));if(!original)continue;entry.append(original);if(member.titleJA)entry.append(node('p','evidence-caption',text(member.titleJA,300)));entry.append(node('p','detail-evidence',text(state.lang==='ko'?member.summaryKO:member.summaryEN,1200)));const values=[];if(Number.isSafeInteger(member.declaredDurationMs)&&member.declaredDurationMs>0&&member.declaredDurationMs<=600000)values.push(String(member.declaredDurationMs)+' ms');if(member.declaredEasing)values.push(text(member.declaredEasing,300));if(values.length)entry.append(node('p','evidence-caption',(state.lang==='ko'?'기법 선언값: ':'Technique declaration: ')+values.join(' / ')));if(Number.isSafeInteger(member.sourceDemoCycleMs)&&member.sourceDemoCycleMs>0&&member.sourceDemoCycleMs<=600000)entry.append(node('p','evidence-caption',(state.lang==='ko'?'원본 시연 반복주기: ':'Source demo cycle: ')+String(member.sourceDemoCycleMs)+' ms'));list.append(entry);}
    box.append(list);panel.append(box);
    if(Array.isArray(study.relatedAssetIds)&&study.relatedAssetIds.length<=12){ensureIndex();const comparisons=node('div','detail-actions');for(const identifier of study.relatedAssetIds){const candidate=itemsById.get(identifier);if(!candidate||candidate.kind==='reference')continue;const control=button(text(candidate.title,300),'outlined-button',()=>openDetail(candidate,control));control.dataset.itemId=identifier;comparisons.append(control);}if(comparisons.children.length)panel.append(node('h3','detail-section-label',state.lang==='ko'?'기법을 비교할 로컬 자료':'Local mechanism comparisons'),node('p','evidence-caption',state.lang==='ko'?'기법을 비교하기 위한 자료이며 원본과 동일한 구현이라는 의미는 아닙니다.':'Compare the mechanisms; these are not claims of identical implementations.'),comparisons);}
  }
  function renderDetail(remember=true){
    if(!state.detail)return;const focusedId=document.activeElement&&document.activeElement.id;if(remember)rememberReader();destroyPreview(detailPreview);detailPreview=null;const item=selectedDetail(),originals=variants(state.detail),fragment=document.createDocumentFragment(),intro=node('div','detail-intro'),heading=node('h2','',text(item.title,250));heading.id='detail-title';intro.append(node('p','detail-type',label('assetType',meta(item).assetType)+' / '+text(item.language,20).toUpperCase()),heading);const description=currentDescription(item,item.description);if(description)intro.append(node('p','detail-description',description));
    if(originals.length>1){
      const group=node('div','detail-variant-control'),labelEl=node('label','',t('variant')),select=node('select');select.id='detail-variant-select';labelEl.htmlFor=select.id;select.setAttribute('aria-describedby','detail-variant-hint detail-variant-keyboard');originals.forEach((original,index)=>{const option=node('option','',(index+1)+' / '+originals.length+' · '+text(original.title,250)+' · '+text(original.sourceName,150));option.value=text(original.id,250);option.selected=original.id===item.id;select.append(option);});
      select.addEventListener('change',()=>{const original=originals.find((entry)=>entry.id===select.value);if(!original)return;rememberReader();state.detailVariant=original.id;state.interaction=false;if(state.detailTab==='code'&&(!original.code||original.kind==='reference'))state.detailTab='overview';renderDetail(false);$('detail-variant-select').focus({preventScroll:true});});
      const hint=node('p','detail-variant-hint',t('variantHint')),keys=node('p','detail-variant-keyboard',t('variantKeyboard'));hint.id='detail-variant-hint';keys.id='detail-variant-keyboard';group.append(labelEl,select,hint,keys);intro.append(node('p','detail-collection-name',t('mergedCollection')+': '+text(state.detail.title,250)),group);
    }
    fragment.append(intro);
    const tabs=node('div','detail-tabs');tabs.setAttribute('role','tablist');['overview','code','license','provenance'].forEach((tab)=>{if(tab==='code'&&(!item.code||item.kind==='reference'))return;const el=button(detailTabLabel(item,tab),state.detailTab===tab?'active':'',()=>{rememberReader();state.detailTab=tab;renderDetail(false);$('detail-tab-'+tab).focus({preventScroll:true});});el.id='detail-tab-'+tab;el.setAttribute('role','tab');el.setAttribute('aria-selected',String(state.detailTab===tab));tabs.append(el);});fragment.append(tabs);
    const panel=node('div','detail-tab-content');panel.setAttribute('role','tabpanel');
    if(state.detailTab==='overview')overview(item,panel);
    else if(state.detailTab==='code'){const documentItem=isDesignDocument(item),toolbar=node('div','detail-code-toolbar');toolbar.append(node('span','',text(item.language,20).toUpperCase()),button(t(documentItem?'copyDocument':'copyCode'),'primary-button',()=>copy(codeText(item))));panel.append(toolbar,node('p','evidence-caption',t(documentItem?'documentHint':'readHint')),reader(codeText(item)));}
    else if(state.detailTab==='license'){
      if(item.kind==='reference'||hasSourceIllustration(item))panel.append(node('h3','detail-section-label',t(item.kind==='reference'?'sourceLicense':'originalSourceLicense')));
      const toolbar=node('div','detail-code-toolbar');toolbar.append(node('span','',text(item.license,200)),button(t('copyLicense'),'outlined-button',()=>copy(licenseText(item))));panel.append(toolbar);
      if(isDesignDocument(item)&&item.license==='MIT')panel.append(node('p','legal-warning',t('documentLicenseScope')));
      if(needsReview(item))panel.append(node('p','legal-warning',t('licenseWarning')));
      panel.append(reader(licenseText(item)),actions(item,false));
    }
    else panel.append(node('p','evidence-caption',t('provenanceHint')),reader(provenance(item)),actions(item,false));
    panel.append(node('p','evidence-caption source-language-note',t('sourceLanguage')));fragment.append(panel);$('detail-content').replaceChildren(fragment);if(['detail-motion-toggle','detail-interaction-toggle','detail-variant-select'].includes(focusedId)&&$(focusedId))$(focusedId).focus({preventScroll:true});
  }
  async function openDetail(item,source){
    const generation=++detailGeneration;returnId=source.dataset.itemId;
    if(item.detailShard){$('detail-content').replaceChildren(node('p','',t('loading')));$('detail-dialog').showModal();$('detail-close').focus();}
    try{const original=await retrievePreviewItem(item);if(generation!==detailGeneration)return;state.detail=original;state.detailVariant=original.id;state.detailSource=null;state.detailTab=isDesignDocument(original)&&original.code?'code':'overview';state.interaction=false;renderDetail();if(!$('detail-dialog').open)$('detail-dialog').showModal();$('detail-close').focus();}catch(_){if(generation===detailGeneration)$('detail-content').replaceChildren(node('p','',t('error')));}
  }
  function closeDetail(){detailGeneration++;rememberReader();destroyPreview(detailPreview);detailPreview=null;state.paused=true;state.detail=null;state.detailVariant=null;state.detailSource=null;$('detail-content').replaceChildren();if(libraryActive){translate();const card=[...$('gallery').querySelectorAll('[data-item-id]')].find((candidate)=>candidate.dataset.itemId===returnId);(card||$('search-input')).focus({preventScroll:true});}}
  const mcpConfig=()=>JSON.stringify({mcpServers:{'motion-lab':{command:'python',args:[ROOT+'/motionlab/launch_mcp.py','--root',ROOT]}}},null,2);
  const cliCommands=()=>'python scripts/build.py\npython -m motionlab search "bounce" --limit 10 --json\npython -m motionlab search --domain motion --effect mask --component image --limit 20 --json\npython -m motionlab search --domain design --category material --limit 20 --json\npython -m motionlab get animate-bounce --json\npython -m motionlab stats\npython -m motionlab serve --port 8787\npython -m motionlab mcp';
  async function downloadCatalog(file){
    if(!['catalog.json','catalog-index.json'].includes(file))return;
    try{const response=await fetch('./'+file);if(!response.ok)throw new Error('Download');const blob=await response.blob();const url=URL.createObjectURL(blob),a=node('a');a.href=url;a.download=file;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);notify(t('downloadFile'));}catch(_){notify(t('downloadFailed'));}
  }
  function compactSample(){return JSON.stringify({total:state.items.length,sample:state.items.slice(0,3).map(item=>({id:item.id,title:item.title,kind:item.kind,analysis:{assetType:item.analysis?.assetType,effects:item.analysis?.effects,components:item.analysis?.components,useCases:item.analysis?.useCases}}))},null,2);}
  function renderConnect(){
    const body=node('div','connect-body'),heading=node('h2','',t('connectionTitle'));heading.id='connect-title';body.append(heading,node('p','',t('connectionDescription')),link(state.lang==='ko'?'SKILL 다운로드 ↓':'Download SKILL ↓',new URL('./motion-lab-skill.zip',location.href).href));const tabs=node('div','connect-tabs');tabs.setAttribute('role','tablist');['mcp','cli','json'].forEach((tab)=>{const el=button(t(tab),state.connectTab===tab?'active':'',()=>{state.connectTab=tab;renderConnect();$('connect-tab-'+tab).focus({preventScroll:true});});el.id='connect-tab-'+tab;el.setAttribute('role','tab');el.setAttribute('aria-selected',String(state.connectTab===tab));tabs.append(el);});body.append(tabs);const controls=node('div','connect-actions');
    if(state.connectTab==='mcp'){body.append(node('p','',t('mcpAbout')),node('p','legal-warning',t('mcpNote')),node('pre','code-block',mcpConfig()));controls.append(button(t('copyTemplate'),'primary-button',()=>copy(mcpConfig())));}
    else if(state.connectTab==='cli'){body.append(node('p','',t('cliAbout')),node('pre','code-block',cliCommands()));controls.append(button(t('copyCommands'),'primary-button',()=>copy(cliCommands())));}
    else{body.append(node('p','',t('jsonAbout')),node('h3','detail-section-label',t('jsonPaths')),node('pre','code-block data-url-block',new URL('./catalog-browse.json',location.href).href+'\n'+new URL('./llms.txt',location.href).href),node('p','',t('apiNote')),node('pre','code-block','GET '+new URL('../api/search-index?effect=mask&component=image&limit=12&offset=0',location.href).href+'\nGET '+new URL('../api/items/gl-transitions-drop-zone-flicker',location.href).href+'\nGET '+new URL('../api/stats',location.href).href));const sample=node('details','json-sample');sample.append(node('summary','',t('jsonSample')),node('pre','code-block',compactSample()));body.append(sample);controls.append(button(t('fullJson'),'outlined-button',()=>downloadCatalog('catalog.json')),button(t('indexJson'),'outlined-button',()=>downloadCatalog('catalog-index.json')),button(t('exportCurrent'),'outlined-button',exportResults));}
    body.append(controls);$('connect-content').replaceChildren(body);body.querySelectorAll('pre').forEach((pre)=>{pre.tabIndex=0;});
  }
  function setLanguage(lang){if(!['ko','en'].includes(lang)||state.lang===lang)return;rememberReader();state.lang=lang;renderLibrary();if(state.detail)renderDetail();if($('connect-dialog').open)renderConnect();document.dispatchEvent(new CustomEvent('motionlab:language',{detail:{lang:state.lang}}));}
  function toggleLanguage(){setLanguage(state.lang==='ko'?'en':'ko');}
  function setPaused(paused){state.paused=reduced.matches||Boolean(paused);translate();galleryPreviews.forEach((el)=>{if(typeof el.setPaused==='function')el.setPaused(true);});if(detailPreview&&typeof detailPreview.setPaused==='function')detailPreview.setPaused(state.paused);if(state.detail&&state.detailTab==='overview')syncDetailMotion($('detail-motion-toggle'));document.dispatchEvent(new CustomEvent('motionlab:pause',{detail:{paused:state.paused}}));}
  function toggleMotion(){
    if(reduced.matches)return;
    const paused=!state.paused;
    window.MotionControls?.rememberPause(paused);
    setPaused(paused);
  }
  function setActive(active){const next=Boolean(active);if(next===libraryActive)return;libraryActive=next;if(libraryActive){state.paused=true;if(!state.loaded)load();else renderLibrary();}else{if($('detail-dialog').open)$('detail-dialog').close();if($('connect-dialog').open)$('connect-dialog').close();destroyGallery();$('gallery').replaceChildren();destroyPreview(detailPreview);detailPreview=null;}}
  function clearFilters(){clearTimeout(searchTimer);Object.values(state.filters).forEach((values)=>values.clear());state.query='';$('search-input').value='';state.page=0;renderLibrary();}
  function changePage(page){const max=Math.max(1,Math.ceil(state.results.length/state.pageSize));if(!Number.isInteger(page)||page<0||page>=max){notify(t('invalidPage'));return;}state.page=page;renderLibrary();$('library-main').scrollIntoView({block:'start',behavior:'instant'});const first=$('gallery').querySelector('[data-grid-index]');if(first)first.focus({preventScroll:true});}
  function goPage(){const value=$('page-input').value;if(!/^\d{1,5}$/.test(value)){notify(t('invalidPage'));return;}changePage(Number(value)-1);}
  function setView(view){if(!VIEWS.includes(view)||state.view===view)return;state.view=view;state.page=0;Object.values(state.filters).forEach((values)=>values.clear());renderLibrary();}
  function rendered(el){return Boolean(el&&el.isConnected&&el.getClientRects().length&&!el.disabled&&getComputedStyle(el).visibility!=='hidden');}
  function focusControl(el){if(!rendered(el))return false;el.focus({preventScroll:true});el.scrollIntoView({block:'nearest',inline:'nearest'});return true;}
  function focusFirstAsset(){return focusControl($('gallery').querySelector('[data-grid-index]'));}
  function moveGrid(event){
    const current=event.target.closest&&event.target.closest('[data-grid-index]');if(!current||!['ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(event.key))return false;
    const items=[...$('gallery').querySelectorAll('[data-grid-index]')],columns=Math.max(1,getComputedStyle($('gallery')).gridTemplateColumns.split(' ').filter(Boolean).length),index=Number(current.dataset.gridIndex),delta=event.key==='ArrowUp'?-columns:event.key==='ArrowDown'?columns:event.key==='ArrowLeft'?-1:1,next=items[index+delta];
    if(index===0&&event.key==='ArrowLeft')focusControl(rendered($('filter-toggle'))?$('filter-toggle'):$('facets').querySelector('summary'));
    else if(!next&&['ArrowDown','ArrowRight'].includes(event.key))focusControl(!$('next-page').disabled?$('next-page'):$('page-input'));
    else if(!next&&event.key==='ArrowUp')focusControl($('search-input'));
    else if(next)focusControl(next);
    event.preventDefault();return true;
  }
  function navigateKeys(event){
    if(!libraryActive)return;
    if(event.defaultPrevented||event.ctrlKey||event.metaKey||event.altKey)return;
    const target=event.target,scope=$('detail-dialog').open?$('detail-dialog'):$('connect-dialog').open?$('connect-dialog'):document;
    if(target instanceof HTMLElement&&target.matches('pre.code-block')){
      if(event.key==='Enter'){event.preventDefault();focusControl(scope.querySelector('[role="tab"][aria-selected="true"]'));}return;
    }
    if(target instanceof HTMLInputElement&&target.type==='checkbox'&&event.key==='Enter'){event.preventDefault();target.click();return;}
    const arrow=['ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(event.key);
    if(!arrow)return;
    if(scope===document&&target===$('search-input')){if(event.key==='ArrowDown'&&focusFirstAsset())event.preventDefault();else if(event.key==='ArrowUp'){event.preventDefault();focusControl(document.querySelector('.brand'));}return;}
    if(scope===document&&moveGrid(event))return;
    if((target instanceof HTMLSelectElement||(target instanceof HTMLInputElement&&target.type==='number'))&&['ArrowUp','ArrowDown'].includes(event.key))return;
    if(target instanceof HTMLInputElement&&!['checkbox','number'].includes(target.type)||target instanceof HTMLTextAreaElement||target.isContentEditable)return;
    if(scope===document&&event.key==='ArrowDown'&&(target===document.body||target===document.documentElement||target===$('library-main'))&&focusFirstAsset()){event.preventDefault();return;}
    const controls=[...scope.querySelectorAll('button,summary,a[href],input,select,pre[tabindex]')].filter((el)=>rendered(el)&&!el.classList.contains('skip-link'));
    if(!controls.length)return;
    const index=controls.indexOf(target),forward=['ArrowDown','ArrowRight'].includes(event.key),next=index<0?(forward?0:controls.length-1):(index+(forward?1:-1)+controls.length)%controls.length;
    event.preventDefault();focusControl(controls[next]);
  }
  function load(){
    if(loadingPromise)return loadingPromise;
    state.loaded=false;state.error=false;renderLibrary();
    loadingPromise=(async()=>{
      try{
        const data=await fetchJson('catalog-browse.json',32*1024*1024);
        if(data?.browseVersion!==1||!Array.isArray(data.items)||data.items.length>100000||!Array.isArray(data.detailShards))throw new Error('Invalid catalog');
        const ids=new Set();
        for(const item of data.items){
          if(!item||typeof item.id!=='string'||typeof item.title!=='string'||ids.has(item.id)||!/^catalog-details\/[a-f0-9]{64}\.json$/.test(item.detailShard))throw new Error('Invalid browse records');
          ids.add(item.id);
        }
        state.data=data;state.items=data.items;state.sources=Array.isArray(data.sources)?data.sources:[];ensureIndex();state.loaded=true;
        const requested=libraryActive&&!openedInitialItem&&initialItem?itemsById.get(initialItem):null;
        if(requested&&!linkedView)state.view=domainOf(requested);
        renderLibrary();resolveCatalog(data);
        document.dispatchEvent(new CustomEvent('motionlab:catalog-ready',{detail:data}));
        if(requested){
          openedInitialItem=true;
          const trigger=[...$('gallery').querySelectorAll('[data-item-id]')].find(button=>button.dataset.itemId===requested.id);
          void openDetail(requested,trigger||{dataset:{itemId:requested.id}});
        }
        return data;
      }catch(_){state.error=true;renderLibrary();resolveCatalog(null);return null;}
      finally{loadingPromise=null;}
    })();
    return loadingPromise;
  }
  $('language-button').addEventListener('click',toggleLanguage);$('detail-language').addEventListener('click',toggleLanguage);$('motion-toggle').addEventListener('click',toggleMotion);$('reset-filters').addEventListener('click',clearFilters);$('empty-reset').addEventListener('click',()=>state.error?load():clearFilters());$('export-button').addEventListener('click',exportResults);
  document.addEventListener('motionlab:performance-change',()=>{if(window.MotionPerformance?.low)setPaused(true);});
  document.addEventListener('motionlab:pause-preference',event=>{if(libraryActive&&event.detail?.paused)setPaused(true);});
  $('assets-tab').addEventListener('click',()=>setView('motion'));$('design-tab').addEventListener('click',()=>setView('design'));$('references-tab').addEventListener('click',()=>setView('references'));$('previous-page').addEventListener('click',()=>changePage(state.page-1));$('next-page').addEventListener('click',()=>changePage(state.page+1));$('go-page').addEventListener('click',goPage);$('page-input').addEventListener('keydown',(event)=>{if(event.key==='Enter'){event.preventDefault();goPage();}});
  $('sort-select').addEventListener('change',(event)=>{state.sort=['balanced','title','source','type'].includes(event.target.value)?event.target.value:'balanced';state.page=0;renderLibrary();});
  $('page-size-select').addEventListener('change',(event)=>{const size=Number(event.target.value);if(!PAGE_SIZES.has(size)){event.target.value=String(state.pageSize);return;}const offset=state.page*state.pageSize;state.pageSize=size;state.page=Math.floor(offset/size);renderLibrary();});
  const searchInput = $('search-input');
  let composingSearch = false;
  searchInput.value = state.query;
  function applySearch() {
    state.query = text(searchInput.value, 200).trim();
    state.page = 0;
    renderLibrary();
  }
  function queueSearch() {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(applySearch, 140);
  }
  searchInput.addEventListener('compositionstart', () => {
    composingSearch = true;
    clearTimeout(searchTimer);
  });
  searchInput.addEventListener('compositionend', () => {
    composingSearch = false;
    queueSearch();
  });
  searchInput.addEventListener('input', event => {
    if (!composingSearch && !event.isComposing) queueSearch();
  });
  searchInput.addEventListener('keydown', event => {
    // Older Safari can report the IME confirmation after compositionend with keyCode 229.
    if (event.key !== 'Enter' || composingSearch || event.isComposing || event.keyCode === 229) return;
    event.preventDefault();
    clearTimeout(searchTimer);
    applySearch();
    $('gallery').querySelector('button')?.focus();
  });
  $('filter-toggle').addEventListener('click',()=>{const open=document.querySelector('.explorer-layout').classList.toggle('filters-open');$('filter-toggle').setAttribute('aria-expanded',String(open));if(open){const first=$('facets').querySelector('summary');if(first)first.focus();}});
  $('close-filters').addEventListener('click',()=>{document.querySelector('.explorer-layout').classList.remove('filters-open');$('filter-toggle').setAttribute('aria-expanded','false');$('filter-toggle').focus();});
  $('detail-close').addEventListener('click',()=>$('detail-dialog').close());$('detail-dialog').addEventListener('close',closeDetail);$('detail-dialog').addEventListener('click',(event)=>{if(event.target===$('detail-dialog')){const r=event.target.getBoundingClientRect();if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)event.target.close();}});
  $('connect-button').addEventListener('click',()=>{renderConnect();$('connect-dialog').showModal();$('connect-close').focus();});$('connect-close').addEventListener('click',()=>$('connect-dialog').close());$('connect-dialog').addEventListener('close',()=>$('connect-button').focus({preventScroll:true}));
  document.addEventListener('keydown',event=>{
    if(!libraryActive||event.isComposing||event.keyCode===229||(event.target===searchInput&&composingSearch))return;
    if(event.key==='Escape')dismissCardInfo();
    navigateKeys(event);
    if(event.defaultPrevented||event.ctrlKey||event.metaKey||event.altKey||event.key!=='/')return;
    const editing=event.target instanceof HTMLInputElement||event.target instanceof HTMLTextAreaElement||event.target.isContentEditable;
    if(!editing&&!$('detail-dialog').open&&!$('connect-dialog').open){
      event.preventDefault();
      document.querySelector('.header-actions [data-keyboard-help][open]')?.removeAttribute('open');
      $('search-input').focus();
    }
  });
  reduced.addEventListener('change',event=>{
    if(event.matches)setPaused(true);
    else translate();
    if(state.detail&&state.detailTab==='overview')renderDetail();
  });window.addEventListener('pagehide',()=>{destroyGallery();destroyPreview(detailPreview);});
  window.addEventListener('pageshow',(event)=>{if(event.persisted){state.paused=true;renderLibrary();if(state.detail)renderDetail();}});
  window.MotionLabLibrary=Object.freeze({ready:catalogReady,load,setActive,setLanguage,setPaused});
  if(libraryActive)load();
})();





